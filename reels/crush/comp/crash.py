"""Crash at Crush (Texas, Sept 15 1896): every 3D shot. Bright sunny prairie valley, track along X, crowd on the south hill (-Y),
the one-day fairground town on the hilltop.
usage: blender -b --python comp/crash.py -- SHOT FRAMES OUTDIR [pct] [spp]
  smash    30 fps f0-113  hook: the two engines meet head-on (impact f8), fronts rear up, both boilers burst, iron + wood fly at us
  crowd    15 fps f0-72   the crowd on the hillside cheers and waves (front row rigged, crowd behind instanced)
  crushman 15 fps f0-51   William Crush beside engine 999 presents it
  plan     15 fps f0-71   the two engines parked nose to nose for the photos; crane up
  town     15 fps f0-105  dolly through the one-day town: tent, well, lemonade stands, jail, the CRUSH depot sign
  warn     15 fps f0-95   old engineer points at the boiler and warns; Crush waves him off and turns away (f76)
  wave     15 fps f0-35   Crush on the speakers' stand lifts his hat and waves it overhead
  jump     15 fps f0-38   engine 999 starts rolling, the engineer jumps off the step and lands on the grass
  charge   15 fps f0-55   tracking beside 999 at speed, then 1001 appears ahead
  boom     30 fps f0-54   from the hillside behind the crowd: impact f10, boilers burst, steam cloud, debris arcs up
  rain     15 fps f0-77   iron and wood rain down on the hillside crowd; people duck and run; half a wheel slams down f62
  photo    15 fps f0-64   the photographer's camera is knocked off its tripod by a flying bolt (f32); he turns away, hand to his eye
  end      15 fps f0-138  the wreck reared up nose to nose, steam drifting; Crush, hat in hand, looks at it; slow push
QAONLY=1 prints measured contacts and exits."""
import bpy, math, os, sys, random
from mathutils import Vector, Matrix, kdtree, noise
sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, grip, people, rail, anim
from mocap import Poser
from locomotion import Mover, load_gaits, foot_drift
from kit import sm, lerp, yawvec, vecyaw, lean, twist, head_yaw, settle_feet

A = lib.args(); SHOT = A[0] if A else 'smash'
FR = A[1] if len(A) > 1 else '0'; OUT = A[2] if len(A) > 2 else '/tmp/crush'
PCT = int(A[3]) if len(A) > 3 else 40; SPP = int(A[4]) if len(A) > 4 else 16
FPS = 30 if SHOT in ('smash', 'boom') else 15
NF = dict(smash=114, crowd=73, crushman=52, plan=72, town=106, warn=96, wave=36, jump=39, charge=56, boom=55, rain=78, photo=65, end=139)[SHOT]
POST = []                       # functions run after the bake (on the baked pose)


def geo_center(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return sum(pts, Vector()) / len(pts)
sc = lib.setup(pct=PCT, spp=SPP); sc.render.fps = FPS
sc.render.use_motion_blur = SHOT in ('smash', 'boom', 'charge', 'rain', 'jump'); sc.render.motion_blur_shutter = 0.3
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
G = 9.81
QA = {}
random.seed(5)

# ---------------- light: sunny Texas afternoon ----------------
lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 1.0, rot=120)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 4.3; sun.data.angle = math.radians(1.5); sun.data.color = (1.0, 0.95, 0.86)
sun.rotation_euler = (math.radians(48), 0, math.radians(-35))


# ---------------- terrain: bowl-shaped valley, track at y = 0 ----------------
def H(x, y):
    if y < -16: h = 9.0 * sm((-y - 16) / 72)
    elif y > 16: h = 7.0 * sm((y - 16) / 80)
    else: h = 0.0
    return h + (0.25 * noise.noise(Vector((x * 0.02, y * 0.02, 0.5))) if abs(y) > 12 else 0.0)


def terrain():
    import bmesh
    me = bpy.data.meshes.new('ground'); o = bpy.data.objects.new('ground', me); sc.collection.objects.link(o)
    bm = bmesh.new(); xs = [-320 + 4 * i for i in range(161)]
    ys = sorted(set([-240 + 4 * j for j in range(121)] + [-12 + 1.0 * j for j in range(25)]))
    vs = {}
    for i, x in enumerate(xs):
        for j, y in enumerate(ys): vs[i, j] = bm.verts.new((x, y, H(x, y) - (0.0 if abs(y) > 3 else 0.0)))
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1): bm.faces.new([vs[i, j], vs[i + 1, j], vs[i + 1, j + 1], vs[i, j + 1]])
    bm.to_mesh(me); bm.free(); rail.smooth(o)
    m = lib.pbr('prairie', 'leafy_grass', 0.25, tint=(0.5, 0.72, 0.28), bump=0.6)
    # golden / green patches
    t = m.node_tree; b = t.nodes['Principled BSDF']; base = t.nodes[m['base']]
    nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.03; nz.inputs['Detail'].default_value = 3
    mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
    t.links.new(nz.outputs['Fac'], mx.inputs['Factor']); t.links.new(base.outputs[2] if base.type == 'MIX' else base.outputs[0], mx.inputs[6])
    mx.inputs[7].default_value = (1.2, 1.05, 0.7, 1); t.links.new(mx.outputs[2], b.inputs['Base Color'])
    o.data.materials.append(m); return o


GROUND = terrain()
rail.mats()
TRACK = rail.track('trk', -400, 400)
# far trees on the hills, telegraph poles along the track
random.seed(3)
for k in range(46):
    x = random.uniform(-300, 300); y = random.choice((-1, 1)) * random.uniform(95, 220)
    lib.gltf_inst(random.choice(('island_tree_01', 'island_tree_02', 'island_tree_03')), (x, y, H(x, y) - 0.2), random.uniform(0, 360), random.uniform(1.1, 1.8))
for x in range(-380, 381, 40): rail.pole(f'tp{x}', (x, 7.0, 0.0))


def grass_patch(x0, x1, y0, y1, n, seed=1, s=(1.2, 2.0)):
    random.seed(seed)
    for k in range(n):
        x = random.uniform(x0, x1); y = random.uniform(y0, y1)
        if abs(y) < 3.2: continue
        lib.gltf_inst(random.choice(('grass_medium_01', 'grass_medium_02')), (x, y, H(x, y) - 0.04), random.uniform(0, 360), random.uniform(*s))


# ---------------- trains ----------------
GREEN, RED = (0.04, 0.4, 0.12), (0.72, 0.07, 0.04)
CARCOL = [(0.85, 0.6, 0.12), (0.55, 0.16, 0.08), (0.9, 0.82, 0.6), (0.2, 0.42, 0.6), (0.85, 0.6, 0.12), (0.55, 0.16, 0.08)]
FRONT = 5.65                                       # loco root -> pilot tip
TRAINS = {}


def make_train(key, paint, trim, num, sgn, ncars=6):
    """sgn +1: comes from -X heading +X (999); -1: from +X heading -X (1001)"""
    D = rail.loco(key, paint, trim, num, (0, 0, 0.5), 0.0 if sgn > 0 else math.pi)
    cars = []
    for i in range(ncars):
        c = rail.boxcar(f'{key}_car{i}', CARCOL[(i + (0 if sgn > 0 else 3)) % 6], (0, 0, 0.5), 0.0 if sgn > 0 else math.pi)
        cars.append(c)
    D['cars'] = cars; D['sgn'] = sgn
    # torn boiler shell (shown after the burst)
    b = D['boiler']; tb = b.copy(); tb.data = b.data.copy(); tb.name = key + '_torn'; sc.collection.objects.link(tb); tb.parent = b.parent
    import bmesh
    bm = bmesh.new(); bm.from_mesh(tb.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=3, use_grid_fill=True)
    kill = [f for f in bm.faces if f.calc_center_median().z > 2.3 - 0.15 + 0.5 * noise.noise(f.calc_center_median() * 2.2) and abs(f.normal.x) < 0.9]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    for v in bm.verts:
        if v.co.z > 2.05: v.co += Vector((0, v.co.y * 0.4, 0.15)) * (1 + noise.noise(v.co * 3))
    bm.to_mesh(tb.data); bm.free(); tb.modifiers.new('s', 'SOLIDIFY').thickness = 0.03; tb.hide_render = True
    TOR = rail.mat('tornin', (0.12, 0.1, 0.09), 0.7, 0.5); tb.data.materials.append(TOR)
    D['torn'] = tb
    # loose parts: unparent (world-keyed) but remember their offset from the body
    bpy.context.view_layer.update()
    Wb = D['body'].matrix_world.copy()
    D['loose_off'] = []
    for o in D['loose']:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw; o.rotation_mode = 'XYZ'
        D['loose_off'].append((o, Wb.inverted() @ mw))
    TRAINS[key] = D
    return D


