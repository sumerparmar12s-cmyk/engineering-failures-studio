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
            if SHOT == 'crush' and side > 0 and y + w > 8.5 and y < 20.5:
                y += w + 0.02; i += 1; continue
            building(f'b{side}_{i}', side, y, y + w, h, fl, bricks[(i + (side > 0)) % 3], stores[i % 4], i * 11 + side)
            y += w + 0.02; i += 1
    # Atlantic Ave elevated railway over the left half of the street: steel columns, cross girders, plate girders, ties
    mb = MB('el', [STEEL, IRON]); ms = MB('elsec', [STEEL, IRON])
    sec = (lambda y: 0.4 < y < 32.6) if SHOT == 'el' else (lambda y: False)
    def run(x0, x1, z0, z1, mi):                         # long member: static outside the section, 0.75 m segments inside
        if SHOT != 'el': mb.box(x0, x1, -40, 140, z0, z1, mi); return
        mb.box(x0, x1, -40, 0.4, z0, z1, mi); mb.box(x0, x1, 32.6, 140, z0, z1, mi)
        for j in range(44): ms.box(x0, x1, 0.4 + j * 0.75, 0.4 + (j + 1) * 0.75, z0, z1, mi)
    for k in range(-3, 13):
        y = k * 11.0; m = ms if sec(y) else mb
        for x in (-6.4, -0.9):
            for z in range(7): m.box(x - 0.18, x + 0.18, y - 0.18, y + 0.18, z * 0.8, (z + 1) * 0.8, 0)   # column
            m.box(x - 0.32, x + 0.32, y - 0.32, y + 0.32, 0.0, 0.35, 0)                   # base
        m.box(-6.8, -0.5, y - 0.25, y + 0.25, 5.6, 6.4, 0)                                  # cross girder
    for x in (-5.6, -1.7):
        run(x - 0.15, x + 0.15, 6.4, 7.9, 0)                                                # plate girder web
        run(x - 0.3, x + 0.3, 7.9, 8.0, 0); run(x - 0.3, x + 0.3, 6.3, 6.4, 0)
        for j in range(-80, 280):
            yy = j * 0.6; (ms if sec(yy) else mb).box(x - 0.22, x + 0.22, yy - 0.03, yy + 0.03, 6.4, 7.9, 0)      # stiffeners
    for j in range(-70, 230):
        yy = j * 0.75; (ms if sec(yy) else mb).box(-6.2, -1.1, yy - 0.11, yy + 0.11, 8.0, 8.18, 1)               # ties
    for x in (-4.4, -2.9):
        run(x - 0.04, x + 0.04, 8.18, 8.33, 1)                                              # rails on the el
    mb.done(); global ELSEC; ELSEC = ms.done()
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


