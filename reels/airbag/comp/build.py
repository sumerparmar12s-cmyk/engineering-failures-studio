"""Airbag reel: build the whole animated scene and save it as a .blend (renders on Kaggle with EEVEE, or locally).
usage: blender -b --python build.py -- OUT.blend
Everything is driven by TL (seconds of the final video, from work/segments.json) so picture and sound stay in sync.
Car frame: road z = 0, driver hip at (-0.37, 0, 0.55), forward = +Y. All car parts are parented to the CAR empty."""
import bpy, sys, os, math, json, random, addon_utils, bmesh
from mathutils import Vector, Matrix, Euler, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '../../../tools3d'))
import tractor_example as T
argv = sys.argv[sys.argv.index('--') + 1:]; OUT = argv[0]
PH = os.path.abspath(os.path.join(HERE, '../../../.toolchain/ph'))
FPS = 24; F = lambda s: int(round(s * FPS)) + 1
SEG = json.load(open(os.path.join(HERE, '../work/segments.json')))
ST = [s['start'] for s in SEG]
TL = dict(
    end=67.0,
    impact=ST[4] + 0.3,            # "The second the car takes that hard hit"
    sensor=ST[4] + 2.2,            # "a tiny sensor inside kicks in"
    sig0=ST[5], sig1=ST[5] + 3.6,  # signal runs sensor -> control box
    crash=ST[6],                   # "It's a serious crash."
    wire0=ST[7] + 0.4, wire1=ST[7] + 2.2,    # control box -> steering wheel
    react=ST[8], gas=ST[8] + 2.8,  # chemical reaction / gas
    burst=ST[9] + 0.1, full=ST[9] + 2.6,      # cover tears, bag full
    lean0=ST[10] - 0.3, lean1=ST[12] + 4.4,  # Jake moves into the bag (slow motion)
    vents0=ST[12], vents1=ST[13] + 5.0,       # gas puffs from the vents
    give0=ST[13], give1=ST[13] + 5.5,        # bag gives way
    powder=ST[14], back0=ST[14] + 0.6, back1=ST[14] + 3.4,
    belt=ST[17], last=ST[18])
json.dump(TL, open(os.path.join(HERE, '../work/timeline.json'), 'w'), indent=1)

bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = F(TL['end'])
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
random.seed(3)
L = lambda: bpy.context.view_layer.update()


def key(ob, path, frame, val=None, idx=-1, interp=None):
    if val is not None:
        setattr(ob, path, val) if idx < 0 else getattr(ob, path).__setitem__(idx, val)
    ob.keyframe_insert(path, frame=frame, index=idx)


def nkey(sock, frame, val):            # keyframe a node socket default_value
    sock.default_value = val; sock.keyframe_insert('default_value', frame=frame)


def smooth(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


# ---------- sky ----------
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = math.radians(110)
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(f'{PH}/hdri/rural_winter_roadside_4k.hdr')
bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = 0.9; o = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], o.inputs[0])

CAR = bpy.data.objects.new('CAR', None); sc.collection.objects.link(CAR)

# ---------- Jake ----------
info = HumanService._create_default_human_info_dict()
info['phenotype'].update(gender=1.0, age=0.5, muscle=0.6, weight=0.5, height=0.55, proportions=0.6, race=dict(asian=0.05, caucasian=0.8, african=0.15))
info.update(skin_mhmat='young_caucasian_male/young_caucasian_male.mhmat', skin_material_type='ENHANCED_SSS', eyes='high-poly/high-poly.mhclo',
            eyebrows='eyebrow010/eyebrow010.mhclo', eyelashes='eyelashes01/eyelashes01.mhclo', hair='short02/short02.mhclo',
            clothes=['male_casualsuit05/male_casualsuit05.mhclo', 'shoes02/shoes02.mhclo'], rig='default', alternative_materials={}, name='man',
            targets=[dict(target=t, value=v) for t, v in (('chin-prominent-incr', 0.3), ('eyebrows-trans-down', 0.3))])
st = HumanService.get_default_deserialization_settings(); st['subdiv_levels'] = 1
base = HumanService.deserialize_from_dict(info, st)
rig = base.parent if base.parent and base.parent.type == 'ARMATURE' else next(o for o in bpy.data.objects if o.type == 'ARMATURE')
MEN = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE')
for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'


def aim(name, d):
    pb = rig.pose.bones.get(name)
    if pb is None: print('MISSING', name); return
    L(); M = pb.matrix.copy(); y = M.to_3x3().col[1].normalized(); q = y.rotation_difference(Vector(d).normalized())
    N = (q.to_matrix() @ M.to_3x3()).to_4x4(); N.translation = M.translation; pb.matrix = N


def ang(a, side=0.0): return (side, -math.sin(math.radians(a)), math.cos(math.radians(a)))


SPINE = ['spine05', 'spine04', 'spine03', 'spine02', 'spine01']; NECK = ['neck01', 'neck02', 'neck03', 'head']
POSES = dict(   # (spine base lean, spine step, neck angles, head)
    drive=(2, 2, (12, 10, 8), 0), thrown=(6, 5, (34, 30, 26), 22), after=(0, 1, (18, 16, 12), 14), slump=(4, 3, (26, 24, 20), 30))


def set_upper(name):
    a0, da, nk, hd = POSES[name]
    for b in SPINE + NECK: rig.pose.bones[b].rotation_quaternion = (1, 0, 0, 0)
    for i, b in enumerate(SPINE): aim(b, ang(a0 + da * i))
    for b, a in zip(NECK, nk + (hd,)): aim(b, ang(a))


for sd, S in ((1, 'L'), (-1, 'R')):
    aim(f'upperleg01.{S}', (0.1 * sd, -1, 0.12)); aim(f'upperleg02.{S}', (0.1 * sd, -1, 0.12))
    aim(f'lowerleg01.{S}', (0.02 * sd, -0.55, -0.83)); aim(f'lowerleg02.{S}', (0.02 * sd, -0.55, -0.83)); aim(f'foot.{S}', (0, -0.9, 0.42))
    aim(f'upperarm01.{S}', (0.22 * sd, -0.72, -0.55)); aim(f'upperarm02.{S}', (0.22 * sd, -0.72, -0.55))
    aim(f'lowerarm01.{S}', (-0.32 * sd, -0.9, 0.28)); aim(f'lowerarm02.{S}', (-0.32 * sd, -0.9, 0.28)); aim(f'wrist.{S}', (-0.35 * sd, -0.9, 0.3))
    for f in range(1, 6):
        for j in (1, 2, 3):
            pb = rig.pose.bones.get(f'finger{f}-{j}.{S}')
            if pb: pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(55 if f > 1 else 20)) @ pb.rotation_quaternion
