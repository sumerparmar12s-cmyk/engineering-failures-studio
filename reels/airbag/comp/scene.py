"""Airbag reel key still: inside a car on a snowy road at dusk, Jake (seatbelt on) meets the airbag at ~30 ms.
X-ray look: see-through airbag with a cyan rim glow and glowing gas, orange-hot inflator in the steering hub.
usage: blender -b --python scene.py -- OUT.png [samples]   env: PCT (resolution %), SHOT (key), CLOTHES"""
import bpy, sys, os, math, random, addon_utils
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../../tools3d'))
import tractor_example as T
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[0]; SAMPLES = int(argv[1]) if len(argv) > 1 else 64
PH = os.path.abspath(os.path.join(HERE, '../../../.toolchain/ph'))
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = int(os.environ.get('PCT', 100))
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.cycles.max_bounces = 8; sc.cycles.transmission_bounces = 8; sc.cycles.volume_bounces = 1
random.seed(3)
L = lambda: bpy.context.view_layer.update()

# ---------- sky: winter roadside at dusk ----------
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = math.radians(float(os.environ.get('SKYROT', 110)))
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(f'{PH}/hdri/rural_winter_roadside_4k.hdr')
bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = float(os.environ.get('SKY', 0.9)); o = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], o.inputs[0])

# ---------- Jake (MakeHuman, CC0), seated ----------
CLOTHES = os.environ.get('CLOTHES', 'male_casualsuit05/male_casualsuit05.mhclo')
info = HumanService._create_default_human_info_dict()
info['phenotype'].update(gender=1.0, age=0.5, muscle=0.6, weight=0.5, height=0.55, proportions=0.6, race=dict(asian=0.05, caucasian=0.8, african=0.15))
info.update(skin_mhmat='young_caucasian_male/young_caucasian_male.mhmat', skin_material_type='ENHANCED_SSS', eyes='high-poly/high-poly.mhclo',
            eyebrows='eyebrow010/eyebrow010.mhclo', eyelashes='eyelashes01/eyelashes01.mhclo', hair='short02/short02.mhclo',
            clothes=[CLOTHES, 'shoes02/shoes02.mhclo'], rig='default', alternative_materials={}, name='man',
            targets=[dict(target=t, value=v) for t, v in (('chin-prominent-incr', 0.3), ('eyebrows-trans-down', 0.3))])
st = HumanService.get_default_deserialization_settings(); st['subdiv_levels'] = 1
base = HumanService.deserialize_from_dict(info, st)
rig = base.parent if base.parent and base.parent.type == 'ARMATURE' else next(o for o in bpy.data.objects if o.type == 'ARMATURE')
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE')


def aim(name, d):
    pb = rig.pose.bones.get(name)
    if pb is None: print('MISSING', name); return
    L(); M = pb.matrix.copy(); y = M.to_3x3().col[1].normalized(); q = y.rotation_difference(Vector(d).normalized())
    N = (q.to_matrix() @ M.to_3x3()).to_4x4(); N.translation = M.translation; pb.matrix = N


def ang(a, side=0.0): return (side, -math.sin(math.radians(a)), math.cos(math.radians(a)))   # armature space: forward = -Y