def sm(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
DEFORM = []                                       # callables(frame) run before the wave update
if SHOT == 'speed':
    # S4b: side tracking shot that keeps pace with the front (~35 mph = 15.6 m/s)
    W.HS = 1.7
    W.front_path = lambda f: 70.0 - 15.6 * f / 30.0
    cam.data.lens = 22; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5   # camera blur sells the speed
    for f in range(0, 76, 3):
        F = W.front_path(f)
        cam.location = (6.0, F - 10.0 + 0.4 * math.sin(f * 0.37), 3.0 + 0.03 * math.sin(f * 1.7)); cam.keyframe_insert('location', frame=f)
        tgt.location = (0.5, F + 3.0, 1.0); tgt.keyframe_insert('location', frame=f)
elif SHOT == 'crush':
    # S5a: a two-storey wooden building racks downstream and folds as the front hits it
    W.HS = 2.0
    W.front_path = lambda f: 30.0 - 9.5 * f / 30.0           # front reaches the building (y 9-20) around f 30-60
    WOODS = lib.pbr('woodcr', 'weathered_plank_siding', 0.8, paint=(0.3, 0.22, 0.14))
    mb = MB('woodhouse', [WOODS, GLASS, TRIMW])
    x0, x1, y0, y1, H = 7.2, 13.0, 9.0, 20.0, 8.2
    for (a, b, c, d) in ((x0, x0 + 0.12, y0, y1), (x1 - 0.12, x1, y0, y1), (x0 + 0.12, x1 - 0.12, y0, y0 + 0.12), (x0 + 0.12, x1 - 0.12, y1 - 0.12, y1)):   # no overlapping corner faces
        zz = 0.0
        while zz < H - 0.01:                                  # walls built from 0.4 m board courses (they bend as boards)
            mb.box(a, b, c, d, zz, min(H, zz + 0.4), 0); zz += 0.4
    for fl in (2.8, 5.6): mb.box(x0 + 0.12, x1 - 0.12, y0 + 0.12, y1 - 0.12, fl - 0.12, fl, 0)   # floors inside the walls (no coplanar seams)
    mb.box(x0 - 0.25, x1, y0 - 0.25, y1 + 0.25, H, H + 0.25, 2)              # cornice / roof
    for fz in (1.0, 3.6, 6.4):
        yy = y0 + 1.0
        while yy < y1 - 1.6:
            mb.box(x0 - 0.04, x0 + 0.02, yy, yy + 1.0, fz, fz + 1.7, 1)       # windows on the street face
            mb.box(x0 - 0.09, x0, yy - 0.08, yy + 1.08, fz - 0.1, fz, 2); yy += 2.2
    house = mb.done()
    mb2 = MB('backblock', [BR2, WALK]); mb2.box(13.0, 24.0, 7.0, 22.0, 0.0, 13.5, 0); mb2.box(7.2, 24.0, 7.0, 22.0, -0.3, 0.02, 1); mb2.done()   # brick block behind the wooden house
    me = house.data; base = [v.co.copy() for v in me.vertices]
    def crush(f):
        b = sm((f - 31) / 24.0); b2 = sm((f - 47) / 18.0)
        for v, c in zip(me.vertices, base):
            h = c.z / H; ly = (y1 - c.y) / (y1 - y0)
            n = noise.noise(Vector((c.x * 0.7, c.y * 0.7, c.z * 0.7)))
            v.co = (c.x + 1.4 * b * h + 0.25 * b * n,
                    c.y - 2.6 * b * h ** 1.3 - 0.6 * b2 * h,
                    c.z * (1 - 0.48 * b2 * (0.6 + 0.4 * ly)) + 0.2 * b * n * h)
        me.update()
    DEFORM.append(crush)
    # loose boards thrown out at impact
    random.seed(11); BOARDS = []
    for k in range(10):
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = (0.03, 1.4, 0.2); o.data.materials.append(WOODS)
        p0 = Vector((x0 + 0.05, random.uniform(y0 + 4, y1), random.uniform(1, 7)))
        BOARDS.append((o, p0, Vector((random.uniform(-3.5, -1), random.uniform(-6, -2), random.uniform(1, 4))), random.uniform(34, 42),
                       Vector([random.uniform(-6, 6) for _ in range(3)])))
    def boards(f):
        for o, p0, v, t0, w in BOARDS:
            t = max(0.0, (f - t0) / 30.0)
            o.location = p0 + v * t + Vector((0, 0, -4.9 * t * t)); o.location.z = max(o.location.z, 0.03)
            o.rotation_euler = (w * t)[:]
    DEFORM.append(boards)
    cam.data.lens = 26
    lib.key(cam, 'location', [(0, (-3.6, 1.0, 1.7)), (75, (-4.2, -0.5, 1.9))])
    lib.key(tgt, 'location', [(0, (8.0, 15.0, 3.6)), (75, (8.5, 12.5, 3.0))])
    lib.shake(cam, 0.004, 13, 7)
elif SHOT == 'el':
    # S5b: the wave knocks out two el columns; the girders sag and twist between y 0 and 33
    W.HS = 2.0
    W.front_path = lambda f: 34.0 - 10.0 * f / 30.0
    me = ELSEC.data; base = [v.co.copy() for v in me.vertices]
    if os.environ.get('ELRED'): me.materials[0] = lib.flat('dbgred', (0.8, 0, 0), 0.5); me.materials[1] = me.materials[0]
    def elbend(f):
        b = sm((f - 36) / 20.0) * (1 + 0.06 * math.sin(max(0, f - 56) * 0.9) * math.exp(-max(0, f - 56) / 10))
        if os.environ.get('ELB'): b = float(os.environ['ELB'])
        for v, c in zip(me.vertices, base):
            u = math.sin(math.pi * min(1, max(0, c.y / 33.0)))
            col = c.z < 5.6
            if col:
                h = c.z / 5.6; ym = round(c.y / 11.0) * 11.0; uc = math.sin(math.pi * ym / 33.0)
                v.co = (c.x + 2.0 * b * uc * h, c.y - 2.4 * b * h ** 1.3, c.z - 3.8 * b * uc * h ** 2)
            else:
                v.co = (c.x + 2.0 * b * u + 0.2 * b * u * (c.z - 7), c.y - 1.6 * b * u * u, c.z - 3.8 * b * u - 0.25 * b * u * (c.x + 3.6))
        me.update()
    DEFORM.append(elbend)
    cam.data.lens = 20
    for f in range(0, 79, 3):                         # camera backs away down the street, staying ahead of the front
        cy = 15.0 - 0.15 * f
        cam.location = (4.4, cy, 1.3); cam.keyframe_insert('location', frame=f)
        tgt.location = (-2.6, cy + 8.0, 6.4); tgt.keyframe_insert('location', frame=f)
    fill = bpy.data.objects.new('elfill', bpy.data.lights.new('elfill', 'AREA')); sc.collection.objects.link(fill)
    fill.data.energy = 6000; fill.data.size = 14; fill.data.color = (1.0, 0.92, 0.82)
    fill.location = (5.5, 8.0, 0.4); fill.rotation_euler = (math.radians(-110), 0, math.radians(-60))   # bounce light from the sunlit street
    lib.shake(cam, 0.004, 13, 9)
elif SHOT == 'car':
    # S5c: a 1919 streetcar on the right-lane track is shoved and tipped about its far rail
    W.HS = 2.0
    W.front_path = lambda f: 36.0 - 10.0 * f / 30.0
    GRN = lib.flat('cargreen', (0.05, 0.12, 0.07), 0.45); CRM = lib.flat('carcream', (0.62, 0.55, 0.4), 0.5)
    RED = lib.flat('carred', (0.35, 0.05, 0.03), 0.5)
    mb = MB('streetcar', [GRN, CRM, GLASS, IRON, RED])
    cx, L, Wd = 2.42, 12.0, 2.4; ya, yb = 10.0, 10.0 + L
    mb.box(cx - Wd / 2, cx + Wd / 2, ya, yb, 0.75, 1.75, 0)                     # lower panels
    mb.box(cx - Wd / 2 - 0.02, cx + Wd / 2 + 0.02, ya, yb, 1.75, 1.85, 4)        # belt rail
    mb.box(cx - Wd / 2, cx + Wd / 2, ya, yb, 2.75, 3.05, 1)                      # letterboard
    yy = ya + 0.3
    while yy < yb - 0.3:                                                     # window posts + glass
        mb.box(cx - Wd / 2, cx + Wd / 2, yy, yy + 0.12, 1.85, 2.75, 1)
        mb.box(cx - Wd / 2 + 0.03, cx + Wd / 2 - 0.03, yy + 0.12, yy + 0.92, 1.85, 2.75, 2); yy += 0.92
    mb.box(cx - Wd / 2, cx + Wd / 2, yy, yb, 1.85, 2.75, 1)
    mb.box(cx - Wd / 2 - 0.08, cx + Wd / 2 + 0.08, ya - 0.1, yb + 0.1, 3.05, 3.15, 1)   # roof
    mb.box(cx - 0.6, cx + 0.6, ya + 0.8, yb - 0.8, 3.15, 3.45, 1)               # clerestory
    mb.box(cx - 0.07, cx + 0.07, ya + 3, yb - 4, 3.45, 3.55, 3)                 # trolley pole base
    for (a, b) in ((ya, ya + 2.2), (yb - 2.2, yb)):
        mb.box(cx - 0.9, cx + 0.9, a + 0.2, b - 0.2, 0.25, 0.75, 3)             # trucks
    mb.box(cx - Wd / 2 + 0.1, cx + Wd / 2 - 0.1, ya - 0.9, ya, 0.75, 1.0, 3)    # platforms / steps
    mb.box(cx - Wd / 2 + 0.1, cx + Wd / 2 - 0.1, yb, yb + 0.9, 0.75, 1.0, 3)
    car = mb.done()
    for (a, b) in ((ya, ya + 2.2), (yb - 2.2, yb)):
        for yw in (a + 0.5, b - 0.5):
            for xw in (1.7, 3.135):
                bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.42, depth=0.1, location=(xw, yw, 0.42), rotation=(0, math.pi / 2, 0))
                w_ = bpy.context.object; w_.data.materials.append(IRON); w_.parent = car
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.025, depth=4.5); pole = bpy.context.object
    pole.data.materials.append(IRON); pole.location = (cx, ya + 5.5, 4.4); pole.rotation_euler = (math.radians(-72), 0, 0); pole.parent = car
    piv = bpy.data.objects.new('carpiv', None); sc.collection.objects.link(piv); piv.location = (3.35, (ya + yb) / 2, 0.0)
    car.parent = piv; car.location = (-3.35, -(ya + yb) / 2, 0.0)
    def tip(f):
        a = sm((f - 40) / 10.0) * 0.12 + sm((f - 48) / 20.0) * 0.88
        piv.rotation_euler = (0, math.radians(74) * a, math.radians(-7) * a)
        piv.location = (3.35 + 1.4 * a, (ya + yb) / 2 - 2.6 * sm((f - 40) / 30.0), 0.05 * math.sin(math.pi * a))
    DEFORM.append(tip)
    cam.data.lens = 28
    lib.key(cam, 'location', [(0, (-0.6, 3.0, 1.35)), (75, (-0.9, 1.0, 1.5))])
    lib.key(tgt, 'location', [(0, (2.8, 15.0, 2.0)), (75, (3.6, 13.0, 1.6))])
    lib.shake(cam, 0.004, 13, 11)


