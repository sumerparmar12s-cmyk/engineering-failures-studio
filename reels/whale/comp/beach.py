"""Exploding-whale reel: every 3D shot (one beach + parking-lot set, bright sunny 1970 Oregon coast).
usage: blender -b --python comp/beach.py -- SHOT FRAMES OUTDIR [pct] [spp]
  crush   30 fps f0-104  hook: a blubber chunk smashes the roof of a turquoise 1970 sedan (impact f8), glass bursts, chunks rain,
                         tilt up to the smoke column over the dunes
  lot     15 fps f0-64   the owner walks up to his crushed car and puts both hands on his head
  beach   15 fps f0-79   crane down to the dead sperm whale; onlookers (one covers her nose, one fans the smell, a kid points)
  truck   15 fps f0-49   orange highway-division truck rolls in and stops beside the whale
  crates  15 fps f0-41   worker carries a dynamite crate to the pile against the whale; second worker steadies the pile
  warn    15 fps f0-45   a veteran steps out of the crowd, points at the crates, shakes his head
  plunger 30 fps f0-47   close-up: the worker pushes the plunger down (f6-12)
  blast   15 fps f0-61   from behind the crowd on the dune: the whale explodes (f2), chunks fly up and rain down
  rain    15 fps f0-50   parking lot: chunks hit cars, people run with arms over their heads
  after   15 fps f0-74   most of the whale still on the beach, smoke, gulls take off and fly away
  end     15 fps f0-67   the owner at his crushed car, hands on hips, shakes his head; slow push-in
QAONLY=1 prints measured contacts and exits."""
import bpy, math, os, sys, random
from mathutils import Vector, Matrix, kdtree, noise
sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, grip, people, props, anim
from mocap import Poser
from locomotion import Mover, load_gaits, foot_drift
from kit import sm, lerp, yawvec, vecyaw, lean, twist, head_yaw, settle_feet

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lib.args(); SHOT = A[0] if A else 'crush'
FR = A[1] if len(A) > 1 else '0'; OUT = A[2] if len(A) > 2 else '/tmp/whale'
PCT = int(A[3]) if len(A) > 3 else 40; SPP = int(A[4]) if len(A) > 4 else 16
FPS = 30 if SHOT in ('crush', 'plunger') else 15
NF = dict(crush=105, lot=65, beach=80, truck=50, crates=42, warn=46, plunger=48, blast=62, rain=51, after=75, end=68)[SHOT]
sc = lib.setup(pct=PCT, spp=SPP); sc.render.fps = FPS
sc.render.use_motion_blur = SHOT in ('crush', 'blast', 'rain'); sc.render.motion_blur_shutter = 0.35
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
G = 9.81
QA = {}
random.seed(7)

# ---------------- light: sunny afternoon, blue sky with clouds ----------------
lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 1.0, rot=150)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 4.2; sun.data.angle = math.radians(1.5); sun.data.color = (1.0, 0.95, 0.88)
sun.rotation_euler = (math.radians(52), 0, math.radians(-28))         # sun behind the camera side (-Y), toward +X

# ---------------- set ----------------
SAND = lib.pbr('sand', 'coast_sand_01', 0.35, tint=(1.08, 0.98, 0.84), bump=0.6)
WET = lib.pbr('wetsand', 'coast_sand_01', 0.35, tint=(0.68, 0.6, 0.5), rough=0.25, bump=0.4)
GRAVEL = lib.pbr('gravel', 'gravel', 0.5, tint=(1.35, 1.28, 1.15))
lib.box('ground', -400, 400, -400, 22, -0.2, 0.0, SAND)
lib.box('wet', -400, 400, 14, 22.5, -0.2, 0.004, WET)
WATER = props.mat('sea', (0.03, 0.26, 0.33), 0.04)
wn = WATER.node_tree; wb = wn.nodes['Principled BSDF']; nz = wn.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35
nz.inputs['Detail'].default_value = 8; bp = wn.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25
wn.links.new(nz.outputs['Fac'], bp.inputs['Height']); wn.links.new(bp.outputs[0], wb.inputs['Normal'])
lib.box('sea', -900, 900, 22, 900, -0.3, -0.02, WATER)
FOAM = props.mat('foam', (0.95, 0.96, 0.95), 0.6)
for i, (y0, w) in enumerate(((22.2, 1.2), (27.0, 0.8), (33.5, 0.6))):
    o = lib.box(f'foam{i}', -900, 900, y0, y0 + w, -0.02, -0.005, FOAM)


def dune(name, y0, y1, h, x0=-160, x1=160, seed=0.0):
    import bmesh
    me = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    bm = bmesh.new(); nx, ny = 160, 24; vs = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            x = x0 + (x1 - x0) * i / nx; y = y0 + (y1 - y0) * j / ny; u = (y - y0) / (y1 - y0)
            z = h * math.sin(math.pi * u) ** 1.6 * (1 + 0.35 * noise.noise(Vector((x * 0.03, seed, 0)))) - 0.05
            vs[i, j] = bm.verts.new((x, y, z))
    for i in range(nx):
        for j in range(ny): bm.faces.new([vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]])
    bm.to_mesh(me); bm.free(); o.data.materials.append(SAND); props.smooth(o); return o


DUNE = dune('dune', -60, -40, 4.8)
def dune_z(x, y):
    u = (y + 60) / 20
    if not 0 < u < 1: return 0.0
    return 4.8 * math.sin(math.pi * u) ** 1.6 * (1 + 0.35 * noise.noise(Vector((x * 0.03, 0.0, 0)))) - 0.05


# beach grass on the dune (instanced Poly Haven grass)
if SHOT in ('crush', 'lot', 'rain', 'end', 'blast', 'beach', 'plunger', 'warn', 'after'):
    for k in range(260):
        x = random.uniform(-70, 70); y = random.uniform(-58, -42)
        lib.gltf_inst('grass_medium_01', (x, y, dune_z(x, y) - 0.05), random.uniform(0, 360), random.uniform(1.3, 2.2))
# parking lot (behind the dune), fence
LOT_Y = -72.0
lib.box('lot', -40, 40, -98, -61, -0.2, 0.012, GRAVEL)
POST = lib.pbr('post', 'weathered_plank_siding', 2.0, tint=(1.0, 0.92, 0.8))
for x in range(-36, 37, 3):
    lib.box(f'post{x}', x - 0.07, x + 0.07, -61.2, -61.06, 0, 0.95, POST)
lib.box('rail', -36, 36, -61.2, -61.1, 0.75, 0.85, POST)