set_upper('drive')
bpy.ops.object.mode_set(mode='OBJECT')
rig.rotation_euler[2] = math.pi; L()
B = lambda n, tail=False: rig.matrix_world @ (rig.pose.bones[n].tail if tail else rig.pose.bones[n].head)
if B('foot.L', True).y < B('foot.L').y: rig.rotation_euler[2] = 0.0; L()
hip = (B('upperleg01.L') + B('upperleg01.R')) / 2
rig.location -= Vector((hip.x + 0.37, hip.y, hip.z - 0.55)); L()
hip = (B('upperleg01.L') + B('upperleg01.R')) / 2
wl, wr = B('wrist.L', True), B('wrist.R', True); head_up = B('head', True)
print('DRIVE HIP', hip, 'WRISTS', wl, wr, 'HEAD', head_up)

# ---------- steering wheel from the hands (drive pose) ----------
nrm = Vector((0, -math.cos(math.radians(28)), math.sin(math.radians(28)))).normalized()
mid = (wl + wr) / 2; RW = max(0.17, min(0.2, (wl - wr).length / 2 / math.sin(math.radians(60))))
up_w = Vector((0, 0, 1)) - nrm * nrm.z; up_w.normalize(); side_w = nrm.cross(up_w).normalized()
WC = mid - up_w * RW * math.cos(math.radians(60)) - nrm * 0.03
rotw = nrm.to_track_quat('Z', 'Y').to_euler()
DARK = T.flat('dark_plastic', (0.025, 0.025, 0.028), 0.55)
dp = DARK.node_tree; nz = dp.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; bmp = dp.nodes.new('ShaderNodeBump'); bmp.inputs['Strength'].default_value = 0.15
dp.links.new(nz.outputs[0], bmp.inputs['Height']); dp.links.new(bmp.outputs[0], dp.nodes['Principled BSDF'].inputs['Normal'])
RIM = T.flat('wheel_leather', (0.03, 0.028, 0.026), 0.45)
bpy.ops.mesh.primitive_torus_add(major_radius=RW, minor_radius=0.017, major_segments=96, minor_segments=16, location=WC, rotation=rotw)
wheel = bpy.context.object; wheel.name = 'wheel'; wheel.data.materials.append(RIM); bpy.ops.object.shade_smooth()
for a in (90, 210, 330):
    d = (Matrix.Rotation(math.radians(a), 3, nrm) @ up_w)
    T.cyl('spoke', 0.012, RW - 0.05, WC + d * (RW / 2 + 0.02), DARK, rot=(d.to_track_quat('Z', 'Y').to_euler()), v=12)

# hub with an x-ray switch: dark plastic <-> see-through with a magenta rim (like the reference's outline glow)
def xray_mat(name, base, rim=(1.0, 0.2, 0.75), rim_str=1.2):
    """base material + mix to a transparent shell with a coloured rim. returns (mat, factor socket) - animate the factor 0..1"""
    m = base.copy(); m.name = name; t = m.node_tree; out = t.nodes['Material Output']; src = out.inputs['Surface'].links[0].from_socket
    tr = t.nodes.new('ShaderNodeBsdfTransparent'); lw = t.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.3
    em = t.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*rim, 1); em.inputs['Strength'].default_value = rim_str
    sh = t.nodes.new('ShaderNodeMixShader'); t.links.new(lw.outputs['Facing'], sh.inputs[0]); t.links.new(tr.outputs[0], sh.inputs[1]); t.links.new(em.outputs[0], sh.inputs[2])
    mx = t.nodes.new('ShaderNodeMixShader'); t.links.new(src, mx.inputs[1]); t.links.new(sh.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], out.inputs['Surface'])
    mx.inputs[0].default_value = 0.0; m.surface_render_method = 'BLENDED'; m.use_transparency_overlap = True
    return m, mx.inputs[0]


HUBM, HUBX = xray_mat('hub_xray', DARK)
hub = T.cyl('hub', 0.075, 0.07, WC - nrm * 0.02, HUBM, rot=rotw, v=40)
INF = T.flat('inflator', (1, 0.4, 0.05)); ib = INF.node_tree.nodes['Principled BSDF']; ib.inputs['Emission Color'].default_value = (1, 0.38, 0.05, 1)
inflator = T.cyl('inflator', 0.045, 0.03, WC + nrm * 0.0, INF, rot=rotw, v=32)
flaps = []
for sd in (1, -1):
    fl = T.box('flap', (0.13, 0.065, 0.006), WC + up_w * sd * 0.033 + nrm * 0.02, HUBM, bevel=0.002); fl.rotation_euler = rotw
    piv = bpy.data.objects.new(f'flap_pivot{sd}', None); sc.collection.objects.link(piv); piv.location = WC + up_w * sd * 0.066 + nrm * 0.02
    fl.parent = piv; fl.matrix_parent_inverse = piv.matrix_world.inverted(); flaps.append((piv, sd))
col_end = WC - nrm * 0.45
T.cyl('column', 0.035, 0.45, (WC + col_end) / 2, DARK, rot=(-nrm).to_track_quat('Z', 'Y').to_euler(), v=20)
pl = bpy.data.lights.new('inflator_glow', 'POINT'); pl.color = (1, 0.45, 0.12); pl.shadow_soft_size = 0.03
po = bpy.data.objects.new('inflator_glow', pl); sc.collection.objects.link(po); po.location = WC + nrm * 0.06

# ---------- IK: hands stay on the wheel while the body moves ----------
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE')
for S, wp in (('L', wl), ('R', wr)):
    tg = bpy.data.objects.new(f'grip_{S}', None); sc.collection.objects.link(tg); tg.location = wp
    el = bpy.data.objects.new(f'elbow_{S}', None); sc.collection.objects.link(el)
    el.location = B(f'lowerarm01.{S}') + Vector((-0.35 if S == 'L' else 0.35, -0.1, -0.25))
    c = rig.pose.bones[f'lowerarm02.{S}'].constraints.new('IK'); c.target = tg; c.pole_target = el; c.chain_count = 4; c.use_tail = True
    c.pole_angle = math.radians(-90 if S == 'L' else -90)
    tg.parent = CAR; el.parent = CAR
bpy.ops.object.mode_set(mode='OBJECT')

