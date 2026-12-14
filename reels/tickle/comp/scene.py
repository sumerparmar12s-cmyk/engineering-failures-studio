"""Tickle-machine reel: one bedroom world on one 30 fps timeline (frame = edit time * 30).
usage: blender -b --python comp/scene.py -- SHOT OUTDIR [pct] [spp] [frames...]
SHOT picks the camera + default frame list; frames given on the command line override (e.g. 30 60 90)."""
import bpy, sys, os, math, random
from mathutils import Vector, Euler, Matrix
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D)
sys.path.insert(0, D); sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
import lib, people, humanfx as hx
A = lib.args(); SHOT = A[0]; OUT = A[1]; PCT = int(A[2]) if len(A) > 2 else 40; SPP = int(A[3]) if len(A) > 3 else 24
FR_ARG = [int(x) for x in A[4:]]
FPS = 30
def F(t): return int(round(t * FPS))
def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)

# --- story beats (seconds, from the VO word timings) ---
T_POP = 3.95; T_PIN = 5.2; T_CROWN = 6.6; T_HANDLE = 8.1; T_CROSS = 9.5; T_TAPE = 10.4
T_DUST = (11.25, 11.55, 11.85, 12.15); T_TWO = 13.2; T_SWITCH = 15.95
T_PUNCH = 16.6; T_SPIN = 17.0; T_DUVET = 18.55; T_SITUP = 19.0; T_FINAL = 19.8; T_SLAP = 20.55

sc = lib.setup(pct=PCT, spp=SPP, w=1080, h=1920)
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = F(22.2)
sc.cycles.max_bounces = 5; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 2
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.35
lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 1.0, rot=120)

# ================= room =================
X0, X1, Y0, Y1, HZ = -2.3, 2.1, -2.35, 2.25, 2.6
floor = lib.box('floor', X0, X1, Y0, Y1, -0.05, 0.0, lib.pbr('parquet', 'herringbone_parquet', 0.7, tint=(1.0, 0.92, 0.82)))
wallm = lib.pbr('wall', 'painted_plaster_wall', 0.5, paint=(0.86, 0.84, 0.8), bump=0.3)
trim = lib.flat('trim', (0.92, 0.91, 0.88), 0.35)
lib.box('wall_back', X0, X1, Y1, Y1 + 0.1, 0, HZ, wallm)
lib.box('wall_right', X1, X1 + 0.1, Y0, Y1, 0, HZ, wallm)
lib.box('wall_front', X0, X1, Y0 - 0.1, Y0, 0, HZ, wallm)
lib.box('ceiling', X0 - 0.1, X1 + 0.1, Y0 - 0.1, Y1 + 0.1, HZ, HZ + 0.1, lib.flat('ceil', (0.9, 0.9, 0.88), 0.8))
# left wall with a window (y -0.3..1.0, z 0.9..2.2)
WY0, WY1, WZ0, WZ1 = -0.55, 0.95, 0.85, 2.2
for nm, y0, y1, z0, z1 in (('wl_a', Y0, WY0, 0, HZ), ('wl_b', WY1, Y1, 0, HZ), ('wl_c', WY0, WY1, 0, WZ0), ('wl_d', WY0, WY1, WZ1, HZ)):
    lib.box(nm, X0 - 0.1, X0, y0, y1, z0, z1, wallm)
for nm, a in (('wf1', (WY0 - 0.06, WY0, WZ0 - 0.06, WZ1 + 0.06)), ('wf2', (WY1, WY1 + 0.06, WZ0 - 0.06, WZ1 + 0.06)),
              ('wf3', (WY0, WY1, WZ0 - 0.06, WZ0)), ('wf4', (WY0, WY1, WZ1, WZ1 + 0.06)), ('wf5', (WY0, WY1, (WZ0 + WZ1) / 2 - 0.02, (WZ0 + WZ1) / 2 + 0.02))):
    lib.box(nm, X0 - 0.06, X0 + 0.03, a[0], a[1], a[2], a[3], trim)
lib.box('sill', X0 - 0.02, X0 + 0.1, WY0 - 0.08, WY1 + 0.08, WZ0 - 0.09, WZ0 - 0.05, trim)
slat = lib.flat('slat', (0.95, 0.94, 0.9), 0.5)
for i in range(26):                                  # half-open blinds -> sun stripes on the floor and bed
    z = WZ0 + 0.03 + i * (WZ1 - WZ0 - 0.06) / 25
    s = lib.box(f'slat{i}', X0 + 0.04, X0 + 0.09, WY0 + 0.02, WY1 - 0.02, z - 0.0008, z + 0.0008, slat)
    s.rotation_euler.y = math.radians(-35)
lib.box('blind_rail', X0 + 0.03, X0 + 0.1, WY0, WY1, WZ1 - 0.04, WZ1, trim)
for nm, x0, x1, y0, y1 in (('base_b', X0, X1, Y1 - 0.015, Y1, ), ('base_r', X1 - 0.015, X1, Y0, Y1), ('base_l', X0, X0 + 0.015, Y0, Y1)):
    lib.box(nm, x0, x1, y0, y1, 0, 0.11, trim)
# door (right wall, front)
lib.box('door', X1 - 0.04, X1, -2.2, -1.3, 0, 2.05, lib.flat('door', (0.93, 0.92, 0.9), 0.35))
lib.box('door_trim', X1 - 0.05, X1, -2.28, -1.22, 2.05, 2.12, trim)

sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 5.5; sun.data.angle = math.radians(1.2); sun.data.color = (1.0, 0.9, 0.78)
sun.rotation_euler = Euler((math.radians(52), 0, math.radians(-78)), 'XYZ')       # low morning sun from the window side
portal = bpy.data.objects.new('portal', bpy.data.lights.new('portal', 'AREA')); sc.collection.objects.link(portal)
portal.data.size = 1.5; portal.data.size_y = 1.35; portal.data.shape = 'RECTANGLE'; portal.data.cycles.is_portal = True
portal.location = (X0 + 0.02, (WY0 + WY1) / 2, (WZ0 + WZ1) / 2); portal.rotation_euler = (0, math.radians(90), 0)
fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'AREA')); sc.collection.objects.link(fill)
fill.data.energy = 70; fill.data.size = 2.0; fill.data.color = (1.0, 0.95, 0.9); fill.location = (0.0, -1.9, 2.35); fill.rotation_euler = (math.radians(58), 0, 0)
ceil_l = bpy.data.objects.new('ceil_l', bpy.data.lights.new('ceil_l', 'AREA')); sc.collection.objects.link(ceil_l)
ceil_l.data.energy = 60; ceil_l.data.size = 1.2; ceil_l.location = (0.1, 0.6, HZ - 0.05)
for _l in (fill, ceil_l): _l.visible_glossy = False