# ---------------- whale ----------------
SKIN, FLESH = props.whale_mats()
CSKIN = props.mat('chunkskin', (0.17, 0.16, 0.16), 0.45, coat=0.3)
cn = CSKIN.node_tree; cwv = cn.nodes.new('ShaderNodeTexWave'); cwv.inputs['Scale'].default_value = 5; cwv.inputs['Distortion'].default_value = 18; cwv.inputs['Detail'].default_value = 4
cbp = cn.nodes.new('ShaderNodeBump'); cbp.inputs['Strength'].default_value = 0.12; cbp.inputs['Distance'].default_value = 0.01; cn.links.new(cwv.outputs['Fac'], cbp.inputs['Height']); cn.links.new(cbp.outputs[0], cn.nodes['Principled BSDF'].inputs['Normal'])
WH = props.whale('whale', (0, 0, 0), 0.0, wound=(SHOT == 'after'), skin=SKIN, flesh=FLESH)
WHW = None
if SHOT == 'blast':
    WHW = props.whale('whaleW', (0, 0, 0), 0.0, wound=True, skin=SKIN, flesh=FLESH)
    for o in [WHW['root']] + list(WHW['root'].children_recursive): o.hide_render = True
CHUNKM_S, CHUNKM_F = CSKIN, FLESH

# ---------------- helpers: characters ----------------
GAITS = None
def gaits():
    global GAITS
    if GAITS is None: GAITS = load_gaits()
    return GAITS


def person(kind, name=None):
    for m_ in bpy.data.materials: m_.use_fake_user = True          # people.make purges orphan data
    rig, ms = people.make(kind, name or kind, subdiv=0)
    body = next(o for o in ms if 'body' in o.name.lower())
    return rig, ms, body, Poser(rig)


def stand(P, pos, yaw, dz=0.0):
    P.reset(); P.root(Matrix.Rotation(math.radians(yaw), 3, 'Z'), Vector((pos[0], pos[1], P.root_z + dz)))


def arms_down(P, fwd, sides=('L', 'R'), swing=0.0):
    right = fwd.cross(Z)
    for s, sg in (('L', -1), ('R', 1)):
        if s not in sides: continue
        sh = P.head(f'upperarm01.{s}')
        P.ik_arm(s, sh + Vector((0, 0, -0.56)) + right * (sg * 0.09) + fwd * (0.05 + swing * sg), sh - fwd * 0.5 + right * sg * 0.2)
        P.aim(f'wrist.{s}', (-Z + fwd * 0.08 + right * sg * 0.05)); P.grip(s, 0.3)


def pts_of(objs, pred=None):
    dg = bpy.context.evaluated_depsgraph_get(); dg.update(); out = []
    for o in objs:
        ev = o.evaluated_get(dg); W = ev.matrix_world
        for v in ev.data.vertices:
            p = W @ v.co
            if pred is None or pred(p): out.append(p)
    return out


def kd_of(pts):
    kd = kdtree.KDTree(len(pts))
    for i, p in enumerate(pts): kd.insert(p, i)
    kd.balance(); return kd


def fit_hand(P, s, body, kd, centre, out, fdir, pole, off, g=0.3, near=0.06):
    """palm on a body/hair surface: signed gap of the hand skin vs the nearest surface point along (p - centre); returns (min gap, off)"""
    mn = 1.0
    for _ in range(10):
        grip.place_hand(P, s, centre + out * off, fdir, -out, pole, grip=g)
        hv, _ = grip._hand_verts(P.rig, body, s)
        gs = []
        for v in hv:
            p, i, d = kd.find(v)
            if d > near: continue
            n = (p - centre).normalized(); gs.append((v - p).dot(n))
        if not gs: off -= 0.01; continue
        mn = min(gs)
        if mn < -0.003: off += -mn; continue
        if mn > 0.004: off -= min(0.01, mn - 0.001); continue
        break
    return mn, off


def head_surface(rig, ms, body):
    """evaluated head skin + hair points (above the neck) and the head centre"""
    hb = rig.pose.bones['head']; hc = (hb.head + hb.tail) * 0.5
    zc = rig.pose.bones['neck02'].tail.z
    objs = [o for o in ms if o.type == 'MESH' and ('body' in o.name.lower() or 'hair' in o.name.lower() or 'short' in o.name.lower())]
    pts = pts_of(objs, lambda p: p.z > zc + 0.03 and (p - hc).length < 0.2)
    return pts, hc


# ---------------- props: cars ----------------
def chunk_mats(): return CHUNKM_S, CHUNKM_F
CARS = {}
if SHOT in ('crush', 'lot', 'rain', 'end'):
    H = Vector((4.0, LOT_Y, 0))
    CARS['hero'] = props.sedan('hero', (0.06, 0.55, 0.56), (0.95, 0.95, 0.92), loc=H, yaw=math.radians(90))
    CARS['mustard'] = props.sedan('mustard', (0.82, 0.58, 0.08), (0.92, 0.88, 0.75), loc=(9.5, LOT_Y - 1.0, 0), yaw=math.radians(90))
    CARS['red'] = props.sedan('red', (0.72, 0.08, 0.06), (0.95, 0.95, 0.92), loc=(-2.5, LOT_Y + 0.6, 0), yaw=math.radians(90))
    CARS['cream'] = props.sedan('cream', (0.9, 0.86, 0.72), (0.3, 0.45, 0.25), loc=(15.0, LOT_Y + 0.3, 0), yaw=math.radians(90))
    CARS['blue'] = props.sedan('blue', (0.15, 0.3, 0.7), (0.95, 0.95, 0.92), loc=(-8.0, LOT_Y - 0.4, 0), yaw=math.radians(90))
    hero = CARS['hero']; HK = props.dent(hero['cabin'], (0.05, -0.3), depth=0.62, rad=0.95)
    HGL = props.GLASSD.copy(); hero['cabin'].material_slots[1].material = HGL
    RK = props.dent(CARS['red']['cabin'], (0.2, -0.5), depth=0.22, rad=0.55)
    HERO_TOP = Vector((H.x, H.y, hero['zroof']))                      # roof point (local y -0.3 -> world x +0.3 because yaw 90)
    ROOF_HIT = Vector((H.x + 0.3, H.y + 0.05, hero['zroof']))

# big chunk on the hero roof
BIG = None
if SHOT in ('crush', 'lot', 'end'):
    BIG = props.chunk('big', 1.6, seed=3, skin=CSKIN, flesh=FLESH)
    REST = ROOF_HIT + Vector((0, 0, -0.62 + 0.36))
    if SHOT != 'crush': BIG.location = REST; BIG.scale = (1.05, 1.05, 0.82); HK.value = 1.0

# small chunks lying around (aftermath) / raining (crush, rain)
SMALL = []
def scatter_chunks(n, centre, rad, seed, zf=lambda x, y: 0.0, size=(0.12, 0.4)):
    random.seed(seed); out = []
    for i in range(n):
        a = random.uniform(0, 2 * math.pi); r = rad * math.sqrt(random.random())
        p = Vector((centre[0] + r * math.cos(a), centre[1] + r * math.sin(a), 0)); s = random.uniform(*size)
        c = props.chunk(f'ch{seed}_{i}', s, seed=seed * 100 + i, skin=CSKIN, flesh=FLESH)
        c.location = (p.x, p.y, zf(p.x, p.y) + s * 0.22); c.rotation_euler = (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), random.uniform(0, 6.28))
        out.append(c)
    return out