def root_mat(D, x, z=0.5):
    return Matrix.Translation((x, 0, z)) @ Matrix.Rotation(0.0 if D['sgn'] > 0 else math.pi, 4, 'Z')


def pose_train(D, f, FI, v=20.0, TB=0.1, fps=None, x_rest=None, crash=True, loose_seed=0, still=False):
    """keys the train at frame f.  FI = impact frame (front pilots meet at x = 0).  x_rest: parked root x instead (no motion)."""
    fps = fps or FPS; s = D['sgn']; t = (f - FI) / fps
    if x_rest is not None:
        xr = x_rest; th = 0.0; bz = 0.0; d = 0.0; travel = 0.0; t = -1.0
    elif t < 0 or not crash:
        travel = v * t; xr = s * (-FRONT + travel); th = 0.0; bz = 0.0; d = 0.0
    else:
        travel = 0.0; d = 2.0 * (1 - math.exp(-t / 0.07)); xr = s * (-FRONT + d)
        th = 0.36 * sm(t / 0.45); bz = 0.35 * sm(t / 0.45)
    root = D['root']; root.location = (xr, 0, 0.5); root.keyframe_insert('location', frame=f)
    body = D['body']; body.location = (0, 0, bz); body.rotation_euler = (0, -th, 0)
    body.keyframe_insert('location', frame=f); body.keyframe_insert('rotation_euler', frame=f)
    u = sm(t / 0.1) if t >= 0 else 0.0
    D['front'].scale = (1 - 0.55 * u, 1 + 0.08 * u, 1 - 0.1 * u); D['front'].keyframe_insert('scale', frame=f)
    ut = sm(t / 0.35) if t >= 0 else 0.0
    ten = D['tender']; ten.location = (-7.2 + 1.1 * ut, 0, 0.45 * ut); ten.rotation_euler = (0.04 * ut * s, -0.14 * ut, 0)
    ten.keyframe_insert('location', frame=f); ten.keyframe_insert('rotation_euler', frame=f)
    for w, r in D['wheels']:
        w.rotation_euler = (0, travel / r, 0); w.keyframe_insert('rotation_euler', frame=f)
    a = travel / 0.8
    for rod, sg in D['rods']:
        ph = a + (0 if sg > 0 else math.pi / 2)
        rod.location = (0.28 * math.sin(ph), sg * 0.92, 0.8 + 0.28 * math.cos(ph)); rod.keyframe_insert('location', frame=f)
    # cars: the first one rides up over the tender, the next ones close up
    for i, c in enumerate(D['cars']):
        base = -FRONT - 15.45 - 9.9 * i
        if t < 0 or x_rest is not None:
            cx = (xr if x_rest is not None else s * (-FRONT + travel)) - s * (15.45 + 9.9 * i) + (0 if x_rest is None else 0)
            c.location = (cx, 0, 0.5); c.rotation_euler = (0, 0, 0 if s > 0 else math.pi)
        else:
            if i == 0: sh, pz, pt, yw = 3.0, 1.6, -0.32, 0.1
            elif i == 1: sh, pz, pt, yw = 2.2, 0.5, 0.12, -0.16
            elif i == 2: sh, pz, pt, yw = 1.4, 0.0, 0.0, 0.07
            else: sh, pz, pt, yw = 0.7, 0.0, 0.0, 0.0
            k = sm(t / (0.3 + 0.08 * i))
            c.location = (s * (base + d + sh * k), yw * 6 * k * s, 0.5 + pz * k)
            c.rotation_euler = (0, pt * k, (0 if s > 0 else math.pi) + yw * k)
        c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_euler', frame=f)
    # boiler burst: swap to the torn shell, loose parts fly
    burst = crash and x_rest is None and t >= TB
    D['boiler'].hide_render = burst; D['boiler'].keyframe_insert('hide_render', frame=f)
    D['torn'].hide_render = not burst; D['torn'].keyframe_insert('hide_render', frame=f)
    Wr = root_mat(D, xr) @ Matrix.Translation((0, 0, bz)) @ Matrix.Rotation(-th, 4, 'Y')
    rnd = random.Random(loose_seed + (1 if s > 0 else 2) * 1000)
    for k, (o, off) in enumerate(D['loose_off']):
        vx, vy, vz = rnd.uniform(-4, 6) * s, rnd.uniform(-7, 5), rnd.uniform(12, 24); w = Vector((rnd.uniform(-9, 9), rnd.uniform(-9, 9), rnd.uniform(-6, 6)))
        if not burst:
            o.matrix_world = Wr @ off
        else:
            # state at the burst (computed with the same formulas), then ballistic onto the terrain
            tb = t - TB
            d0 = 2.0 * (1 - math.exp(-TB / 0.07)); th0 = 0.36 * sm(TB / 0.45); bz0 = 0.35 * sm(TB / 0.45)
            M0 = root_mat(D, s * (-FRONT + d0)) @ Matrix.Translation((0, 0, bz0)) @ Matrix.Rotation(-th0, 4, 'Y') @ off
            p0 = M0.translation; v0 = Vector((vx, vy, vz))
            p = p0 + v0 * tb - Z * 0.5 * G * tb * tb
            gz = H(p.x, p.y) + 0.15
            if p.z < gz:
                lo, hi = 0.0, tb
                for _ in range(30):
                    mid = (lo + hi) / 2; q = p0 + v0 * mid - Z * 0.5 * G * mid * mid
                    if q.z < H(q.x, q.y) + 0.15: hi = mid
                    else: lo = mid
                tb = lo; p = p0 + v0 * tb - Z * 0.5 * G * tb * tb
            R = M0.to_3x3() @ Matrix.Rotation(w.length * tb, 3, w.normalized() if w.length else Z)
            o.matrix_world = Matrix.Translation(p) @ R.to_4x4()
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)


def train_keys(D, FI, **kw):
    for f in range(NF): pose_train(D, f, FI, **kw)


# ---------------- debris (iron, wood, bolts, half wheels) ----------------
def fly(o, p0, v0, w, f0, size=0.2, fps=None):
    """ballistic flight launched at frame f0 (may be negative = launched before the shot), lands on the terrain"""
    fps = fps or FPS; o.rotation_mode = 'XYZ'
    tl = None
    for f in range(NF):
        t = (f - f0) / fps
        if t < 0:
            o.location = p0; o.scale = (0.001,) * 3
        else:
            tt = t
            if tl is None:
                p = p0 + v0 * tt - Z * 0.5 * G * tt * tt
                if p.z < H(p.x, p.y) + size * 0.25:
                    lo, hi = 0.0, tt
                    for _ in range(30):
                        mid = (lo + hi) / 2; q = p0 + v0 * mid - Z * 0.5 * G * mid * mid
                        if q.z < H(q.x, q.y) + size * 0.25: hi = mid
                        else: lo = mid
                    tl = lo
            if tl is not None: tt = tl
            o.location = p0 + v0 * tt - Z * 0.5 * G * tt * tt; o.scale = (1, 1, 1)
            o.rotation_euler = w * tt
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f); o.keyframe_insert('scale', frame=f)
    return tl


IRON = rail.mat('debiron', (0.06, 0.06, 0.065), 0.5, 0.7)
PAINTED = None


