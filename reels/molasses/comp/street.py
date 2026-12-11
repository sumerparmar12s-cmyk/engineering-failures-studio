"""1919 Boston street (Commercial St style) + the molasses wave. Shots: street (S1a), front (S1b close-up).
usage: blender -b --python comp/street.py -- SHOT FRAMES OUTDIR [pct] [spp]      FRAMES: "a-b" or "a,b,c"
Layout: the street runs along +Y away from the camera; x in [-5, 5] roadway, sidewalks to |x| = 7.2, buildings beyond.
The wave comes down the street toward -Y. Everything is procedural or Poly Haven CC0."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, noise
sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
import wave as W

A = lib.args(); SHOT = A[0] if A else 'street'
FR = A[1] if len(A) > 1 else '0'
OUT = A[2] if len(A) > 2 else '/tmp/st'
PCT = int(A[3]) if len(A) > 3 else 40
SPP = int(A[4]) if len(A) > 4 else 16
NOPEOPLE = os.environ.get('NOPEOPLE') == '1'

sc = lib.setup(pct=PCT, spp=SPP)
lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 0.9, rot=200)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.0; sun.data.angle = math.radians(1.5); sun.data.color = (1.0, 0.93, 0.84)
sun.rotation_euler = (math.radians(63), 0, math.radians(-16))       # Jan noon: low sun (27 deg) shining down the street from behind the camera

# ---------------- materials ----------------
COB = lib.pbr('cobble', 'cobblestone_floor_08', 0.45, tint=(0.62, 0.6, 0.57), bump=1.2)
WALK = lib.pbr('walk', 'brick_pavement_02', 0.6, tint=(0.75, 0.7, 0.66))
GRAN = lib.pbr('granite', 'rock_face_03', 1.2, tint=(0.85, 0.83, 0.8), rough=0.75, bump=0.4)
BR1 = lib.pbr('brick1', 'brick_wall_02', 0.42, bump=1.0)
BR2 = lib.pbr('brick2', 'brown_brick_02', 0.42, tint=(0.62, 0.42, 0.34), bump=1.0)
BR3 = lib.pbr('brick3', 'brick_wall_02', 0.42, tint=(0.7, 0.62, 0.55), bump=1.0)
WOODG = lib.pbr('woodgreen', 'weathered_plank_siding', 0.8, paint=(0.08, 0.16, 0.1))
WOODB = lib.pbr('woodbrown', 'weathered_plank_siding', 0.8, paint=(0.22, 0.12, 0.06))
WOODR = lib.pbr('woodred', 'weathered_plank_siding', 0.8, paint=(0.32, 0.07, 0.05))
PLANK = lib.pbr('planks', 'dark_planks', 1.0)
GLASS = lib.flat('glass', (0.02, 0.025, 0.03), rough=0.05)
TRIMW = lib.flat('trimw', (0.62, 0.6, 0.55), rough=0.6)
STEEL = lib.pbr('elsteel', 'rusty_painted_metal', 0.7, tint=(0.25, 0.28, 0.26), bump=0.6)
RAIL = lib.flat('rail', (0.42, 0.4, 0.37), rough=0.4, metal=0.35)
IRON = lib.flat('iron', (0.03, 0.035, 0.03), rough=0.5, metal=0.6)
MOL = W.material()

# ---------------- bmesh box builder (one mesh per building / structure) ----------------
class MB:
    def __init__(self, name, mats):
        self.name = name; self.bm = bmesh.new(); self.mats = mats
    def box(self, x0, x1, y0, y1, z0, z1, mi=0):
        vs = [self.bm.verts.new((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            fc = self.bm.faces.new([vs[i] for i in f]); fc.material_index = mi
    def done(self):
        me = bpy.data.meshes.new(self.name); self.bm.normal_update(); self.bm.to_mesh(me); self.bm.free()
        for m in self.mats: me.materials.append(m)
        o = bpy.data.objects.new(self.name, me); sc.collection.objects.link(o); return o


def building(name, side, y0, y1, h, floors, brick, store, seed):
    """side=-1 left (face at x=-7.2, facing +x), +1 right (face at x=7.2, facing -x)"""
    r = random.Random(seed); F = 7.2 * side; D = 9.0
    mb = MB(name, [brick, GLASS, GRAN, store, TRIMW, IRON])
    xa, xb = (F - D, F) if side < 0 else (F, F + D)
    mb.box(xa, xb, y0, y1, 0, h, 0)
    o = -side            # outward normal of the facade (towards the street)
    def fx(d0, d1):      # x range for something sticking out d0..d1 metres from the facade
        a, b = F + o * d0, F + o * d1; return (min(a, b), max(a, b))
    # cornice
    mb.box(*fx(-0.01, 0.32), y0, y1, h - 0.45, h - 0.25, 2); mb.box(*fx(-0.01, 0.18), y0, y1, h - 0.25, h, 2)
    # floors: windows with granite sills + lintels, dark frames
    fh = (h - 4.2) / max(1, floors - 1)
    nw = max(2, int((y1 - y0) / 2.6)); sp = (y1 - y0) / nw
    for fl in range(1, floors):
        z = 4.2 + (fl - 1) * fh + 0.75
        for k in range(nw):
            yc = y0 + sp * (k + 0.5); ww = 0.55
            mb.box(*fx(-0.05, 0.005), yc - ww, yc + ww, z, z + 1.75, 1)                 # glass (slightly recessed look)
            mb.box(*fx(0.0, 0.03), yc - ww - 0.06, yc - ww, z, z + 1.75, 4); mb.box(*fx(0.0, 0.03), yc + ww, yc + ww + 0.06, z, z + 1.75, 4)
            mb.box(*fx(0.0, 0.03), yc - ww, yc + ww, z + 0.86, z + 0.92, 4)            # meeting rail of the sash
            mb.box(*fx(0.0, 0.09), yc - ww - 0.12, yc + ww + 0.12, z - 0.12, z, 2)     # sill
            mb.box(*fx(0.0, 0.05), yc - ww - 0.15, yc + ww + 0.15, z + 1.75, z + 2.0, 2)  # lintel
    # ground floor storefront
    mb.box(*fx(0.0, 0.12), y0 + 0.15, y1 - 0.15, 0, 4.0, 3)
    nb = max(1, int((y1 - y0) / 4.5)); bs = (y1 - y0 - 0.3) / nb
    for k in range(nb):
        a = y0 + 0.15 + k * bs
        if k == nb // 2: mb.box(*fx(0.08, 0.14), a + bs / 2 - 0.55, a + bs / 2 + 0.55, 0, 2.4, 1); continue   # door
        mb.box(*fx(0.1, 0.15), a + 0.25, a + bs - 0.25, 0.75, 3.0, 1)                  # shop window
        mb.box(*fx(0.1, 0.17), a + bs / 2 - 0.03, a + bs / 2 + 0.03, 0.75, 3.0, 3)    # mullion
    mb.box(*fx(0.1, 0.3), y0 + 0.1, y1 - 0.1, 3.2, 3.9, 3)                             # sign board (blank)
    mb.box(*fx(0.0, 0.2), y0, y1, 3.95, 4.15, 2)                                      # stone band
    ob = mb.done()
    return ob


def build_street():
    # roadway (cobbles) + sidewalks + curbs
    mb = MB('road', [COB]); mb.box(-5.0, 5.0, -40, 140, -0.3, 0.0, 0); road = mb.done()
    mb = MB('walks', [WALK, GRAN])
    for s in (-1, 1):
        a, b = sorted((5.0 * s, 7.2 * s)); mb.box(a, b, -40, 140, -0.3, 0.15, 0)
        c, d = sorted((5.0 * s, 5.0 * s + 0.25 * s)); mb.box(c, d, -40, 140, -0.3, 0.16, 1)
    mb.done()
    # streetcar track (right lane), rails flush with the cobbles
    mb = MB('rails', [RAIL])
    for x in (1.7, 3.135):
        for dx in (0.0, 0.0):
            mb.box(x - 0.028, x + 0.028, -40, 140, -0.02, 0.006, 0)
    mb.done()
    # buildings, both sides
    random.seed(7); bricks = [BR1, BR2, BR3]; stores = [WOODG, WOODB, WOODR, WOODG]
    for side in (-1, 1):
        y = -30.0; i = 0
        while y < 125:
            w = random.uniform(7, 13); h = random.choice((12.5, 14.0, 15.5, 17.0)); fl = 4 if h < 15 else 5
            building(f'b{side}_{i}', side, y, y + w, h, fl, bricks[(i + (side > 0)) % 3], stores[i % 4], i * 11 + side)
            y += w + 0.02; i += 1
    # Atlantic Ave elevated railway over the left half of the street: steel columns, cross girders, plate girders, ties
    mb = MB('el', [STEEL, IRON])
    for k in range(-3, 13):
        y = k * 11.0
        for x in (-6.4, -0.9):
            mb.box(x - 0.18, x + 0.18, y - 0.18, y + 0.18, 0.0, 5.6, 0)                    # column
            mb.box(x - 0.32, x + 0.32, y - 0.32, y + 0.32, 0.0, 0.35, 0)                   # base
        mb.box(-6.8, -0.5, y - 0.25, y + 0.25, 5.6, 6.4, 0)                                 # cross girder
    for x in (-5.6, -1.7):
        mb.box(x - 0.15, x + 0.15, -40, 140, 6.4, 7.9, 0)                                   # plate girder web
        mb.box(x - 0.3, x + 0.3, -40, 140, 7.9, 8.0, 0); mb.box(x - 0.3, x + 0.3, -40, 140, 6.3, 6.4, 0)
        for j in range(-80, 280):
            yy = j * 0.6; mb.box(x - 0.22, x + 0.22, yy - 0.03, yy + 0.03, 6.4, 7.9, 0)      # stiffeners
    for j in range(-70, 230):
        yy = j * 0.75; mb.box(-6.2, -1.1, yy - 0.11, yy + 0.11, 8.0, 8.18, 1)               # ties
    for x in (-4.4, -2.9):
        mb.box(x - 0.04, x + 0.04, -40, 140, 8.18, 8.33, 1)                                 # rails on the el
    mb.done()
    # lamp posts and props on the sidewalks
    mb = MB('lamps', [IRON, GLASS])
    for k in range(-2, 11):
        for x in (6.0, -6.0):
            y = k * 13.0 + (6.5 if x < 0 else 0)
            mb.box(x - 0.07, x + 0.07, y - 0.07, y + 0.07, 0.15, 3.9, 0); mb.box(x - 0.14, x + 0.14, y - 0.14, y + 0.14, 0.15, 0.6, 0)
            mb.box(x - 0.2, x + 0.2, y - 0.2, y + 0.2, 3.9, 4.45, 1); mb.box(x - 0.24, x + 0.24, y - 0.24, y + 0.24, 4.45, 4.55, 0)
    mb.done()
    random.seed(3)
    for k in range(9):
        bb = W.wooden_barrel(); bb.location = (random.choice((-6.6, 6.6)), random.uniform(-6, 70), 0.6)
        lib.gltf_inst('wooden_crate_01', (random.choice((-6.5, 6.5)), random.uniform(-6, 70), 0.15), random.uniform(0, 360), 1.0)


build_street()
wave = W.Wave(MOL)            # the molasses wave (front moves down the street, see wave.py)

# ---------------- shots ----------------
cam, tgt = lib.camera(30)
if SHOT == 'street':
    W.front_path = lambda f: 34.0 - 9.0 * f / 30.0
    cam.data.lens = 40
    lib.key(cam, 'location', [(0, (2.3, -4.5, 1.5)), (90, (2.2, -8.5, 1.45))])
    lib.key(tgt, 'location', [(0, (0.4, 30, 3.0)), (90, (0.4, 18, 2.4))])
    lib.shake(cam, 0.0025, 14, 3)
elif SHOT == 'front':
    # the clerk's dropped parcel and a lost cap lie on the cobbles; the front rolls over them
    pc = W.parcel()['o']; pc.location = (2.95, 2.0, 0.06); pc.rotation_euler = (0, 0, 0.5); wave.pickup(pc, spin=1.0)
    import people
    capm = lib.flat('capm', (0.06, 0.055, 0.05), 0.85)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1); cp = bpy.context.object; cp.scale = (0.1, 0.12, 0.045)
    cp.data.materials.append(capm); cp.location = (2.2, 3.2, 0.02); bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=1, depth=0.008)
    br = bpy.context.object; br.scale = (0.09, 0.06, 1); br.location = (2.2, 3.07, 0.006); br.data.materials.append(capm); br.parent = cp
    br.matrix_parent_inverse = cp.matrix_world.inverted(); wave.pickup(cp, spin=0.6)
    cam.data.lens = 40
    W.front_path = lambda f: 7.0 - 2.2 * f / 30.0
    lib.key(cam, 'location', [(0, (3.3, -2.0, 0.28)), (90, (3.2, -3.0, 0.42))])
    lib.key(tgt, 'location', [(0, (2.4, 6, 0.95)), (90, (2.4, 3, 1.3))])
    lib.shake(cam, 0.002, 12, 5)

def smooth(a, b, f):
    u = max(0.0, min(1.0, (f - a) / (b - a))); return u * u * (3 - 2 * u)


def add_people():
    import addon_utils; addon_utils.enable('io_anim_bvh', default_set=True)
    import people, locomotion as L
    G = L.load_gaits(); movers = {}
    # P1 worker: walking toward camera, hears it, looks back, breaks into a run
    r, _ = people.make('worker', subdiv=1); m = L.Mover(r, G)
    m.plan([(2.6, 9.5), (2.9, -30)], lambda f: 1.35 + 2.85 * smooth(22, 40, f), lambda f: smooth(22, 36, f),
           lambda f: 85 * smooth(6, 14, f) * (1 - smooth(20, 28, f)) - 45 * smooth(58, 63, f) * (1 - smooth(66, 72, f)))
    movers['worker'] = m
    # P2 docker: already running under the el
    r, _ = people.make('docker', subdiv=1); m = L.Mover(r, G)
    m.plan([(-2.4, 15.0), (-2.6, -30)], lambda f: 4.0, lambda f: 1.0, lambda f: 60 * smooth(28, 33, f) * (1 - smooth(37, 42, f)), start_phase=0.3)
    movers['docker'] = m
    # P3 clerk: crossing the street, startled, drops his parcel, turns and runs
    r, _ = people.make('clerk', subdiv=1); m = L.Mover(r, G)
    parcel = W.parcel()
    def carry(mv, f, parcel=parcel, drop=14):
        P = mv.P
        if f <= drop:
            P.grip('R', 0.62)
            wr = mv.rig.pose.bones['wrist.R']; M = mv.rig.matrix_world @ wr.matrix
            parcel['o'].matrix_world = M @ parcel['off']; parcel['hist'].append(parcel['o'].matrix_world.copy())
        else:
            parcel['fall'](f - drop)
        parcel['o'].keyframe_insert('location', frame=f); parcel['o'].keyframe_insert('rotation_euler', frame=f)
    m.plan([(4.6, 12.5), (3.4, 12.5), (2.2, 12.0), (1.2, 11.0), (0.6, 9.5), (0.4, -30)], lambda f: 1.4 + 2.9 * smooth(14, 34, f),
           lambda f: smooth(16, 30, f), lambda f: -80 * smooth(3, 10, f) * (1 - smooth(16, 24, f)) + 60 * smooth(56, 61, f) * (1 - smooth(65, 70, f)),
           start_phase=0.6, extra=carry)
    movers['clerk'] = m
    # P4 youth: farther back, sprinting
    r, _ = people.make('youth', subdiv=1); m = L.Mover(r, G)
    m.plan([(-4.0, 17.0), (-3.7, -30)], lambda f: 4.5, lambda f: 1.0, lambda f: -70 * smooth(8, 12, f) * (1 - smooth(16, 21, f)), start_phase=0.8)
    movers['youth'] = m
    for k, mv in movers.items():
        mv.bake(0, 95); print('DRIFT', k, L.foot_drift(mv.rig, 0, 95))
    import json
    steps = []
    for k, mv in movers.items():
        for f, sd, p in L.contacts(mv.rig, 0, 95): steps.append(dict(who=k, f=f, side=sd, pos=p))
    json.dump(steps, open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'work', 'steps_street.json'), 'w'))
    if os.environ.get('STEPSONLY'): sys.exit(0)
    # QA: distance from each person to the toe of the wave
    for f in (0, 30, 60, 82, 95):
        sc.frame_set(f); fr = W.front_path(f) - 2.8
        print('GAP', f, {k: round(fr - (mv.rig.matrix_world @ mv.rig.pose.bones['root'].head).y, 2) for k, mv in movers.items()})
    return movers


if SHOT == 'street' and not NOPEOPLE:
    MOVERS = add_people()
cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 5.6
if os.environ.get('QACAM'):                     # QA close-up camera: "x,y,z,tx,ty,tz[,lens]"
    q = [float(v) for v in os.environ['QACAM'].split(',')]
    for o in (cam, tgt):
        if o.animation_data: o.animation_data_clear()
    cam.location = q[:3]; tgt.location = q[3:6]; cam.data.lens = q[6] if len(q) > 6 else 50; cam.data.dof.use_dof = False

bpy.app.handlers.frame_change_pre.append(lambda s, d=None: wave.update(s.frame_current))


def frames(s):
    if ',' in s: return [int(x) for x in s.split(',')]
    a, _, b = s.partition('-'); return list(range(int(a), int(b or a) + 1))


os.makedirs(OUT, exist_ok=True)
for f in frames(FR):
    p = f'{OUT}/f_{f:04d}.jpg'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    print('FRAME', f, flush=True)
