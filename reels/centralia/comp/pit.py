"""1962 reconstruction (leading theory): trash burning in an old strip-mine pit; the fire slips into an exposed coal seam.
usage: blender -b --python pit.py -- OUTDIR F0 F1 [PCT SPP]      84 frames (18.26-21.04 s). Desaturated 1960s grade is done in the edit."""
import bpy, sys, os, math, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
A = lib.args(); OUT = A[0]; FR = [int(x) for x in A[1].split(',')] if ',' in A[1] else list(range(int(A[1]), int(A[2]) + 1)); PCT = int(A[3]) if len(A) > 3 else 50; SPP = int(A[4]) if len(A) > 4 else 16
sc = lib.setup(PCT, SPP); random.seed(11)
lib.world('farmland_overcast_4k.hdr', 0.7, 60)
WALL = lib.pbr('wall', 'rock_face_03', 0.5, tint=(0.62, 0.58, 0.54))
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
for k in range(6): lib.gltf_inst('shrub_01', (random.uniform(-7, 7), random.uniform(6.5, 9), 0), random.uniform(0, 360), random.uniform(0.8, 1.3))
for x in (-9, 3, 10): lib.gltf_inst('tree_small_02', (x, random.uniform(10, 14), 0), random.uniform(0, 360), 1.3)
# trash heap: a low charred mound against the back wall, piled with boxes, bags, crates, tyres, paper
TR = Vector((0.0, 1.7, -4.0)); HX, HY, HZ = 2.0, 1.0, 0.55
def hz(x, y):      # mound surface height at (x, y)
    q = 1 - ((x - TR.x) / (HX * 1.12)) ** 2 - ((y - TR.y) / (HY * 1.12)) ** 2
    return max(TR.z, TR.z - 0.35 + (HZ + 0.35) * math.sqrt(max(0.0, q)))
bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=50, size=1, location=(TR.x, TR.y, 0)); mound = bpy.context.object
mound.scale = (HX * 2.5, HY * 2.5, 1); bpy.ops.object.transform_apply(scale=True)
for v in mound.data.vertices:
    w = mound.matrix_world @ v.co; v.co.z = hz(w.x, w.y) + 0.005 + 0.04 * math.sin(w.x * 7.1) * math.sin(w.y * 5.3) * (hz(w.x, w.y) > TR.z + 0.02)
mound.data.update(); bpy.ops.object.shade_smooth(); mound.data.materials.append(FLOOR)
def soot(root, v):      # scorched / dirty: darken the imported base colour (each material once)
    for ob in root.children_recursive:
        for sl in getattr(ob, 'material_slots', []):
            m = sl.material
            if not m or not m.use_nodes or m.get('soot'): continue
            m['soot'] = 1; nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if not b or not b.inputs['Base Color'].links: continue
            hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = v; hs.inputs['Saturation'].default_value = 0.8
            l = b.inputs['Base Color'].links[0]; nt.links.new(l.from_socket, hs.inputs['Color']); nt.links.new(hs.outputs[0], b.inputs['Base Color'])
POOL = ['cardboard_box_01'] * 5 + ['trashbag'] * 5 + ['wooden_crate_01'] * 2 + ['old_tyre'] * 3 + ['barrel_03', 'metal_trash_can']
random.shuffle(POOL)
for k, nm in enumerate(POOL):
    a = random.uniform(0, 6.283); rr = math.sqrt(random.uniform(0.0, 0.85))
    x = TR.x + math.cos(a) * rr * HX * 0.95; y = TR.y + math.sin(a) * rr * HY * 0.95
    if nm == 'metal_trash_can': x, y = TR.x + 2.1, TR.y - 0.9          # one knocked-over can at the edge, not a row of cans
    if nm == 'barrel_03': x, y = TR.x - 2.0, TR.y + 0.2
    z = hz(x, y) - (0.12 if nm in ('trashbag', 'old_tyre') else 0.08)
    s = {'cardboard_box_01': random.uniform(0.9, 1.3)}.get(nm, 1.0)
    r = lib.gltf(nm, (x, y, z), random.uniform(0, 360), s); soot(r, 0.42 if nm == 'cardboard_box_01' else 0.7)
    if nm == 'metal_trash_can': r.rotation_euler = (math.radians(88), 0, math.radians(25)); r.location.z = TR.z + 0.28
    elif nm == 'old_tyre': r.rotation_euler[0] = math.radians(random.uniform(10, 40))
    elif nm != 'barrel_03': r.rotation_euler[0] = math.radians(random.uniform(-18, 18)); r.rotation_euler[1] = math.radians(random.uniform(-15, 15))
# loose paper / scraps around the heap
PAPER = lib.flat('paper', (0.5, 0.47, 0.42), 0.85)
for k in range(22):
    a = random.uniform(0, 6.283); rr = random.uniform(0.75, 1.35)
    x = TR.x + math.cos(a) * rr * HX; y = TR.y + math.sin(a) * rr * HY
    if y > 2.95: continue
    bpy.ops.mesh.primitive_plane_add(size=random.uniform(0.12, 0.3), location=(x, y, max(hz(x, y), TR.z) + 0.01))
    p = bpy.context.object; p.rotation_euler = (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), random.uniform(0, 6)); p.data.materials.append(PAPER)
# open fire: several flame volumes over the heap (little smoke inside them), one smoke column above; firelight
for i, (fx, fy, w, h) in enumerate(((-1.0, 1.6, 1.5, 2.2), (0.1, 1.8, 1.7, 3.0), (1.1, 1.6, 1.5, 2.5), (0.3, 2.4, 1.6, 2.2))):
    lib.volume(f'fire{i}', (fx, fy, hz(fx, fy) - 0.15 + h / 2), (w, w * 0.8, h), 'fire', dens=30.0, speed=2.2, scale=4.0, temp=1800, glow=50, seed=2 + i * 1.7, smoke=0.1, stretch=3.0, flame_h=1.0)
lib.volume('smoke', (TR.x, TR.y + 0.3, 0.8), (3.4, 2.2, 6.4), 'smoke', dens=0.5, speed=1.2, scale=0.9, seed=5, smoke_col=(0.2, 0.19, 0.18))
for i in range(4): lib.flicker_light(f'fl{i}', (TR.x - 1.2 + i * 0.8, TR.y - 0.3, -2.9), 110, 1600, 0.5, seed=i)
# the theory: glow creeping along the seam from the heap (spread grows)
sp = COAL.node_tree.nodes['spread']
for f, v in ((0, 0.6), (40, 1.4), (83, 4.5)): sp.outputs[0].default_value = v; sp.outputs[0].keyframe_insert('default_value', frame=f)
lib.flicker_light('seamglow', (TR.x + 2.2, 2.45, -3.25), 60, 1300, 0.3, seed=9)

cam, tgt = lib.camera(28); cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 4.0
for f in range(0, 84):
    u = f / 83; u = u * u * (3 - 2 * u)
    cam.location = Vector((-2.6, -6.8, 1.0)).lerp(Vector((-0.6, -2.6, -2.7)), u); tgt.location = Vector((0.2, 2.0, -3.3)).lerp(Vector((1.4, 2.8, -3.2)), u)
    cam.keyframe_insert('location', frame=f); tgt.keyframe_insert('location', frame=f)
lib.shake(cam, 0.002, 18)
sc.frame_start, sc.frame_end = 0, 83
if OUT.endswith('.blend'): bpy.ops.wm.save_as_mainfile(filepath=OUT); sys.exit(0)
os.makedirs(OUT, exist_ok=True)
for f in FR:
    p = f'{OUT}/f_{f:04d}.jpg'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