# ---------- the airbag (x-ray: see-through skin, glowing gas) ----------
BAGC = WC + nrm * 0.19 + up_w * 0.07
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=1, location=(0, 0, 0))
bag = bpy.context.object; bag.name = 'bag'; bpy.ops.object.shade_smooth()
bag_piv = bpy.data.objects.new('bag_pivot', None); sc.collection.objects.link(bag_piv); bag_piv.location = WC + nrm * 0.02; bag_piv.rotation_euler = rotw
bag.parent = bag_piv; bag.location = (0, 0.07, 0.17)          # local: z = along nrm (toward driver), y = up_w
sub = bag.modifiers.new('s', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
WR = []
for k, (sz, stg) in enumerate(((0.09, 0.012), (0.03, 0.004))):
    tx = bpy.data.textures.new(f'wr{k}', 'CLOUDS'); tx.noise_scale = sz; tx.noise_depth = 2
    d = bag.modifiers.new(f'd{k}', 'DISPLACE'); d.texture = tx; d.strength = stg; d.texture_coords = 'OBJECT'; WR.append(d)
m = bpy.data.materials.new('bag_xray'); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
out = t.nodes.new('ShaderNodeOutputMaterial')
tr = t.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (0.93, 0.96, 1, 1)
gl = t.nodes.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.18
fr = t.nodes.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.3
skin = t.nodes.new('ShaderNodeMixShader'); t.links.new(fr.outputs[0], skin.inputs[0]); t.links.new(tr.outputs[0], skin.inputs[1]); t.links.new(gl.outputs[0], skin.inputs[2])
lw = t.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.25
em = t.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.1, 0.75, 1, 1); em.inputs['Strength'].default_value = 1.0
mix = t.nodes.new('ShaderNodeMixShader'); t.links.new(lw.outputs['Facing'], mix.inputs[0]); t.links.new(skin.outputs[0], mix.inputs[1]); t.links.new(em.outputs[0], mix.inputs[2])
t.links.new(mix.outputs[0], out.inputs['Surface'])
vol = t.nodes.new('ShaderNodeVolumePrincipled'); vol.inputs['Color'].default_value = (0.1, 0.3, 0.85, 1); vol.inputs['Absorption Color'].default_value = (0.12, 0.42, 1, 1)
vol.inputs['Emission Color'].default_value = (0.05, 0.35, 1, 1); vol.inputs['Emission Strength'].default_value = 0.4
vn = t.nodes.new('ShaderNodeTexNoise'); vn.inputs['Scale'].default_value = 9; vn.inputs['Detail'].default_value = 6
vtc = t.nodes.new('ShaderNodeTexCoord'); vmp = t.nodes.new('ShaderNodeMapping'); t.links.new(vtc.outputs['Object'], vmp.inputs[0]); t.links.new(vmp.outputs[0], vn.inputs[0])
vr = t.nodes.new('ShaderNodeMapRange'); vr.inputs[1].default_value = 0.35; vr.inputs[2].default_value = 0.75; vr.inputs[3].default_value = 0.05; vr.inputs[4].default_value = 6
t.links.new(vn.outputs[0], vr.inputs[0]); t.links.new(vr.outputs[0], vol.inputs['Density'])
t.links.new(vol.outputs[0], out.inputs['Volume']); m.surface_render_method = 'BLENDED'; m.volume_intersection_method = 'ACCURATE'
BAGM = dict(mat=m, gas=vol.inputs['Emission Strength'], swirl=vmp.inputs['Location'], dmax=vr.inputs[4])
bag.data.materials.append(m)
bl = bpy.data.lights.new('bag_glow', 'POINT'); bl.color = (0.2, 0.5, 1); bl.shadow_soft_size = 0.15
bo = bpy.data.objects.new('bag_glow', bl); sc.collection.objects.link(bo); bo.parent = bag_piv; bo.location = (0, 0.07, 0.17)
FULL = Vector((0.29, 0.27, 0.15))

# vents: two small holes on the back of the bag (dark rings) + gas puffs (glowing volumes)
VENT = T.flat('vent', (0.02, 0.03, 0.05), 0.6)
puffs = []
for sd in (1, -1):
    vloc = Vector((sd * 0.16, 0.02, 0.07))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.016, minor_radius=0.004, location=(0, 0, 0)); vr_ = bpy.context.object; vr_.name = f'vent{sd}'
    vr_.data.materials.append(VENT); vr_.parent = bag_piv; vr_.location = vloc; vr_.rotation_euler = Euler((0, sd * math.radians(55), 0))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1, location=(0, 0, 0)); pf = bpy.context.object; pf.name = f'puff{sd}'
    pm = bpy.data.materials.new(f'puff{sd}'); pm.use_nodes = True; pt = pm.node_tree; pt.nodes.clear(); po_ = pt.nodes.new('ShaderNodeOutputMaterial')
    pv = pt.nodes.new('ShaderNodeVolumePrincipled'); pv.inputs['Color'].default_value = (0.5, 0.75, 1, 1); pv.inputs['Emission Color'].default_value = (0.2, 0.6, 1, 1)
    pv.inputs['Emission Strength'].default_value = 0.6; pn = pt.nodes.new('ShaderNodeTexNoise'); pn.inputs['Scale'].default_value = 14
    pr_ = pt.nodes.new('ShaderNodeMapRange'); pr_.inputs[1].default_value = 0.45; pr_.inputs[2].default_value = 0.8; pr_.inputs[4].default_value = 4
    grad = pt.nodes.new('ShaderNodeTexGradient'); grad.gradient_type = 'SPHERICAL'; ptc = pt.nodes.new('ShaderNodeTexCoord'); pt.links.new(ptc.outputs['Object'], grad.inputs[0])
    mul = pt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; pt.links.new(pn.outputs[0], pr_.inputs[0]); pt.links.new(pr_.outputs[0], mul.inputs[0]); pt.links.new(grad.outputs[0], mul.inputs[1])
    dens = pt.nodes.new('ShaderNodeMath'); dens.operation = 'MULTIPLY'; pt.links.new(mul.outputs[0], dens.inputs[0]); dens.inputs[1].default_value = 0.0
    pt.links.new(dens.outputs[0], pv.inputs['Density']); pt.links.new(pv.outputs[0], po_.inputs['Volume']); pm.volume_intersection_method = 'ACCURATE'
    pf.data.materials.append(pm); pf.parent = bag_piv; pf.location = vloc + Vector((sd * 0.07, 0, -0.06)); pf.scale = (0.07, 0.07, 0.07)
    puffs.append((pf, dens.inputs[1], sd))