# seated, thrown forward into the bag (seatbelt holds the hips), arms on the wheel at 10 and 2
for i, b in enumerate(['spine05', 'spine04', 'spine03', 'spine02', 'spine01']): aim(b, ang(6 + 5 * i))
aim('neck01', ang(34)); aim('neck02', ang(30)); aim('neck03', ang(26)); aim('head', ang(22))
for sd, S in ((1, 'L'), (-1, 'R')):
    aim(f'upperleg01.{S}', (0.1 * sd, -1, 0.12)); aim(f'upperleg02.{S}', (0.1 * sd, -1, 0.12))
    aim(f'lowerleg01.{S}', (0.02 * sd, -0.55, -0.83)); aim(f'lowerleg02.{S}', (0.02 * sd, -0.55, -0.83)); aim(f'foot.{S}', (0, -0.9, 0.42))
    aim(f'upperarm01.{S}', (0.22 * sd, -0.72, -0.55)); aim(f'upperarm02.{S}', (0.22 * sd, -0.72, -0.55))
    aim(f'lowerarm01.{S}', (-0.32 * sd, -0.9, 0.28)); aim(f'lowerarm02.{S}', (-0.32 * sd, -0.9, 0.28)); aim(f'wrist.{S}', (-0.35 * sd, -0.9, 0.3))
    for f in range(1, 6):
        for j in (1, 2, 3):
            pb = rig.pose.bones.get(f'finger{f}-{j}.{S}')
            if pb: pb.rotation_mode = 'XYZ'; pb.rotation_euler.x += math.radians(55 if f > 1 else 20)
bpy.ops.object.mode_set(mode='OBJECT')
rig.rotation_euler[2] = math.pi          # face +Y (car forward)
L()
B = lambda n, tail=False: rig.matrix_world @ (rig.pose.bones[n].tail if tail else rig.pose.bones[n].head)
toe = B('foot.L', True); heel = B('foot.L')
if toe.y < heel.y:                       # facing the wrong way: turn round
    rig.rotation_euler[2] = 0.0; L()
hip = (B('upperleg01.L') + B('upperleg01.R')) / 2
rig.location -= Vector((hip.x + 0.37, hip.y, hip.z - 0.55))   # hip point: x = -0.37 (US driver seat), y = 0, 0.55 m above the road
L(); hip = (B('upperleg01.L') + B('upperleg01.R')) / 2
wl, wr = B('wrist.L', True), B('wrist.R', True); head = B('head', True); neck = B('neck01'); chest = B('spine03')
print('HIP', hip, 'WRISTS', wl, wr, 'HEAD', head, 'CHEST', chest)

# ---------- steering wheel from the hands ----------
nrm = Vector((0, -math.cos(math.radians(28)), math.sin(math.radians(28)))).normalized()   # wheel faces the driver, tilted back
mid = (wl + wr) / 2; RW = max(0.17, min(0.2, (wl - wr).length / 2 / math.sin(math.radians(60))))
up_w = Vector((0, 0, 1)) - nrm * nrm.z; up_w.normalize()
WC = mid - up_w * RW * math.cos(math.radians(60)) - nrm * 0.03
DARK = T.flat('dark_plastic', (0.025, 0.025, 0.028), 0.55)
dp = DARK.node_tree; nz = dp.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; bmp = dp.nodes.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.15
dp.links.new(nz.outputs[0], bmp.inputs['Height']); dp.links.new(bmp.outputs[0], dp.nodes['Principled BSDF'].inputs['Normal'])
RIM = T.flat('wheel_leather', (0.03, 0.028, 0.026), 0.45)
rotw = nrm.to_track_quat('Z', 'Y').to_euler()
bpy.ops.mesh.primitive_torus_add(major_radius=RW, minor_radius=0.017, major_segments=96, minor_segments=16, location=WC, rotation=rotw)
wheel = bpy.context.object; wheel.data.materials.append(RIM); bpy.ops.object.shade_smooth()
for a in (90, 210, 330):                 # three spokes
    d = (Matrix.Rotation(math.radians(a), 3, nrm) @ up_w)
    T.cyl('spoke', 0.012, RW - 0.05, WC + d * (RW / 2 + 0.02), DARK, rot=(d.to_track_quat('Z', 'Y').to_euler()), v=12)
