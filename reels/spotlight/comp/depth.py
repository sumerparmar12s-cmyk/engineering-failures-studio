"""How deep is each overlap check.py found? For (person, object) at a few frames: max penetration depth and the body part.
usage: blender -b work/spotlight.blend --python depth.py -- work/issues.json"""
import bpy, sys, json, collections
from mathutils import Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]
I = json.load(open(argv[0])); sc = bpy.context.scene
by = collections.defaultdict(list)
for x in I:
    if x['what'] != 'under floor': by[(x['who'], x['what'])].append(x['f'])


def top(o):
    while o.parent: o = o.parent
    return o


import os
ONLY = os.environ.get('PAIRS', '').split(',') if os.environ.get('PAIRS') else None
for (who, what), frs in sorted(by.items()):
    if ONLY and who not in ONLY: continue
    rig = bpy.data.objects[who + '_rig'] if who + '_rig' in bpy.data.objects else None
    if not rig: continue
    pm = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig and not any(s in o.name for s in ('eyelash', 'eyebrow', 'high-poly'))]
    om = [o for o in bpy.data.objects if o.type == 'MESH' and (top(o).name == what or o.name == what)]
    worst = (0, None, None, None)
    for f in frs[:: max(1, len(frs) // 5)]:
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        vs, ps = [], []
        for o in om:
            e = o.evaluated_get(dg); m = e.to_mesh(); M = e.matrix_world; b = len(vs)
            vs += [M @ v.co for v in m.vertices]; ps += [[b + i for i in p.vertices] for p in m.polygons]; e.to_mesh_clear()
        if not ps: continue
        T = BVHTree.FromPolygons(vs, ps)
        lo = Vector([min(v[i] for v in vs) for i in range(3)]); hi = Vector([max(v[i] for v in vs) for i in range(3)])
        for o in pm:
            e = o.evaluated_get(dg); m = e.to_mesh(); M = e.matrix_world
            for v in m.vertices:
                p = M @ v.co
                if not all(lo[i] - 0.01 < p[i] < hi[i] + 0.01 for i in range(3)): continue
                loc, n, idx, d = T.find_nearest(p)
                if loc is None: continue
                if (p - loc).dot(n) < 0 and d > worst[0]:
                    og = o.original; grp = max(v.groups, key=lambda g: g.weight).group if len(v.groups) else -1
                    gn = sorted(((g.weight, og.vertex_groups[g.group].name) for g in v.groups if og.vertex_groups[g.group].name not in ('Left', 'Right', 'Mid')), reverse=True)
                    worst = (d, f, o.name, (gn[0][1] if gn else '?') + ' @ ' + str(tuple(round(c, 2) for c in p)) + ' obj ' + str(tuple(round(c, 2) for c in loc)))
            e.to_mesh_clear()
    print(f'DEPTH {who:8s} {what:30s} {len(frs):4d} fr  max {worst[0] * 100:5.1f} cm at f{worst[1]} {worst[2]} / {worst[3]}', flush=True)