# ---------- cabin ----------
SEATM = T.pbr_box('seat', f'{PH}/tex/poly_wool_herringbone', 6.0, tint=(0.22, 0.22, 0.24)); SEATM.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0
HEAD = T.flat('headliner', (0.42, 0.4, 0.37), 0.9)


def rbox(name, size, loc, mat, rot=(0, 0, 0), bev=0.03):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); ob = bpy.context.object; ob.name = name; ob.scale = size
    bpy.ops.object.transform_apply(scale=True); b = ob.modifiers.new('b', 'BEVEL'); b.width = bev; b.segments = 4
    ob.data.materials.append(mat); bpy.ops.object.shade_smooth(); return ob


X = hip.x; Z0 = hip.z; ROOF = head_up.z + 0.1; DOOR = -0.78; YD = WC.y + 0.3
print('ROOF', ROOF)
rbox('cushion', (0.52, 0.55, 0.12), (X, hip.y + 0.06, Z0 - 0.12), SEATM, bev=0.05)
rbox('backrest', (0.52, 0.12, 0.72), (X, hip.y - 0.3, Z0 + 0.3), SEATM, rot=(math.radians(-14), 0, 0), bev=0.05)
rbox('headrest', (0.28, 0.1, 0.2), (X, hip.y - 0.42, Z0 + 0.78), SEATM, rot=(math.radians(-14), 0, 0), bev=0.04)
for nm, xx in (('pcushion', 0.37), ):     # passenger seat (seen in wide shots)
    rbox(nm, (0.52, 0.55, 0.12), (xx, hip.y + 0.06, Z0 - 0.12), SEATM, bev=0.05)
    rbox('pbackrest', (0.52, 0.12, 0.72), (xx, hip.y - 0.3, Z0 + 0.3), SEATM, rot=(math.radians(-14), 0, 0), bev=0.05)
    rbox('pheadrest', (0.28, 0.1, 0.2), (xx, hip.y - 0.42, Z0 + 0.78), SEATM, rot=(math.radians(-14), 0, 0), bev=0.04)
DASHM, DASHX = xray_mat('dash_xray', DARK, rim=(1, 0.25, 0.8), rim_str=0.8)
rbox('dash', (1.7, 0.55, 0.32), (0, YD + 0.25, WC.z - 0.08), DASHM, bev=0.08)
rbox('dash_top', (1.7, 0.35, 0.06), (0, YD + 0.42, WC.z + 0.09), DASHM, rot=(math.radians(-8), 0, 0), bev=0.03)
rbox('console', (0.22, 0.9, 0.22), (0.0, hip.y + 0.25, Z0 - 0.08), DARK, bev=0.04)
DOORM, DOORX = xray_mat('door_xray', DARK, rim=(1, 0.25, 0.8), rim_str=0.8)
rbox('door', (0.08, 1.9, 0.6), (DOOR, hip.y + 0.1, Z0 + 0.0), DOORM, bev=0.03)
rbox('armrest', (0.1, 0.45, 0.06), (DOOR + 0.07, hip.y + 0.05, Z0 + 0.2), SEATM, bev=0.02)
rbox('roof_in', (1.7, 2.4, 0.03), (0, hip.y - 0.1, ROOF), HEAD, bev=0.01)
rbox('floor', (1.7, 2.6, 0.04), (0, hip.y + 0.3, Z0 - 0.32), DARK, bev=0.01)
dz = Z0 + 0.3
bp = Vector((DOOR + 0.02, hip.y - 0.55, dz)); T.cyl('bpillar', 0.05, ROOF - dz, (bp.x, bp.y, (dz + ROOF) / 2), HEAD, v=16)
a0 = Vector((DOOR + 0.04, YD + 0.5, WC.z + 0.12)); a1 = Vector((DOOR + 0.12, YD - 0.2, ROOF))
T.cyl('apillar', 0.035, (a1 - a0).length, (a0 + a1) / 2, DARK, rot=(a1 - a0).to_track_quat('Z', 'Y').to_euler(), v=16)
T.cyl('apillar_r', 0.035, (a1 - a0).length, (Vector((-a0.x, a0.y, a0.z)) + Vector((-a1.x, a1.y, a1.z))) / 2, DARK,
      rot=(Vector((-a1.x, a1.y, a1.z)) - Vector((-a0.x, a0.y, a0.z))).to_track_quat('Z', 'Y').to_euler(), v=16)

# crash sensor (front), control box (under the dash), wires; signal = glowing pulse travelling along the wire
GLOW = lambda name, col: (lambda m: (m.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].__setattr__('default_value', (*col, 1)), m)[1])(T.flat(name, (0.05, 0.05, 0.05), 0.4))
SENSM = GLOW('sensor', (1, 0.85, 0.1)); BOXM = GLOW('ecu', (1, 0.85, 0.1)); WIREM = GLOW('wire', (1, 0.8, 0.1))
sensor = T.box('sensor', (0.08, 0.05, 0.04), (-0.25, 2.45, 0.55), SENSM, bevel=0.008)
ecu = T.box('ecu', (0.16, 0.12, 0.05), (0.0, YD + 0.05, Z0 - 0.18), BOXM, bevel=0.01)


def wire(name, pts, r=0.006):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('NURBS'); sp.points.add(len(pts) - 1)
    for p, v in zip(sp.points, pts): p.co = (*v, 1)
    sp.use_endpoint_u = True; sp.order_u = 3; cu.bevel_depth = r; cu.bevel_resolution = 3; cu.bevel_factor_end = 0.0
    ob = bpy.data.objects.new(name, cu); sc.collection.objects.link(ob); cu.materials.append(WIREM); return ob


w1 = wire('wire1', [Vector((-0.25, 2.42, 0.55)), Vector((-0.2, 2.0, 0.6)), Vector((-0.1, 1.5, 0.62)), Vector((0.0, YD + 0.4, Z0 - 0.1)), ecu.location + Vector((0, 0.06, 0))])
w2 = wire('wire2', [ecu.location + Vector((-0.08, -0.02, 0.02)), Vector((-0.2, YD + 0.1, Z0 + 0.05)), col_end + Vector((0, 0.05, -0.05)), (col_end + WC) / 2 - up_w * 0.045, WC - nrm * 0.02 - up_w * 0.03])
pulse = bpy.data.objects.new('pulse_light', bpy.data.lights.new('pulse', 'POINT')); sc.collection.objects.link(pulse); pulse.data.color = (1, 0.8, 0.2); pulse.data.shadow_soft_size = 0.02