# ================= helpers =================
def glb(path, name):
    for o in bpy.context.selected_objects: o.select_set(False)
    bpy.ops.import_scene.gltf(filepath=path); objs = list(bpy.context.selected_objects)
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    for o in objs:
        if o.parent is None: o.parent = root
    return root, [o for o in objs if o.type == 'MESH']


def bbox(objs):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])


def fit(root, ms, size, axis=2, loc=(0, 0, 0), yaw=0.0):
    mn, mx = bbox(ms); s = size / (mx[axis] - mn[axis]); root.scale = (s, s, s); bpy.context.view_layer.update()
    root.rotation_euler.z = math.radians(yaw); bpy.context.view_layer.update()
    mn, mx = bbox(ms); root.location += Vector((loc[0] - (mn.x + mx.x) / 2, loc[1] - (mn.y + mx.y) / 2, loc[2] - mn.z)); bpy.context.view_layer.update()
    return s


def keyp(o, path, pairs, interp='BEZIER', idx=None):
    for t, v in pairs:
        setattr(o, path, v); o.keyframe_insert(path, frame=F(t) if isinstance(t, float) else t)
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            if fc.data_path == path:
                for k in fc.keyframe_points: k.interpolation = interp


def hide_until(objs, t, after=None):
    for o in objs:
        o.hide_render = True; o.keyframe_insert('hide_render', frame=0)
        o.hide_render = False; o.keyframe_insert('hide_render', frame=F(t))
        if after is not None: o.hide_render = True; o.keyframe_insert('hide_render', frame=F(after))


def mat_metal(name, col=(0.6, 0.6, 0.62), rough=0.3):
    m = lib.flat(name, col, rough, 1.0); t = m.node_tree; b = t.nodes['Principled BSDF']
    nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 300; nz.inputs['Detail'].default_value = 2
    tc = t.nodes.new('ShaderNodeTexCoord'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 60)
    t.links.new(tc.outputs['Object'], mp.inputs[0]); t.links.new(mp.outputs[0], nz.inputs[0])
    mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value = rough - 0.1; mr.inputs[4].default_value = rough + 0.12
    t.links.new(nz.outputs['Fac'], mr.inputs[0]); t.links.new(mr.outputs[0], b.inputs['Roughness']); return m


def wood(name, col=(0.62, 0.45, 0.28)):
    m = lib.pbr(name, 'wood_table_001', 6.0, tint=col, rough=0.55); return m


