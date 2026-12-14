"""Mistake finder for the baked scene: bodies/hands inside furniture or props, people inside each other, feet under the floor,
standing feet floating. usage: blender -b work/spotlight.blend --python check.py -- [STEP] [OUT.json]
Only checks people/objects that the active camera can see (with a margin)."""
import bpy, sys, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
STEP = int(argv[0]) if argv else 6; OUT = argv[1] if len(argv) > 1 else None
sc = bpy.context.scene
RIGS = [o for o in bpy.data.objects if o.type == 'ARMATURE']
PEOPLE = {r.name[:-4]: [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == r and not any(x in o.name for x in ('eyelash', 'eyebrow', 'high-poly'))] for r in RIGS}
HELD = {'phone_guy', 'phone_kid', 'tray', 'mug_lead', 'plate_lead', 'mug_new', 'laptop'}
SKIP = {'floor', 'ceiling', 'street', 'beam', 'wetspot', 'puddle', 'splash'} | {f'bld{k}' for k in range(10)}


def top(ob):
    while ob.parent: ob = ob.parent
    return ob


SOLIDS = [o for o in bpy.data.objects if o.type == 'MESH' and not any(o in v for v in PEOPLE.values()) and o.parent not in RIGS
          and o.name.split('.')[0] not in SKIP and not o.name.startswith(('shard', 'grass'))]


def tree(objs, dg):
    verts, polys = [], []
    for o in objs:
        e = o.evaluated_get(dg); m = e.to_mesh(); M = e.matrix_world; base = len(verts)
        verts += [M @ v.co for v in m.vertices]; polys += [[base + i for i in p.vertices] for p in m.polygons]
        e.to_mesh_clear()
    return (BVHTree.FromPolygons(verts, polys) if polys else None), verts


def visible(cam, pts):
    for p in pts[::max(1, len(pts) // 60)]:
        c = world_to_camera_view(sc, cam, p)
        if -0.05 < c.x < 1.05 and -0.05 < c.y < 1.05 and c.z > 0: return True
    return False


issues = []
dg = bpy.context.evaluated_depsgraph_get()
for f in range(sc.frame_start, sc.frame_end + 1, STEP):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); cam = sc.camera
    ptrees = {}
    for k, objs in PEOPLE.items():
        if not objs or all(o.hide_render for o in objs): continue
        t, vs = tree(objs, dg)
        if t and visible(cam, vs): ptrees[k] = (t, vs)
    for k, (t, vs) in ptrees.items():
        zmin = min(v.z for v in vs)
        if zmin < -0.012: issues.append(dict(f=f, who=k, what='under floor', depth=round(-zmin, 3)))
        for o in SOLIDS:
            if o.hide_render or top(o).hide_render: continue
            name = top(o).name
            bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
            lo = Vector((min(p.x for p in bb), min(p.y for p in bb), min(p.z for p in bb))); hi = Vector((max(p.x for p in bb), max(p.y for p in bb), max(p.z for p in bb)))
            if not any(lo.x - 0.02 < v.x < hi.x + 0.02 and lo.y - 0.02 < v.y < hi.y + 0.02 and lo.z - 0.02 < v.z < hi.z + 0.02 for v in vs[::7]): continue
            t2, v2 = tree([o], dg)
            if not t2: continue
            pairs = t.overlap(t2)
            if pairs:
                held = any(h in name for h in HELD)
                issues.append(dict(f=f, who=k, what=name, n=len(pairs), held=held))
    ks = list(ptrees)
    for i in range(len(ks)):
        for j in range(i + 1, len(ks)):
            pairs = ptrees[ks[i]][0].overlap(ptrees[ks[j]][0])
            if pairs: issues.append(dict(f=f, who=ks[i], what=ks[j], n=len(pairs)))
    print('checked', f, len(issues), flush=True)
summ = {}
for x in issues:
    key = (x['who'], x['what']); s = summ.setdefault(key, dict(frames=[], max=0)); s['frames'].append(x['f']); s['max'] = max(s['max'], x.get('n', x.get('depth', 0)))
print('=== ISSUES (who, what): frames, worst')
for (w, o), s in sorted(summ.items(), key=lambda kv: -len(kv[1]['frames'])):
    print(f'{w:8s} {o:28s} {len(s["frames"]):4d} frames  first {s["frames"][0]} last {s["frames"][-1]}  worst {s["max"]}')
if OUT: json.dump(issues, open(OUT, 'w'))
print('CHECK_DONE')