def drop_keys(o, land, t_land, v_h=Vector((0, 0, 0)), h0=None, bounce=0.18, fps=None):
    """ballistic fall onto 'land' at frame t_land with horizontal velocity v_h; small bounce; keys location per frame"""
    fps = fps or FPS
    for f in range(0, NF):
        dt = (t_land - f) / fps
        if dt > 0:
            p = land - v_h * dt + Vector((0, 0, 0.5 * G * dt * dt))
        else:
            tb = -dt; vb = bounce * G * 0.6; hb = max(0.0, vb * tb - 0.5 * G * tb * tb)
            p = land + v_h * 0.04 * min(tb, 0.3) + Vector((0, 0, hb))
        o.location = p; o.keyframe_insert('location', frame=f)
        o.rotation_euler.x += 0.12 if dt > 0 else 0.0; o.keyframe_insert('rotation_euler', frame=f)


# ---------------- smoke / sand column over the whale ----------------
COL = None
if SHOT in ('crush', 'blast', 'rain'):
    COL = lib.volume('column', (0, -2, 20), (30, 30, 40), kind='smoke', dens=1.0, speed=1.2, scale=0.075, smoke_col=(0.66, 0.6, 0.5), top_fade=True, edge=0.45)
    if SHOT == 'blast':
        anim.fade_volume(COL, [(0, 0.0), (2, 0.0), (5, 1.6), (30, 1.1), (61, 0.8)])
        lib.key(COL, 'scale', [(2, (0.15, 0.15, 0.05)), (6, (0.5, 0.5, 0.35)), (16, (0.85, 0.85, 0.75)), (40, (1.05, 1.05, 0.95)), (61, (1.15, 1.15, 1.05))])
        lib.key(COL, 'location', [(2, (0, -2, 1.5)), (6, (0, -2, 8)), (16, (0, -2, 15)), (40, (0, -2, 19)), (61, (0, -2, 21))])

# ---------------- cameras ----------------
cam, tgt = lib.camera(28)
def cam_keys(keys_pos, keys_tgt, lens=None):
    for f, p in keys_pos: cam.location = p; cam.keyframe_insert('location', frame=f)
    for f, p in keys_tgt: tgt.location = p; tgt.keyframe_insert('location', frame=f)
    if lens: cam.data.lens = lens
    for ob in (cam, tgt):
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.easing = 'AUTO'


def dof(dist_obj, fstop):
    cam.data.dof.use_dof = True; cam.data.dof.focus_object = dist_obj; cam.data.dof.aperture_fstop = fstop


BAKE = []      # (f -> None) functions that pose characters, run for every frame then keyed


# ================================================================== SHOTS
if SHOT == 'crush':
    H = CARS['hero']['root'].location.copy()
    # big chunk falls (came from the beach: moving -Y), hits the roof at f8, then sits in the dent
    FI = 12; vh = Vector((0.6, -4.5, 0)); V0 = 18.0
    for f in range(NF):
        dt = (FI - f) / FPS
        if dt > 0: BIG.location = ROOF_HIT + Vector((0, 0, 0.36)) - vh * dt + Vector((0, 0, V0 * dt + 0.5 * G * dt * dt)); BIG.scale = (1, 1, 1)
        else:
            u = sm((f - FI) / 3.0); BIG.location = REST.lerp(REST + Vector((0.05, -0.08, 0)), u); BIG.scale = (1 + 0.05 * u, 1 + 0.05 * u, 1 - 0.18 * u)
        BIG.rotation_euler = (0.8 + 0.6 * max(0, dt), -0.5, 0.4 + 0.8 * max(0, dt))
        for p in ('location', 'scale', 'rotation_euler'): BIG.keyframe_insert(p, frame=f)
    HK.value = 0.0; HK.keyframe_insert('value', frame=FI)
    HK.value = 0.85; HK.keyframe_insert('value', frame=FI + 2); HK.value = 1.0; HK.keyframe_insert('value', frame=FI + 4)
    root = CARS['hero']['root']
    for f, dz, rx in ((FI - 1, 0, 0), (FI, 0, 0), (FI + 2, -0.09, 0.02), (FI + 5, 0.025, -0.01), (FI + 8, -0.01, 0.004), (FI + 12, 0, 0)):
        root.location.z = dz; root.rotation_euler.x = rx; root.keyframe_insert('location', frame=f); root.keyframe_insert('rotation_euler', frame=f)
    # glass shards burst out of the side windows (both sides) + windscreen
    GL = props.mat('shard', (0.75, 0.88, 0.92), 0.02, coat=1.0)
    import bmesh
    random.seed(11)
    gb_ = HGL.node_tree.nodes['Principled BSDF']
    for f_, col, rg in ((FI, (0.07, 0.1, 0.12), 0.05), (FI + 1, (0.62, 0.68, 0.7), 0.55)):
        gb_.inputs['Base Color'].default_value = (*col, 1); gb_.inputs['Roughness'].default_value = rg
        gb_.inputs['Base Color'].keyframe_insert('default_value', frame=f_); gb_.inputs['Roughness'].keyframe_insert('default_value', frame=f_)
    for i in range(130):
        me = bpy.data.meshes.new(f'sh{i}'); o = bpy.data.objects.new(f'sh{i}', me); sc.collection.objects.link(o)
        bm = bmesh.new(); s = random.uniform(0.03, 0.09)
        vs = [bm.verts.new((random.uniform(-s, s), random.uniform(-s, s), random.uniform(-s * 0.2, s * 0.2))) for _ in range(3)]
        bm.faces.new(vs); bm.to_mesh(me); bm.free(); o.data.materials.append(GL)
        side = random.choice((-1, 1)); along = random.uniform(-1.2, 0.8)
        p0 = H + Vector((along, side * 0.86, random.uniform(1.1, 1.35)))     # car yawed 90: car local X = world -Y? (side windows at world y = H.y +- 0.86)
        v0 = Vector((random.uniform(-1.0, 1.0), side * random.uniform(1.5, 3.5), random.uniform(0.5, 2.5)))
        o.rotation_mode = 'XYZ'; w = Vector((random.uniform(-20, 20) for _ in range(3)))
        for f in range(NF):
            t = max(0.0, (f - FI) / FPS)
            p = p0 + v0 * t + Vector((0, 0, -0.5 * G * t * t))
            if p.z < 0.012:                                               # landed: stays on the gravel
                tl = (v0.z + math.sqrt(v0.z ** 2 + 2 * G * (p0.z - 0.012))) / G; p = p0 + v0 * tl * 1.0 + Vector((0, 0, -0.5 * G * tl * tl)); p.z = 0.012; t = tl
            o.location = p; o.rotation_euler = w * t
            o.hide_render = f < FI
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f); o.keyframe_insert('hide_render', frame=f)
    # rain of small chunks around the car (already falling at frame 0)
    random.seed(21); SMALL = []
    for i in range(26):
        s = random.uniform(0.12, 0.38); c = props.chunk(f'rc{i}', s, seed=500 + i, skin=CSKIN, flesh=FLESH)
        a = random.uniform(0, 6.28); r = random.uniform(1.8, 9.0); land = H + Vector((r * math.cos(a) - 1.0, r * math.sin(a) + 2.0, s * 0.22))
        if i == 0: land = H + Vector((-1.6, 0.2, 0.98 + s * 0.25))         # one on the hood
        if i == 1: land = H + Vector((2.1, -0.1, 0.98 + s * 0.25))         # one on the trunk
        drop_keys(c, land, random.uniform(-2, 90), v_h=Vector((0.4, -4.0, 0)))
        SMALL.append(c)
    # dust puff at the impact
    dp = lib.volume('puff', ROOF_HIT + Vector((0, 0, 0.6)), (2.6, 2.6, 1.6), kind='smoke', dens=0.0, speed=2.0, scale=1.2, smoke_col=(0.85, 0.8, 0.72))
    anim.fade_volume(dp, [(FI - 1, 0.0), (FI + 1, 0.6), (FI + 10, 0.25), (FI + 30, 0.0)])
    # two people run away in the background
    for kind, path, ph in (('cr_m1', [(H.x + 10, H.y + 8), (H.x - 16, H.y + 6)], 0.0), ('cr_f1', [(H.x + 13, H.y + 10.5), (H.x - 14, H.y + 9.5)], 0.4)):
        rig, ms, body, P = person(kind)
        mv = Mover(rig, gaits()); mv.plan(path, lambda f: 3.4 if FPS == 30 else 3.4, run=lambda f: 1.0, start_phase=ph); mv.bake(0, NF - 1, fps=FPS)
    # camera: low 3/4 front; impact shake; then pan + tilt up to the column over the dune
    P0 = H + Vector((-4.3, -3.5, 2.0)); T0 = H + Vector((0.35, 0.1, 0.95))
    cam_keys([(0, P0), (70, P0 + Vector((0.1, 0.15, 0.02))), (104, P0 + Vector((0.0, 0.2, 0.25)))],
             [(0, T0), (70, T0 + Vector((0.0, 0.1, 0.05))), (100, Vector((0.0, -6.0, 30.0)))], lens=26)
    anim.impact(cam, FI, dur=18, amp=0.045)