def cyl(name, r, h, loc, rot=(0, 0, 0), mat=None, v=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    if mat: o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    bv = o.modifiers.new('bv', 'BEVEL'); bv.width = min(r, h) * 0.12; bv.segments = 2; bv.limit_method = 'ANGLE'
    return o


def gear(name, r, teeth, th, hole=0.0, mat=None, spokes=0):
    """flat sprocket in the XY plane, centred at the origin, thickness th along Z"""
    import bmesh
    bm = bmesh.new(); n = teeth * 4; pts = []
    for i in range(n):
        a = 2 * math.pi * i / n; k = i % 4
        rr = r if k in (1, 2) else r * (1 - 0.09 * (12 / max(12, teeth)) - 0.015)
        pts.append((rr * math.cos(a), rr * math.sin(a)))
    top = [bm.verts.new((x, y, th / 2)) for x, y in pts]; bot = [bm.verts.new((x, y, -th / 2)) for x, y in pts]
    bm.faces.new(top); bm.faces.new(list(reversed(bot)))
    for i in range(n): bm.faces.new((top[i], top[(i + 1) % n], bot[(i + 1) % n], bot[i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    if mat: o.data.materials.append(mat)
    cutters = []
    if hole:
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=hole, depth=th * 3); cutters.append(bpy.context.object)
    for i in range(spokes):
        a = 2 * math.pi * (i + 0.5) / spokes
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r * 0.22, depth=th * 3, location=(r * 0.52 * math.cos(a), r * 0.52 * math.sin(a), 0)); cutters.append(bpy.context.object)
    for c in cutters:
        md = o.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = c; md.solver = 'FAST'
    bpy.context.view_layer.objects.active = o
    for md in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=md.name)
    for c in cutters: bpy.data.objects.remove(c)
    bv = o.modifiers.new('bv', 'BEVEL'); bv.width = th * 0.25; bv.segments = 2; bv.limit_method = 'ANGLE'
    return o


STEEL = mat_metal('steel', (0.62, 0.62, 0.64), 0.28)
CHROME = mat_metal('chrome', (0.8, 0.8, 0.82), 0.12)
BLACKST = mat_metal('blacksteel', (0.08, 0.08, 0.085), 0.35)
PINE = wood('pine', (0.95, 0.78, 0.55)); OAK = wood('oak', (0.62, 0.43, 0.25))
TAPE = lib.flat('ducttape', (0.55, 0.56, 0.58), 0.45, 0.6)
for _m in (STEEL, CHROME, BLACKST, PINE, OAK, TAPE): _m.use_fake_user = True   # MPFB purges orphan data

# ================= bed =================
bed_r, bed_ms = glb(f'{R}/dl/97e361e8beda.glb', 'BED')
BEDCX, BEDY0, BEDY1 = 0.15, -0.02, Y1 - 0.02
fit(bed_r, bed_ms, 2.22, axis=1, loc=(BEDCX, (BEDY0 + BEDY1) / 2, 0.0), yaw=0)
bmn, bmx = bbox(bed_ms)
if bmx.y - bmn.y < 1.95:                     # model long axis is X: turn it
    bed_r.rotation_euler.z = math.radians(90); bpy.context.view_layer.update(); fit(bed_r, bed_ms, 2.22, axis=1, loc=(BEDCX, (BEDY0 + BEDY1) / 2, 0.0), yaw=90)
bmn, bmx = bbox(bed_ms)
# headboard must be at +Y (the back wall): check where the tall part is
hb = [o for o in bed_ms]; ys_hi = [(o.matrix_world @ Vector(c)) for o in hb for c in o.bound_box]
top_pts = [p for p in ys_hi if p.z > bmx.z - 0.05]
if top_pts and sum(p.y for p in top_pts) / len(top_pts) < (bmn.y + bmx.y) / 2:
    bed_r.rotation_euler.z += math.pi; bpy.context.view_layer.update(); fit(bed_r, bed_ms, 2.22, axis=1, loc=(BEDCX, (BEDY0 + BEDY1) / 2, 0.0), yaw=math.degrees(bed_r.rotation_euler.z))
bmn, bmx = bbox(bed_ms)
dg = bpy.context.evaluated_depsgraph_get()
def ray_down(x, y, z0=3.0, objs=None):
    best = None
    for o in (objs or bed_ms):
        mi = o.matrix_world.inverted(); oo = mi @ Vector((x, y, z0)); dd = (mi.to_3x3() @ Vector((0, 0, -1))).normalized()
        ok, loc, nrm, idx = o.ray_cast(oo, dd)
        if ok:
            w = o.matrix_world @ loc
            if best is None or w.z > best: best = w.z
    return best
MAT_Z = ray_down(BEDCX, (bmn.y + bmx.y) / 2 - 0.3) or 0.5
PIL_Z = ray_down(BEDCX - 0.25, bmx.y - 0.45) or MAT_Z + 0.12
print('BED bbox', bmn, bmx, 'mattress', MAT_Z, 'pillow', PIL_Z)
BX0, BX1 = bmn.x, bmx.x

# ================= roommate (lying in bed) =================
roomie, rms = people.make('roomie', subdiv=1)
rbody = next(o for o in rms if o.name.endswith('.body'))
hx.skin_detail(rbody)
for o in rms:
    n = o.name.lower()
    if 't-shirt' in n: hx.fabric(o, (0.42, 0.44, 0.46))
    if 'jeans' in n: hx.fabric(o, (0.1, 0.12, 0.16), scale=1500)
    if n.endswith('.short02'):
        o.data.materials.clear(); o.data.materials.append(lib.flat('hairbase', (0.09, 0.055, 0.03), 0.55))
hx.strand_hair(rbody, length=0.055, melanin=0.62, redness=0.3, comb=(0.12, 0.5, 0.1))
hx.stubble(rbody, melanin=0.62)
HEAD_X = BEDCX - 0.05                        # his side of the bed (left, nearer machine A and the camera)
LIE = Euler((math.radians(-90), 0, 0), 'XYZ')
roomie.rotation_mode = 'XYZ'
LIE_LOC = Vector((HEAD_X, bmx.y - 1.85, MAT_Z + 0.1))
SIT_LOC = Vector((BX0 - 0.02, 1.05, 0.0))


def RR(n, x=0, y=0, z=0, f=None):
    hx.rot(roomie, n, x, y, z, f)


def arms_down(rig, f, spread=0.0, bend=0.15):
    for s, m in (('L', 1), ('R', -1)):
        hx.aim(rig, f'upperarm01.{s}', (m * (0.12 + spread), -0.1, -1.0), f)
        hx.aim(rig, f'lowerarm01.{s}', (m * (0.1 + spread), -bend, -1.0), f)


def legs(rig, f, knee=0.0, apart=0.04):
    for s, m in (('L', 1), ('R', -1)):
        hx.aim(rig, f'upperleg01.{s}', (m * apart, -math.sin(knee), -math.cos(knee)), f)
        hx.aim(rig, f'lowerleg01.{s}', (m * apart, math.sin(knee), -math.cos(knee)), f)


def lie_pose(f, head_yaw=0.0, knee=0.0, curl=0.0, arm=0.0):
    roomie.location = LIE_LOC; roomie.rotation_euler = LIE; roomie.keyframe_insert('location', frame=f); roomie.keyframe_insert('rotation_euler', frame=f)
    RR('neck01', x=math.radians(18), f=f); RR('head', x=math.radians(6), z=head_yaw, f=f)
    for i, sp in enumerate(('spine05', 'spine04', 'spine03', 'spine02', 'spine01')): RR(sp, x=curl * 0.2, f=f)
    legs(roomie, f, knee=knee)
    for s in ('L', 'R'): RR(f'foot.{s}', x=-0.3, f=f)
    arms_down(roomie, f, spread=arm)


def sit_pose(f, reach=0.0, look=0.0):
    roomie.location = SIT_LOC; roomie.rotation_euler = Euler((0, 0, math.radians(-90)), 'XYZ')
    roomie.keyframe_insert('location', frame=f); roomie.keyframe_insert('rotation_euler', frame=f)
    RR('neck01', x=0, f=f); RR('head', x=math.radians(-4), z=look, f=f)
    for sp in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01'): RR(sp, x=math.radians(3), f=f)
    for s, m in (('L', 1), ('R', -1)):
        hx.aim(roomie, f'upperleg01.{s}', (m * 0.08, -1.0, -0.05), f); hx.aim(roomie, f'lowerleg01.{s}', (m * 0.05, -0.1, -1.0), f); RR(f'foot.{s}', x=0, f=f)
    arms_down(roomie, f, spread=0.1)
    hx.aim(roomie, 'upperarm01.R', (-0.35 - 0.6 * reach, -0.2 - 0.6 * reach, -1.0 + 1.0 * reach), f)
    hx.aim(roomie, 'lowerarm01.R', (-0.3 - 0.7 * reach, -0.3 - 0.6 * reach, -1.0 + 1.1 * reach), f)


# S1: asleep, head turns away from the ringing clock; tickle punch; sit-up; final sitting
lie_pose(0, head_yaw=math.radians(-8))
lie_pose(F(0.9), head_yaw=math.radians(-35), knee=0.05)
lie_pose(F(2.3), head_yaw=math.radians(-38), knee=0.05)
lie_pose(F(T_PUNCH), head_yaw=math.radians(-30), knee=0.04)
lie_pose(F(T_PUNCH + 0.35), head_yaw=math.radians(-55), knee=0.12, curl=0.1)       # ignores the alarm again
hx.face(roomie, f=F(T_PUNCH + 0.35))
# convulsing laughter while the dusters hit (17.2 .. 19.0)
rnd = random.Random(4); t = T_SPIN + 0.25; k = 0
while t < T_SITUP:
    side = 1 if k % 2 == 0 else -1
    lie_pose(F(t), head_yaw=math.radians(32 * side + rnd.uniform(-6, 6)), knee=0.35 + 0.25 * rnd.random(), curl=0.25 + 0.2 * rnd.random(), arm=math.radians(20 * rnd.random()))
    hx.face(roomie, f=F(t), jaw=0.22 + 0.12 * rnd.random(), smile=0.8, squint=1.0, brow=0.4)
    t += 0.2; k += 1
# sit up in bed (19.0 .. 19.8): torso swings up
for i, u in enumerate((0.0, 0.5, 1.0)):
    f = F(T_SITUP + 0.4 * i)
    roomie.location = LIE_LOC; roomie.rotation_euler = LIE; roomie.keyframe_insert('location', frame=f); roomie.keyframe_insert('rotation_euler', frame=f)
    for sp in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01'): RR(sp, x=math.radians(17) * u, f=f)
    RR('neck01', x=math.radians(18) * (1 - u), f=f); RR('head', z=math.radians(10) * (1 - u), f=f)
    legs(roomie, f, knee=0.25 * (1 - u)); arms_down(roomie, f, spread=0.1)
    hx.face(roomie, f=f, jaw=0.1 * (1 - u), smile=0.4 * (1 - u), squint=0.2 * (1 - u), brow=0.6 * u)
# final: sitting up in bed, wide awake, turns to the clock when it rings
def upright(f, look=0.0, armL=0.0):
    roomie.location = LIE_LOC; roomie.rotation_euler = LIE; roomie.keyframe_insert('location', frame=f); roomie.keyframe_insert('rotation_euler', frame=f)
    for sp in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01'): RR(sp, x=math.radians(17), f=f)
    RR('neck01', x=math.radians(-4), f=f); RR('head', x=0, z=look, f=f)
    legs(roomie, f, knee=0.0)
    arms_down(roomie, f, spread=0.05)
    if armL: hx.aim(roomie, 'upperarm01.L', (0.6 * armL + 0.12, -0.5 * armL, -1.0 + 0.6 * armL), f)
upright(F(T_FINAL), look=math.radians(-15)); hx.face(roomie, f=F(T_FINAL), brow=0.8)
upright(F(T_SLAP - 0.3), look=math.radians(-10))
upright(F(T_SLAP + 0.1), look=math.radians(40), armL=0.6)
upright(F(T_SLAP + 0.8), look=math.radians(40), armL=0.6)
upright(F(22.2), look=math.radians(-10), armL=0.0)
if roomie.animation_data:
    for fc in roomie.animation_data.action.fcurves:
        if fc.data_path in ('location', 'rotation_euler'):
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

# ================= duvet (shrink-wrapped over the sleeper) =================
import bmesh
DUV_W, DUV_Y0, DUV_Y1 = (BX1 - BX0) + 0.3, bmn.y - 0.05, bmx.y - 0.62
bpy.ops.mesh.primitive_grid_add(x_subdivisions=90, y_subdivisions=80, size=1); duv = bpy.context.object; duv.name = 'duvet'
duv.scale = (DUV_W, DUV_Y1 - DUV_Y0, 1); duv.location = ((BX0 + BX1) / 2, (DUV_Y0 + DUV_Y1) / 2, MAT_Z + 0.03)
bpy.ops.object.transform_apply(scale=True)
for v in duv.data.vertices:                         # drape over the sides / foot of the bed
    w = duv.matrix_world @ v.co; over = max(0.0, abs(w.x - (BX0 + BX1) / 2) - (BX1 - BX0) / 2 + 0.03)
    ofoot = max(0.0, bmn.y + 0.03 - w.y)
    d_ = max(over, ofoot); v.co.z -= min(d_ * 2.2, MAT_Z - 0.12); v.co.x += math.copysign(min(d_, 0.05) * 0.0, w.x)
import numpy as np
from mathutils.bvhtree import BVHTree
BASE = np.array([tuple(v.co) for v in duv.data.vertices])                  # local coords (object at duv.location)
NXD = len(np.unique(np.round(BASE[:, 0], 5))); NYD = len(np.unique(np.round(BASE[:, 1], 5)))
ORD = np.lexsort((BASE[:, 0], BASE[:, 1]))                                   # row-major: y rows, x columns
GX = BASE[ORD, 0].reshape(NYD, NXD); GY = BASE[ORD, 1].reshape(NYD, NXD); GZ0 = BASE[ORD, 2].reshape(NYD, NXD)
CELL = DUV_W / (NXD - 1)


def drape(scene, *_):
    dg = bpy.context.evaluated_depsgraph_get(); ev = rbody.evaluated_get(dg)
    tree = BVHTree.FromObject(ev, dg)
    mw = rbody.matrix_world; mi = mw.inverted(); dloc = Vector(duv.location)
    H = GZ0.copy()
    for j in range(NYD):
        for i in range(NXD):
            p = Vector((GX[j, i], GY[j, i], 3.0)) + dloc
            o = mi @ p; d = (mi.to_3x3() @ Vector((0, 0, -1))).normalized()
            hit = tree.ray_cast(o, d)
            if hit[0] is not None:
                z = (mw @ hit[0]).z - dloc.z + 0.055
                if z > H[j, i]: H[j, i] = z
    slope = 0.75 * CELL
    for _ in range(14):                                     # cloth tents off the body
        Hp = np.pad(H, 1, mode='edge')
        nb = np.maximum.reduce([Hp[:-2, 1:-1], Hp[2:, 1:-1], Hp[1:-1, :-2], Hp[1:-1, 2:]]) - slope
        H = np.maximum(H, nb)
    for _ in range(3):
        Hp = np.pad(H, 1, mode='edge'); H = (H * 4 + Hp[:-2, 1:-1] + Hp[2:, 1:-1] + Hp[1:-1, :-2] + Hp[1:-1, 2:]) / 8
    H = np.maximum(H, GZ0)
    co = BASE.copy(); co[ORD, 2] = H.reshape(-1)
    duv.data.vertices.foreach_set('co', co.reshape(-1)); duv.data.update()


bpy.app.handlers.frame_change_post.append(drape)
dp = duv.modifiers.new('wrinkle', 'DISPLACE'); wt = bpy.data.textures.new('wr', 'CLOUDS'); wt.noise_scale = 0.18; dp.texture = wt; dp.strength = 0.025; dp.texture_coords = 'GLOBAL'
sd = duv.modifiers.new('thick', 'SOLIDIFY'); sd.thickness = 0.03; sd.offset = -1
ss = duv.modifiers.new('sub', 'SUBSURF'); ss.levels = 0; ss.render_levels = 1
duv.data.materials.append(lib.pbr('duvet', 'rough_linen', 2.5, tint=(0.62, 0.72, 0.85), bump=0.6))
for p in duv.data.polygons: p.use_smooth = True
hide_until([duv], 0.0, after=T_DUVET)
# kicked-off duvet heap on the floor
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1); heap = bpy.context.object; heap.name = 'duvet_heap'
heap.scale = (0.42, 0.5, 0.17); heap.location = (BX1 + 0.62, 0.35, 0.12)
dh = heap.modifiers.new('d', 'DISPLACE'); ht = bpy.data.textures.new('hp', 'CLOUDS'); ht.noise_scale = 0.12; ht.noise_depth = 3; dh.texture = ht; dh.strength = 0.16
heap.data.materials.append(duv.data.materials[0])
for p in heap.data.polygons: p.use_smooth = True
hide_until([heap], T_DUVET)

