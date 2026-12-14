import bpy, sys, math, os
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D)
sys.path.insert(0, D); sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
import lib, people, humanfx as hx
a = lib.args(); out = a[0]; kind = a[1]; mood = a[2] if len(a) > 2 else 'calm'
sc = lib.setup(pct=40, spp=32, w=1080, h=1350)
lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 0.6, rot=200)
rig, ms = people.make(kind, subdiv=1)
body = next(o for o in ms if o.name.endswith('.body'))
hx.skin_detail(body)
for o in ms:
    n = o.name.lower()
    if 't-shirt' in n: hx.fabric(o, (0.42, 0.44, 0.46) if kind == 'roomie' else (0.03, 0.06, 0.16))
    if 'jeans' in n: hx.fabric(o, (0.12, 0.2, 0.34), scale=1500)
    if 'cargo' in n: hx.fabric(o, (0.3, 0.27, 0.2), scale=1200)
if kind == 'roomie':
    hairo = next(o for o in ms if o.name.endswith('.short02')); hairo.hide_render = True
    hx.strand_hair(body, length=0.05, melanin=0.62, redness=0.3, comb=(0.25, 0.45, -0.1))
    hx.stubble(body, melanin=0.6)
else:
    shirt = next(o for o in ms if 't-shirt' in o.name.lower())
    hx.chest_print(shirt, rig, f'{R}/assets/factsphere_tee.png', width=0.2)
if mood.startswith('laugh'):
    v = {'laughA': (1, 1), 'laughB': (-1, 1), 'laughC': (1, -1), 'laughD': (-1, -1)}[mood]
    hx.face(rig, jaw=0.3, smile=1.0, squint=1.0, brow=0.5, sgn=v[0], lev=v[1])
key = bpy.data.objects.new('key', bpy.data.lights.new('key', 'AREA')); sc.collection.objects.link(key)
key.data.energy = 420; key.data.size = 1.5; key.location = (-0.6, -1.8, 1.9); key.rotation_euler = (math.radians(55), 0, math.radians(-35))
rim = bpy.data.objects.new('rim', bpy.data.lights.new('rim', 'AREA')); sc.collection.objects.link(rim)
rim.data.energy = 150; rim.data.size = 1.0; rim.location = (1.0, 1.2, 1.9); rim.rotation_euler = (math.radians(-60), 0, math.radians(140))
cam, tgt = lib.camera(85)
if kind == 'roomie': cam.location = (0.3, -1.15, 1.6); tgt.location = (0, 0, 1.55)
else: cam.location = (0.3, -2.0, 1.45); tgt.location = (0, 0, 1.3)
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
