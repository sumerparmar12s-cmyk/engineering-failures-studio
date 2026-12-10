"""Cross-section of the ground under Centralia: town on top, rock layers, a burning coal seam with an old mine tunnel.
usage: blender -b --python under.py -- SHOT OUTDIR F0 F1 [PCT SPP]
SHOT = dive  (8.8-13.76 s: close on the burning tunnel, pull back to reveal the town)  147 frames
       wide  (21.0-28.2 s: wide 3/4 view; bore pipes go in, fire spreads, houses sink)   216 frames"""
import bpy, sys, os, math, random
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
A = lib.args(); SHOT = A[0]; OUT = A[1]; FR = [int(x) for x in A[2].split(',')] if ',' in A[2] else list(range(int(A[2]), int(A[3]) + 1)); PCT = int(A[4]) if len(A) > 4 else 50; SPP = int(A[5]) if len(A) > 5 else 16
sc = lib.setup(PCT, SPP); random.seed(3)
sc.cycles.max_bounces = 4
lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 0.55, 140, cam_col=(0.012, 0.012, 0.014))
X0, X1, Y1 = -14.0, 14.0, 26.0            # block extent (cut face at y=0, camera on -y)
SEAM0, SEAM1 = -22.0, -18.0                # coal seam
TZ0, TZ1, TY = -21.6, -19.3, 3.2           # tunnel floor / roof / depth (open to the cut face)

# ---------- materials ----------
SOIL = lib.pbr('soil', 'excavated_soil_wall', 0.35, tint=(0.85, 0.72, 0.6))
ROCK = lib.pbr('rock', 'cliff_side', 0.1, tint=(0.75, 0.68, 0.6))
ROCK2 = lib.pbr('rock2', 'rock_face_03', 0.12, tint=(0.55, 0.53, 0.5))
SHALE = lib.pbr('shale', 'dark_rock', 0.18, tint=(0.5, 0.48, 0.46))
GRASS = lib.pbr('grass', 'leafy_grass', 0.25, tint=(0.62, 0.8, 0.5))
ROAD = lib.pbr('road', 'asphalt_02', 0.2, tint=(0.7, 0.7, 0.7))