# ================= operator (deadpan, FactSphere tee) =================
op, oms = people.make('op', subdiv=1)
obody = next(o for o in oms if o.name.endswith('.body')); hx.skin_detail(obody)
for o in oms:
    n = o.name.lower()
    if 't-shirt' in n: hx.fabric(o, (0.035, 0.06, 0.16)); oshirt = o
    if 'cargo' in n: hx.fabric(o, (0.3, 0.27, 0.2), scale=1200)
hx.chest_print(oshirt, op, f'{R}/assets/factsphere_tee.png', width=0.2)
OPLOC = Vector((-1.0, -0.55, 0.0))
op.location = OPLOC; op.rotation_euler = (0, 0, math.radians(70))
arms_down(op, 0, spread=math.radians(6))
for f in range(0, F(22.3), 12):                     # breathing + tiny weight shift
    t = f / FPS
    hx.rot(op, 'spine03', x=0.012 * math.sin(t * 2 * math.pi / 3.6), f=f)
    hx.rot(op, 'head', z=math.radians(4) * math.sin(t * 0.7), x=math.radians(2) * math.sin(t * 0.9), f=f)
# right toe presses the strip switch
legs(op, 0, apart=0.06)
for t, a in ((T_SWITCH - 0.4, 0.0), (T_SWITCH - 0.1, -0.18), (T_SWITCH, 0.12), (T_SWITCH + 0.35, 0.12), (T_SWITCH + 0.6, 0.0)):
    hx.rot(op, 'foot.R', x=a, f=F(t))