# seatbelt (mesh strip on the torso surface, drive pose; shrinkwrap keeps it on the chest when he leans)
BELT = T.flat('belt', (0.05, 0.05, 0.06), 0.6)
dg = bpy.context.evaluated_depsgraph_get()
SPN = sorted([B(n) for n in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01', 'neck01')] + [B('head')], key=lambda v: v.z)


def cy(z):
    for a, b in zip(SPN, SPN[1:]):
        if a.z <= z <= b.z: return a.y + (b.y - a.y) * (z - a.z) / (b.z - a.z)
    return SPN[0].y if z < SPN[0].z else SPN[-1].y


def surf(x, z, lift=0.012):
    o0 = Vector((x, cy(z), z)); hits = []
    for ob in MEN:
        e = ob.evaluated_get(dg); Mi = e.matrix_world.inverted(); org = Mi @ o0; dr = (Mi.to_3x3() @ Vector((0, 1, 0))).normalized(); d0 = 0
        for _ in range(8):
            ok, loc, n, fi = e.ray_cast(org + dr * (d0 + 1e-4), dr, distance=0.4)
            if not ok: break
            hits.append((e.matrix_world @ loc).y - o0.y); d0 = (loc - org).length
    hits.sort(); last = None
    for h in hits:
        if last is not None and h - last > 0.04: break
        last = h
    return Vector((x, o0.y + (last if last is not None else 0.12) + lift, z))


def strip(name, P, wdt=0.048):
    Q = []
    for k in range(len(P) - 1):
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


sl = B('clavicle.L', True); pr = B('upperleg01.R'); pl_ = B('upperleg01.L')
top = Vector((sl.x - 0.02, sl.y - 0.02, sl.z + 0.05)); bot = Vector((pr.x + 0.06, 0, pr.z + 0.08))
pts = [Vector((bp.x + 0.06, bp.y + 0.05, sl.z + 0.14)), Vector((top.x, sl.y - 0.06, top.z + 0.02)), top + Vector((0, 0.04, 0.0))]
pts += [surf(top.x + (bot.x - top.x) * k / 7, top.z + (bot.z - top.z) * k / 7) for k in range(1, 8)]
pts.append(Vector((0.12, pr.y + 0.05, Z0 - 0.02)))
belt = strip('belt', pts)
lap = [Vector((pl_.x - 0.14, pl_.y - 0.05, pl_.z + 0.02))] + [surf(pl_.x - 0.04 + (pr.x + 0.06 - pl_.x + 0.04) * k / 5, pl_.z + 0.07) for k in range(6)] + [pts[-1]]
lapb = strip('lap', lap)
# the chest belt follows the torso: armature deform with the spine bones (weights from the nearest spine bone)
for ob, bones in ((belt, ('spine05', 'spine04', 'spine03', 'spine02', 'clavicle.L')), (lapb, ('spine01',))):
    for bn in bones: ob.vertex_groups.new(name=bn)
    for v in ob.data.vertices:
        p = ob.matrix_world @ v.co
        if p.z > sl.z + 0.1 and p.y < sl.y - 0.04: continue          # anchor on the B pillar stays put
        best = min(bones, key=lambda bn: (p - (B(bn) + B(bn, True)) / 2).length)
        ob.vertex_groups[best].add([v.index], 1.0, 'REPLACE')
    am = ob.modifiers.new('arm', 'ARMATURE'); am.object = rig
    ob.modifiers.move(len(ob.modifiers) - 1, 0)

# ---------- car body (lofted, no brand) ----------
PAINT = T.dirty_paint('paint', (0.32, 0.03, 0.03)); pb_ = PAINT.node_tree.nodes['Principled BSDF']
pb_.inputs['Coat Weight'].default_value = 0.8; pb_.inputs['Metallic'].default_value = 0.3
BODYM, BODYX = xray_mat('body_xray', PAINT, rim=(1, 0.2, 0.75), rim_str=1.2)
GLASSM = bpy.data.materials.new('car_glass'); GLASSM.use_nodes = True; gb = GLASSM.node_tree.nodes['Principled BSDF']
gb.inputs['Base Color'].default_value = (0.02, 0.025, 0.03, 1); gb.inputs['Roughness'].default_value = 0.05; gb.inputs['Alpha'].default_value = 0.35
GLASSM.surface_render_method = 'BLENDED'
GLX, GLASSX = xray_mat('glass_xray', GLASSM, rim=(1, 0.2, 0.75), rim_str=0.6)
HW = 0.9; YF, YR = 2.62, -2.3; WS0, WS1, RR0, RR1 = a0.y, a1.y - 0.05, -0.9, -1.65; BELTZ = 1.0; RZT = ROOF + 0.05


def top_z(y):
    if y > WS0: return BELTZ - 0.08 - 0.12 * smooth((y - WS0) / (YF - WS0))       # hood
    if y > WS1: return BELTZ + (RZT - BELTZ) * smooth((WS0 - y) / (WS0 - WS1))    # windshield
    if y > RR0: return RZT                                                       # roof
    if y > RR1: return RZT - (RZT - BELTZ) * smooth((RR0 - y) / (RR0 - RR1))      # rear glass
    return BELTZ - 0.02 - 0.06 * smooth((RR1 - y) / (RR1 - YR))                   # trunk


def half_w(y, z):
    e = 1 - (abs(y - (YF + YR) / 2) / ((YF - YR) / 2)) ** 6; ww = HW * max(e, 0.0) ** (1 / 6)
    if z > BELTZ: ww *= 1 - 0.24 * (z - BELTZ) / max(RZT - BELTZ, 0.1)          # tumblehome
    return ww


bm = bmesh.new(); NY, NS = 90, 40; rings = []
for i in range(NY + 1):
    y = YR + (YF - YR) * i / NY; zt = top_z(y); zb = 0.26 + 0.08 * smooth(abs(y - 0.15) / 2.4 - 0.6); ring = []
    for j in range(NS):
        th = 2 * math.pi * j / NS; c, s_ = math.cos(th), math.sin(th)
        zz = (zt + zb) / 2 + (zt - zb) / 2 * math.copysign(abs(s_) ** (2 / 5), s_)
        xx = half_w(y, zz) * math.copysign(abs(c) ** (2 / 5), c)
        if i in (0, NY): xx *= 0.92; zz = (zt + zb) / 2 + (zz - (zt + zb) / 2) * 0.92
        ring.append(bm.verts.new((xx, y, zz)))
    rings.append(ring)
for i in range(NY):
    for j in range(NS):
        bm.faces.new((rings[i][j], rings[i][(j + 1) % NS], rings[i + 1][(j + 1) % NS], rings[i + 1][j]))
bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[NY])
body = T.obj_from_bm('body', bm, BODYM); body.data.materials.append(GLX)
for p in body.data.polygons:     # glass: greenhouse faces on the sides/front/back, not the roof
    c = p.center
    if c.z > BELTZ + 0.04 and c.z < RZT - 0.02 and RR1 + 0.05 < c.y < WS0 - 0.03 and not (abs(c.x) < 0.2 and abs(p.normal.z) > 0.9): p.material_index = 1
body.modifiers.new('sub', 'SUBSURF').levels = 1
WHY = (1.62, -1.38)
for wy in WHY:
    bpy.ops.mesh.primitive_cylinder_add(radius=0.39, depth=2.2, location=(0, wy, 0.33), rotation=(0, math.pi / 2, 0)); cut = bpy.context.object
    bo_ = body.modifiers.new('arch', 'BOOLEAN'); bo_.object = cut; bo_.operation = 'DIFFERENCE'; cut.hide_render = True; cut.hide_viewport = True; cut.parent = CAR
body.modifiers.move(len(body.modifiers) - 1, len(body.modifiers) - 1)
RUB = T.flat('tyre', (0.02, 0.02, 0.02), 0.8); RIMM = T.flat('rim', (0.6, 0.6, 0.62), 0.25, 1.0)
wheels = []
for wy in WHY:
    for sd in (1, -1):
        piv = bpy.data.objects.new('wheel_piv', None); sc.collection.objects.link(piv); piv.location = (sd * 0.78, wy, 0.33)
        ty = T.tyre('tyre', 0.33, 0.21, 0, RUB, lug_h=0.0, chevron=False) if True else None
        ty.parent = piv; ty.location = (0, 0, 0)
        rim = T.cyl('rimdisc', 0.2, 0.2, (0, 0, 0), RIMM, rot=(0, math.pi / 2, 0), v=32); rim.parent = piv; rim.location = (0, 0, 0)
        wheels.append(piv); piv.parent = CAR
LAMP = GLOW('headlamp', (1, 0.95, 0.85))
for sd in (1, -1):
    hl = T.box('headlamp', (0.32, 0.06, 0.09), (sd * 0.6, YF - 0.12, 0.72), LAMP, bevel=0.02)
    sl_ = bpy.data.lights.new('beam', 'SPOT'); sl_.energy = 800; sl_.spot_size = math.radians(55); sl_.color = (1, 0.95, 0.85)
    so_ = bpy.data.objects.new('beam', sl_); sc.collection.objects.link(so_); so_.location = (sd * 0.6, YF, 0.72); so_.rotation_euler = (math.radians(-85), 0, 0); so_.parent = CAR
TAIL = GLOW('taillamp', (1, 0.05, 0.02))
for sd in (1, -1): T.box('taillamp', (0.3, 0.05, 0.08), (sd * 0.62, YR + 0.1, 0.86), TAIL, bevel=0.02)

# parent all car parts to CAR (built at identity, so transforms are kept)
WORLD = set()
for ob in list(sc.collection.objects):
    if ob is CAR or ob.parent is not None: continue
    ob.parent = CAR
rig.parent = CAR

# ---------- outside: snowy road, the pole ----------
road = T.pbr_box('road', f'{PH}/tex/asphalt_snow', 0.25); road.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0
road.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.6     # icy sheen
snow = T.pbr_box('snow', f'{PH}/tex/snow_02', 0.2); snow.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0.002)); r = bpy.context.object; r.name = 'road'; r.scale = (7.5, 200, 1); r.data.materials.append(road)
bpy.ops.mesh.primitive_plane_add(size=400, location=(0, 0, -0.01)); bpy.context.object.name = 'snowfield'; bpy.context.object.data.materials.append(snow)
for k in range(2):   # snow banks along the road
    bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=200, location=((k * 2 - 1) * 4.8, 0, -0.55), rotation=(math.pi / 2, 0, 0)); sb = bpy.context.object
    sb.scale = (1.4, 1, 0.8); sb.data.materials.append(snow); dd = sb.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('sb', 'CLOUDS'); tx.noise_scale = 0.8; dd.texture = tx; dd.strength = 0.25