# hub: torn-open cover, glowing inflator inside (x-ray)
HUBC = WC - nrm * 0.02
T.cyl('hub', 0.075, 0.07, HUBC, DARK, rot=rotw, v=40)
INF = T.flat('inflator', (1, 0.4, 0.05)); ib = INF.node_tree.nodes['Principled BSDF']; ib.inputs['Emission Color'].default_value = (1, 0.38, 0.05, 1); ib.inputs['Emission Strength'].default_value = 40
T.cyl('inflator', 0.045, 0.03, WC + nrm * 0.02, INF, rot=rotw, v=32)
for sd in (1, -1):                       # two cover flaps blown open up/down
    fl = T.box('flap', (0.13, 0.065, 0.006), WC + up_w * sd * 0.1 + nrm * 0.05, DARK, bevel=0.002)
    if fl: fl.rotation_euler = (Matrix.Rotation(math.radians(-60 * sd), 3, nrm.cross(up_w)) @ rotw.to_matrix()).to_euler()
col_end = WC - nrm * 0.45
T.cyl('column', 0.035, 0.45, (WC + col_end) / 2, DARK, rot=(-nrm).to_track_quat('Z', 'Y').to_euler(), v=20)
pl = bpy.data.lights.new('inflator_glow', 'POINT'); pl.energy = 25; pl.color = (1, 0.45, 0.12); pl.shadow_soft_size = 0.03
po = bpy.data.objects.new('inflator_glow', pl); sc.collection.objects.link(po); po.location = WC + nrm * 0.05

# ---------- the airbag at ~30 ms (x-ray: see-through skin, glowing gas) ----------
BAG = WC + nrm * float(os.environ.get('BAGOFF', 0.19)) + up_w * 0.07
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=1, location=BAG, rotation=rotw)
bag = bpy.context.object; bag.scale = (0.29, 0.27, 0.15); bpy.ops.object.shade_smooth()
sub = bag.modifiers.new('s', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
for k, (sz, stg) in enumerate(((0.09, 0.012), (0.03, 0.004))):
    tx = bpy.data.textures.new(f'wr{k}', 'CLOUDS'); tx.noise_scale = sz; tx.noise_depth = 2
    d = bag.modifiers.new(f'd{k}', 'DISPLACE'); d.texture = tx; d.strength = stg; d.texture_coords = 'OBJECT'
m = bpy.data.materials.new('bag_xray'); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
out = t.nodes.new('ShaderNodeOutputMaterial')
tr = t.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (0.93, 0.96, 1, 1)
gl = t.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.18
fr = t.nodes.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.3
skin = t.nodes.new('ShaderNodeMixShader'); t.links.new(fr.outputs[0], skin.inputs[0]); t.links.new(tr.outputs[0], skin.inputs[1]); t.links.new(gl.outputs[0], skin.inputs[2])
lw = t.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = float(os.environ.get('RIMB', 0.25))
em = t.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.1, 0.75, 1, 1); em.inputs['Strength'].default_value = float(os.environ.get('RIM', 1.0))
mix = t.nodes.new('ShaderNodeMixShader'); t.links.new(lw.outputs['Facing'], mix.inputs[0]); t.links.new(skin.outputs[0], mix.inputs[1]); t.links.new(em.outputs[0], mix.inputs[2])
t.links.new(mix.outputs[0], out.inputs['Surface'])
vol = t.nodes.new('ShaderNodeVolumePrincipled'); vol.inputs['Density'].default_value = 1.5; vol.inputs['Color'].default_value = (0.1, 0.3, 0.85, 1); vol.inputs['Absorption Color'].default_value = (0.12, 0.42, 1, 1); vol.inputs['Emission Color'].default_value = (0.05, 0.35, 1, 1)
vol.inputs['Emission Strength'].default_value = float(os.environ.get('GAS', 0.4)); vol.inputs['Emission Color'].default_value = (0.35, 0.7, 1, 1)
vn = t.nodes.new('ShaderNodeTexNoise'); vn.inputs['Scale'].default_value = 9; vn.inputs['Detail'].default_value = 6
vr = t.nodes.new('ShaderNodeMapRange'); vr.inputs[1].default_value = 0.35; vr.inputs[2].default_value = 0.75; vr.inputs[3].default_value = 0.05; vr.inputs[4].default_value = float(os.environ.get('GASD', 6))
t.links.new(vn.outputs[0], vr.inputs[0]); t.links.new(vr.outputs[0], vol.inputs['Density'])
t.links.new(vol.outputs[0], out.inputs['Volume'])
bag.data.materials.append(m)
bl = bpy.data.lights.new('bag_glow', 'POINT'); bl.energy = 3; bl.color = (0.2, 0.5, 1); bl.shadow_soft_size = 0.15
bo = bpy.data.objects.new('bag_glow', bl); sc.collection.objects.link(bo); bo.location = BAG