# ================= machines =================
fan_path = f'{R}/dl/e037fa6d6082.glb'


def build_machine(tag, base, yaw, assemble=True, t_shift=0.0, phase=0.0):
    """base = floor point under the fan; yaw rotates the whole rig. Returns dict of parts."""
    rootM = bpy.data.objects.new(f'M_{tag}', None); sc.collection.objects.link(rootM)
    fr, fms = glb(fan_path, f'FAN_{tag}')
    s = fit(fr, fms, 0.42, axis=2, loc=(0, 0, 0), yaw=-90)          # model front (+X) -> world -Y
    cage = [o for o in fms if 'pCylinder55' in o.name]; blades = [o for o in fms if 'polySurface' in o.name or 'pCylinder43' in o.name]
    for o in fms:
        if o in cage: o.data.materials.clear(); o.data.materials.append(CHROME)
        elif o in blades: o.data.materials.clear(); o.data.materials.append(STEEL)
        else: o.data.materials.clear(); o.data.materials.append(mat_metal(f'fanbody{tag}', (0.18, 0.32, 0.26), 0.35))
    fr.parent = rootM
    hmn, hmx = bbox([o for o in fms if 'pCylinder43' in o.name])
    shaft = Vector(((hmn.x + hmx.x) / 2, hmn.y, (hmn.z + hmx.z) / 2))         # shaft tip (front of the hub)
    # --- pop the cage + blades off ---
    pop = bpy.data.objects.new(f'pop_{tag}', None); sc.collection.objects.link(pop); pop.parent = rootM; pop.location = shaft
    bpy.context.view_layer.update()
    for o in cage + blades:
        mw = o.matrix_world.copy(); o.parent = pop; o.matrix_world = mw
    tp = T_POP + t_shift
    if assemble:
        keyp(pop, 'location', [(0, shaft), (F(tp), shaft), (F(tp + 0.12), shaft + Vector((0.05, -0.25, 0.12))), (F(tp + 0.55), shaft + Vector((0.6, -1.4, 0.9)))])
        keyp(pop, 'rotation_euler', [(F(tp), Euler((0, 0, 0))), (F(tp + 0.55), Euler((2.5, 0.8, 1.6)))])
        hide_until(cage + blades, 0.0, after=tp + 0.55)
    else:
        for o in cage + blades: o.hide_render = True
    # --- pinion on the shaft (axis Y) ---
    pin = gear(f'pin_{tag}', 0.045, 14, 0.008, hole=0.006, mat=BLACKST)
    pin.rotation_euler = (math.radians(90), 0, 0); pin.parent = rootM
    RB = 0.15; ZC = shaft.z + 0.045 + 0.006
    crown = gear(f'crown_{tag}', RB, 44, 0.007, hole=0.013, mat=CHROME, spokes=5); crown.parent = rootM
    axle = shaft + Vector((RB - 0.01, -0.02, 0))
    # --- paint-can stand + broom handle + cross + tape + dusters (all on a spinning hub) ---
    can = cyl(f'can_{tag}', 0.085, 0.19, (axle.x, axle.y, 0.095), mat=mat_metal(f'can{tag}', (0.7, 0.7, 0.72), 0.25)); can.parent = rootM
    lid = cyl(f'canlid_{tag}', 0.087, 0.012, (axle.x, axle.y, 0.19), mat=lib.flat('canred', (0.62, 0.08, 0.06), 0.4)); lid.parent = rootM
    hub = bpy.data.objects.new(f'hub_{tag}', None); sc.collection.objects.link(hub); hub.parent = rootM; hub.location = (axle.x, axle.y, 0)
    crown.parent = hub; crown.location = (0, 0, ZC)
    HTOP = 0.88
    handle = cyl(f'handle_{tag}', 0.012, HTOP - 0.12, (0, 0, 0.12 + (HTOP - 0.12) / 2), mat=PINE); handle.parent = hub
    cross = bpy.data.objects.new(f'cross_{tag}', None); sc.collection.objects.link(cross); cross.parent = hub; cross.location = (0, 0, HTOP)
    sticks = []
    for i, a in enumerate((0, 90)):
        st = cyl(f'stick{i}_{tag}', 0.011, 1.36, (0, 0, 0.012 * i), rot=(0, math.radians(90), math.radians(a)), mat=OAK); st.parent = cross; sticks.append(st)
    tape = cyl(f'tape_{tag}', 0.028, 0.06, (0, 0, 0.006), mat=TAPE); tape.parent = cross
    tape2 = cyl(f'tape2_{tag}', 0.02, 0.05, (0, 0, -0.03), mat=TAPE); tape2.parent = cross
    dusters = []
    for i in range(4):
        a = math.radians(90 * i + 45 * 0)
        d = bpy.data.objects.new(f'dust{i}_{tag}', None); sc.collection.objects.link(d); d.parent = cross
        d.location = (0.68 * math.cos(a), 0.68 * math.sin(a), 0.006 * (i % 2)); d.rotation_euler = (0, 0, a)
        hd = cyl(f'dh{i}_{tag}', 0.011, 0.26, (0.13, 0, -0.02), rot=(0, math.radians(95), 0), mat=lib.flat(f'dhm{i}{tag}', (0.85, 0.2, 0.5) if i % 2 else (0.15, 0.55, 0.85), 0.3)); hd.parent = d
        tb = cyl(f'dt{i}_{tag}', 0.016, 0.06, (0.0, 0, 0.0), rot=(0, math.radians(90), 0), mat=TAPE); tb.parent = d
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1, location=(0.33, 0, -0.06)); pl = bpy.context.object; pl.name = f'plume{i}_{tag}'
        pl.scale = (0.11, 0.06, 0.06); pl.parent = d
        pl.data.materials.append(lib.flat(f'plcore{i}{tag}', (0.2, 0.15, 0.15), 0.8))
        ps = pl.modifiers.new('feathers', 'PARTICLE_SYSTEM'); st_ = ps.particle_system.settings
        st_.type = 'HAIR'; st_.count = 900; st_.hair_length = 0.1; st_.use_advanced_hair = False; st_.child_type = 'INTERPOLATED'
        st_.rendered_child_count = 25; st_.child_percent = 2; st_.clump_factor = 0.3; st_.roughness_1 = 0.03; st_.roughness_2 = 0.02; st_.roughness_endpoint = 0.015
        st_.kink = 'CURL'; st_.kink_amplitude = 0.004; st_.kink_frequency = 8; st_.root_radius = 1; st_.tip_radius = 0.3; st_.radius_scale = 0.0012
        hm = bpy.data.materials.new(f'feather{i}{tag}'); hm.use_nodes = True; nt = hm.node_tree
        for n in list(nt.nodes):
            if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
        hb_ = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); hb_.parametrization = 'COLOR'
        hi = nt.nodes.new('ShaderNodeHairInfo'); cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
        pal = [(0.95, 0.25, 0.55, 1), (1.0, 0.78, 0.15, 1), (0.2, 0.75, 0.95, 1), (0.6, 0.35, 0.95, 1)]
        e[0].color = pal[i % 4]; e[1].color = pal[(i + 1) % 4]; e[0].position = 0.45; e[1].position = 0.55
        nt.links.new(hi.outputs['Random'], cr.inputs[0]); nt.links.new(cr.outputs[0], hb_.inputs['Color']); hb_.inputs['Roughness'].default_value = 0.5; hb_.inputs['Radial Roughness'].default_value = 0.8
        nt.links.new(hb_.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0])
        pl.data.materials.append(hm); st_.material = 2
        dusters.append((d, [hd, tb, pl]))
    # gear sits at the pinion: pinion is under the crown rim on the -X side of the hub
    pin.location = shaft + Vector((0, -0.004, 0)); pin.parent = rootM
    rootM.location = base; rootM.rotation_euler = (0, 0, yaw)
    ts = t_shift
    if assemble:
        hide_until([pin], T_PIN + ts)
        keyp(pin, 'location', [(F(T_PIN + ts), shaft + Vector((0, -0.25, 0.05))), (F(T_PIN + ts + 0.3), shaft + Vector((0, -0.004, 0)))])
        hide_until([crown], T_CROWN + ts)
        keyp(crown, 'location', [(F(T_CROWN + ts), Vector((0, 0, ZC + 0.6))), (F(T_CROWN + ts + 0.28), Vector((0, 0, ZC))), (F(T_CROWN + ts + 0.36), Vector((0, 0, ZC + 0.012))), (F(T_CROWN + ts + 0.44), Vector((0, 0, ZC)))])
        hide_until([can, lid, handle, tape2], T_HANDLE + ts)
        keyp(handle, 'location', [(F(T_HANDLE + ts), Vector((0, 0, 0.12 + (HTOP - 0.12) / 2 + 1.2))), (F(T_HANDLE + ts + 0.3), Vector((0, 0, 0.12 + (HTOP - 0.12) / 2)))])
        for c_ in (can, lid):
            keyp(c_, 'scale', [(F(T_HANDLE + ts - 0.05), Vector((0.01, 0.01, 0.01))), (F(T_HANDLE + ts + 0.15), Vector((1.08, 1.08, 1.08))), (F(T_HANDLE + ts + 0.25), Vector((1, 1, 1)))])
        hide_until(sticks, T_CROSS + ts)
        for i, st in enumerate(sticks):
            d0 = Vector((-0.9, 0.4, 0.5)) if i == 0 else Vector((0.7, -0.9, 0.4))
            keyp(st, 'location', [(F(T_CROSS + ts + 0.15 * i), d0), (F(T_CROSS + ts + 0.15 * i + 0.3), Vector((0, 0, 0.012 * i)))])
        hide_until([tape], T_TAPE + ts)
        keyp(tape, 'scale', [(F(T_TAPE + ts), Vector((0.3, 0.3, 0.05))), (F(T_TAPE + ts + 0.35), Vector((1, 1, 1)))])
        for i, (d, parts) in enumerate(dusters):
            td = T_DUST[i] + ts; hide_until(parts, td)
            p0 = d.location.copy()
            keyp(d, 'location', [(F(td), p0 * 2.2 + Vector((0, 0, 0.4))), (F(td + 0.2), p0 * 0.97), (F(td + 0.28), p0)])
            keyp(d, 'scale', [(F(td), Vector((0.4, 0.4, 0.4))), (F(td + 0.2), Vector((1.1, 1.1, 1.1))), (F(td + 0.3), Vector((1, 1, 1)))])
    # --- spin: motor runs from the switch; hub (big gear + cross) turns slower than the pinion ---
    w_hub = 2 * math.pi * 0.62; ratio = 44 / 14
    def spin_ang(t):
        if t <= T_SPIN: return 0.0
        tt = t - T_SPIN; ramp = 0.35
        a = (tt * tt / (2 * ramp)) if tt < ramp else (ramp / 2 + (tt - ramp))
        if t > T_FINAL:                         # coast down to a rest angle with the sticks diagonal (clear of the sleeper)
            a_end = spin_ang(T_FINAL - 1e-4); q = math.radians(90)
            tgt_a = a_end + ((math.radians(45) - (a_end + phase)) % q)
            u = min(1.0, (t - T_FINAL) / 0.45); u = 1 - (1 - u) ** 2
            return a_end + (tgt_a - a_end) * u
        return a * w_hub
    for f in range(F(T_SPIN) - 1, F(T_FINAL + 0.5) + 2):
        a = spin_ang(f / FPS)
        hub.rotation_euler = (0, 0, a + phase); hub.keyframe_insert('rotation_euler', frame=f)
        pin.rotation_euler = (math.radians(90), 0, -a * ratio); pin.keyframe_insert('rotation_euler', frame=f)
    hub.rotation_euler = (0, 0, phase); hub.keyframe_insert('rotation_euler', frame=0)
    return dict(root=rootM, hub=hub, shaft=shaft, fan=fr, axle=axle)