def coal_mat():
    """Black glossy coal; burning cracks glow where the fire mask (x-range, animated) allows."""
    m = lib.pbr('coal', 'dark_rock', 0.3, tint=(0.09, 0.085, 0.08), rough=0.35, bump=1.4); t = m.node_tree; b = t.nodes['Principled BSDF']
    tc = t.nodes.new('ShaderNodeTexCoord')
    nz = t.nodes.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 0.9; nz.inputs['Detail'].default_value = 8; nz.inputs['Roughness'].default_value = 0.65
    lib._frame_driver(nz.inputs['W'], 'frame*0.25/30'); t.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    vr = t.nodes.new('ShaderNodeTexVoronoi'); vr.feature = 'DISTANCE_TO_EDGE'; vr.inputs['Scale'].default_value = 1.6; t.links.new(tc.outputs['Object'], vr.inputs['Vector'])
    cr = t.nodes.new('ShaderNodeMapRange'); cr.inputs[1].default_value = 0.0; cr.inputs[2].default_value = 0.06; cr.inputs[3].default_value = 1; cr.inputs[4].default_value = 0
    t.links.new(vr.outputs['Distance'], cr.inputs[0])
    hot = t.nodes.new('ShaderNodeMapRange'); hot.inputs[1].default_value = 0.56; hot.inputs[2].default_value = 0.78; t.links.new(nz.outputs[0], hot.inputs[0])
    mx = t.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'; t.links.new(cr.outputs[0], mx.inputs[0]); t.links.new(hot.outputs[0], mx.inputs[1])
    gl = t.nodes.new('ShaderNodeMath'); gl.operation = 'ADD'; t.links.new(mx.outputs[0], gl.inputs[0]); t.links.new(hot.outputs[0], gl.inputs[1]); gl.inputs[1].default_value = 0
    # fire extent along x: |x - c| < spread  (spread is keyed on the 'spread' value node)
    sep = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['Object'], sep.inputs[0])
    ab = t.nodes.new('ShaderNodeMath'); ab.operation = 'ABSOLUTE'; t.links.new(sep.outputs[0], ab.inputs[0])
    sp = t.nodes.new('ShaderNodeValue'); sp.name = 'spread'; sp.outputs[0].default_value = 30
    d = t.nodes.new('ShaderNodeMath'); d.operation = 'SUBTRACT'; t.links.new(sp.outputs[0], d.inputs[0]); t.links.new(ab.outputs[0], d.inputs[1])
    msk = t.nodes.new('ShaderNodeMapRange'); msk.inputs[1].default_value = 0; msk.inputs[2].default_value = 2.5; t.links.new(d.outputs[0], msk.inputs[0])
    g2 = t.nodes.new('ShaderNodeMath'); g2.operation = 'MULTIPLY'; t.links.new(gl.outputs[0], g2.inputs[0]); t.links.new(msk.outputs[0], g2.inputs[1])
    ramp = t.nodes.new('ShaderNodeValToRGB'); e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = (0, 0, 0, 1); e[1].position = 1.0; e[1].color = (1.0, 0.55, 0.12, 1)
    mid = e.new(0.45); mid.color = (0.55, 0.06, 0.0, 1)
    t.links.new(g2.outputs[0], ramp.inputs[0]); t.links.new(ramp.outputs[0], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 3.2
    return m


COAL = coal_mat()
WOOD = lib.pbr('timber', 'wood_planks_dirt', 0.6, tint=(0.35, 0.27, 0.2))
CHAR = lib.pbr('char', 'wood_planks_dirt', 0.6, tint=(0.06, 0.05, 0.045), rough=0.9)

# ---------- the block of ground: layers ----------
L = [(-0.0, -1.4, SOIL), (-1.4, -6.5, ROCK), (-6.5, -9.0, SHALE), (-9.0, -15.5, ROCK2), (-15.5, -18.0, SHALE), (SEAM1, SEAM0, COAL), (-22.0, -27.0, SHALE), (-27.0, -40.0, ROCK)]
tun = lib.box('tunnel_cut', X0 - 1, X1 + 1, -1, TY, TZ0, TZ1)
gal = [lib.box(f'gal{i}', gx - 1.3, gx + 1.3, TY - 0.5, 14.0, TZ0, TZ1 - 0.3) for i, gx in enumerate((-8.5, 0.5, 8.0))]
layers = []
for z1, z0, m in L:
    o = lib.box('layer', X0, X1, 0, Y1, z0, z1, m); layers.append(o)
    if m is COAL:
        lib.cut(o, tun)
        for g in gal: lib.cut(o, g)
# thin top: grass
top = lib.box('lawn', X0, X1, 0, Y1, -0.02, 0.0, GRASS)

# ---------- mine timber sets along the tunnel ----------
TIMB = []
for i, x in enumerate([X0 + 1.2 + 2.2 * k for k in range(13)]):
    burnt = random.random() < 0.5
    mt = CHAR if burnt else WOOD
    for yy in (0.35, TY - 0.3):
        p = lib.box(f'post{i}', x - 0.13, x + 0.13, yy - 0.13, yy + 0.13, TZ0, TZ1 - 0.25, mt, 0.02)
        p.rotation_euler[0] = math.radians(random.uniform(-3, 3)); TIMB.append(p)
    cap = lib.box(f'cap{i}', x - 0.15, x + 0.15, 0.15, TY - 0.1, TZ1 - 0.28, TZ1 - 0.02, mt, 0.02)
    cap.rotation_euler[1] = math.radians(random.uniform(-2, 2))
    if random.random() < 0.25: cap.rotation_euler[0] = math.radians(random.uniform(4, 9))   # sagging
# rubble on the floor
for k in range(60):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=random.uniform(0.08, 0.3), location=(random.uniform(X0 + 0.5, X1 - 0.5), random.uniform(0.3, TY - 0.2), TZ0 + 0.05))
    r = bpy.context.object; r.scale = (1, random.uniform(0.6, 1.2), random.uniform(0.4, 0.7)); r.data.materials.append(COAL)
    r.rotation_euler = [random.uniform(0, 6.28) for _ in range(3)]
    r.data.materials[0] = SHALE
# old rails
RAIL = lib.flat('rail', (0.16, 0.1, 0.07), 0.5, 0.8)
for yy in (1.1, 1.9):
    lib.box('rail', X0, X1, yy - 0.03, yy + 0.03, TZ0, TZ0 + 0.09, RAIL)

# ---------- fire in the tunnel (main light) ----------
FIRES = []
for i, (cx, w) in enumerate(((-9.5, 7.0), (-2.0, 6.5), (5.0, 6.0), (11.0, 5.0))):
    FIRES.append(lib.volume(f'fire{i}', (cx, TY / 2 + 0.2, (TZ0 + TZ1) / 2), (w, TY - 0.3, TZ1 - TZ0 - 0.05), 'fire', dens=5.0, speed=1.1, scale=2.2, temp=1250, glow=5, seed=i * 3.1))