# ---------- cabin, built around the driver ----------
SEATM = T.pbr_box('seat', f'{PH}/tex/poly_wool_herringbone', 6.0, tint=(0.22, 0.22, 0.24)); SEATM.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0
HEAD = T.flat('headliner', (0.42, 0.4, 0.37), 0.9)
GLASS = bpy.data.materials.new('glass'); GLASS.use_nodes = True; gb = GLASS.node_tree.nodes['Principled BSDF']
gb.inputs['Transmission Weight'].default_value = 1; gb.inputs['Roughness'].default_value = 0.02; gb.inputs['IOR'].default_value = 1.5; gb.inputs['Base Color'].default_value = (0.9, 0.95, 0.95, 1)


def rbox(name, size, loc, mat, rot=(0, 0, 0), bev=0.03):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); ob = bpy.context.object; ob.name = name; ob.scale = size
    bpy.ops.object.transform_apply(scale=True); b = ob.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 4
    ob.data.materials.append(mat); bpy.ops.object.shade_smooth(); return ob


def plane(name, corners, mat):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(c) for c in corners], [], [(0, 1, 2, 3)]); ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob); me.materials.append(mat); s = ob.modifiers.new('t', 'SOLIDIFY'); s.thickness = 0.006; return ob


X = hip.x; Z0 = hip.z; ROOF = head.z + 0.16; DOOR = -0.78; YD = WC.y + 0.3        # driver x, roof height, door plane, dash rear face
rbox('cushion', (0.52, 0.55, 0.12), (X, hip.y + 0.06, Z0 - 0.12), SEATM, bev=0.05)
rbox('backrest', (0.52, 0.12, 0.72), (X, hip.y - 0.3, Z0 + 0.3), SEATM, rot=(math.radians(-14), 0, 0), bev=0.05)
rbox('headrest', (0.28, 0.1, 0.2), (X, hip.y - 0.42, Z0 + 0.78), SEATM, rot=(math.radians(-14), 0, 0), bev=0.04)
rbox('dash', (1.7, 0.55, 0.32), (0, YD + 0.25, WC.z - 0.08), DARK, bev=0.08)
rbox('dash_top', (1.7, 0.35, 0.06), (0, YD + 0.42, WC.z + 0.09), DARK, rot=(math.radians(-8), 0, 0), bev=0.03)
rbox('console', (0.22, 0.9, 0.22), (0.0, hip.y + 0.25, Z0 - 0.08), DARK, bev=0.04)
rbox('door', (0.08, 1.9, 0.6), (DOOR, hip.y + 0.1, Z0 + 0.0), DARK, bev=0.03)
rbox('armrest', (0.1, 0.45, 0.06), (DOOR + 0.07, hip.y + 0.05, Z0 + 0.2), SEATM, bev=0.02)
rbox('roof', (1.8, 2.2, 0.04), (0, hip.y + 0.05, ROOF), HEAD, bev=0.01)
rbox('floor', (1.8, 2.2, 0.04), (0, hip.y + 0.3, Z0 - 0.32), DARK, bev=0.01)
dz = Z0 + 0.3
bp = Vector((DOOR + 0.02, hip.y - 0.55, dz)); T.cyl('bpillar', 0.05, ROOF - dz, (bp.x, bp.y, (dz + ROOF) / 2), HEAD, v=16)
a0 = Vector((DOOR + 0.04, YD + 0.5, WC.z + 0.12)); a1 = Vector((DOOR + 0.12, YD - 0.2, ROOF))
T.cyl('apillar', 0.035, (a1 - a0).length, (a0 + a1) / 2, DARK, rot=(a1 - a0).to_track_quat('Z', 'Y').to_euler(), v=16)
if os.environ.get('GLASSPANES'): plane('windshield', [(DOOR + 0.04, a0.y, a0.z), (0.78, a0.y, a0.z), (0.78, a1.y, ROOF), (DOOR + 0.12, a1.y, ROOF)], GLASS)
if os.environ.get('GLASSPANES'): plane('sidewin', [(DOOR, bp.y, dz), (DOOR, a0.y - 0.02, dz), (DOOR + 0.1, a1.y, ROOF), (DOOR, bp.y, ROOF)], GLASS)