def debris_burst(FI, n_iron=70, n_wood=50, n_bolt=30, seed=9, toward=None, fps=None):
    """pieces launched from both burst points at the impact (+ burst delay)"""
    fps = fps or FPS; random.seed(seed); out = []
    WOODM = rail.M['wood']
    for i in range(n_iron + n_wood + n_bolt):
        if i < n_iron:
            s = random.uniform(0.15, 0.7); o = rail.iron_piece(f'ir{i}', s, seed * 100 + i, IRON if i % 4 else TRAINS['a']['paint'] if i % 8 == 0 else TRAINS['b']['paint'])
        elif i < n_iron + n_wood:
            s = random.uniform(0.4, 1.4); o = rail.plank(f'pk{i}', s, seed * 100 + i, WOODM)
        else:
            s = 0.12; o = rail.bolt(f'bt{i}', IRON)
        side = random.choice((-1, 1)); p0 = Vector((side * random.uniform(1.0, 3.5), random.uniform(-0.8, 0.8), random.uniform(2.0, 3.6)))
        az = random.uniform(0, 2 * math.pi); vh = random.uniform(3, 16)
        v0 = Vector((vh * math.cos(az), vh * math.sin(az), random.uniform(9, 30)))
        if toward is not None and i % 3 == 0:
            d = (toward - p0); d.z = 0; d.normalize(); v0 = d * random.uniform(10, 22) + Z * random.uniform(4, 12) + Vector((random.uniform(-3, 3), random.uniform(-3, 3), 0))
        w = Vector([random.uniform(-12, 12) for _ in range(3)])
        fly(o, p0, v0, w, FI + 3 * fps // 30, s, fps); out.append(o)
    return out


def blast_fx(FI, fps=None, big=1.0):
    fps = fps or FPS; f = lambda sec: FI + int(sec * fps)
    st = lib.volume('steam', (0, 0, 5), (26 * big, 20 * big, 24 * big), kind='smoke', dens=1.0, speed=1.4, scale=0.11, smoke_col=(0.84, 0.84, 0.82), top_fade=True, edge=0.42)
    anim.fade_volume(st, [(0, 0.0), (FI, 0.0), (f(0.1), 0.9), (f(1.0), 1.2), (NF, 1.0)])
    lib.key(st, 'scale', [(FI, (0.08, 0.08, 0.05)), (f(0.15), (0.4, 0.4, 0.3)), (f(0.6), (0.75, 0.75, 0.7)), (f(2.0), (1.0, 1.0, 1.0)), (max(NF, f(2.1)), (1.15, 1.15, 1.2))])
    lib.key(st, 'location', [(FI, (0, 0, 3)), (f(0.6), (0, 0, 8)), (f(2.0), (0, 0, 12)), (max(NF, f(2.1)), (0, 0, 15))])
    so = lib.volume('soot', (0, 0, 4), (10 * big, 8 * big, 10 * big), kind='smoke', dens=1.0, speed=1.8, scale=0.25, smoke_col=(0.25, 0.23, 0.22), top_fade=True, edge=0.4)
    anim.fade_volume(so, [(0, 0.0), (FI, 0.0), (f(0.08), 1.2), (f(1.2), 0.5), (NF, 0.2)])
    lib.key(so, 'scale', [(FI, (0.1, 0.1, 0.1)), (f(0.3), (0.8, 0.8, 0.7)), (max(NF, f(1.5)), (1.2, 1.2, 1.4))])
    lib.key(so, 'location', [(FI, (0, 0, 2.5)), (max(NF, f(1.5)), (0, 0, 9))])
    fl = bpy.data.objects.new('flash', bpy.data.lights.new('flash', 'POINT')); sc.collection.objects.link(fl); fl.location = (0, -1, 3.5); fl.data.color = (1, 0.75, 0.45)
    for ff, e in ((FI, 0), (FI + 1, 8e3), (f(0.12), 3e3), (f(0.3), 0)): fl.data.energy = e; fl.data.keyframe_insert('energy', frame=ff)
    return st


def stack_smoke(D, name, size=(18, 3, 4)):
    """dark wood smoke trailing back from the stack of a running engine (parented to the body)"""
    v = lib.volume(name, (0, 0, 0), size, kind='smoke', dens=0.7, speed=0.6, scale=0.35, smoke_col=(0.35, 0.33, 0.31), top_fade=False, edge=0.38)
    v.parent = D['body']; v.location = (3.85 - size[0] / 2 + 0.6, 0, 2.3 + 0.72 + 1.6 + size[2] / 2 - 0.4)
    return v


# ---------------- people helpers ----------------
GAITS = None
def gaits():
    global GAITS
    if GAITS is None: GAITS = load_gaits()
    return GAITS


def person(kind, name=None):
    for m_ in bpy.data.materials: m_.use_fake_user = True
    rig, ms = people.make(kind, name or kind, subdiv=0)
    body = next(o for o in ms if 'body' in o.name.lower())
    return rig, ms, body, Poser(rig)


def stand(P, pos, yaw, dz=0.0, z=None):
    zz = z if z is not None else (H(pos[0], pos[1]) if len(pos) < 3 else pos[2])
    P.reset(); P.root(Matrix.Rotation(math.radians(yaw), 3, 'Z'), Vector((pos[0], pos[1], P.root_z + zz + dz)))


def arms_down(P, fwd, sides=('L', 'R'), swing=0.0):
    right = fwd.cross(Z)
    for s, sg in (('L', -1), ('R', 1)):
        if s not in sides: continue
        sh = P.head(f'upperarm01.{s}')
        P.ik_arm(s, sh + Vector((0, 0, -0.56)) + right * (sg * 0.09) + fwd * (0.05 + swing * sg), sh - fwd * 0.5 + right * sg * 0.2)
        P.aim(f'wrist.{s}', (-Z + fwd * 0.08 + right * sg * 0.05)); P.grip(s, 0.3)


def arm_up(P, s, fwd, f, amp=0.12, ph=0.0, h=0.62):
    right = fwd.cross(Z); sg = -1 if s == 'L' else 1
    sh = P.head(f'upperarm01.{s}')
    t = sh + Z * h + right * sg * (0.18 + amp * math.sin(f * 0.9 + ph)) + fwd * 0.08
    P.ik_arm(s, t, sh + right * sg * 0.5 - fwd * 0.3); P.aim(f'wrist.{s}', Z + right * sg * 0.2 * math.sin(f * 0.9 + ph)); P.grip(s, 0.15)


def cover_head(P, fwd, w):
    right = fwd.cross(Z); hd = P.head('head')
    for s, sg in (('L', -1), ('R', 1)):
        sh = P.head(f'upperarm01.{s}'); c0, _, _ = grip.palm(P, s)
        t = hd + Z * 0.15 + right * sg * 0.07 + fwd * 0.03
        P.ik_arm(s, c0.lerp(t, w), sh + Z * 0.1 + right * sg * 0.5 - fwd * 0.2); P.aim(f'wrist.{s}', -right * sg + Z * 0.2); P.grip(s, 0.3)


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
    hb = rig.pose.bones['head']; hc = (hb.head + hb.tail) * 0.5
    zc = rig.pose.bones['neck02'].tail.z
    objs = [o for o in ms if o.type == 'MESH' and ('body' in o.name.lower() or 'hair' in o.name.lower() or 'short' in o.name.lower())]
    pts = pts_of(objs, lambda p: p.z > zc + 0.03 and (p - hc).length < 0.2)
    return pts, hc


# static posed crowd variants for instancing (posed once, baked to plain meshes)
STATIC = {}


def static_variant(kind, pose):
    key = (kind, pose)
    if key in STATIC: return STATIC[key]
    rig, ms, body, P = person(kind, f'st_{kind}_{pose}')
    stand(P, (0, 0), 0.0, z=0.0); fwd = yawvec(0.0)
    arms_down(P, fwd, swing=random.uniform(-0.03, 0.03))
    if pose == 'cheer': arm_up(P, 'R', fwd, random.uniform(0, 6), amp=0.0)
    if pose == 'cheer2': arm_up(P, 'R', fwd, 0, amp=0.0); arm_up(P, 'L', fwd, 1, amp=0.0)
    if pose == 'cover': lean(P, fwd, 22, 18); cover_head(P, fwd, 1.0)
    if pose == 'look': head_yaw(P, random.uniform(-25, 25)); lean(P, fwd, 3, -8)
    bpy.context.view_layer.update()
    col = bpy.data.collections.new(f'stc_{kind}_{pose}'); sc.collection.children.link(col)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in ms:
        if o.type != 'MESH': continue
        ev = o.evaluated_get(dg); me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=False, depsgraph=dg)
        no = bpy.data.objects.new(o.name + '_st', me); col.objects.link(no); no.matrix_world = o.matrix_world.copy()
        for i, sl in enumerate(o.material_slots):
            if i < len(no.material_slots): no.material_slots[i].material = sl.material
    for o in list(ms) + [rig]: bpy.data.objects.remove(o, do_unlink=True)
    bpy.context.view_layer.layer_collection.children[col.name].exclude = True
    STATIC[key] = col; return col