for i, gx in enumerate((-8.5, 0.5, 8.0)):
    FIRES.append(lib.volume(f'gfire{i}', (gx, 8.5, (TZ0 + TZ1) / 2 - 0.15), (2.4, 10, TZ1 - TZ0 - 0.4), 'fire', dens=5.0, speed=1.0, scale=2.0, temp=1200, glow=4, seed=10 + i))
LIGHTS = []
for i in range(9):
    x = X0 + 1.5 + i * (X1 - X0 - 3) / 8
    LIGHTS.append(lib.flicker_light(f'fl{i}', (x, TY * 0.5, TZ0 + 0.4), 450, 1450, 0.8, seed=i))
for i, gx in enumerate((-8.5, 0.5, 8.0)):
    LIGHTS.append(lib.flicker_light(f'gl{i}', (gx, 9.0, TZ0 + 0.6), 350, 1350, 0.8, seed=20 + i))

# ---------- fissures: smoke paths from the seam up to the surface ----------
GLOWF = bpy.data.materials.new('fissure'); GLOWF.use_nodes = True; gb = GLOWF.node_tree.nodes['Principled BSDF']
gb.inputs['Base Color'].default_value = (0.01, 0.008, 0.006, 1); gb.inputs['Emission Color'].default_value = (1.0, 0.3, 0.05, 1); gb.inputs['Roughness'].default_value = 0.9
_t = GLOWF.node_tree; _g = _t.nodes.new('ShaderNodeNewGeometry'); _s = _t.nodes.new('ShaderNodeSeparateXYZ'); _t.links.new(_g.outputs['Position'], _s.inputs[0])
_m = _t.nodes.new('ShaderNodeMapRange'); _m.inputs[1].default_value = -18.5; _m.inputs[2].default_value = -12.0; _m.inputs[3].default_value = 1.6; _m.inputs[4].default_value = 0.0
_t.links.new(_s.outputs[2], _m.inputs[0]); _t.links.new(_m.outputs[0], gb.inputs['Emission Strength'])
VENTS = [(-10.5, 6.0), (-3.5, 9.0), (4.5, 5.5), (10.0, 10.0)]
for i, (vx, vy) in enumerate(VENTS):
    cu = bpy.data.curves.new(f'fis{i}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.03; cu.bevel_resolution = 1
    sp = cu.splines.new('POLY'); pts = []
    x = vx + random.uniform(-2, 2)
    for k, z in enumerate([SEAM1 + 0.1 + (SEAM0 - SEAM1) * 0] + [SEAM1 - (SEAM1 - 0) * f for f in (0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0)]):
        x += random.uniform(-0.9, 0.9) * (0 if k == 0 else 1)
        pts.append((x if k < 7 else vx * 0.6 + x * 0.4, -0.01, min(z, -0.05)))
    sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts): p.co = (*c, 1)
    ob = bpy.data.objects.new(f'fis{i}', cu); sc.collection.objects.link(ob); cu.materials.append(GLOWF)

# ---------- surface: road, houses, trees, smoke vents ----------
rd = lib.box('road', X0, X1, 2.0, 5.2, 0.0, 0.03, ROAD)
SIDING = [lib.pbr(f'siding{i}', 'weathered_plank_siding', 0.5, paint=c) for i, c in enumerate(((0.82, 0.8, 0.74), (0.45, 0.55, 0.65), (0.75, 0.62, 0.45), (0.6, 0.64, 0.56)))]
ROOF = lib.pbr('roof', 'dark_planks', 0.5, tint=(0.25, 0.22, 0.21))
WIN = lib.flat('win', (0.05, 0.06, 0.07), 0.08)
TRIM = lib.flat('trim', (0.85, 0.85, 0.82), 0.5)
HOUSES = []


def house(name, x, y, w, d, h, mat, rot=0):
    r = lib.house(name, x, y, w, d, h, mat, ROOF, TRIM, WIN, rot); HOUSES.append(r); return r


for i, x in enumerate((-10.6, -5.4, -0.2, 5.0, 10.2)):
    house(f'h{i}', x, 10.5 + random.uniform(-0.4, 0.4), 4.6, 6.5, 5.6 + random.uniform(-0.3, 0.4), SIDING[i % 4])
for i, x in enumerate((-12, -6.5, -1.0, 4.3, 9.6)):
    house(f'k{i}', x + 1.0, 21.0, 4.4, 6.0, 5.4, SIDING[(i + 2) % 4], 180)