# ---------- seatbelt over the left (door-side) shoulder ----------
BELT = T.flat('belt', (0.05, 0.05, 0.06), 0.6)
dg = bpy.context.evaluated_depsgraph_get()
MEN = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]
SPN = sorted([B(n) for n in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01', 'neck01')] + [B('head')], key=lambda v: v.z)


def cy(z):                                # spine y at height z
    for a, b in zip(SPN, SPN[1:]):
        if a.z <= z <= b.z: return a.y + (b.y - a.y) * (z - a.z) / (b.z - a.z)
    return SPN[0].y if z < SPN[0].z else SPN[-1].y


def surf(x, z, lift=0.012):               # front surface of the torso (inside -> out, stops at the first gap: skips arms)
    o0 = Vector((x, cy(z), z)); hits = []
    for ob in MEN:
        e = ob.evaluated_get(dg); Mi = e.matrix_world.inverted(); org = Mi @ o0; dr = (Mi.to_3x3() @ Vector((0, 1, 0))).normalized(); d0 = 0
        for _ in range(8):
            ok, loc, n, fi = e.ray_cast(org + dr * (d0 + 1e-4), dr, distance=0.4)
            if not ok: break
            wl_ = e.matrix_world @ loc; hits.append(wl_.y - o0.y); d0 = (loc - org).length
    hits.sort(); last = None
    for h in hits:
        if last is not None and h - last > 0.04: break
        last = h
    return Vector((x, o0.y + (last if last is not None else 0.12) + lift, z))


sl = B('clavicle.L', True); pr = B('upperleg01.R'); pl_ = B('upperleg01.L')
top = Vector((sl.x - 0.02, sl.y - 0.02, sl.z + 0.05)); bot = Vector((pr.x + 0.06, 0, pr.z + 0.08))
pts = [Vector((bp.x + 0.06, bp.y + 0.05, sl.z + 0.14)), Vector((top.x, sl.y - 0.06, top.z + 0.02)), top + Vector((0, 0.04, 0.0))]
pts += [surf(top.x + (bot.x - top.x) * k / 7, top.z + (bot.z - top.z) * k / 7) for k in range(1, 8)]
pts.append(Vector((0.12, pr.y + 0.05, Z0 - 0.02)))


def strip(name, P, wdt=0.048):
    from mathutils.geometry import interpolate_bezier
    import bmesh
    Q = []
    for k in range(len(P) - 1):           # smooth: Catmull-Rom
        p0, p1, p2, p3 = P[max(k - 1, 0)], P[k], P[k + 1], P[min(k + 2, len(P) - 1)]
        for u in range(8):
            t_ = u / 8; Q.append(0.5 * ((2 * p1) + (-p0 + p2) * t_ + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t_ * t_ + (-p0 + 3 * p1 - 3 * p2 + p3) * t_ ** 3))
    Q.append(P[-1]); bm = bmesh.new(); prev = None
    for k, q in enumerate(Q):
        tg = (Q[min(k + 1, len(Q) - 1)] - Q[max(k - 1, 0)]).normalized(); side = tg.cross(Vector((0, 1, 0))).normalized() * wdt / 2
        a = bm.verts.new(q + side); b = bm.verts.new(q - side)
        if prev: bm.faces.new((prev[0], prev[1], b, a))
        prev = (a, b)
    ob = T.obj_from_bm(name, bm, BELT); so = ob.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.003; return ob


strip('belt', pts)
lap = [Vector((pl_.x - 0.14, pl_.y - 0.05, pl_.z + 0.02))] + [surf(pl_.x - 0.04 + (pr.x + 0.06 - pl_.x + 0.04) * k / 5, pl_.z + 0.07) for k in range(6)] + [pts[-1]]
strip('lap', lap)
print('BELT', [tuple(round(c, 3) for c in v) for v in pts])

# ---------- outside: snowy road, the pole ahead ----------
GZ = Z0 - 0.55
road = T.pbr_box('road', f'{PH}/tex/asphalt_snow', 0.25); road.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0
snow = T.pbr_box('snow', f'{PH}/tex/snow_02', 0.2); snow.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0
SK = math.radians(25)                     # the car slides at an angle to the road
bpy.ops.mesh.primitive_plane_add(size=1, location=(1.0, 20, GZ), rotation=(0, 0, SK)); r = bpy.context.object; r.scale = (7, 80, 1); r.data.materials.append(road)
bpy.ops.mesh.primitive_plane_add(size=300, location=(0, 0, GZ - 0.02)); bpy.context.object.data.materials.append(snow)
WOOD = T.pbr_box('wood', f'{PH}/tex/bark_brown_02', 2.0); WOOD.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0
# ---------- light ----------
al = bpy.data.lights.new('fill', 'AREA'); al.energy = float(os.environ.get('FILL', 60)); al.size = 1.2; al.color = (0.8, 0.88, 1)
ao = bpy.data.objects.new('fill', al); sc.collection.objects.link(ao); ao.visible_camera = False; ao.location = (0.9, hip.y + 0.6, head.z + 0.2)
ao.rotation_euler = (head - ao.location).to_track_quat('-Z', 'Y').to_euler()

# ---------- camera: passenger seat, looking at Jake and the bag ----------
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
DBG = os.environ.get('DBG')
if DBG: BELT.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (1, 0, 0, 1)
cd.lens = float(os.environ.get('LENS', 24)); cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.8
cam.location = Vector((float(os.environ.get('CX', 0.38)), hip.y + float(os.environ.get('CY', 0.42)), head.z + float(os.environ.get('CZ', -0.02))))
tgt = (head + BAG) / 2 + Vector((0, 0, float(os.environ.get('TZ', -0.14))))
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler(); cd.dof.focus_distance = (BAG - cam.location).length - 0.05
vd = (tgt - cam.location); vd.z = 0; vd.normalize(); pd = Matrix.Rotation(math.radians(float(os.environ.get('POLEANG', -16))), 3, 'Z') @ vd
POLE = cam.location + pd * float(os.environ.get('POLED', 4.0)); POLE.z = GZ
T.cyl('pole', 0.14, 9, (POLE.x, POLE.y, GZ + 4.5), WOOD, v=24)
T.cyl('crossarm', 0.06, 2.0, (POLE.x, POLE.y, GZ + 8.2), WOOD, rot=(0, math.pi / 2, 0), v=12)

if DBG:
    bag.hide_render = True; cam.location = Vector((hip.x + 0.1, hip.y + 1.3, head.z - 0.2)); cam.rotation_euler = (Vector((hip.x, hip.y, head.z - 0.35)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    for n in ('wheel', 'hub', 'inflator', 'column', 'dash', 'dash_top', 'windshield'):
        for ob in bpy.data.objects:
            if ob.name.startswith(n) or ob.name.startswith('spoke') or ob.name.startswith('flap'): ob.hide_render = True
print('CAM', cam.location, 'TGT', tgt, 'BAG', BAG, 'WC', WC)
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('STILL_DONE')