def crowd_field(kinds, poses, n, region, face, seed=1, bob=0.0, yaw_jit=25):
    """instanced static crowd: region = (x0, x1, y0, y1); face = (x, y) everyone looks toward"""
    random.seed(seed); out = []
    variants = [static_variant(k, p) for k in kinds for p in poses]
    x0, x1, y0, y1 = region
    pts = []
    tries = 0
    while len(pts) < n and tries < n * 30:
        tries += 1; x = random.uniform(x0, x1); y = random.uniform(y0, y1)
        if all((x - a) ** 2 + (y - b) ** 2 > 0.72 ** 2 for a, b in pts): pts.append((x, y))
    for i, (x, y) in enumerate(pts):
        e = bpy.data.objects.new(f'cw{seed}_{i}', None); e.instance_type = 'COLLECTION'; e.instance_collection = random.choice(variants)
        sc.collection.objects.link(e); z = H(x, y)
        yaw = vecyaw(Vector((face[0] - x, face[1] - y, 0)).normalized()) + random.uniform(-yaw_jit, yaw_jit)
        e.location = (x, y, z); e.rotation_euler.z = math.radians(yaw)
        if bob:
            ph = random.uniform(0, 6.28); fr = random.uniform(0.5, 0.9)
            for f in range(0, NF, 2):
                e.location.z = z + bob * max(0.0, math.sin(f * fr + ph)); e.keyframe_insert('location', frame=f)
        out.append(e)
    return out


# ---------------- cameras ----------------
cam, tgt = lib.camera(28)
def cam_keys(keys_pos, keys_tgt, lens=None, interp='BEZIER'):
    for f, p in keys_pos: cam.location = p; cam.keyframe_insert('location', frame=f)
    for f, p in keys_tgt: tgt.location = p; tgt.keyframe_insert('location', frame=f)
    if lens: cam.data.lens = lens
    for ob in (cam, tgt):
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = interp; kp.easing = 'AUTO'


def dof(obj, fstop):
    cam.data.dof.use_dof = True; cam.data.dof.focus_object = obj; cam.data.dof.aperture_fstop = fstop


BAKE = []
EXTRA_KEY = []          # Poser objects to key every frame


# ================================================================== SHOTS
if SHOT in ('smash', 'boom', 'rain', 'photo', 'end', 'charge'):
    TA = make_train('a', GREEN, RED, '999', +1); TB_ = make_train('b', RED, GREEN, '1001', -1)

if SHOT == 'smash':
    FI = 8
    for D in (TA, TB_): train_keys(D, FI, TB=0.1)
    blast_fx(FI)
    CAMP = Vector((4.6, -10.5, 1.35))
    debris_burst(FI, 60, 40, 24, seed=11, toward=CAMP)
    grass_patch(-30, 30, -30, -4, 260, seed=2)
    grass_patch(-30, 30, 4, 30, 120, seed=4)
    for D in (TA, TB_): stack_smoke(D, D['root'].name + '_sm', (14, 2.4, 3.2))
    cam_keys([(0, CAMP), (60, CAMP + Vector((-0.4, 0.6, 0.1))), (113, CAMP + Vector((-0.8, 1.2, 1.5)))],
             [(0, Vector((0, 0, 2.6))), (60, Vector((0, 0, 3.6))), (113, Vector((0, 0, 10.0)))], lens=24)
    anim.impact(cam, FI, dur=26, amp=0.06)

if SHOT == 'boom':
    FI = 10
    for D in (TA, TB_): train_keys(D, FI, TB=0.1)
    blast_fx(FI, big=1.1)
    debris_burst(FI, 50, 34, 10, seed=21)
    for D in (TA, TB_): stack_smoke(D, D['root'].name + '_sm', (14, 2.4, 3.2))
    crowd_field(('sp_m1', 'sp_f1', 'sp_m2', 'sp_f2', 'sp_m3', 'sp_f3'), ('stand', 'look'), 70, (-22, 14, -50, -40), (0, 0), seed=31)
    crowd_field(('sp_m1', 'sp_f3', 'sp_m4', 'sp_f4'), ('stand',), 120, (-60, 50, -64, -50), (0, 0), seed=32)
    grass_patch(-30, 30, -48, -12, 200, seed=6)
    cam_keys([(0, Vector((-3.0, -58.0, 10.5))), (54, Vector((-2.8, -57.0, 10.4)))], [(0, Vector((0, 0, 3.0))), (54, Vector((0, 0, 7.0)))], lens=38)
    anim.impact(cam, FI + 3, dur=24, amp=0.02)

if SHOT == 'rain':
    # the wreck in the background (state after impact), steam rising; debris falls on the hillside crowd
    for D in (TA, TB_): train_keys(D, -int(1.6 * FPS), TB=0.1)
    st = blast_fx(-int(1.6 * FPS), big=1.1)
    random.seed(41)
    CAMP = Vector((2.0, -78.0, H(2, -78) + 1.7))
    targets = [Vector((random.uniform(-14, 16), random.uniform(-74, -52), 0)) for _ in range(46)]
    for i, tp in enumerate(targets):
        tp.z = H(tp.x, tp.y)
        fl = random.randint(4, 70); T = random.uniform(2.6, 3.6)
        p0 = Vector((random.uniform(-3, 3), random.uniform(-1, 1), 3.0)); v0 = (tp - p0) / T + Z * 0.5 * G * T
        if i % 3 == 0: o = rail.plank(f'rp{i}', random.uniform(0.4, 1.1), 700 + i, rail.M['wood']); s = 0.4
        elif i % 3 == 1: o = rail.iron_piece(f'ri{i}', random.uniform(0.15, 0.5), 700 + i, IRON); s = 0.3
        else: o = rail.bolt(f'rb{i}', IRON); s = 0.12
        fly(o, p0, v0, Vector([random.uniform(-10, 10) for _ in range(3)]), fl - T * FPS, s)
    # the half wheel lands close to camera at f62
    HW = rail.half_wheel('halfw', 0.8, TRAINS['a']['trim'], rail.M['steel'])
    tp = Vector((3.2, -70.0, 0)); tp.z = H(tp.x, tp.y) + 0.35; T = 3.2
    p0 = Vector((-2.0, 0, 3.0)); v0 = (tp - p0) / T + Z * 0.5 * G * T
    HW.rotation_mode = 'XYZ'
    for f in range(NF):
        t = (f - (62 - T * FPS)) / FPS
        if f <= 62:
            HW.location = p0 + v0 * t - Z * 0.5 * G * t * t; HW.rotation_euler = (1.2 + t * 2.0, 0.3, t * 0.7)
        else:
            u = sm((f - 62) / 4); HW.location = tp + Vector((0.25 * u, -0.1 * u, -0.25 * u)); HW.rotation_euler = (1.2 + T * 2.0 + 0.3 * u, 0.3, T * 0.7)
        HW.keyframe_insert('location', frame=f); HW.keyframe_insert('rotation_euler', frame=f)
    dp = lib.volume('thud', tp + Vector((0, 0, 0.6)), (3, 3, 1.6), kind='smoke', dens=0.0, speed=1.6, scale=1.2, smoke_col=(0.6, 0.55, 0.45))
    anim.fade_volume(dp, [(61, 0.0), (63, 0.7), (70, 0.3), (77, 0.05)])
    # hillside crowd: static ducking crowd + rigged people near the camera (duck / run uphill)
    crowd_field(('sp_m1', 'sp_f1', 'sp_m2', 'sp_f2', 'sp_m3', 'sp_f3'), ('cover', 'look'), 90, (-20, 22, -70, -52), (0, 0), seed=51)
    grass_patch(-12, 14, -80, -58, 220, seed=7)
    hero = []
    for kind, p, yaw, mode in (('sp_m1', (-1.6, -70.5), 175, 'duck'), ('sp_f1', (0.4, -69.0), 190, 'duck'), ('sp_k1', (-0.6, -71.2), 160, 'duck')):
        r = person(kind); hero.append((r, Vector(p), yaw, mode))
    def pose_rain(f):
        for (rig, ms, body, P), pos, yaw, mode in hero:
            stand(P, pos, yaw); fwd = yawvec(yaw)
            w = sm((f - 6) / 6)
            arms_down(P, fwd)
            lean(P, fwd, 30 * w, 25 * w); cover_head(P, fwd, w)
    BAKE.append((None, pose_rain))
    for kind, path, ph in (('sp_m2', [(5.5, -63.5), (28.0, -63.0)], 0.2), ('sp_f3', [(7.5, -62.0), (30.0, -61.5)], 0.6)):
        rig, ms, body, P = person(kind)
        def exr(mv, f):
            P = mv.P; pos, fwd = mv.at(mv.s); right = fwd.cross(Z); hd = P.head('head')
            for s, sg in (('L', -1), ('R', 1)):
                sh = P.head(f'upperarm01.{s}')
                P.ik_arm(s, hd + Z * 0.16 + right * sg * 0.07 + fwd * 0.02, sh + Z * 0.1 + right * sg * 0.5 - fwd * 0.2); P.aim(f'wrist.{s}', -right * sg + Z * 0.2); P.grip(s, 0.3)
        mv = Mover(rig, gaits()); mv.plan(path, lambda f: 3.0, run=lambda f: 1.0, start_phase=ph, extra=exr); mv.bake(0, NF - 1, fps=FPS)
        rig.location.z = H(path[0][0], path[0][1])
    cam_keys([(0, CAMP), (77, CAMP + Vector((0.3, 0.8, -0.1)))], [(0, Vector((0, -40, 7.5))), (77, Vector((0, -46, 5.5)))], lens=24)
    anim.impact(cam, 62, dur=10, amp=0.02)