# ---------- car motion: slides on the ice, nose turned left, hits the pole with the front-left ----------
YAW = math.radians(18)
def car_pose(t):
    """car position along the road (y) and slide angle at video time t"""
    ti = TL['impact']
    if t < 6.9: y = -30 + 26.0 * (t / 6.9) ** 0.85            # sliding in
    elif t < ti: y = -4.0 + 4.0 * smooth((t - 6.9) / (ti - 6.9)) ** 0.7   # slow motion to contact
    else: y = 0.18 * smooth((t - ti) / 4.0)                    # crush, then stopped
    yaw = YAW * smooth(t / 5.0) + math.radians(3) * smooth((t - ti) / 3.0)
    x = 0.4 + 0.012 * (-y if y < 0 else 0)
    return Vector((x, y, 0)), yaw


for f in range(1, sc.frame_end + 1, 2):
    loc, yaw = car_pose((f - 1) / FPS)
    CAR.location = loc; CAR.rotation_euler = (0, 0, yaw); CAR.keyframe_insert('location', frame=f); CAR.keyframe_insert('rotation_euler', frame=f)
# pole: touching the front-left bumper at impact
lt, yt = car_pose(TL['impact'] + 0.01)
POLE = Matrix.Translation(lt) @ Matrix.Rotation(yt, 4, 'Z') @ Vector((-0.42, YF + 0.16, 0)); POLE.z = 0
WOOD = T.pbr_box('wood', f'{PH}/tex/bark_brown_02', 2.0); WOOD.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0
T.cyl('pole', 0.15, 9, (POLE.x, POLE.y, 4.5), WOOD, v=24); T.cyl('crossarm', 0.06, 2.0, (POLE.x, POLE.y, 8.2), WOOD, rot=(0, math.pi / 2, 0), v=12)
print('POLE', POLE)

# ---------- animation ----------
# body: drive -> thrown (slow motion into the bag) -> after (back in the seat, powder) -> slump
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE')
def pose_key(name, t):
    sc.frame_set(F(t)); set_upper(name)
    for b in SPINE + NECK: rig.pose.bones[b].keyframe_insert('rotation_quaternion', frame=F(t))
