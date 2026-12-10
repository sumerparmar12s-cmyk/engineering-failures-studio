"""Import the CC-BY Tundra (Sketchfab via Objaverse), split wheels, metres, clean paint -> work/truck.blend"""
import bpy, math
from mathutils import Vector, Matrix
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='dl/truck_tundra.glb')
S = 0.0254; CX = 48.1; R = 16.9
AX = {'R': 47.5, 'F': 195.0}
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
# strip brand lettering/emblems (trademarks): door letters, grille + tailgate badges
def bb(o):
    ps = [o.matrix_world @ Vector(c) for c in o.bound_box]
    mn = Vector(map(min, *[tuple(p) for p in ps])); mx = Vector(map(max, *[tuple(p) for p in ps])); return (mn + mx) / 2, mx - mn
gone = 0
for o in list(ms):
    if not o.data.vertices: continue
    c, sz = bb(o)
    if ((c.x < 12 or c.x > 84) and 140 < c.y < 162 and 26 < c.z < 32 and max(sz) < 3) or \
       (c.y > 216 and 36 < c.x < 60 and 30 < c.z < 58 and max(sz) < 10) or (c.y < 8 and 28 < c.x < 68 and 24 < c.z < 52 and max(sz) < 9):
        ms.remove(o); bpy.data.objects.remove(o); gone += 1
print('BADGES removed', gone)
groups = {k: [] for k in ('body', 'FL', 'FR', 'RL', 'RR')}
for o in ms:
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    if not pts: continue
    g = 'body'
    for a, yc in AX.items():
        if all((p.y - yc) ** 2 + (p.z - R) ** 2 < (R + 0.8) ** 2 for p in pts):
            xs = [p.x for p in pts]
            if max(xs) < 20: g = a + 'L'
            elif min(xs) > 76: g = a + 'R'
    groups[g].append(o)
print('GROUPS', {k: len(v) for k, v in groups.items()})
root = bpy.data.objects.new('truck', None); bpy.context.scene.collection.objects.link(root)
out = {}
for g, obs in groups.items():
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
    bpy.ops.object.join(); j = bpy.context.view_layer.objects.active; j.name = 'truck_' + g
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.remove_doubles(threshold=0.001); bpy.ops.object.mode_set(mode='OBJECT')
    try: bpy.ops.mesh.customdata_custom_splitnormals_clear()
    except Exception as e: print('nocn', e)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    # inches -> metres, centre x, y measured from mid-wheelbase, x forward? keep +Y forward
    ymid = (AX['R'] + AX['F']) / 2
    j.data.transform(Matrix.Translation((-CX * S, -ymid * S, 0)) @ Matrix.Scale(S, 4))
    if g != 'body':
        c = Vector((0 if g[1] == 'L' else 0, (AX[g[0]] - ymid) * S, R * S))
        xs = [v.co.x for v in j.data.vertices]; c.x = (min(xs) + max(xs)) / 2
        j.data.transform(Matrix.Translation(-c)); j.location = c
    j.parent = root; out[g] = j
for o in list(bpy.data.objects):
    if o.type == 'EMPTY' and o.name != 'truck': bpy.data.objects.remove(o)
# mirror X? model is built with front at +Y; keep. Paint override
def pbr(name, col, rough, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat; return m
import sys
paint = pbr('paint', (0.32, 0.025, 0.02), 0.32, 0.35, 0.8)
rubber = pbr('rubber', (0.02, 0.02, 0.02), 0.85)
PAINT = sys.argv[sys.argv.index('--') + 1:]
for g, o in out.items():
    for s in o.material_slots:
        if s.material and s.material.name in PAINT: s.material = paint if g == 'body' else rubber
# front bumper/fender: the source has trim faces fighting with the paint skin (speckles). Make the whole zone body colour,
# keeping lights, glass, tyres and black trim, so any remaining overlap is paint-on-paint and invisible.
me_ = out['body'].data; pidx = [i for i, m in enumerate(me_.materials) if m and m.name == 'paint'][0]
nre = 0
for p in me_.polygons:
    m = me_.materials[p.material_index]; mo = m.name if m else ''
    c = p.center
    if c.y > 2.2 and c.z < 1.0 and p.material_index != pidx and (mo == 'black__env_3' or not any(k in mo.lower() for k in ('light', 'glass', 'rubber', 'black', 'g07', 'e04', 'c07'))):
        p.material_index = pidx; nre += 1
print('front faces repainted', nre)
# speckles = smooth-shading across faces with mixed winding: recalc winding + flat shade that zone
import bmesh
bm = bmesh.new(); bm.from_mesh(me_); bm.faces.ensure_lookup_table()
zone = [f for f in bm.faces if f.calc_center_median().y > 2.2 and f.calc_center_median().z < 1.0]
bmesh.ops.recalc_face_normals(bm, faces=zone)
for f in zone: f.smooth = False
bm.to_mesh(me_); bm.free()
print('WHEELS', {g: tuple(round(x, 3) for x in o.location) for g, o in out.items()})
bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath('//') + 'x' if False else 'work/truck.blend')