if SHOT == 'photo':
    for D in (TA, TB_): train_keys(D, -int(1.0 * FPS), TB=0.1)
    blast_fx(-int(1.0 * FPS), big=1.1)
    PH_ = Vector((-14.0, -34.0, 0)); PH_.z = H(PH_.x, PH_.y)
    TRI, HEAD, LEGS = rail.tripod_camera('tripod', PH_ + Vector((0.0, 0.9, 0.0)), math.pi)
    # head faces +Y (toward the wreck); the bolt hits it at f32 and it tumbles back
    HEAD.rotation_mode = 'XYZ'
    for f in range(NF):
        if f < 32: HEAD.location = (0, 0, 1.35); HEAD.rotation_euler = (0, 0, 0)
        else:
            t = (f - 32) / FPS; tl = min(t, 0.45)
            HEAD.location = Vector((0.3 * tl * 4, 1.6 * tl, 1.35 + 2.2 * tl - 0.5 * G * tl * tl)) if t < 0.45 else Vector((0.54, 0.72, 0.18 - 1.35 + 1.35))
            HEAD.rotation_euler = (2.6 * min(t, 0.45) * 3, 0.4 * min(t, 0.45), 0)
        HEAD.keyframe_insert('location', frame=f); HEAD.keyframe_insert('rotation_euler', frame=f)
    for k, l in enumerate(LEGS):
        l.keyframe_insert('rotation_euler', frame=33)
        l.rotation_euler.x += 0.25 * (k - 1); l.keyframe_insert('rotation_euler', frame=37)
    bl = rail.bolt('hitbolt', IRON); bl.rotation_mode = 'XYZ'
    hitp = PH_ + Vector((0.0, 0.9, 1.5)) + Vector((0, -0.42, 0))
    for f in range(NF):
        t = (f - 32) / FPS
        bl.location = hitp + Vector((2.0, 14.0, 3.0)) * (-t) if t < 0 else hitp + Vector((-0.6, -2.0, 0.5)) * min(t, 0.25) - Z * 0.5 * G * min(t, 0.6) ** 2
        bl.rotation_euler = (f * 0.9, f * 0.4, 0); bl.hide_render = f < 26
        for p in ('location', 'rotation_euler', 'hide_render'): bl.keyframe_insert(p, frame=f)
    spark = lib.volume('chips', hitp, (0.8, 0.8, 0.8), kind='smoke', dens=0.0, speed=2.0, scale=3.0, smoke_col=(0.55, 0.45, 0.35))
    anim.fade_volume(spark, [(31, 0.0), (33, 0.6), (40, 0.0)])
    rig, ms, body, P = person('photog')
    pos = PH_ + Vector((0.0, 0.25, 0)); fwd = Y.copy(); yaw = vecyaw(fwd)
    st_ = {}
    def pose_ph(f):
        stand(P, pos, yaw); arms_down(P, fwd)
        right = fwd.cross(Z)
        w = sm((f - 33) / 5)
        if f < 33:
            lean(P, fwd, 14, 12)                                   # bent over the camera, hand on the box
            c = PH_ + Vector((0.0, 0.9, 1.35 + 0.3)); off = st_.get('o', 0.03)
            grip.place_hand(P, 'R', c + Vector((0.12, 0, 0)) + Z * off, (fwd + right * 0.2).normalized(), -Z, c + right * 0.5 - fwd * 0.2 + Z * 0.2, grip=0.2)
        else:
            # recoils: turns away, steps back a little, palm over the right eye
            yy = yaw + 40 * w; stand(P, pos - fwd * 0.25 * w, yy); fw2 = yawvec(yy); arms_down(P, fw2)
            lean(P, fw2, -6 * w + 18 * sm((f - 42) / 8), 20 * w)
            if w > 0.3:
                pts, hc = head_surface(rig, ms, body)
                r2 = fw2.cross(Z)
                eye = max((p for p in pts if abs(p.z - (hc.z + 0.01)) < 0.03), key=lambda p: p.dot(fw2 + r2 * 0.4))
                face = [p for p in pts if (p - eye).length < 0.07]; kd = kd_of(face)
                g, off = fit_hand(P, 'R', body, kd, eye - fw2 * 0.08, (fw2 + r2 * 0.3).normalized(), (Z * 0.8 - r2 * 0.5).normalized(), eye + r2 * 0.5 - Z * 0.3, st_.get('e', 0.1), g=0.25)
                st_['e'] = off; QA['eye_hand_mm'] = round(g * 1000, 1)
    BAKE.append((P, pose_ph))
    crowd_field(('sp_m1', 'sp_f1', 'sp_m3', 'sp_f2'), ('cover', 'look'), 40, (-40, 10, -60, -44), (0, 0), seed=61)
    grass_patch(-22, -6, -40, -26, 140, seed=8)
    cam_keys([(0, PH_ + Vector((-3.6, -2.2, 1.65))), (64, PH_ + Vector((-3.0, -1.6, 1.6)))], [(0, PH_ + Vector((0.2, 0.7, 1.45))), (64, PH_ + Vector((0.2, 0.5, 1.4)))], lens=40)
    anim.impact(cam, 32, dur=8, amp=0.012)

if SHOT == 'charge':
    FI = 64                                    # impact just after the shot ends
    for D in (TA, TB_): train_keys(D, FI, crash=True, TB=9)
    for D in (TA, TB_): stack_smoke(D, D['root'].name + '_sm', (20, 3.0, 4.0))
    grass_patch(-130, 20, -16, -4, 500, seed=9, s=(1.4, 2.4))
    # camera tracks beside 999 (x follows the cab), then stops at f36 and the train runs on toward 1001
    def ax(f): return -FRONT + 20.0 * (f - FI) / FPS
    keys_p, keys_t = [], []
    for f in range(0, NF, 2):
        cx = ax(min(f, 34)) - 1.0 + (0 if f <= 34 else 0)
        keys_p.append((f, Vector((cx, -10.5, 1.9 + 0.6 * sm((f - 34) / 20)))))
        keys_t.append((f, Vector((ax(min(f, 34)) - 1.0 + 30 * sm((f - 34) / 18), 0, 2.2))))
    cam_keys(keys_p, keys_t, lens=26, interp='LINEAR')