pose_key('drive', 0); pose_key('drive', 11.0); pose_key('thrown', 12.2); pose_key('drive', 14.0)   # jolt at the hit
pose_key('drive', TL['lean0']); pose_key('thrown', TL['lean1']); pose_key('thrown', TL['back0'])
pose_key('after', TL['back1']); pose_key('slump', TL['back1'] + 3.0); pose_key('after', TL['back1'] + 6.0); pose_key('after', TL['end'])
bpy.ops.object.mode_set(mode='OBJECT')

# x-ray switches
for sock in (BODYX, GLASSX):
    nkey(sock, F(TL['impact'] + 0.6), 0.0); nkey(sock, F(TL['sensor'] - 0.3), 1.0); nkey(sock, F(TL['wire1'] + 0.5), 1.0); nkey(sock, F(TL['wire1'] + 1.0), 0.0)
for sock in (DASHX, DOORX):
    nkey(sock, F(TL['sig0']), 0.0); nkey(sock, F(TL['sig0'] + 0.6), 1.0); nkey(sock, F(TL['wire1'] + 0.5), 1.0); nkey(sock, F(TL['wire1'] + 1.0), 0.0)
nkey(DOORX, F(TL['give0'] - 0.5), 0.0); nkey(DOORX, F(TL['give0']), 0.85); nkey(DOORX, F(TL['give1']), 0.85); nkey(DOORX, F(TL['give1'] + 0.5), 0.0)
nkey(HUBX, F(TL['wire0']), 0.0); nkey(HUBX, F(TL['wire0'] + 0.5), 1.0); nkey(HUBX, F(TL['burst']), 1.0); nkey(HUBX, F(TL['burst'] + 0.4), 0.0)
# sensor + signal
es = SENSM.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; nkey(es, F(TL['sensor'] - 0.4), 0.0); nkey(es, F(TL['sensor']), 8.0); nkey(es, F(TL['sig1'] + 1), 3.0)
eb = BOXM.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; nkey(eb, F(TL['sig1'] - 0.2), 0.0); nkey(eb, F(TL['sig1']), 8.0); nkey(eb, F(TL['wire1'] + 1), 3.0)
ew = WIREM.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; nkey(ew, F(TL['sig0']), 5.0)
for wob, t0, t1 in ((w1, TL['sig0'], TL['sig1']), (w2, TL['wire0'], TL['wire1'])):
    nkey_ = lambda fr, v: (setattr(wob.data, 'bevel_factor_end', v), wob.data.keyframe_insert('bevel_factor_end', frame=fr))
    nkey_(F(t0), 0.0); nkey_(F(t1), 1.0)
# pulse light follows the wire tips
dgp = None
for f in range(F(TL['sig0']), F(TL['wire1']) + 1):
    t = (f - 1) / FPS
    if t <= TL['sig1']: wob, u = w1, (t - TL['sig0']) / (TL['sig1'] - TL['sig0'])
    elif t < TL['wire0']: wob, u = w1, 1.0
    else: wob, u = w2, (t - TL['wire0']) / (TL['wire1'] - TL['wire0'])
    pts_ = [Vector(p.co[:3]) for p in wob.data.splines[0].points]; u = max(0, min(1, u)) * (len(pts_) - 1); i0 = min(int(u), len(pts_) - 2)
    pulse.location = pts_[i0].lerp(pts_[i0 + 1], u - i0); pulse.parent = CAR; pulse.keyframe_insert('location', frame=f)
    pulse.data.energy = 3.0; pulse.data.keyframe_insert('energy', frame=f)
pulse.data.energy = 0; pulse.data.keyframe_insert('energy', frame=F(TL['sig0']) - 1); pulse.data.keyframe_insert('energy', frame=F(TL['wire1']) + 3)
# inflator + gas
ie = ib.inputs['Emission Strength']; nkey(ie, F(TL['wire1'] - 0.2), 0.0); nkey(ie, F(TL['wire1'] + 0.3), 4.0); nkey(ie, F(TL['react']), 4.0)
nkey(ie, F(TL['react'] + 1.5), 30.0); nkey(ie, F(TL['full']), 30.0); nkey(ie, F(TL['full'] + 2.0), 0.5)
pl.energy = 0; pl.keyframe_insert('energy', frame=F(TL['react'])); pl.energy = 30; pl.keyframe_insert('energy', frame=F(TL['react'] + 1.5))
pl.keyframe_insert('energy', frame=F(TL['full'])); pl.energy = 0.5; pl.keyframe_insert('energy', frame=F(TL['full'] + 2.0))
# bag: tiny + hidden inside the hub, swelling under the cover, bursting out, full, giving way
def bag_key(t, s, depth=None, wr=1.0):
    sx, sy, sz = FULL.x * s, FULL.y * s, (FULL.z if depth is None else depth) * s
    bag.scale = (sx, sy, sz); bag.keyframe_insert('scale', frame=F(t))
    bag.location = (0, 0.07 * s, max(0.01, (0.17 if depth is None else 0.17 - (FULL.z - depth)) * s)); bag.keyframe_insert('location', frame=F(t))
    for d_, base in zip(WR, (0.012, 0.004)): d_.strength = base * wr; d_.keyframe_insert('strength', frame=F(t))
bag_key(0, 0.02); bag_key(TL['gas'], 0.02); bag_key(TL['burst'], 0.16, wr=3)
bag_key(TL['burst'] + 0.6, 0.55, wr=2.2); bag_key(TL['full'], 1.0, wr=1.0); bag_key(TL['give0'], 1.0, wr=1.0)
bag_key(TL['give1'], 0.95, depth=0.1, wr=2.0); bag_key(TL['back1'], 0.85, depth=0.07, wr=3.2); bag_key(TL['end'], 0.82, depth=0.06, wr=3.4)
bag.hide_render = True; bag.keyframe_insert('hide_render', frame=F(TL['gas']) - 1); bag.hide_render = False; bag.keyframe_insert('hide_render', frame=F(TL['gas']))
nkey(BAGM['gas'], F(TL['gas']), 0.4); nkey(BAGM['gas'], F(TL['give1']), 0.4); nkey(BAGM['gas'], F(TL['back1']), 0.1)
for f in range(F(TL['gas']), F(TL['end']), 6):                # gas swirls inside
    BAGM['swirl'].default_value = (0.02 * f, 0.01 * f, -0.015 * f); BAGM['swirl'].keyframe_insert('default_value', frame=f)
