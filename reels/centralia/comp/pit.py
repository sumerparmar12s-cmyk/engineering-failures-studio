"""1962 reconstruction (leading theory): trash burning in an old strip-mine pit; the fire slips into an exposed coal seam.
usage: blender -b --python pit.py -- OUTDIR F0 F1 [PCT SPP]      84 frames (18.26-21.04 s). Desaturated 1960s grade is done in the edit."""
import bpy, sys, os, math, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
A = lib.args(); OUT = A[0]; FR = [int(x) for x in A[1].split(',')] if ',' in A[1] else list(range(int(A[1]), int(A[2]) + 1)); PCT = int(A[3]) if len(A) > 3 else 50; SPP = int(A[4]) if len(A) > 4 else 16
sc = lib.setup(PCT, SPP); random.seed(11)
lib.world('farmland_overcast_4k.hdr', 0.7, 60)
WALL = lib.pbr('wall', 'cliff_side', 0.25, tint=(0.62, 0.58, 0.54))
FLOOR = lib.pbr('floor', 'burned_ground_01', 0.5, tint=(0.6, 0.56, 0.52))
SEAM = lib.pbr('seam', 'dark_rock', 0.5, tint=(0.08, 0.075, 0.07), rough=0.35)
# coal seam emission (glowing cracks), made from the studio coal recipe
import importlib.util
spec = importlib.util.spec_from_file_location('M', os.path.join(os.path.dirname(__file__), '../../../3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio/materials.py'))
M = importlib.util.module_from_spec(spec); sys.modules['lib'] = lib; spec.loader.exec_module(M)
COAL = M.coal(True, glow=2.6, scale=0.6)

# pit: floor 4 m below the rim, back wall (+y) with an exposed coal seam band near the bottom
lib.box('floor', -8, 8, -6, 6, -4.2, -4.0, FLOOR)
back = lib.box('back', -8, 8, 3.0, 6, -4.0, 0.0, WALL)
lib.box('seam', -8, 8, 2.75, 3.05, -3.6, -2.9, COAL)       # coal seam outcrop in the back wall
lib.box('left', -8, -5.0, -6, 6, -4.0, 0.0, WALL); lib.box('right', 5.0, 8, -6, 6, -4.0, 0.0, WALL)
for o in bpy.data.objects:
    if o.name in ('back', 'left', 'right'):
        d = o.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('w', 'CLOUDS'); tx.noise_scale = 0.8; d.texture = tx; d.strength = 0.35
        s = o.modifiers.new('s', 'SUBSURF'); s.subdivision_type = 'SIMPLE'; s.levels = s.render_levels = 5; o.modifiers.move(1, 0)
# rim ground + scrub
lib.box('rim', -30, 30, 6, 40, -0.3, 0.0, lib.pbr('rimg', 'leafy_grass', 0.4, tint=(0.55, 0.6, 0.45)))
for k in range(6): lib.gltf('shrub_01', (random.uniform(-7, 7), random.uniform(6.5, 9), 0), random.uniform(0, 360), random.uniform(0.8, 1.3))
for x in (-9, 3, 10): lib.gltf('tree_small_02', (x, random.uniform(10, 14), 0), random.uniform(0, 360), 1.3)
# trash heap against the back wall
TR = Vector((0.3, 1.6, -4.0))
for k in range(14):
    nm = random.choice(['cardboard_box_01', 'cardboard_box_01', 'trashbag', 'trashbag', 'wooden_crate_01', 'old_tyre', 'metal_trash_can', 'barrel_03'])
    s = {'cardboard_box_01': random.uniform(0.8, 1.4), 'trashbag': random.uniform(0.9, 1.2)}.get(nm, 1.0)
    r = lib.gltf(nm, TR + Vector((random.uniform(-1.8, 1.8), random.uniform(-0.8, 0.9), 0)), random.uniform(0, 360), s)
    r.rotation_euler[0] = math.radians(random.uniform(-15, 15)) if nm not in ('metal_trash_can', 'barrel_03') else 0
# loose paper / scraps
PAPER = lib.flat('paper', (0.75, 0.72, 0.66), 0.8)
for k in range(40):
    bpy.ops.mesh.primitive_plane_add(size=random.uniform(0.15, 0.35), location=(TR.x + random.uniform(-2.4, 2.4), TR.y + random.uniform(-1.6, 1.2), -3.99 + random.uniform(0, 0.05)))
    p = bpy.context.object; p.rotation_euler = (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), random.uniform(0, 6)); p.data.materials.append(PAPER)
# fire on the heap + smoke column; firelight
F1V = lib.volume('fire', (TR.x, TR.y, -3.1), (3.6, 1.8, 2.0), 'fire', dens=4.0, speed=1.5, scale=2.8, temp=1500, glow=8, seed=2)
lib.volume('smoke', (TR.x, TR.y + 0.3, 1.0), (4.0, 3.0, 8.0), 'smoke', dens=0.9, speed=1.0, scale=0.9, seed=5, smoke_col=(0.22, 0.21, 0.2))
for i in range(4): lib.flicker_light(f'fl{i}', (TR.x - 1.2 + i * 0.8, TR.y - 0.3, -3.5), 260, 1500, 0.5, seed=i)
# the theory: glow creeping along the seam from the heap (spread grows)
sp = COAL.node_tree.nodes['spread']
for f, v in ((0, 0.6), (40, 1.4), (83, 4.5)): sp.outputs[0].default_value = v; sp.outputs[0].keyframe_insert('default_value', frame=f)
lib.flicker_light('seamglow', (TR.x + 0.4, 2.4, -3.2), 120, 1300, 0.3, seed=9)

cam, tgt = lib.camera(28); cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 4.0
for f in range(0, 84):
    u = f / 83; u = u * u * (3 - 2 * u)
    cam.location = Vector((-3.2, -6.5, 1.2)).lerp(Vector((-1.6, -1.8, -2.3)), u); tgt.location = Vector((0.0, 2.0, -3.2)).lerp(Vector((0.4, 2.7, -3.3)), u)
    cam.keyframe_insert('location', frame=f); tgt.keyframe_insert('location', frame=f)
lib.shake(cam, 0.002, 18)
sc.frame_start, sc.frame_end = 0, 83
if OUT.endswith('.blend'): bpy.ops.wm.save_as_mainfile(filepath=OUT); sys.exit(0)
os.makedirs(OUT, exist_ok=True)
for f in FR:
    p = f'{OUT}/f_{f:04d}.jpg'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