if SHOT in ('lot', 'end'):
    H = CARS['hero']['root'].location.copy()
    SMALL = scatter_chunks(16, (H.x, H.y + 1), 8.0, 31) + scatter_chunks(4, (H.x, H.y), 1.6, 32, zf=lambda x, y: 0.98)
    # glass bits on the gravel
    GL = props.mat('shard', (0.75, 0.88, 0.92), 0.02, coat=1.0)
    for i in range(40):
        side = random.choice((-1, 1))
        o = lib.box(f'gl{i}', -0.02, 0.02, -0.015, 0.015, 0, 0.004, GL); o.location = H + Vector((random.uniform(-1.5, 1.0), side * random.uniform(1.0, 2.6), 0.012)); o.rotation_euler.z = random.uniform(0, 6)
    rig, ms, body, P = person('owner'); OWN = (rig, ms, body, P)
    if SHOT == 'lot':
        stop = 42; FWDEND = Y.copy()
        path = [(H.x - 3.4, H.y - 4.6), (H.x - 1.3, H.y - 2.1), (H.x - 1.0, H.y - 1.6)]
        total = sum((Vector(path[i + 1]) - Vector(path[i])).length for i in range(len(path) - 1))
        travelled = [0.0]
        def spd(f):
            if f >= stop: return 0.0
            rem = total - travelled[0]; v = min(1.3, max(0.25, rem * 1.2)) if rem > 0.05 else 0.0
            travelled[0] += v / FPS; return v
        state = {}
        def extra(mv, f):
            P = mv.P; fwd = (Vector(path[-1]) - Vector(path[-2])).to_3d().normalized()
            if f >= stop:
                settle_feet(P, sm((f - stop) / 5), fwd)
            w = sm((f - stop - 2) / 7)
            if w > 0:
                for o in ms: o.hide_viewport = False
                pts, hc = head_surface(rig, ms, body); kd = kd_of(pts)
                right = fwd.cross(Z)
                for s, sg in (('L', -1), ('R', 1)):
                    out = (right * sg * 0.85 + Z * 0.45 - fwd * 0.15).normalized()
                    c0, _, _ = grip.palm(P, s)
                    if w < 1:
                        tgt_ = c0.lerp(hc + out * 0.12, w); grip.place_hand(P, s, tgt_, (Z * 0.6 - fwd * 0.5 + right * -sg * 0.2).normalized(), -out, hc + right * sg * 0.5 - fwd * 0.2, grip=0.3)
                    else:
                        g, off = fit_hand(P, s, body, kd, hc, out, (Z * 0.6 - fwd * 0.5 + right * -sg * 0.2).normalized(), hc + right * sg * 0.5 - fwd * 0.2, state.get(s, 0.11))
                        state[s] = off; QA[f'own_head_{s}_mm'] = round(g * 1000, 1)
                head_yaw(P, -10 * math.sin(f * 0.4) * w)
                for o in ms: o.hide_viewport = True
        mv = Mover(rig, gaits()); mv.plan(path, spd, extra=extra); mv.bake(0, NF - 1, fps=FPS)
        QA['own_drift'] = foot_drift(rig, stop + 6, NF - 1)
        cam_keys([(0, H + Vector((0.8, 4.6, 2.0))), (64, H + Vector((0.2, 3.8, 1.9)))], [(0, H + Vector((-1.0, -1.8, 1.2))), (64, H + Vector((-0.9, -1.6, 1.3)))], lens=28)
    else:   # end: standing at the driver's door, hands on hips, slow head shake
        pos = Vector((H.x - 0.6, H.y - 1.6, 0)); fwd = (Vector((H.x + 0.4, H.y, 0)) - pos).normalized(); yaw = vecyaw(fwd)
        state = {}
        def pose_end(f):
            stand(P, pos, yaw)
            right = fwd.cross(Z); pc0 = P.head('root')
            pts = pts_of([o for o in ms if o.type == 'MESH' and o != body and 'hair' not in o.name.lower() and 'eye' not in o.name.lower()],
                         lambda p: abs(p.z - (P.root_z + 0.06)) < 0.07 and ((p - pc0) * Vector((1, 1, 0))).length < 0.24)
            arms_down(P, fwd)
            if not pts: return
            kd = kd_of(pts); pc = P.head('root') + Z * 0.06
            for s, sg in (('L', -1), ('R', 1)):
                out = (right * sg).normalized()
                g, off = fit_hand(P, s, body, kd, pc, out, (-Z * 0.7 + fwd * 0.6).normalized(), pc + right * sg * 0.6 - fwd * 0.35 + Z * 0.3, state.get(s, 0.2), g=0.35)
                state[s] = off; QA[f'end_hip_{s}_mm'] = round(g * 1000, 1)
            head_yaw(P, 14 * math.sin(f * 0.35) * sm(f / 10))
            lean(P, fwd, 4, 8)
        BAKE.append((P, pose_end))
        cam_keys([(0, H + Vector((-4.4, 6.6, 2.7))), (67, H + Vector((-3.6, 5.4, 2.5)))], [(0, H + Vector((-0.5, -1.2, 1.15))), (67, H + Vector((-0.6, -1.4, 1.3)))], lens=34)

