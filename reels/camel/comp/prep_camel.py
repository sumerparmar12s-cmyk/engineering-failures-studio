"""Normalise the CC-BY 'Camel 1' model (MOHMAX1, Sketchfab 306bbbfa...) -> assets/camel_norm.blend:
one mesh 'camel' (body+eyes+nails), real size, head toward +X, feet on z=0, centred."""
import bpy, mathutils, math, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=f'{R}/assets/camel_src.glb')
keep = [o for o in bpy.data.objects if o.type == 'MESH' and any(k in o.name for k in ('DROMEDAR', 'OJO', 'UNA'))]
for o in list(bpy.data.objects):
    if o not in keep and o.type == 'MESH': bpy.data.objects.remove(o)
for o in keep:
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
for o in list(bpy.data.objects):
    if o.type != 'MESH': bpy.data.objects.remove(o)
bpy.ops.object.select_all(action='DESELECT')
for o in keep: o.select_set(True)
bpy.context.view_layer.objects.active = keep[0]
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in keep: o['part'] = 'eye' if 'OJO' in o.name else ('nail' if 'UNA' in o.name else 'body')
body = [o for o in keep if o['part'] == 'body'][0]
vs = [v.co for v in body.data.vertices]
mn = mathutils.Vector([min(v[i] for v in vs) for i in range(3)]); mx = mathutils.Vector([max(v[i] for v in vs) for i in range(3)])
top = max(vs, key=lambda v: v.z)
print('BB', mn, mx, 'TOP', top)
H = 2.3; s = H / (mx.z - mn.z)
yaw = -math.pi / 2 if top.y > (mn.y + mx.y) / 2 else math.pi / 2   # head (highest point) -> +X
M = mathutils.Matrix.Rotation(yaw, 4, 'Z') @ mathutils.Matrix.Scale(s, 4) @ mathutils.Matrix.Translation(-mathutils.Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)))
for o in keep: o.data.transform(M); o.data.update()
print('scale', s, 'yaw', yaw)
bpy.ops.wm.save_as_mainfile(filepath=f'{R}/assets/camel_norm.blend')