POOL_SHOTS = ('aftermath', 'rescue', 'rescuewide', 'today')
RESCUE = None
if SHOT == 'today':
    # S12 (15 fps): the same street now: quiet summer day, the el long gone (demolished 1938), trees, asphalt
    for o in [wave.o] + [it['o'] for it in wave.items] + [st['o'] for st in wave.strands] + [b['o'] for b in wave.blobs]:
        o.hide_render = True; o.hide_viewport = True
    for n in ('el', 'elsec', 'rails'):
        if n in bpy.data.objects: bpy.data.objects[n].hide_render = True
    bpy.data.objects['road'].data.materials[0] = lib.pbr('asphalt', 'asphalt_02', 1.5, tint=(0.8, 0.8, 0.78))
    sun.data.energy = 4.2; sun.data.color = (1.0, 0.95, 0.86); sun.rotation_euler = (math.radians(32), 0, math.radians(-30))
    random.seed(41)
    for k in range(9):
        for xs in (-6.3, 6.3):
            lib.gltf_inst('tree_small_02', (xs, -2 + k * 9 + random.uniform(-1, 1), 0.15), random.uniform(0, 360), random.uniform(1.6, 2.0))
    sc.render.fps = 15
    cam.data.lens = 40
    lib.key(cam, 'location', [(0, (2.3, -4.5, 1.5)), (104, (2.2, -1.5, 1.55))])
    lib.key(tgt, 'location', [(0, (0.4, 30, 3.2)), (104, (0.4, 30, 3.6))])