if SHOT == 'end':
    for D in (TA, TB_): train_keys(D, -int(4.0 * FPS), TB=0.1)
    wisp = lib.volume('wisp', (0, 0, 6), (10, 8, 12), kind='smoke', dens=0.45, speed=0.5, scale=0.25, smoke_col=(0.9, 0.9, 0.88), top_fade=True, edge=0.4)
    random.seed(71)
    for i in range(60):          # wreckage lying around
        o = rail.plank(f'ep{i}', random.uniform(0.4, 1.4), 900 + i, rail.M['wood']) if i % 2 else rail.iron_piece(f'ei{i}', random.uniform(0.2, 0.6), 900 + i, IRON)
        x = random.uniform(-16, 16); y = random.uniform(-14, 12)
        if abs(y) < 2.2 and abs(x) < 14: y += 3.5 * (1 if y >= 0 else -1)
        o.location = (x, y, H(x, y) + 0.05); o.rotation_euler = (random.uniform(-0.2, 0.2), random.uniform(-0.2, 0.2), random.uniform(0, 6.3))
    crowd_field(('sp_m1', 'sp_f1', 'sp_m2', 'sp_f2', 'sp_m3', 'sp_f4', 'sp_k1'), ('stand', 'look'), 60, (-30, 30, -32, -18), (0, 0), seed=72)
    grass_patch(-14, 12, -24, -6, 240, seed=10)
    rig, ms, body, P = person('crush')
    hat = [o for o in ms if any(sl.material and ('_straw' in sl.material.name or '_ribbon' in sl.material.name) for sl in o.material_slots)]
    pos = Vector((-1.2, -9.0, 0)); fwd = (Vector((0.0, 0.0, 0)) - pos).normalized(); yaw = vecyaw(fwd)
    bpy.context.view_layer.update()
    HATREF = {}
    def pose_end(f):
        stand(P, pos, yaw); arms_down(P, fwd); lean(P, fwd, 3, -6 + 4 * math.sin(f * 0.05))
        head_yaw(P, 12 * math.sin(f * 0.04))
        # hat held in both hands at the waist (brim between the palms)
        hc = P.head('root') + fwd * 0.3 + Z * 0.12; right = fwd.cross(Z)
        for s, sg in (('L', -1), ('R', 1)):
            grip.place_hand(P, s, hc + right * sg * 0.2, (fwd * 0.5 + Z * 0.5 - right * sg * 0.4).normalized(), -right * sg, hc + right * sg * 0.6 - fwd * 0.4, grip=0.45)
        bpy.context.view_layer.update()
        if not HATREF:
            for o in hat: HATREF[o.name] = o.matrix_world.copy()
            cen = geo_center(hat); HATREF['_c'] = cen
            unparent_keep(hat)
        cen = HATREF['_c']
        Rm = (Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(80), 4, 'X') @ Matrix.Rotation(math.radians(-yaw), 4, 'Z'))
        for o in hat:
            o.matrix_world = Matrix.Translation(hc + Z * 0.0) @ Rm @ Matrix.Translation(-cen) @ HATREF[o.name]
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
        c0, _, _ = grip.palm(P, 'R'); c1, _, _ = grip.palm(P, 'L')
        QA['hat_palms_mm'] = round(((c0 - c1).length - 0.4) * 1000, 1)
    BAKE.append((P, pose_end))
    cam_keys([(0, Vector((-9.0, -26.0, 3.2))), (138, Vector((-6.5, -19.0, 2.6)))], [(0, Vector((0, 0, 3.0))), (138, Vector((-0.5, -2.0, 3.0)))], lens=30)

# ---------------- shots before the crash ----------------
if SHOT in ('crushman', 'plan', 'warn', 'jump'):
    TA = make_train('a', GREEN, RED, '999', +1, ncars=3 if SHOT != 'plan' else 2)
    TB_ = make_train('b', RED, GREEN, '1001', -1, ncars=3 if SHOT != 'plan' else 2)

if SHOT == 'crushman':
    for f in range(NF): pose_train(TA, f, 0, x_rest=-12.0); pose_train(TB_, f, 0, x_rest=60.0)
    grass_patch(-24, 6, -16, -3, 260, seed=12)
    crowd_field(('sp_m1', 'sp_f1', 'sp_m2', 'sp_f2'), ('stand', 'look'), 40, (-40, 10, -48, -36), (0, 0), seed=81)
    rig, ms, body, P = person('crush')
    pos = Vector((-8.6, -3.8, 0)); fwd = yawvec(-25); yaw = -25
    def pose_cm(f):
        stand(P, pos, yaw); arms_down(P, fwd); lean(P, fwd, 2, 0)
        w = sm((f - 6) / 8)
        if w > 0:                                         # presents the engine with an open left hand
            sh = P.head('upperarm01.L'); right = fwd.cross(Z)
            d = (Vector((-8.0, 0.0, 2.4)) - sh).normalized()
            c0, _, _ = grip.palm(P, 'L'); tg = c0.lerp(sh + d * 0.55 - Z * 0.05, w)
            P.ik_arm('L', tg, sh - Z * 0.4 - right * 0.4); P.aim('wrist.L', (d + Z * 0.15).normalized()); P.grip('L', 0.05)
        head_yaw(P, -20 * sm((f - 10) / 10) + 25 * sm((f - 30) / 10))
    BAKE.append((P, pose_cm))
    cam_keys([(0, Vector((-6.9, -8.6, 1.62))), (51, Vector((-7.3, -7.7, 1.6)))], [(0, Vector((-9.6, -2.2, 1.75))), (51, Vector((-9.3, -2.6, 1.6)))], lens=30)

if SHOT == 'plan':
    for f in range(NF): pose_train(TA, f, 0, x_rest=-FRONT - 0.6); pose_train(TB_, f, 0, x_rest=FRONT + 0.6)
    grass_patch(-30, 30, -22, -3, 360, seed=13)
    crowd_field(('sp_m1', 'sp_f1', 'sp_m2', 'sp_f3', 'sp_m3'), ('stand', 'look'), 70, (-30, 30, -44, -30), (0, 0), seed=82)
    cam_keys([(0, Vector((-2.0, -13.0, 1.2))), (40, Vector((0.0, -10.0, 1.6))), (71, Vector((0.5, -9.0, 5.5)))],
             [(0, Vector((0, 0, 1.8))), (40, Vector((0, 0, 2.0))), (71, Vector((0, 1.0, 2.6)))], lens=26)

if SHOT == 'warn':
    for f in range(NF): pose_train(TB_, f, 0, x_rest=8.0); pose_train(TA, f, 0, x_rest=-60.0)
    grass_patch(-6, 16, -14, -3, 240, seed=14)
    BOIL = Vector((8.0 - 0.65, -0.75, 2.8))                      # 1001 faces -X: boiler centre at root.x - 0.65
    old = person('eng_old'); cr = person('crush')
    po = Vector((5.0, -3.2, 0)); fo = (Vector((BOIL.x, BOIL.y, 0)) - po).normalized(); yo = vecyaw(fo)
    pc = Vector((6.1, -4.1, 0)); fc = (po - pc).normalized(); fc.z = 0; fc.normalize(); yc = vecyaw(fc)
    def pose_warn(f):
        rig, ms, body, P = old
        stand(P, po, yo + 25 * sm((f - 70) / 10)); fwd = yawvec(yo); arms_down(P, fwd)
        w = sm((f - 44) / 6) * (1 - sm((f - 80) / 8))
        if w > 0:
            sh = P.head('upperarm01.R'); d = (BOIL - sh).normalized()
            c0, _, _ = grip.palm(P, 'R'); P.ik_arm('R', c0.lerp(sh + d * 0.6, w), sh - Z * 0.4 + fwd.cross(Z) * 0.4); P.aim('wrist.R', d); P.grip('R', 0.9)
            for j in (1, 2, 3):
                pb = P.rig.pose.bones.get(f'finger2-{j}.R')
                if pb: pb.rotation_quaternion = (1, 0, 0, 0)
            P.upd()
        head_yaw(P, -35 * sm((f - 56) / 6) * (1 - sm((f - 66) / 6)) + 18 * math.sin((f - 60) * 0.8) * sm((f - 60) / 4) * (1 - sm((f - 74) / 4)))
        rig, ms, body, P = cr
        yy = yc + 150 * sm((f - 76) / 10)
        stand(P, pc, yy); fw = yawvec(yy); arms_down(P, fw)
        w2 = sm((f - 64) / 4) * (1 - sm((f - 74) / 4))               # dismissive flick of the right hand
        if w2 > 0:
            sh = P.head('upperarm01.R'); right = fw.cross(Z)
            P.ik_arm('R', sh + fw * 0.35 + right * (0.25 + 0.15 * math.sin(f * 1.4)) - Z * 0.15, sh - Z * 0.4 + right * 0.4); P.aim('wrist.R', right + fw * 0.3); P.grip('R', 0.1)
        head_yaw(P, 10 * math.sin(f * 0.1))
    BAKE.append((old[3], pose_warn)); EXTRA_KEY.append(cr[3])
    cam_keys([(0, Vector((2.4, -11.2, 1.7))), (95, Vector((2.9, -10.0, 1.65)))], [(0, Vector((5.7, -2.6, 1.75))), (95, Vector((5.7, -2.9, 1.65)))], lens=30)