MA = build_machine('A', Vector((BX0 - 0.38, 0.97, 0)), 0.0, assemble=True, phase=math.radians(45))
MB = build_machine('B', Vector((BX1 + 0.36, 0.97, 0)), math.radians(180), assemble=False, phase=0.0)
# machine B slides in at "make two"
MB['root'].keyframe_insert('location', frame=0)
pB = MB['root'].location.copy()
keyp(MB['root'], 'location', [(0, pB + Vector((2.5, 0, 0))), (F(T_TWO), pB + Vector((2.5, 0, 0))), (F(T_TWO + 0.4), pB - Vector((0.05, 0, 0))), (F(T_TWO + 0.55), pB)])
for o in [MB['root']] + list(MB['root'].children_recursive):
    pass

# ================= power strip + cables =================
bpy.context.scene.frame_set(0); bpy.context.view_layer.update()
_fb = op.pose.bones['foot.R']; toe = op.matrix_world @ _fb.tail
_d = (op.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
strip_loc = Vector((toe.x, toe.y, 0.0)) + _d * 0.06
strip = lib.box('strip', -0.17, 0.17, -0.03, 0.03, 0, 0.04, lib.flat('strip', (0.92, 0.92, 0.9), 0.4), bevel=0.008)
strip.location = strip_loc; strip.rotation_euler.z = math.radians(70)
bpy.context.view_layer.update(); strip.location += strip_loc - (strip.matrix_world @ Vector((-0.14, 0, 0)))
sw_ = lib.box('switch', -0.012, 0.012, -0.018, 0.018, 0.035, 0.05, None, bevel=0.003); sw_.parent = strip; sw_.location = (-0.14, 0, 0)
swm = lib.flat('switchred', (0.8, 0.05, 0.03), 0.3); sw_.data.materials.append(swm)
eb = swm.node_tree.nodes['Principled BSDF']; eb.inputs['Emission Color'].default_value = (1, 0.1, 0.03, 1)
eb.inputs['Emission Strength'].default_value = 0.0; eb.inputs['Emission Strength'].keyframe_insert('default_value', frame=F(T_SWITCH) - 1)
eb.inputs['Emission Strength'].default_value = 3.0; eb.inputs['Emission Strength'].keyframe_insert('default_value', frame=F(T_SWITCH))
keyp(sw_, 'rotation_euler', [(F(T_SWITCH) - 1, Euler((0.0, 0, 0))), (F(T_SWITCH), Euler((0.35, 0, 0)))], interp='CONSTANT')


def cable(name, pts):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.004; cu.bevel_resolution = 3
    sp = cu.splines.new('BEZIER'); sp.bezier_points.add(len(pts) - 1)
    for b_, p in zip(sp.bezier_points, pts): b_.co = p; b_.handle_left_type = b_.handle_right_type = 'AUTO'
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); o.data.materials.append(lib.flat('cable', (0.05, 0.05, 0.05), 0.4)); return o