CROWD = []
if SHOT in ('beach', 'truck'):
    spots = [('cr_m1', (-5.5, -5.6), 20), ('cr_f1', (-3.6, -5.0), 5), ('cr_f2', (-1.4, -5.9), -8), ('cr_k1', (-4.4, -4.2), 10),
             ('cr_m2', (0.9, -5.3), -20), ('owner', (2.9, -6.0), -25)]
    for kind, p, yaw in spots:
        rig, ms, body, P = person(kind); CROWD.append((kind, rig, ms, body, P, Vector((*p, 0)), yaw))
    nose_state = {}
    def pose_crowd(f):
        for kind, rig, ms, body, P, pos, yaw in CROWD:
            yy = 180 + yaw
            if SHOT == 'truck': yy += sm((f - 5) / 15) * (30 if pos.x > -3 else 20)
            stand(P, pos, yy); fwd = yawvec(yy)                                                  # facing +Y (toward the whale)
            arms_down(P, fwd, swing=0.02 * math.sin(f * 0.2 + pos.x))
            lean(P, fwd, 2 + 1.5 * math.sin(f * 0.15 + pos.x), 0)
            if kind == 'cr_f1' and SHOT == 'beach':                     # palm over nose + mouth
                pts, hc = head_surface(rig, ms, body)
                nose = max((p for p in pts if abs(p.z - (hc.z - 0.03)) < 0.03), key=lambda p: p.dot(fwd))
                face = [p for p in pts if (p - nose).length < 0.07]; kd = kd_of(face)
                g, off = fit_hand(P, 'R', body, kd, nose - fwd * 0.08, fwd, (Z * 0.75 - fwd.cross(Z) * 0.65).normalized(), nose + fwd.cross(Z) * 0.5 - Z * 0.3, nose_state.get('o', 0.1), g=0.2)
                nose_state['o'] = off; QA['nose_mm'] = round(g * 1000, 1)
            if kind == 'cr_m2' and SHOT == 'beach':                     # fans the smell away
                sh = P.head('upperarm01.L'); right = fwd.cross(Z)
                P.ik_arm('L', sh + fwd * 0.38 + Z * (0.05 + 0.04 * math.sin(f * 1.3)) + right * (0.12 + 0.1 * math.sin(f * 1.3)), sh - fwd * 0.3 - Z * 0.4)
                P.aim('wrist.L', fwd * 0.3 + Z + right * 0.3 * math.cos(f * 1.3)); P.grip('L', 0.05)
            if kind == 'cr_k1' and SHOT == 'beach':                     # kid points at the whale
                sh = P.head('upperarm01.R'); d = (Vector((-2.0, 0.0, 1.6)) - sh).normalized()
                P.ik_arm('R', sh + d * 0.52, sh - Z * 0.5 + fwd.cross(Z) * 0.3); P.aim('wrist.R', d); P.grip('R', 0.85)
                for j in (1, 2, 3):
                    pb = rig.pose.bones.get(f'finger2-{j}.R')
                    if pb: pb.rotation_quaternion = (1, 0, 0, 0)
                P.upd()
            if SHOT == 'truck': head_yaw(P, 35 * sm((f - 5) / 15))
    for c in CROWD: BAKE.append((c[4], (lambda f, c=c: None)))
    BAKE.append((None, pose_crowd))
    if SHOT == 'beach':
        cam_keys([(0, Vector((-17, -26, 11.5))), (79, Vector((-10.5, -15.5, 2.4)))], [(0, Vector((0, 0, 0.6))), (79, Vector((-0.6, -1.5, 1.4)))], lens=28)
    else:
        TR = props.truck('truck', (-40, -9.5, 0), math.radians(-90))
        stopx = -11.0; x0 = -40.0
        for f in range(NF):
            u = sm(f / 42.0); x = x0 + (stopx - x0) * (1 - (1 - min(1, f / 42.0)) ** 2)
            TR['root'].location.x = x; TR['root'].keyframe_insert('location', frame=f)
            TR['root'].rotation_euler.x = 0.01 * max(0, 1 - abs(f - 44) / 4) if f > 40 else 0.0; TR['root'].keyframe_insert('rotation_euler', frame=f)
            for w in TR['wheels']:
                w.rotation_euler.x = -(x - x0) / 0.5; w.keyframe_insert('rotation_euler', frame=f)
        cam_keys([(0, Vector((-24, -24.0, 2.0))), (49, Vector((-17.5, -22.5, 2.0)))], [(0, Vector((-30, -9.5, 1.4))), (49, Vector((-9, -6.5, 1.5)))], lens=32)

if SHOT in ('crates', 'warn', 'plunger', 'blast', 'after'):
    CM = props.crate_mats()
    if SHOT in ('crates', 'warn'):
        PILE = []
        k = 0
        for lay, (n, z) in enumerate(((8, 0.0), (6, 0.28), (5, 0.56))):
            for i in range(n):
                x = -1.9 + i * 0.52 + lay * 0.26; PILE.append(props.crate(f'cr{k}', (x + 0.6, -1.62 - 0.01 * lay, z), rot=random.uniform(-0.04, 0.04), M=CM)); k += 1
        PILE_TOP = Vector((0.6 + 0.2, -1.62, 0.84))
        TRK = props.truck('truck', (-11.0, -9.5, 0), math.radians(-90))

