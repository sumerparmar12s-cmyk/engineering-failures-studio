"""Locomotion QA: worker walks, looks back, breaks into a run. Prints foot drift; renders a side-view sheet.
blender -b --python comp/loco_test.py -- OUTDIR"""
import bpy, sys, os, math
sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio'); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
OUT = lib.args()[0]
sc = lib.setup(pct=25, spp=8)
import people, locomotion as L
addon = __import__('addon_utils'); addon.enable('io_anim_bvh', default_set=True)
lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 1.0)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 3; sun.rotation_euler = (0.9, 0, 0.4)
lib.box('ground', -10, 10, -20, 20, -0.1, 0, lib.flat('g', (0.35, 0.34, 0.32), 0.9))
for k in range(-20, 21, 2): lib.box('m', -3, 3, k - 0.02, k + 0.02, 0, 0.002, lib.flat('m', (0.9, 0.9, 0.9)))
rig, ms = people.make('worker')
G = L.load_gaits(); M = L.Mover(rig, G)
sm = lambda a, b, f: max(0, min(1, (f - a) / (b - a))) ** 2 * (3 - 2 * max(0, min(1, (f - a) / (b - a))))
M.plan(path=[(0, 8), (0, -30)], speed=lambda f: 1.35 + (4.2 - 1.35) * sm(24, 40, f), run=lambda f: sm(24, 36, f),
       look=lambda f: 85 * sm(8, 16, f) * (1 - sm(22, 30, f)))
M.bake(0, 90)
print('DRIFT', L.foot_drift(rig, 0, 90, verbose=True)); sys.exit(0) if os.environ.get('NORENDER') else None
cam, tgt = lib.camera(50); cam.location = (3.5, -1.5, 1.5)
cn = tgt.constraints.new('COPY_LOCATION'); cn.target = rig; cn.subtarget = 'root'; cn.use_z = False
os.makedirs(OUT, exist_ok=True)
for f in (12, 18, 40, 50):
    sc.frame_set(f); sc.render.filepath = f'{OUT}/f_{f:04d}.jpg'; bpy.ops.render.render(write_still=True)