if SHOT == 'jump':
    # 999 starts to roll (+X), the engineer stands on the step at the cab's rear corner and jumps at f22
    def xr(f): t = f / FPS; return -10.0 + 0.5 * 2.2 * t * t
    for f in range(NF):
        pose_train(TA, f, 0, x_rest=xr(f))
        for w, r in TA['wheels']: w.rotation_euler = (0, (xr(f) + 10.0) / r, 0); w.keyframe_insert('rotation_euler', frame=f)
    for f in range(NF): pose_train(TB_, f, 0, x_rest=80.0)
    puff = lib.volume('cylsteam', (0, 0, 0), (3.0, 3.0, 1.4), kind='smoke', dens=0.8, speed=1.2, scale=0.9, smoke_col=(0.93, 0.93, 0.92), top_fade=True, edge=0.4)
    for f in range(NF): puff.location = (xr(f) + 3.6 - 0.8 * f / NF, -1.6, 0.9); puff.keyframe_insert('location', frame=f)
    sm_ = stack_smoke(TA, 'a_sm', (6, 2.0, 3.0))
    grass_patch(-22, 0, -14, -3, 260, seed=15)
    rig, ms, body, P = person('eng1')
    J0, JL = 22, 28
    step = lambda f: Vector((xr(f) - 3.95, -1.62, 1.08 + 0.5))     # step plate (world)
    stand(P, (0, 0), 0.0, z=0.0); P.upd()
    ANK = {s: P.head(f'foot.{s}') - Vector((P.head('root').x, P.head('root').y, 0)) for s in ('L', 'R')}
    v_launch = Vector((0.5 * 2.2 * 2 * J0 / FPS * 1.0, -1.6, 2.2))
    p_launch = step(J0)
    land_t = (v_launch.z + math.sqrt(v_launch.z ** 2 + 2 * G * p_launch.z)) / G
    land_p = p_launch + v_launch * land_t - Z * 0.5 * G * land_t * land_t; land_p.z = 0.0
    QA['jump_land_f'] = round(J0 + land_t * FPS, 1)
    def pose_j(f):
        yaw = -90 if f < J0 else -90 + 0 * (f - J0)
        fwd = yawvec(yaw)                                         # faces -Y (away from the engine) at the jump
        right = fwd.cross(Z)
        t = (f - J0) / FPS
        if f < J0:
            B = step(f); crouch = 0.12 * sm((f - J0 + 5) / 4); tuck = 0.0
        elif t < land_t:
            B = p_launch + v_launch * t - Z * 0.5 * G * t * t; crouch = 0.12; tuck = 0.22 * math.sin(math.pi * t / land_t)
        else:
            ts = t - land_t; slide = Vector((v_launch.x, 0, 0)) * min(ts, 0.25) * 0.5
            B = land_p + slide; crouch = 0.38 * (1 - sm((ts - 0.15) / 0.6)) + 0.04; tuck = 0.0
        stand(P, (B.x, B.y), yaw, z=B.z, dz=-crouch)
        for s, sg in (('L', -1), ('R', 1)):
            a = Vector((B.x, B.y, B.z)) + Matrix.Rotation(math.radians(yaw), 3, 'Z') @ Vector((ANK[s].x, ANK[s].y, 0)) + Z * (ANK[s].z + tuck)
            P.ik_leg(s, a, a + fwd * 0.6 + Z * 0.4)
            P.aim(f'foot.{s}', (fwd - Z * 0.35).normalized())
        lean(P, fwd, 10 + 20 * (crouch / 0.38), 6)
        if f < J0:                                                  # right hand on the cab grab rail
            arms_down(P, fwd, sides=('L',))
            gr = Vector((xr(f) - 3.85, -1.45, 2.75)); c0, _, _ = grip.palm(P, 'R')
            P.ik_arm('R', gr, gr + right * 0.4 - fwd * 0.3); P.aim('wrist.R', Z); P.grip('R', 0.7)
        else:
            for s, sg in (('L', -1), ('R', 1)):
                sh = P.head(f'upperarm01.{s}')
                P.ik_arm(s, sh + right * sg * 0.5 + Z * (0.05 if t < land_t else -0.2) + fwd * 0.15, sh - fwd * 0.4 - Z * 0.2); P.grip(s, 0.3)
        if f >= JL + 2:
            QA['land_ankle_dz_mm'] = round(min(P.head(f'foot.{s}').z for s in ('L', 'R')) * 1000 - ANK['L'].z * 1000, 1)
    BAKE.append((P, pose_j))
    cam_keys([(0, Vector((-15.0, -7.8, 1.35))), (22, Vector((-13.0, -7.8, 1.35))), (38, Vector((-10.4, -8.4, 1.2)))], [(0, Vector((-12.8, -1.4, 2.0))), (22, Vector((-11.2, -1.8, 1.9))), (38, Vector((-8.9, -2.7, 0.9)))], lens=28)

if SHOT == 'crowd':
    grass_patch(-20, 20, -60, -40, 300, seed=16)
    crowd_field(('sp_m1', 'sp_f1', 'sp_m2', 'sp_f3', 'sp_m3', 'sp_f2'), ('cheer', 'cheer2'),
                520, (-26, 26, -84, -50), (0, 0), seed=91, bob=0.04)
    GS = rail.grandstand('gstand', (-30.0, -50.0, H(-30, -50)), 0.0, w=18.0)
    hero = []
    for i, (kind, p) in enumerate((('sp_m1', (-3.2, -47.8)), ('sp_f1', (-1.8, -48.5)), ('sp_m2', (-0.4, -47.6)), ('sp_f3', (1.0, -48.4)),
                                    ('sp_k1', (2.2, -47.9)), ('sp_m3', (3.5, -48.6)), ('sp_f2', (4.8, -47.7)))):
        r = person(kind); hero.append((r, Vector(p), 180 + random.uniform(-12, 12), i))
    def pose_crowd(f):
        for (rig, ms, body, P), pos, yaw, i in hero:
            stand(P, pos, yaw); fwd = yawvec(yaw); arms_down(P, fwd, swing=0.02 * math.sin(f * 0.2 + i))
            if i % 3 != 2: arm_up(P, 'R', fwd, f, amp=0.12, ph=i)
            if i % 3 == 0: arm_up(P, 'L', fwd, f, amp=0.1, ph=i + 2)
            head_yaw(P, 10 * math.sin(f * 0.12 + i))
            lean(P, fwd, -4 + 3 * math.sin(f * 0.5 + i), -10)
    BAKE.append((None, pose_crowd))
    cam_keys([(0, Vector((-0.8, -42.0, H(0, -42) + 1.3))), (72, Vector((-0.5, -43.5, H(0, -43.5) + 1.4)))],
             [(0, Vector((0.5, -56.0, H(0, -56) + 1.6))), (72, Vector((0.5, -56.0, H(0, -56) + 1.4)))], lens=28)