if SHOT == 'crates':
    rig1, ms1, body1, P1 = person('hw1'); rig2, ms2, body2, P2 = person('hw2')
    carry = props.crate('carry', (0, 0, 0), M=CM); carry.rotation_mode = 'XYZ'
    path = [(-4.2, -7.4), (-1.3, -4.0), (-0.6, -3.1)]
    stop = 34
    st = {}
    def ex1(mv, f):
        P = mv.P; pos, fwd = mv.at(mv.s); fwd = fwd.normalized()
        if f >= stop: settle_feet(P, sm((f - stop) / 5), fwd)
        right = fwd.cross(Z)
        ch = P.head('spine03'); c = Vector((ch.x, ch.y, ch.z)) + fwd * 0.34 - Z * 0.3
        carry.location = c - Z * 0.14; carry.rotation_euler = (0, 0, math.atan2(fwd.y, fwd.x) + math.pi / 2)
        carry.keyframe_insert('location', frame=f); carry.keyframe_insert('rotation_euler', frame=f)
        bpy.context.view_layer.update()
        lean(P, fwd, 6, 4)
        for s, sg in (('L', -1), ('R', 1)):
            off = st.get(s, 0.265)
            for _ in range(8):
                grip.place_hand(P, s, c + right * sg * off, (fwd * 0.5 - Z * 0.85).normalized(), -right * sg, c + right * sg * 0.5 - fwd * 0.3 - Z * 0.2, grip=0.25)
                for o in ms1: o.hide_viewport = False
                hv, _ = grip._hand_verts(rig1, body1, s)
                for o in ms1: o.hide_viewport = True
                gs = [(v - c).dot(right * sg) - 0.25 for v in hv if abs((v - c).dot(fwd)) < 0.16 and abs((v - c).z) < 0.16]
                if not gs: break
                mn = min(gs)
                if mn < -0.003: off += -mn; continue
                if mn > 0.004: off -= min(0.01, mn - 0.001); continue
                break
            st[s] = off; QA[f'carry_{s}_mm'] = round(mn * 1000, 1) if gs else None
    trav = [0.0]; total = sum((Vector(path[i + 1]) - Vector(path[i])).length for i in range(2))
    def spd1(f):
        rem = total - trav[0]
        v = 0.0 if f >= stop or rem < 0.03 else min(1.15, max(0.3, rem * 1.4)); trav[0] += v / FPS; return v
    mv = Mover(rig1, gaits()); mv.plan(path, spd1, extra=ex1, start_phase=0.2); mv.bake(0, NF - 1, fps=FPS)
    QA['hw1_drift'] = foot_drift(rig1, 0, NF - 1)
    pos2 = Vector((1.62, -2.2, 0)); fwd2 = (Vector((1.3, -1.64, 0)) - pos2).normalized(); yaw2 = vecyaw(fwd2)
    st2 = {}
    def pose2(f):
        stand(P2, pos2, yaw2); arms_down(P2, fwd2); lean(P2, fwd2, 10, 10)
        top = Vector((1.30, -1.64, 0.84)); off = st2.get('o', 0.03)
        for _ in range(8):
            grip.place_hand(P2, 'L', top + Z * off, (fwd2 + fwd2.cross(Z) * 0.3).normalized(), -Z, top - fwd2 * 0.3 - fwd2.cross(Z) * 0.4 + Z * 0.3, grip=0.15)
            hv, _ = grip._hand_verts(rig2, body2, 'L')
            gs = [v.z - top.z for v in hv if abs(v.x - top.x) < 0.25 and abs(v.y - top.y) < 0.16]
            if not gs: break
            mn = min(gs)
            if mn < -0.003: off += -mn; continue
            if mn > 0.004: off -= min(0.01, mn - 0.001); continue
            break
        st2['o'] = off; QA['hw2_palm_mm'] = round(mn * 1000, 1) if gs else None
        head_yaw(P2, -25 + 10 * math.sin(f * 0.2))
    BAKE.append((P2, pose2))
    cam_keys([(0, Vector((-3.6, -9.0, 1.6))), (41, Vector((-3.1, -8.3, 1.55)))], [(0, Vector((-1.2, -2.9, 1.0))), (41, Vector((-0.3, -2.4, 1.0)))], lens=26)

if SHOT == 'warn':
    hw = person('hw1'); hwf = Vector((-0.96, -0.27, 0)); stand(hw[3], Vector((1.6, -3.2, 0)), vecyaw(hwf)); arms_down(hw[3], hwf); hw[3].key(0)
    crowd = []
    for kind, p, yaw in (('cr_m1', (2.7, -4.4), 258), ('cr_f2', (3.3, -3.5), 250)):
        r = person(kind); crowd.append((r, Vector((*p, 0)), yaw))
    def pose_crowd_w(f):
        for (rig, ms, body, P), pos, yaw in crowd:
            stand(P, pos, yaw); fwd = Vector((math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0))
            arms_down(P, fwd, swing=0.02 * math.sin(f * 0.2 + pos.x)); head_yaw(P, 10 * sm((f - 18) / 10))
    BAKE.append((None, pose_crowd_w))
    rig, ms, body, P = person('veteran')
    path = [(-3.9, -4.7), (-2.4, -4.3)]; stop = 18
    trav = [0.0]
    def spdv(f):
        rem = 1.55 - trav[0]; v = 0.0 if f >= stop or rem < 0.03 else min(1.1, max(0.3, rem * 1.5)); trav[0] += v / FPS; return v
    def exv(mv, f):
        P = mv.P; fwd = Vector((1.0, 0.27, 0)).normalized()
        if f >= stop: settle_feet(P, sm((f - stop) / 5), fwd)
        w = sm((f - 20) / 6)
        if w > 0:
            sh = P.head('upperarm01.R'); d = (PILE_TOP - sh).normalized()
            c0, _, _ = grip.palm(P, 'R'); tgt_ = c0.lerp(sh + d * 0.6, w)
            P.ik_arm('R', tgt_, sh - Z * 0.4 + fwd.cross(Z) * 0.4); P.aim('wrist.R', d); P.grip('R', 0.9)
            for j in (1, 2, 3):
                pb = P.rig.pose.bones.get(f'finger2-{j}.R')
                if pb: pb.rotation_quaternion = (1, 0, 0, 0)
            P.upd()
        head_yaw(P, 22 * math.sin((f - 24) * 0.75) * sm((f - 24) / 4))
    mv = Mover(rig, gaits()); mv.plan(path, spdv, extra=exv); mv.bake(0, NF - 1, fps=FPS)
    QA['vet_drift'] = foot_drift(rig, stop + 6, NF - 1)
    cam_keys([(0, Vector((-5.0, -9.5, 1.7))), (45, Vector((-4.6, -8.8, 1.65)))], [(0, Vector((-0.4, -3.2, 1.2))), (45, Vector((-0.5, -3.3, 1.25)))], lens=26)