bpy.context.view_layer.update()
fa = MA['root'].matrix_world @ (MA['shaft'] + Vector((0, 0.18, -0.24)))
cable('cableA', [Vector((fa.x, fa.y, 0.006)), Vector((fa.x - 0.1, fa.y - 0.5, 0.006)), strip_loc + Vector((0.15, 0.05, 0.02))])
fb = Vector((BX1 + 0.3, 1.25, 0.006))
cable('cableB', [fb, Vector((BX1 + 0.3, -0.25, 0.006)), Vector((0.2, -0.55, 0.006)), Vector((-1.0, -0.3, 0.006)), strip_loc + Vector((0.12, 0.06, 0.02))])

# ================= dressing =================
ns = lib.gltf('ClassicNightstand_01', (BX1 + 0.42, Y1 - 0.32, 0), rot=180, s=1.0)
ns_ms = [o for o in ns.children_recursive if o.type == 'MESH']; nmn, nmx = bbox(ns_ms); NS_TOP = nmx.z
clock = lib.gltf('alarm_clock_01', (BX1 + 0.32, Y1 - 0.3, NS_TOP), rot=200, s=1.0)
cms = [o for o in clock.children_recursive if o.type == 'MESH']
cmn, cmx = bbox(cms); print('CLOCK h', cmx.z - cmn.z)
ring_times = [(0.0, 2.6), (T_PUNCH, T_SPIN + 0.4), (T_SLAP - 0.25, T_SLAP + 0.15)]
c0 = clock.location.copy()
for f in range(0, F(22.3)):
    t = f / FPS; ringing = any(a <= t < b for a, b in ring_times)
    clock.location = c0 + (Vector((0.004 * math.sin(t * 190), 0.003 * math.cos(t * 170), 0.002 * abs(math.sin(t * 230)))) if ringing else Vector())
    clock.rotation_euler = (0, 0, math.radians(200) + (0.06 * math.sin(t * 150) if ringing else 0)); clock.keyframe_insert('location', frame=f); clock.keyframe_insert('rotation_euler', frame=f)
lamp = lib.gltf('desk_lamp_arm_01', (BX1 + 0.55, Y1 - 0.22, NS_TOP), rot=215, s=1.0)
# mug with the logo
mug = cyl('mug', 0.042, 0.1, (BX1 + 0.48, Y1 - 0.48, NS_TOP + 0.05), mat=lib.flat('mug', (0.95, 0.94, 0.9), 0.15), v=40)
plant = lib.gltf('potted_plant_01', (X0 + 0.35, Y1 - 0.35, 0), rot=30, s=1.0)
rug = lib.box('rug', BX0 - 0.75, BX1 + 0.75, -1.0, 1.3, 0.0, 0.012, lib.pbr('rug', 'cotton_jersey', 1.2, tint=(0.82, 0.78, 0.72), bump=0.8), bevel=0.004)
# poster above the bed (FactSphere), + two frames
pm = bpy.data.materials.new('poster'); pm.use_nodes = True; pb = pm.node_tree.nodes['Principled BSDF']
pt = pm.node_tree.nodes.new('ShaderNodeTexImage'); pt.image = bpy.data.images.load(f'{R}/assets/poster.jpg'); pm.node_tree.links.new(pt.outputs[0], pb.inputs['Base Color']); pb.inputs['Roughness'].default_value = 0.35
bpy.ops.mesh.primitive_plane_add(size=1, location=(BEDCX, Y1 - 0.012, 1.72), rotation=(math.radians(90), 0, math.radians(180))); pos = bpy.context.object; pos.name = 'poster'
pos.scale = (0.62, 0.88, 1); pos.data.materials.append(pm)
bpy.ops.object.transform_apply(scale=True)
pos.data.uv_layers.active.data.foreach_set('uv', [c for l in pos.data.loops for c in ((1 - pos.data.uv_layers.active.data[l.index].uv[0]), pos.data.uv_layers.active.data[l.index].uv[1])])
lib.box('poster_frame', BEDCX - 0.325, BEDCX + 0.325, Y1 - 0.03, Y1, 1.72 - 0.455, 1.72 + 0.455, lib.flat('pframe', (0.05, 0.05, 0.05), 0.4))
pos.location.y -= 0.02
fr1 = lib.gltf('hanging_picture_frame_01', (X1 - 0.03, 0.4, 1.55), rot=90, s=1.0)
# mug logo decal
mm = bpy.data.materials.new('muglogo'); mm.use_nodes = True; mb_ = mm.node_tree.nodes['Principled BSDF']
mt = mm.node_tree.nodes.new('ShaderNodeTexImage'); mt.image = bpy.data.images.load(f'{R}/assets/factsphere_tee.png')
mm.node_tree.links.new(mt.outputs['Alpha'], mb_.inputs['Alpha']); mb_.inputs['Base Color'].default_value = (0.05, 0.12, 0.35, 1)
bpy.ops.mesh.primitive_plane_add(size=1); ml = bpy.context.object; ml.name = 'muglogo'; ml.scale = (0.06, 0.026, 1)
ml.rotation_euler = (math.radians(90), 0, math.radians(200)); ml.location = (BX1 + 0.48 - 0.043 * math.sin(math.radians(20)), Y1 - 0.48 - 0.043 * math.cos(math.radians(20)), NS_TOP + 0.05)
ml.data.materials.append(mm)