TREES = [lib.gltf('tree_small_02', (x, y, 0), random.uniform(0, 360), random.uniform(0.8, 1.1)) for x, y in ((-13, 1.2), (-7.8, 15), (2.6, 14.5), (7.6, 1.0), (12.8, 15.5), (-2.6, 1.0))]
SMOKE = []
for i, (vx, vy) in enumerate(VENTS):
    SMOKE.append(lib.volume(f'vent{i}', (vx, vy, 4.5), (3.0, 3.0, 9.0), 'smoke', dens=0.9, speed=0.7, scale=0.9, seed=30 + i, smoke_col=(0.55, 0.55, 0.55), edge=0.45))      # wide soft edge: no box-shaped columns
# soft daylight on the town
sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 2.2; sun.angle = math.radians(3); sun.color = (1.0, 0.93, 0.85)
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(-50), math.radians(10), math.radians(-25))
# faint rim from below so the cut face isn't pitch black away from the fire
fill = bpy.data.lights.new('fill', 'AREA'); fill.energy = 2500; fill.size = 30; fill.color = (0.75, 0.8, 1.0)
fo = bpy.data.objects.new('fill', fill); sc.collection.objects.link(fo); fo.location = (0, -40, -10); fo.rotation_euler = (math.radians(90), 0, 0)

# ---------- shots ----------
cam, tgt = lib.camera(24)
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 5.6; cam.data.dof.focus_object = tgt


def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def lerp(a, b, u): return tuple(a[i] + (b[i] - a[i]) * u for i in range(len(a)))


def pathkeys(keys, lens=None, n=None):
    """keys: list of (frame, cam_pos, tgt_pos, lens); per-frame smoothstep between keys (written as linear keyframes every frame)."""
    for f in range(keys[0][0], keys[-1][0] + 1):
        for (fa, pa, ta, la), (fb, pb, tb, lb) in zip(keys, keys[1:]):
            if fa <= f <= fb:
                u = ease((f - fa) / max(1, fb - fa)); cam.location = lerp(pa, pb, u); tgt.location = lerp(ta, tb, u); cam.data.lens = la + (lb - la) * u
                cam.keyframe_insert('location', frame=f); tgt.keyframe_insert('location', frame=f); cam.data.keyframe_insert('lens', frame=f); break


spread = COAL.node_tree.nodes['spread'].outputs[0]
if SHOT == 'dive':
    # 0..62: slow push on the burning tunnel; 62..146: pull back and up to the town
    pathkeys([(0, (-2.0, -4.2, -20.7), (1.5, 2.2, -20.3), 22), (60, (-1.4, -2.8, -20.6), (1.5, 2.4, -20.4), 22),
              (146, (0.0, -44.0, -2.5), (0.0, 6.0, -9.5), 34)])
    sc.frame_start, sc.frame_end = 0, 146
    lib.shake(cam, 0.003, 14)
elif SHOT == 'wide':
    # bore pipes slide into the ground (0-60), fire spreads along the seam, houses sink 160-215
    vn = COAL.node_tree.nodes['spread']
    for f, v in ((0, 9.0), (60, 9.0), (150, 30.0)): vn.outputs[0].default_value = v; vn.outputs[0].keyframe_insert('default_value', frame=f)
    PIPE = lib.flat('pipe', (0.3, 0.3, 0.32), 0.35, 1.0)
    for i, px in enumerate((-6.0, 2.5, 7.0)):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=22, location=(px, 0.9, 11)); p = bpy.context.object; p.data.materials.append(PIPE)
        lib.key(p, 'location', [(0 + i * 8, (px, 0.9, 13.0)), (55 + i * 8, (px, 0.9, -8.0))])
        rig = lib.box(f'rig{i}', px - 0.8, px + 0.8, 0.1, 1.7, 0.0, 0.6, lib.flat('rigc', (0.75, 0.55, 0.1), 0.5)); rig.parent = None
    pathkeys([(0, (-30.0, -46.0, 12.0), (0.0, 8.0, -12.0), 35), (215, (-18.0, -52.0, 8.0), (0.0, 8.0, -12.5), 35)])
    for i, h in enumerate(HOUSES):          # the town is moved away: houses go one by one
        f0 = 158 + int(i * 4.5)
        lib.key(h, 'scale', [(f0, (1.0, 1.0, 1.0)), (f0 + 9, (0.001, 0.001, 0.001))])
    for v in SMOKE: v.hide_render = False
    sc.frame_start, sc.frame_end = 0, 215
    lib.shake(cam, 0.0015, 20)

if OUT.endswith('.blend'):
    bpy.ops.wm.save_as_mainfile(filepath=OUT); sys.exit(0)
os.makedirs(OUT, exist_ok=True)
for f in FR:
    p = f'{OUT}/f_{f:04d}.jpg'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