if SHOT == 'plunger':
    PP = Vector((-6.0, -34.0, 0)); PL = props.plunger('plunger', PP, 0.0)
    # wire to the whale
    WIREM = props.mat('wire', (0.05, 0.05, 0.05), 0.5)
    cu = bpy.data.curves.new('wire', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.004
    sp = cu.splines.new('POLY'); pts = [PP + Vector((0.1, 0.13, 0.22))] + [PP.lerp(Vector((0, -2, 0)), u) + Vector((0.3 * math.sin(u * 9), 0, 0.006)) for u in (0.03, 0.1, 0.3, 0.6, 1.0)]
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    wo = bpy.data.objects.new('wire', cu); sc.collection.objects.link(wo); wo.data.materials.append(WIREM)
    for i, z in ((0, 0.62), (6, 0.62), (12, 0.34), (47, 0.34)):
        PL['rod'].location.z = z; PL['rod'].keyframe_insert('location', frame=i)
    rig, ms, body, P = person('hw1')
    pos = PP + Vector((0, 0.42, 0)); fwd = -Y.copy(); yaw = vecyaw(fwd)
    ANK = {}
    st = {}
    def pose_pl(f):
        bpy.context.view_layer.update()
        hz = PP.z + PL['rod'].location.z
        dip = 0.14 + (0.62 - PL['rod'].location.z) * 0.75
        stand(P, pos, yaw)
        if not ANK: ANK.update({s: P.head(f'foot.{s}') for s in ('L', 'R')})
        stand(P, pos + fwd * 0.05, yaw, dz=-dip)
        right = fwd.cross(Z)
        for s, sg in (('L', -1), ('R', 1)):
            P.ik_leg(s, ANK[s], ANK[s] + fwd * 0.6 + Z * 0.4)
        lean(P, fwd, 44 + 14 * (0.62 - PL['rod'].location.z) / 0.28, 34)
        for s, sg in (('L', 1), ('R', -1)):           # character faces -Y: his left hand is at world +x... grips each handle end
            c = Vector((PP.x + sg * 0.12, PP.y, hz)); off = st.get(s, 0.03)
            for _ in range(8):
                grip.place_hand(P, s, c + Z * off, (fwd * 0.9 - Z * 0.2).normalized(), -Z, c + Vector((sg * 0.4, 0.5, 0.4)), grip=0.55)
                hv, _ = grip._hand_verts(rig, body, s)
                # signed gap to the handle cylinder (axis along X, radius 0.016)
                gs = [math.hypot(v.y - c.y, v.z - c.z) - 0.016 for v in hv if abs(v.x - c.x) < 0.06 and v.z > c.z - 0.004]   # palm side; curled fingers wrap below
                if not gs: break
                mn = min(gs)
                if mn < -0.003: off += -mn; continue
                if mn > 0.006: off -= min(0.008, mn - 0.002); continue
                break
            st[s] = off; QA[f'plunger_{s}_mm'] = round(mn * 1000, 1) if gs else None
    BAKE.append((P, pose_pl))
    cam_keys([(0, PP + Vector((0.75, -1.55, 0.32))), (47, PP + Vector((0.62, -1.3, 0.3)))], [(0, PP + Vector((0.0, 0.2, 0.62))), (47, PP + Vector((0.0, 0.2, 0.55)))], lens=35)
    foc = bpy.data.objects.new('foc', None); sc.collection.objects.link(foc); foc.location = PP + Vector((0, 0.1, 0.5)); dof(foc, 4.0)

if SHOT == 'blast':
    # crowd on the dune crest watching the whale (backs to camera), flinch at the blast
    crowd = []
    for i, (kind, p) in enumerate((('cr_m1', (-6.0, -44.5)), ('cr_f1', (-4.6, -44.9)), ('owner', (-2.6, -44.2)), ('cr_k1', (-1.4, -44.6)), ('veteran', (0.4, -44.4)), ('cr_f2', (1.9, -44.8)))):
        r = person(kind); crowd.append((r, Vector((p[0], p[1], dune_z(p[0], p[1]))), 180 + random.uniform(-10, 10), i))
    def pose_bl(f):
        for (rig, ms, body, P), pos, yaw, i in crowd:
            stand(P, pos, yaw, dz=pos.z); fwd = Vector((math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0))
            w = sm((f - 3 - i % 3) / 4) * (1 - 0.6 * sm((f - 30) / 20))
            arms_down(P, fwd)
            if w > 0:
                right = fwd.cross(Z)
                for s, sg in (('L', -1), ('R', 1)):
                    sh = P.head(f'upperarm01.{s}'); c0, _, _ = grip.palm(P, s)
                    t = P.head('head') + fwd * 0.22 + right * sg * 0.08 + Z * 0.05
                    P.ik_arm(s, c0.lerp(t, w), sh - Z * 0.3 + right * sg * 0.4); P.aim(f'wrist.{s}', Z); P.grip(s, 0.2)
                lean(P, -fwd, 8 * w, 10 * w)
    BAKE.append((None, pose_bl))
    # swap whale for the wounded one at f2; flash light; chunks fly
    for o in [WH['root']] + list(WH['root'].children_recursive):
        o.hide_render = False; o.keyframe_insert('hide_render', frame=1); o.hide_render = True; o.keyframe_insert('hide_render', frame=2)
    for o in [WHW['root']] + list(WHW['root'].children_recursive):
        if o.name.endswith('_cut'): continue
        o.hide_render = True; o.keyframe_insert('hide_render', frame=1); o.hide_render = False; o.keyframe_insert('hide_render', frame=2)
    fl = bpy.data.objects.new('flash', bpy.data.lights.new('flash', 'POINT')); sc.collection.objects.link(fl); fl.location = (0, -2, 3); fl.data.color = (1, 0.7, 0.35)
    for f, e in ((1, 0), (2, 2.5e5), (3, 9e4), (5, 0)): fl.data.energy = e; fl.data.keyframe_insert('energy', frame=f)
    random.seed(77); FLY = []
    for i in range(110):
        s = random.uniform(0.15, 0.9) if i % 6 else random.uniform(0.8, 1.6)
        c = props.chunk(f'fl{i}', s, seed=900 + i, skin=CSKIN, flesh=FLESH); c.rotation_mode = 'XYZ'
        p0 = Vector((random.uniform(-2, 3), random.uniform(-2.2, 0), random.uniform(0.8, 2.2)))
        az = random.uniform(0, 2 * math.pi); vh = random.uniform(2, 13); v0 = Vector((vh * math.cos(az), vh * math.sin(az) - random.uniform(0, 6), random.uniform(14, 30)))
        w = Vector([random.uniform(-6, 6) for _ in range(3)])
        for f in range(NF):
            t = max(0.0, (f - 2) / FPS); p = p0 + v0 * t + Vector((0, 0, -0.5 * G * t * t))
            if p.z < s * 0.2:
                tl = (v0.z + math.sqrt(v0.z ** 2 + 2 * G * (p0.z - s * 0.2))) / G; p = p0 + v0 * tl + Vector((0, 0, -0.5 * G * tl * tl)); p.z = s * 0.2; t = tl
            c.location = p; c.rotation_euler = w * t; c.scale = (1, 1, 1) if f >= 2 else (0.001, 0.001, 0.001)
            c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_euler', frame=f); c.keyframe_insert('scale', frame=f)
    # sand spray: many small dark grains in a fountain
    SG = props.mat('grain', (0.55, 0.45, 0.32), 0.9)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.12); gr = bpy.context.object; gr.data.materials.append(SG)
    for i in range(160):
        o = gr.copy(); sc.collection.objects.link(o)
        p0 = Vector((random.uniform(-3, 3), random.uniform(-2, 1), 0.5)); az = random.uniform(0, 6.28); vh = random.uniform(1, 9)
        v0 = Vector((vh * math.cos(az), vh * math.sin(az), random.uniform(10, 26)))
        for f in range(NF):
            t = max(0.0, (f - 2) / FPS); p = p0 + v0 * t + Vector((0, 0, -0.5 * G * t * t)); p.z = max(p.z, 0.05)
            o.location = p; o.scale = (1, 1, 1) if f >= 2 else (0.001,) * 3
            o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
    gr.hide_render = True
    cam_keys([(0, Vector((-3.2, -51.5, 6.9))), (61, Vector((-3.0, -50.5, 6.7)))], [(0, Vector((0, 0, 4.0))), (14, Vector((0, 0, 8))), (61, Vector((0, -8, 7)))], lens=42)
    anim.impact(cam, 3, dur=14, amp=0.02)