elif SHOT in POOL_SHOTS:
    # after the wave: the street is a still, glossy sheet of molasses ~0.9 m deep, with debris
    for o in [wave.o] + [it['o'] for it in wave.items] + [st['o'] for st in wave.strands] + [b['o'] for b in wave.blobs]:
        o.hide_render = True; o.hide_viewport = True
    SURF = 0.9
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=160, y_subdivisions=600, size=1); pool = bpy.context.object
    PMOL = MOL.copy(); PMOL.name = 'molasses_pool'; nt = PMOL.node_tree
    for n in nt.nodes:
        if n.type == 'MAP_RANGE': n.inputs[3].default_value = 0.22; n.inputs[4].default_value = 0.42     # thick, satin rather than mirror
        if n.type == 'BUMP': n.inputs['Strength'].default_value = 0.45
        if n.type == 'MAPPING': n.inputs['Scale'].default_value = (14.0, 3.0, 1.0)
        if n.type == 'VALTORGB': n.color_ramp.elements[0].color = (0.016, 0.006, 0.002, 1); n.color_ramp.elements[1].color = (0.09, 0.035, 0.01, 1)
    pool.scale = (14.6, 120.0, 1); pool.location = (0, 40.0, SURF); pool.data.materials.append(PMOL)
    for pp in pool.data.polygons: pp.use_smooth = True
    tx = bpy.data.textures.new('poolnz', 'CLOUDS'); tx.noise_scale = 0.45; tx.noise_depth = 3
    dm = pool.modifiers.new('ripple', 'DISPLACE'); dm.texture = tx; dm.strength = 0.06; dm.mid_level = 0.5
    random.seed(23)
    for k in range(14):                                   # half-sunk barrels, floating planks
        bb = W.wooden_barrel(); bb.location = (random.uniform(-6, 6), random.uniform(-4, 60), SURF - 0.25)
        bb.rotation_euler = (random.uniform(1.2, 1.9), random.uniform(-0.4, 0.4), random.uniform(0, 6.28))
    for k in range(22):
        bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = (0.22, random.uniform(1.2, 3.0), 0.05)
        o.location = (random.uniform(-6.5, 6.5), random.uniform(-4, 60), SURF + 0.01); o.rotation_euler = (random.uniform(-0.1, 0.1), random.uniform(-0.15, 0.15), random.uniform(0, 3.14))
        o.data.materials.append(PLANK)
    sc.render.fps = 15