bl.energy = 0; bl.keyframe_insert('energy', frame=F(TL['gas'])); bl.energy = 3; bl.keyframe_insert('energy', frame=F(TL['full']))
bl.keyframe_insert('energy', frame=F(TL['give1'])); bl.energy = 0.5; bl.keyframe_insert('energy', frame=F(TL['back1']))
for piv, sd in flaps:                                          # cover flaps tear open
    piv.rotation_euler = (0, 0, 0); piv.keyframe_insert('rotation_euler', frame=F(TL['burst']))
    piv.rotation_euler = (Matrix.Rotation(math.radians(-110 * sd), 3, side_w)).to_euler(); piv.keyframe_insert('rotation_euler', frame=F(TL['burst'] + 0.5))
for pf, dsock, sd in puffs:                                     # vents puff gas while he presses in
    for k in range(8):
        t0 = TL['vents0'] + k * (TL['vents1'] - TL['vents0']) / 8
        nkey(dsock, F(t0), 0.0); nkey(dsock, F(t0 + 0.25), 1.0); nkey(dsock, F(t0 + 0.6), 0.0)
        pf.scale = (0.04,) * 3; pf.keyframe_insert('scale', frame=F(t0)); pf.scale = (0.09,) * 3; pf.keyframe_insert('scale', frame=F(t0 + 0.6))

# powder in the cabin after the crash
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.3, (Z0 + ROOF) / 2)); pw = bpy.context.object; pw.name = 'powder'; pw.scale = (1.5, 2.2, ROOF - Z0 + 0.4); pw.parent = CAR
pm = bpy.data.materials.new('powder'); pm.use_nodes = True; pt = pm.node_tree; pt.nodes.clear(); pout = pt.nodes.new('ShaderNodeOutputMaterial')
pv = pt.nodes.new('ShaderNodeVolumePrincipled'); pv.inputs['Color'].default_value = (0.95, 0.95, 0.95, 1)
pn = pt.nodes.new('ShaderNodeTexNoise'); pn.inputs['Scale'].default_value = 3; pn.inputs['Detail'].default_value = 5
ptc = pt.nodes.new('ShaderNodeTexCoord'); pmp = pt.nodes.new('ShaderNodeMapping'); pt.links.new(ptc.outputs['Object'], pmp.inputs[0]); pt.links.new(pmp.outputs[0], pn.inputs[0])
prr = pt.nodes.new('ShaderNodeMapRange'); prr.inputs[1].default_value = 0.4; prr.inputs[2].default_value = 0.75
pt.links.new(pn.outputs[0], prr.inputs[0]); pt.links.new(prr.outputs[0], pv.inputs['Density']); pt.links.new(pv.outputs[0], pout.inputs['Volume'])
pw.data.materials.append(pm)
nkey(prr.inputs[4], F(TL['powder']), 0.0); nkey(prr.inputs[4], F(TL['powder'] + 2.0), 0.9); nkey(prr.inputs[4], F(TL['end']), 0.6)
for f in range(F(TL['powder']), F(TL['end']) + 1, 6):
    pmp.inputs['Location'].default_value = (0.004 * f, -0.006 * f, 0.003 * f); pmp.inputs['Location'].keyframe_insert('default_value', frame=f)
pw.hide_render = True; pw.keyframe_insert('hide_render', frame=F(TL['powder']) - 1); pw.hide_render = False; pw.keyframe_insert('hide_render', frame=F(TL['powder']))

# yellow 3D arrows (gas outward from the inflator; gas out of the vents) - flat, emissive, appear with a pop
YEL = T.flat('arrow', (1, 0.8, 0.0)); yb = YEL.node_tree.nodes['Principled BSDF']; yb.inputs['Emission Color'].default_value = (1, 0.75, 0.0, 1); yb.inputs['Emission Strength'].default_value = 2.0


def arrow(name, length=0.12, wdt=0.02):
    bm = bmesh.new(); hl, hw = length * 0.38, wdt * 2.2
    P = [(-wdt / 2, 0), (wdt / 2, 0), (wdt / 2, length - hl), (hw / 2, length - hl), (0, length), (-hw / 2, length - hl), (-wdt / 2, length - hl)]
    vs = [bm.verts.new((x, y, 0)) for x, y in P]; bm.faces.new(vs)
    ob = T.obj_from_bm(name, bm, YEL, smooth=False); so = ob.modifiers.new('s', 'SOLIDIFY'); so.thickness = 0.004; return ob


ARROWS = []
for k, a in enumerate((90, 210, 330)):           # out of the inflator (react -> gas)
    ar = arrow(f'arr_inf{k}', 0.09, 0.014); ar.parent = bag_piv
    ar.location = Matrix.Rotation(math.radians(a), 3, 'Z') @ Vector((0, 0.055, 0.035)); ar.rotation_euler = (0, 0, math.radians(a))
    ARROWS.append((ar, TL['react'] + 0.8, TL['burst'] - 0.1))
for pf, _, sd in puffs:                          # out of the vents
    ar = arrow(f'arr_vent{sd}', 0.12, 0.018); ar.parent = bag_piv; ar.location = Vector((sd * 0.19, 0.02, 0.0)); ar.rotation_euler = (math.radians(90), 0, math.radians(-90 * sd) + math.radians(20 * sd))
    ARROWS.append((ar, TL['vents0'] + 0.3, TL['vents1']))
for ar, t0, t1 in ARROWS:
    for fr, s in ((F(t0) - 1, 0.001), (F(t0 + 0.25), 1.15), (F(t0 + 0.4), 1.0), (F(t1), 1.0), (F(t1 + 0.25), 0.001)):
        ar.scale = (s, s, s); ar.keyframe_insert('scale', frame=fr)

# make every fcurve smooth (bezier auto-clamped), car keys linear (sampled every 2 frames)
for ob in bpy.data.objects:
    ad = ob.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR' if ob is CAR else 'BEZIER'
bpy.context.view_layer.update()
json.dump(dict(WC=list(WC), nrm=list(nrm), up_w=list(up_w), hip=list(hip), head=list(head_up), BAGC=list(BAGC), POLE=list(POLE), YD=YD, ROOF=ROOF, Z0=Z0,
               sensor=list(sensor.location), ecu=list(ecu.location)), open(os.path.join(HERE, '../work/layout.json'), 'w'), indent=1)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
print('SAVED', OUT)
