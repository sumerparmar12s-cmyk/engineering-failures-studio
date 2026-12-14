"""QA harness for the rescue rig. blender -b --python comp/rescue_test.py -- OUTDIR FRAMES [cam: side|hands]
Prints per-frame contact QA; renders FRAMES (comma list) at 25 %."""
import bpy, sys, os, math
sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, rescue, wave as W
A = lib.args(); OUT = A[0]; FR = [int(x) for x in A[1].split(',')] if len(A) > 1 and A[1] else []
CAM = A[2] if len(A) > 2 else 'side'
sc = lib.setup(pct=25, spp=12)
lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 1.0, rot=200)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.0; sun.rotation_euler = (math.radians(60), 0, math.radians(-20))
MOL = W.material(); PL = lib.pbr('planks', 'dark_planks', 1.0)
lib.box('ground', -6, 6, -4, 16, -0.1, 0, lib.flat('g', (0.3, 0.3, 0.3), 0.9))
if os.environ.get('SURF') == '1':
    lib.box('surf', -6, 6, -4, 16, rescue.SURF - 0.02, rescue.SURF, MOL)
R = rescue.build(sc, MOL, PL)
cam, tgt = lib.camera(40)
if CAM == 'side': cam.location = (0.0, 2.2, 1.5); tgt.location = (0.0, 6.0, 1.2)
else: cam.location = (0.55, 4.9, 1.95); tgt.location = (0.0, 6.0, 1.2); cam.data.lens = 55
worst = 0.0
for f in range(0, 82, 3):
    R['update'](f); q = R['qa'](f); print('QA', q, flush=True)
    if q['held']: worst = max(worst, q['gap'])
print('WORST_HELD_GAP', worst)
os.makedirs(OUT, exist_ok=True)
for f in FR:
    R['update'](f); sc.render.filepath = f'{OUT}/f_{f:04d}.jpg'; bpy.ops.render.render(write_still=True)