if SHOT in ('rescue', 'rescuewide'):
    import rescue
    RESCUE = rescue.build(sc, MOL, PLANK, y=6.0)
    # meniscus where the molasses meets the trapped man's waist + his sinking left arm; strands from the lifted right arm
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.22, major_segments=48, minor_segments=12); ring = bpy.context.object
    ring.data.materials.append(PMOL); ring.scale = (0.12, 0.17, 0.06)   # low meniscus in the pool's own material (a fat MOL torus read as a rubber ring)
    for pp in ring.data.polygons: pp.use_smooth = True
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.3, major_segments=24, minor_segments=8); ring2 = bpy.context.object
    ring2.data.materials.append(PMOL); ring2.scale = (0.065, 0.065, 0.035)
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=1, depth=1); strand = bpy.context.object; strand.data.materials.append(MOL)
    ring.hide_render = ring2.hide_render = True   # QA: at this scale the meniscus tori read as black hoops, so they are left out
    man = RESCUE['man']
    def goo(f):
        t = f / 15.0; b = man.pose.bones; M = man.matrix_world
        r0 = M @ b['root'].head; r1 = M @ b['spine01'].head                      # where the torso crosses the surface
        k = (SURF - r0.z) / max(1e-4, (r1.z - r0.z)); pv = r0.lerp(r1, max(0.0, min(1.0, k))); ring.location = (pv.x, pv.y, SURF + 0.005)
        if os.environ.get('RDBG'): print('RDBG', f, {n: tuple(round(x, 2) for x in (M @ b[n].head)) for n in ('root', 'pelvis.L', 'spine05', 'spine01', 'neck01', 'wrist.L', 'wrist.R', 'upperleg01.L', 'foot.L')}, 'ring', tuple(round(x,2) for x in pv))
        la = M @ b['lowerarm01.L'].head; lw = M @ b['wrist.L'].head
        k = (SURF - lw.z) / max(1e-4, (la.z - lw.z)); k = max(0.0, min(1.0, k)); pt = lw.lerp(la, k)
        ring2.location = (pt.x, pt.y, SURF + 0.004)
        # strand: from the underside of the right forearm down to the surface; thins and snaps as the arm rises
        fa = (M @ b['lowerarm01.R'].head).lerp(M @ b['wrist.R'].head, 0.55) + Vector((0, 0, -0.035))
        base = Vector((fa.x + 0.05, fa.y, SURF)); L = fa.z - SURF
        life = max(0.0, 1.0 - max(0.0, t - 1.5) / 0.5)
        r = 0.012 * life * (1.0 - min(1.0, max(0.0, (L - 0.3) / 0.6)))
        strand.hide_render = r < 0.002 or L < 0.02
        strand.location = (base + fa) / 2; strand.scale = (max(r, 1e-4), max(r, 1e-4), max(L, 0.01))
    DEFORM.append(lambda f: (RESCUE['update'](f), goo(f)))