if SHOT == 'wave':
    ST = Vector((-6.0, -24.0, 0)); ST.z = H(ST.x, ST.y)
    stw = lib.pbr('standw', 'wood_planks', 1.3, tint=(1.0, 0.85, 0.65))
    plat = lib.box('platform', ST.x - 1.6, ST.x + 1.6, ST.y - 1.2, ST.y + 1.2, ST.z - 0.5, ST.z + 1.2, stw)
    cols = [(0.8, 0.06, 0.05), (0.95, 0.95, 0.92), (0.08, 0.2, 0.6)]
    for k in range(13):
        x = ST.x - 1.6 + k * 0.2462
        bt = lib.box(f'bt{k}', x, x + 0.2462, ST.y - 1.23, ST.y - 1.21, ST.z + 0.7, ST.z + 1.15, rail.mat(f'bunt{k % 3}', cols[k % 3], 0.7))
    crowd_field(('sp_m1', 'sp_f1', 'sp_m2', 'sp_f2', 'sp_m3', 'sp_f3', 'sp_k1'), ('cheer', 'look', 'stand'), 160, (-40, 30, -70, -30), (0, 0), seed=92, bob=0.03)
    grass_patch(-16, 4, -32, -14, 200, seed=17)
    rig, ms, body, P = person('crush')
    hat = [o for o in ms if any(sl.material and ('_straw' in sl.material.name or '_ribbon' in sl.material.name or '_flower' in sl.material.name) for sl in o.material_slots)]
    pos = Vector((ST.x, ST.y, ST.z + 1.2)); fwd = yawvec(-10); yaw = -10
    HR = {}
    def pose_w(f):
        stand(P, pos, yaw, z=pos.z); arms_down(P, fwd); lean(P, fwd, -2, -6)
        right = fwd.cross(Z); sh = P.head('upperarm01.R')
        bpy.context.view_layer.update()
        if not HR:
            for o in hat: HR[o.name] = o.matrix_world.copy()
            HR['_hd'] = P.rig.pose.bones['head'].matrix.copy()
            cen = geo_center(hat); HR['_c'] = cen
            unparent_keep(hat)
        cen = HR['_c']; brim = cen + right * 0.16 - Z * 0.03                  # grip point: right side of the brim
        u1 = sm((f - 4) / 6)                                                   # hand up to the brim
        u2 = sm((f - 12) / 7)                                                  # hat lifted overhead
        top = sh + Z * 0.68 + right * 0.2 + fwd * 0.05
        wav = 0.22 * math.sin((f - 18) * 0.95) * sm((f - 18) / 3)
        c0, _, _ = grip.palm(P, 'R')
        if u2 <= 0:
            tg = c0.lerp(brim, u1)
        else:
            tg = brim.lerp(top + right * wav, u2)
        P.ik_arm('R', tg - right * 0.03, sh + right * 0.5 - fwd * 0.3 - Z * 0.1); P.aim('wrist.R', (Z * (0.3 + u2) + right * 0.4 * (1 - u2) - fwd * 0.1).normalized()); P.grip('R', 0.65)
        HR.setdefault('_u', {})[f] = (u1, u2, brim.copy())
        head_yaw(P, 8 * math.sin(f * 0.3))
    BAKE.append((P, pose_w))
    def hat_post():
        # second pass on the BAKED pose: the hat rides on the head until the hand reaches the brim, then on the palm
        def headM():
            return P.rig.matrix_world @ P.rig.pose.bones['head'].matrix
        sc.frame_set(0); bpy.context.view_layer.update(); H0i = headM().inverted()
        for f in range(NF):
            sc.frame_set(f); bpy.context.view_layer.update()
            u1, u2, brim = HR['_u'][f]
            pc, _, _ = grip.palm(P, 'R')
            onhead = headM() @ H0i
            if os.environ.get('DBGPY') and f in (10, 26): print('POSTPC', f, tuple(round(v, 2) for v in pc), tuple(round(v, 2) for v in (onhead @ brim)), tuple(round(v,2) for v in P.rig.matrix_world.translation), flush=True)
            if u1 < 1:
                M = onhead
            else:
                b0 = onhead @ brim                                   # where the brim would be on the head
                tilt = Matrix.Translation(pc) @ Matrix.Rotation(math.radians(-70 * u2), 4, fwd) @ Matrix.Translation(-pc)
                M = tilt @ Matrix.Translation(pc - b0) @ onhead
                QA['hat_grip_mm'] = max(QA.get('hat_grip_mm', 0), round((pc - b0).length * 1000, 1)) if u2 <= 0 else QA.get('hat_grip_mm', 0)
            for o in hat:
                o.matrix_world = M @ HR[o.name]
                o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    POST.append(hat_post)
    cam_keys([(0, ST + Vector((-1.7, 3.6, 2.7))), (35, ST + Vector((-1.5, 3.2, 2.75)))], [(0, ST + Vector((0.5, -5.0, 2.3))), (35, ST + Vector((0.5, -5.0, 2.4)))], lens=26)

if SHOT == 'town':
    TY = -128.0; TZ = H(0, TY)
    tentM = rail.tent('bigtop', (-12.0, TY - 22.0, TZ), r=9.0, h=9.0)
    rail.tent('tent2', (14.0, TY - 26.0, TZ), r=5.0, h=6.0, c1=(0.1, 0.3, 0.7))
    rail.well('well', (-30.0, TY + 1.5, TZ))
    rail.well('well2', (-26.5, TY - 4.0, TZ))
    rail.stand_booth('lem1', (-21.0, TY + 1.0, TZ), 0.0, (0.95, 0.8, 0.1), 'LEMONADE 5c', (0.6, 0.1, 0.05))
    rail.stand_booth('lem2', (-16.0, TY + 1.0, TZ), 0.0, (0.15, 0.55, 0.2), 'LEMONADE', (0.1, 0.3, 0.6))
    rail.stand_booth('cig', (-11.0, TY + 1.0, TZ), 0.0, (0.75, 0.1, 0.08), 'CIGARS', (0.1, 0.1, 0.1))
    rail.jail('jail', (-4.0, TY - 0.5, TZ), 0.0)
    rail.depot_sign('sign', (6.0, TY - 2.0, TZ), 0.0, 'CRUSH')
    for x in (-36, -24, -8, 2, 12): rail.pole(f'tpt{x}', (x, TY + 4.5, TZ), 6.0)
    crowd_field(('sp_m1', 'sp_f1', 'sp_m2', 'sp_f2', 'sp_m3', 'sp_f3', 'sp_m4', 'sp_f4', 'sp_k1'), ('stand', 'look'), 110, (-44, 22, TY - 14, TY - 3), (-5, TY + 6), seed=93)
    grass_patch(-40, 14, TY + 1, TY + 14, 320, seed=18)
    walkers = []
    for kind, path, ph in (('sp_m1', [(-34, TY + 4.0), (12, TY + 4.6)], 0.1), ('sp_f1', [(-26, TY + 5.6), (16, TY + 5.2)], 0.5), ('sp_m2', [(-8, TY + 3.0), (-40, TY + 3.4)], 0.3)):
        rig, ms, body, P = person(kind)
        mv = Mover(rig, gaits()); mv.plan(path, lambda f: 1.25, start_phase=ph); mv.bake(0, NF - 1, fps=FPS)
        rig.location.z = TZ
        walkers.append(rig)
    QA['walk_drift'] = foot_drift(walkers[0], 0, NF - 1)
    cam_keys([(0, Vector((-46.0, TY + 26.0, TZ + 16.0))), (30, Vector((-36.0, TY + 13.0, TZ + 4.5))), (45, Vector((-25.0, TY + 11.0, TZ + 2.2))),
              (65, Vector((-10.0, TY + 10.5, TZ + 2.2))), (83, Vector((2.0, TY + 9.5, TZ + 2.0))), (105, Vector((4.0, TY + 8.0, TZ + 2.0)))],
             [(0, Vector((-14.0, TY - 6.0, TZ + 2.0))), (30, Vector((-29.0, TY + 1.0, TZ + 1.0))), (45, Vector((-19.0, TY + 1.0, TZ + 1.2))),
              (65, Vector((-4.0, TY - 0.5, TZ + 1.6))), (83, Vector((6.0, TY - 2.0, TZ + 2.8))), (105, Vector((6.0, TY - 2.0, TZ + 3.0)))], lens=26)


# ---------------- bake character poses ----------------
def unparent_keep(objs):
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw


def bake_all():
    if not BAKE: return
    rigs = {id(p): p for p, fn in BAKE if p is not None}
    for f in range(NF):
        sc.frame_set(f)
        for P, fn in BAKE: fn(f)
        for P in rigs.values(): P.key(f)
        for P in EXTRA_KEY: P.key(f)
        if SHOT == 'crowd':
            for (r, pos, yaw, i) in hero: r[3].key(f)
        if SHOT == 'rain':
            for (r, pos, yaw, mode) in hero: r[3].key(f)
        if os.environ.get('QAONLY') and f % 5 == 0: print('QA', f, dict(QA), flush=True)


bpy.context.view_layer.update()
bake_all()
for fn in POST: fn()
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
