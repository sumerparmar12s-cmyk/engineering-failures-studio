"""Normalise downloaded CC-BY models to real-world size, metres, Z up, front = +X, base at z=0.
Reads .toolchain/cc_models/<src>.glb (fetch_cc_models.py), writes .toolchain/cc_models/<name>.blend, each with one top empty <NAME> holding the model.
usage: blender -b --python comp/prep.py -- NAME   (elephant|silverado|gas_pump|grill|gas_can)"""
import bpy, sys, mathutils, math, os
R = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '.toolchain', 'cc_models'))
NAME = sys.argv[sys.argv.index('--') + 1]
# target size (metres) on axis, yaw so front faces +X
SPEC = {'chevy_new': ('y', 5.0, 90), 'chevy_used': ('y', 5.0, 90), 'chevy_ruined': ('y', 5.0, 90), 'elephant': ('z', 3.0, -90), 'silverado': ('x', 5.89, 0), 'gas_pump': ('z', 2.1, 0),
        'grill': ('z', 1.12, 0), 'gas_can': ('z', 0.42, 0)}
bpy.ops.wm.read_factory_settings(use_empty=True)
SRC = 'chevy3' if NAME.startswith('chevy') else NAME
bpy.ops.import_scene.gltf(filepath=f'{R}/{SRC}.glb')
if SRC == 'chevy3':                                    # pack holds 3 trucks side by side: keep one
    lo, hi = {'chevy_ruined': (-99, -10), 'chevy_used': (-8, 8), 'chevy_new': (10, 99)}[NAME]
    bpy.context.view_layer.update()
    for o in list(bpy.data.objects):
        if o.type == 'MESH':
            cx = sum((o.matrix_world @ mathutils.Vector(v)).x for v in o.bound_box) / 8
            if not (lo < cx < hi): bpy.data.objects.remove(o)
for o in list(bpy.data.objects):
    if o.name.startswith('Icosphere') or o.type in ('CAMERA', 'LIGHT'): bpy.data.objects.remove(o)
for a in list(bpy.data.actions):
    if 'Camera' in a.name: bpy.data.actions.remove(a)
top = [o for o in bpy.data.objects if o.parent is None]
E = bpy.data.objects.new(NAME.upper(), None); bpy.context.scene.collection.objects.link(E)
for o in top: o.parent = E
PRE = {'silverado': -149.3}
E.rotation_euler = (0, 0, math.radians(PRE.get(NAME, 0)))
bpy.context.view_layer.update()
ms = [o for o in bpy.data.objects if o.type == 'MESH']
pts = [o.matrix_world @ mathutils.Vector(c) for o in ms for c in o.bound_box]
mn = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); mx = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
ax, size, yaw = SPEC[NAME]; i = 'xyz'.index(ax)
s = size / (mx[i] - mn[i]); c = (mn + mx) / 2
yaw += PRE.get(NAME, 0)
E.scale = (s, s, s); E.rotation_euler = (0, 0, math.radians(yaw))
bpy.context.view_layer.update()
pts = [o.matrix_world @ mathutils.Vector(c) for o in ms for c in o.bound_box]
c2 = sum(pts, mathutils.Vector()) / len(pts); z0 = min(p.z for p in pts)
mn2 = mathutils.Vector([min(p[i] for p in pts) for i in range(3)]); mx2 = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
E.location = (-(mn2.x + mx2.x) / 2, -(mn2.y + mx2.y) / 2, -z0)
bpy.context.view_layer.update()
pts = [o.matrix_world @ mathutils.Vector(c) for o in ms for c in o.bound_box]
mn = [round(min(p[i] for p in pts), 2) for i in range(3)]; mx = [round(max(p[i] for p in pts), 2) for i in range(3)]
print('NORM', NAME, 'scale', s, 'bbox', mn, mx, 'meshes', len(ms), 'actions', [a.name for a in bpy.data.actions])
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=f'{R}/{NAME}.blend', compress=True)