if SHOT == 'aftermath':
    # S6 (15 fps): slow descending crane over the still, flooded street
    cam.data.lens = 28
    lib.key(cam, 'location', [(0, (3.2, -6.0, 6.5)), (40, (2.8, -4.5, 4.6))])
    lib.key(tgt, 'location', [(0, (-0.5, 24.0, 1.5)), (40, (-0.5, 20.0, 1.3))])
elif SHOT == 'rescue':
    # S7 (15 fps): side medium on the plank rescue, pushing in to the hands as they meet
    cam.data.lens = 40
    # higher, looking down onto the hands: a grazing camera turned the pool into a bright sky-reflection strip
    lib.key(cam, 'location', [(0, (0.55, 2.6, 2.25)), (36, (0.6, 3.4, 2.1)), (82, (0.6, 3.7, 2.05))])
    lib.key(tgt, 'location', [(0, (0.15, 6.0, 1.15)), (36, (0.2, 6.0, 1.2)), (82, (0.2, 6.0, 1.25))])
    lib.shake(cam, 0.0015, 10, 4)
elif SHOT == 'rescuewide':
    # S8 (15 fps): high wide, slowly rising, the rescue small in a flooded street
    cam.data.lens = 30
    lib.key(cam, 'location', [(0, (2.4, 2.9, 2.3)), (52, (2.9, 2.0, 3.1))])
    lib.key(tgt, 'location', [(0, (-0.1, 6.1, 1.1)), (52, (-0.1, 6.3, 1.0))])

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
sc.cycles.use_persistent_data = os.environ.get("NOPERSIST") != "1"
cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 5.6
if os.environ.get('QACAM'):                     # QA close-up camera: "x,y,z,tx,ty,tz[,lens]"
    q = [float(v) for v in os.environ['QACAM'].split(',')]
    for o in (cam, tgt):
        if o.animation_data: o.animation_data_clear()
    cam.location = q[:3]; tgt.location = q[3:6]; cam.data.lens = q[6] if len(q) > 6 else 50; cam.data.dof.use_dof = False

def _upd(s_, d=None):
    for fn in DEFORM: fn(s_.frame_current)
    if SHOT not in POOL_SHOTS: wave.update(s_.frame_current)
bpy.app.handlers.frame_change_pre.append(_upd)


def frames(s):
    if ',' in s: return [int(x) for x in s.split(',')]
    a, _, b = s.partition('-'); return list(range(int(a), int(b or a) + 1))


if os.environ.get("CHK"):
    o = bpy.data.objects["elsec"]; print("NV", len(o.data.vertices))
    for ob in bpy.data.objects:
        if ob.type == "MESH" and ob.data.vertices and min((ob.matrix_world @ v.co - Vector((-0.72, 11.18, 5.6))).length for v in ob.data.vertices) < 0.05: print("HAS", ob.name)
    i = min(range(len(o.data.vertices)), key=lambda k: (o.data.vertices[k].co - Vector((-0.72, 11.18, 5.6))).length)
    for f in (0, 60):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); oe = o.evaluated_get(dg)
        print("CHKF", f, [round(x,2) for x in o.data.vertices[i].co], [round(x,2) for x in oe.data.vertices[i].co], o.hide_render, o.users_collection[0].name)
    sys.exit(0)
os.makedirs(OUT, exist_ok=True)
for f in frames(FR):
    p = f'{OUT}/f_{f:04d}.jpg'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    print('FRAME', f, flush=True)