# ================= cameras =================
cam, tgt = lib.camera(20)
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0; cam.data.dof.focus_object = tgt
CAMS = {}


def shot(name, t0, t1, keys, lens, fstop=4.0, step=1):
    CAMS[name] = (t0, t1, keys, lens, fstop, step)


sc.frame_set(F(18.55)); bpy.context.view_layer.update()
_hb = roomie.pose.bones['head']; face_pt = roomie.matrix_world @ ((_hb.head + _hb.tail) / 2)
print('FACE_PT', face_pt); sc.frame_set(1)
WIDE = ((-0.45, -2.1, 1.38), (BEDCX - 0.25, 0.9, 0.7))
shot('s1', 0.0, 2.45, [(0.0, WIDE[0], WIDE[1]), (2.45, (-0.32, -2.05, 1.48), WIDE[1])], 17)
fanw = lambda M, v: MA['root'].matrix_world @ (MA['shaft'] + Vector(v))
bpy.context.view_layer.update()
shot('s2', 2.45, 5.1, [(2.45, fanw(MA, (-0.38, -0.62, 0.1)), fanw(MA, (0.0, 0.05, -0.06))), (5.1, fanw(MA, (-0.32, -0.52, 0.1)), fanw(MA, (0.02, 0.05, -0.05)))], 32, 2.8, 2)
shot('s3', 5.1, 7.8, [(5.1, fanw(MA, (-0.3, -0.5, 0.22)), fanw(MA, (0.08, 0.02, 0.03))), (7.8, fanw(MA, (-0.26, -0.45, 0.26)), fanw(MA, (0.1, 0.02, 0.04)))], 30, 2.8, 2)
ax = MA['root'].matrix_world @ MA['axle']
shot('s4', 7.8, 11.1, [(7.8, ax + Vector((-0.55, -1.25, 0.45)), ax + Vector((0, 0, 0.35))), (9.4, ax + Vector((-0.6, -1.45, 0.75)), ax + Vector((0, 0, 0.7))), (11.1, ax + Vector((-0.65, -1.55, 0.95)), ax + Vector((0, 0, 0.85)))], 24, 4.0, 2)
shot('s5', 11.1, 13.0, [(11.1, ax + Vector((-0.55, -1.15, 1.25)), ax + Vector((0.05, 0.1, 0.82))), (13.0, ax + Vector((-0.6, -1.3, 1.3)), ax + Vector((0.05, 0.1, 0.82)))], 22, 4.0, 2)
shot('s6', 13.0, 15.4, [(13.0, (BEDCX - 0.1, -1.25, 2.05), (BEDCX, 1.25, 0.6)), (15.4, (BEDCX - 0.1, -1.75, 2.3), (BEDCX, 1.2, 0.55))], 18, 5.6)
sl = strip_loc
shot('s7', 15.4, 16.6, [(15.4, sl + Vector((0.55, -0.42, 0.2)), sl + Vector((-0.05, 0.02, 0.03))), (16.6, sl + Vector((0.5, -0.38, 0.18)), sl + Vector((-0.05, 0.02, 0.03)))], 32, 2.8)
shot('s8a', 16.6, 18.55, [(16.6, (BEDCX - 0.2, -0.95, 1.75), (BEDCX - 0.05, 1.45, 0.62)), (18.55, (BEDCX - 0.2, -0.75, 1.7), (BEDCX - 0.05, 1.5, 0.62))], 19, 5.6)
shot('s8b', 18.55, 19.0, [(18.55, face_pt + Vector((-0.16, -0.42, 0.5)), face_pt), (19.0, face_pt + Vector((-0.12, -0.3, 0.38)), face_pt)], 35, 2.8)
shot('s8c', 19.0, 19.8, [(19.0, (BEDCX - 0.3, -0.85, 1.6), (BEDCX - 0.1, 1.45, 0.75)), (19.8, (BEDCX - 0.3, -0.95, 1.6), (BEDCX - 0.1, 1.4, 0.85))], 19, 5.6)
shot('side', 0.0, 22.2, [(0.0, (1.95, 0.2, 1.9), (0.1, 1.2, 0.7))], 20)
shot('s9', 19.8, 22.2, [(19.8, (-0.32, -2.05, 1.48), WIDE[1]), (22.2, WIDE[0], WIDE[1])], 17)

if os.environ.get('DBG'):
    sc.frame_set(30); dg = bpy.context.evaluated_depsgraph_get(); ev = duv.evaluated_get(dg)
    zs = [(ev.matrix_world @ v.co).z for v in ev.data.vertices]; print('DUV z', min(zs), max(zs), 'MAT', MAT_Z)
    evb = rbody.evaluated_get(dg); bz = [(evb.matrix_world @ v.co) for v in evb.data.vertices]
    print('BODY z', min(p.z for p in bz), max(p.z for p in bz), 'y', min(p.y for p in bz), max(p.y for p in bz), 'x', min(p.x for p in bz), max(p.x for p in bz))
if SHOT == 'side':
    for o in [MB['root']] + list(MB['root'].children_recursive): o.hide_render = True
    for o in MB['root'].children_recursive:
        if o.animation_data: o.animation_data_clear()
    MB['root'].animation_data_clear(); MB['root'].location.z = -5
if SHOT == 'top':
    cam.constraints.clear(); cam.data.type = 'ORTHO'; cam.data.ortho_scale = 5.6; cam.location = (-0.1, -0.3, 2.5); cam.rotation_euler = (0, 0, 0)
    cam.data.dof.use_dof = False; bpy.data.objects['ceiling'].hide_render = True; bpy.data.objects['ceil_l'].hide_render = True
    sc.render.resolution_x, sc.render.resolution_y = 1000, 1100
    for f in FR_ARG:
        sc.frame_set(f); sc.render.filepath = f'{OUT}/top_{f:04d}.jpg'; bpy.ops.render.render(write_still=True)
    sys.exit(0)
if SHOT == 'list':
    for k, v in CAMS.items(): print('SHOT', k, F(v[0]), F(v[1]) - 1, v[3]); sys.exit(0)
t0, t1, keys, lens, fstop, step = CAMS[SHOT]; step = int(os.environ.get('STEP', step))
cam.data.lens = lens; cam.data.dof.aperture_fstop = fstop
for t, p, q in keys:
    cam.location = p; tgt.location = q; cam.keyframe_insert('location', frame=F(t)); tgt.keyframe_insert('location', frame=F(t))
lib.shake(cam, amp=0.0025, scale=18)
frames = FR_ARG or list(range(F(t0), F(t1), step))
os.makedirs(OUT, exist_ok=True)
for f in frames:
    p = f'{OUT}/f_{f:04d}.jpg'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
print('SHOT_DONE', SHOT)