if SHOT == 'rain':
    H = CARS['hero']['root'].location.copy()
    HK.value = 1.0
    red = CARS['red']['root'].location.copy()
    # chunks rain onto the lot; one dents the red car's roof at f20
    random.seed(41)
    big2 = props.chunk('big2', 0.75, seed=41, skin=CSKIN, flesh=FLESH)
    land2 = red + Vector((0.4, 0.15, 1.43 - 0.22 + 0.2)); drop_keys(big2, land2, 20, v_h=Vector((0.5, -4.0, 0)), bounce=0.05)
    RK.value = 0.0; RK.keyframe_insert('value', frame=20); RK.value = 1.0; RK.keyframe_insert('value', frame=23)
    rr = CARS['red']['root']
    for f, dz in ((19, 0), (21, -0.06), (24, 0.015), (27, 0)): rr.location.z = dz; rr.keyframe_insert('location', frame=f)
    for i in range(44):
        s = random.uniform(0.12, 0.5); c = props.chunk(f'rn{i}', s, seed=600 + i, skin=CSKIN, flesh=FLESH)
        land = Vector((random.uniform(-9, 8), LOT_Y + random.uniform(-11, 6), s * 0.22))
        drop_keys(c, land, random.uniform(-3, 48), v_h=Vector((0.4, -4.5, 0)))
    for kind, path, ph in (('cr_m2', [(4.5, LOT_Y - 4.5), (-14, LOT_Y - 6.5)], 0.1), ('cr_f2', [(6.5, LOT_Y - 6.0), (-12, LOT_Y - 8.0)], 0.55), ('cr_k1', [(3.5, LOT_Y - 7.6), (-12, LOT_Y - 9.4)], 0.3)):
        rig, ms, body, P = person(kind)
        def exr(mv, f):
            P = mv.P; pos, fwd = mv.at(mv.s); right = fwd.cross(Z); hd = P.head('head')
            for s, sg in (('L', -1), ('R', 1)):
                sh = P.head(f'upperarm01.{s}')
                P.ik_arm(s, hd + Z * 0.16 + right * sg * 0.07 + fwd * 0.02, sh + Z * 0.1 + right * sg * 0.5 - fwd * 0.2); P.aim(f'wrist.{s}', -right * sg + Z * 0.2); P.grip(s, 0.3)
        mv = Mover(rig, gaits()); mv.plan(path, lambda f: 3.2, run=lambda f: 1.0, start_phase=ph, extra=exr); mv.bake(0, NF - 1, fps=FPS)
    cam_keys([(0, Vector((-1.0, LOT_Y - 14.0, 1.6))), (50, Vector((-0.6, LOT_Y - 13.0, 1.55)))], [(0, Vector((-1.0, LOT_Y, 2.2))), (50, Vector((-1.0, LOT_Y, 1.8)))], lens=26)

if SHOT == 'after':
    # crater ring of dark wet sand around the wound, chunks everywhere, smoke wisps, gulls fly off
    CR = props.mat('crater', (0.3, 0.23, 0.16), 0.85)
    bpy.ops.mesh.primitive_circle_add(vertices=48, radius=4.5, fill_type='NGON', location=(0.6, -2.4, 0.006)); cr = bpy.context.object
    for v in cr.data.vertices: v.co *= 1 + 0.25 * noise.noise(v.co * 0.7)
    cr.data.materials.append(CR)
    scatter_chunks(40, (0.5, -4), 14.0, 51)
    wisp = lib.volume('wisp', (0.6, -1.6, 3.0), (5, 5, 6), kind='smoke', dens=0.35, speed=0.6, scale=0.5, smoke_col=(0.7, 0.66, 0.6))
    GM = dict(white=props.mat('gw', (0.95, 0.95, 0.94), 0.6), wing=props.mat('gwing', (0.62, 0.65, 0.68), 0.6), beak=props.mat('gb', (0.95, 0.75, 0.1), 0.4))
    random.seed(61)
    for i in range(10):
        g, wings = props.gull(f'g{i}', GM)
        p0 = Vector((random.uniform(-7, 2), random.uniform(-8, -4), 0.08)); t0 = random.randint(44, 54)
        d = Vector((random.uniform(-0.3, 0.6), 1.0, 0)).normalized(); g.rotation_euler.z = math.atan2(-d.x, d.y)
        for f in range(NF):
            t = max(0.0, (f - t0) / FPS)
            p = p0 + d * (4.5 * t + 1.2 * t * t) + Vector((0, 0, 2.2 * t + 0.6 * t * t))
            g.location = p; g.keyframe_insert('location', frame=f)
            for s, wp in zip((-1, 1), wings):
                a = (0.9 * math.sin(f * 1.9 + i)) if f >= t0 else 0.15
                wp.rotation_euler = (0, s * a, 0) if f >= t0 else (0, s * 0.2, -s * 1.45); wp.keyframe_insert('rotation_euler', frame=f)
            g.scale = (1.0,) * 3
    cam_keys([(0, Vector((-10.5, -12.5, 1.0))), (74, Vector((-8.0, -9.6, 1.15)))], [(0, Vector((0.4, -1.0, 1.2))), (74, Vector((0.6, -1.2, 1.4)))], lens=28)


# ---------------- bake character poses (static rigs posed per frame and keyed) ----------------
def bake_all():
    rigs = {id(p): p for p, fn in BAKE if p is not None}
    if not BAKE: return
    for f in range(NF):
        sc.frame_set(f)
        for P, fn in BAKE: fn(f)
        for P in rigs.values(): P.key(f)
        if SHOT in ('beach', 'truck'):
            for c in CROWD: c[4].key(f)
        if SHOT == 'warn':
            for (r, pos, yaw) in crowd: r[3].key(f)
        if SHOT == 'blast':
            for (r, pos, yaw, i) in crowd: r[3].key(f)
        if os.environ.get('QAONLY') and f % 5 == 0: print('QA', f, dict(QA), flush=True)


bpy.context.view_layer.update()
bake_all()
if os.environ.get('QAONLY'):
    print('QA_FINAL', dict(QA), flush=True); sys.exit(0)

if os.environ.get('DBGPY'): exec(open(os.environ['DBGPY']).read()); sys.exit(0)


def frames(s):
    if ',' in s: return [int(x) for x in s.split(',')]
    a, _, b = s.partition('-'); return list(range(int(a), int(b or a) + 1))


os.makedirs(OUT, exist_ok=True)
for f in frames(FR):
    p = f'{OUT}/f_{f:04d}.jpg'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    print('FRAME', f, dict(QA), flush=True)
