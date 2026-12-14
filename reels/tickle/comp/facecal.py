import bpy, sys, math, os
D = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, D); sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
import lib, people, humanfx as hx
sc = lib.setup(pct=100, spp=8, w=260, h=260)
lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 0.8, rot=200)
rig, ms = people.make('op', subdiv=0)
for o in ms:
    if 't-shirt' in o.name.lower():
        hx.fabric(o, (0.03, 0.06, 0.16)); print('SHIRTMAT', [s.material.name for s in o.material_slots], o.active_material.name, len(o.data.materials), o.data.materials[0].name)
cam, tgt = lib.camera(85); cam.location = (0.0, -0.75, 1.58); tgt.location = (0, 0, 1.56)
tests = [('base', None, 0, 0)]
for b in ('jaw', 'risorius02.L', 'risorius03.L', 'levator03.L', 'levator05.L', 'oris04.L', 'oris03.L', 'oris07.L', 'orbicularis03.L', 'orbicularis04.L', 'temporalis01.L', 'levator06.L'):
    for ax in ('x', 'z'):
        for v in (0.35, -0.35): tests.append((f'{b}_{ax}{v:+}', b, *(dict(x=(v, 0), z=(0, v))[ax])))
for name, b, x, z in tests:
    for pb in rig.pose.bones: pb.rotation_mode = 'XYZ'; pb.rotation_euler = (0, 0, 0)
    if b: hx.rot(rig, b, x=x, z=z)
    sc.render.filepath = f'{D}/../work/cal/{name}.png'; bpy.ops.render.render(write_still=True)
