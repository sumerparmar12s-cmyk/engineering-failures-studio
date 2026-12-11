"""S3: the molasses tank by the harbor splits open (structural tear, no fireball).
usage: blender -b --python comp/tank.py -- SHOT FRAMES OUTDIR [pct] [spp]       SHOT: tank | leak | paint
Tank: 50 ft (15.24 m) tall, 90 ft (27.43 m) diameter, riveted steel courses painted brown, manhole near the base.
World: tank centre at (0, 18); Commercial St + el in the foreground along X; harbor behind the tank."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix, noise
sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
import wave as W

A = lib.args(); SHOT = A[0] if A else 'tank'
FR = A[1] if len(A) > 1 else '0'; OUT = A[2] if len(A) > 2 else '/tmp/tk'
PCT = int(A[3]) if len(A) > 3 else 40; SPP = int(A[4]) if len(A) > 4 else 16
sc = lib.setup(pct=PCT, spp=SPP)
lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 0.9, rot=200)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.0; sun.data.angle = math.radians(1.5); sun.data.color = (1.0, 0.93, 0.84)
sun.rotation_euler = (math.radians(63), 0, math.radians(-25))
TR, TH, TC = 13.72, 15.24, Vector((0, 18, 0))        # radius, height, centre
COURSE = TH / 7

# ---------------- materials ----------------
GROUND = lib.pbr('yard', 'gravel_road', 0.35, tint=(0.75, 0.72, 0.68))
COB = lib.pbr('cobble', 'cobblestone_floor_08', 0.45, tint=(0.62, 0.6, 0.57), bump=1.2)
STEEL = lib.pbr('elsteel', 'rusty_painted_metal', 0.7, tint=(0.25, 0.28, 0.26), bump=0.6)
IRON = lib.flat('iron', (0.03, 0.035, 0.03), rough=0.5, metal=0.6)
PLANK = lib.pbr('planks', 'dark_planks', 1.0)
BRICK = lib.pbr('brick1', 'brick_wall_02', 0.42, bump=1.0)
WOODR = lib.pbr('woodred', 'weathered_plank_siding', 0.8, paint=(0.3, 0.08, 0.05))
MOL = W.material()


def tank_paint(name='tankpaint', streaks=True):
    """brown paint over riveted steel: plate seams (horizontal every course, staggered vertical), rivet rows as bump,
    rust and dark molasses streaks running down from the seams"""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; N = t.nodes.new
    def math_(op, a, bb=None, c=None):
        n = N('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, bb, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: t.links.new(v, n.inputs[i])
        return n.outputs[0]
    tc = N('ShaderNodeTexCoord'); sep = N('ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['Object'], sep.inputs[0])
    x, y, z = sep.outputs[0], sep.outputs[1], sep.outputs[2]
    arc = math_('MULTIPLY', math_('ARCTAN2', y, x), TR)                       # arc length around the tank
    cz = math_('DIVIDE', z, COURSE); course = math_('FLOOR', cz)
    dh = math_('MULTIPLY', math_('ABSOLUTE', math_('SUBTRACT', math_('FRACT', math_('ADD', cz, 0.5)), 0.5)), COURSE)   # to horizontal seam
    av = math_('DIVIDE', math_('ADD', arc, math_('MULTIPLY', course, 1.2)), 2.4)
    dv = math_('MULTIPLY', math_('ABSOLUTE', math_('SUBTRACT', math_('FRACT', math_('ADD', av, 0.5)), 0.5)), 2.4)        # to vertical seam
    # rivets: dots every 7 cm in two rows 4 cm either side of each seam
    ra = math_('MULTIPLY', math_('SUBTRACT', math_('FRACT', math_('ADD', math_('DIVIDE', arc, 0.1), 0.5)), 0.5), 0.1)
    rz = math_('MULTIPLY', math_('SUBTRACT', math_('FRACT', math_('ADD', math_('DIVIDE', z, 0.1), 0.5)), 0.5), 0.1)
    rh = math_('SQRT', math_('ADD', math_('POWER', ra, 2), math_('POWER', math_('SUBTRACT', dh, 0.06), 2)))
    rv = math_('SQRT', math_('ADD', math_('POWER', rz, 2), math_('POWER', math_('SUBTRACT', dv, 0.06), 2)))
    riv = math_('MAXIMUM', math_('SUBTRACT', 1, math_('DIVIDE', rh, 0.022)), math_('SUBTRACT', 1, math_('DIVIDE', rv, 0.022)))
    riv = math_('MAXIMUM', riv, 0)
    lap = math_('MINIMUM', math_('DIVIDE', math_('MINIMUM', dh, dv), 0.012), 1)      # plate lap edge (step)
    h = math_('ADD', math_('MULTIPLY', riv, 1.0), math_('MULTIPLY', lap, 0.4))
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1.0; bp.inputs['Distance'].default_value = 0.02; t.links.new(h, bp.inputs['Height'])
    # paint colour + rust + streaks
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.4; nz.inputs['Detail'].default_value = 8; t.links.new(tc.outputs['Object'], nz.inputs[0])
    mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2.5, 2.5, 0.22); t.links.new(tc.outputs['Object'], mp.inputs[0])
    sn = N('ShaderNodeTexNoise'); sn.inputs['Scale'].default_value = 3.0; sn.inputs['Detail'].default_value = 4; t.links.new(mp.outputs[0], sn.inputs[0])
    st_ = N('ShaderNodeMapRange'); st_.inputs[1].default_value = 0.66; st_.inputs[2].default_value = 0.8; t.links.new(sn.outputs['Fac'], st_.inputs[0])
    paint = N('ShaderNodeMix'); paint.data_type = 'RGBA'; paint.inputs[6].default_value = (0.21, 0.1, 0.055, 1); paint.inputs[7].default_value = (0.17, 0.085, 0.048, 1)
    t.links.new(nz.outputs['Fac'], paint.inputs[0])
    col = paint.outputs[2]
    if streaks:
        sk = N('ShaderNodeMix'); sk.data_type = 'RGBA'; t.links.new(col, sk.inputs[6]); sk.inputs[7].default_value = (0.035, 0.016, 0.006, 1)
        t.links.new(st_.outputs[0], sk.inputs[0]); col = sk.outputs[2]
    t.links.new(col, b.inputs['Base Color']); t.links.new(bp.outputs[0], b.inputs['Normal'])
    rr = N('ShaderNodeMapRange'); rr.inputs[3].default_value = 0.35; rr.inputs[4].default_value = 0.55; t.links.new(nz.outputs['Fac'], rr.inputs[0]); t.links.new(rr.outputs[0], b.inputs['Roughness'])
    b.inputs['Metallic'].default_value = 0.1
    return m


PAINT = tank_paint()


class MB:
    def __init__(self, name, mats): self.name = name; self.bm = bmesh.new(); self.mats = mats
    def box(self, x0, x1, y0, y1, z0, z1, mi=0):
        vs = [self.bm.verts.new((x, y, z)) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
            self.bm.faces.new([vs[i] for i in f]).material_index = mi
    def done(self):
        me = bpy.data.meshes.new(self.name); self.bm.to_mesh(me); self.bm.free()
        for m in self.mats: me.materials.append(m)
        o = bpy.data.objects.new(self.name, me); sc.collection.objects.link(o); return o


# ---------------- tank: wall with an opening for the failing section, roof, failing plates ----------------
FAIL_A = (-math.pi / 2 - 0.42, -math.pi / 2 + 0.42)     # angle range facing the street (-Y side)
FAIL_Z = 2 * COURSE + 0.02                               # the two lowest courses fail first (manhole course)


def ring_wall(name, a0, a1, z0, z1, seg=160, th=0.03):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); n = max(2, int(seg * (a1 - a0) / (2 * math.pi)))
    rows = []
    for z in (z0, z1):
        rows.append([bm.verts.new((TR * math.cos(a0 + (a1 - a0) * i / n), TR * math.sin(a0 + (a1 - a0) * i / n), z)) for i in range(n + 1)])
    for i in range(n): bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(PAINT)
    sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = th; sd.offset = -1
    return o


tank = bpy.data.objects.new('tank', None); sc.collection.objects.link(tank); tank.location = TC
parts = [ring_wall('wall_up', 0, 2 * math.pi, FAIL_Z, TH), ring_wall('wall_low', FAIL_A[1], FAIL_A[0] + 2 * math.pi, 0, FAIL_Z)]
# shallow conical roof
bpy.ops.mesh.primitive_cone_add(vertices=96, radius1=TR + 0.15, radius2=0.6, depth=1.6, location=(0, 0, TH + 0.8)); roof = bpy.context.object
roof.data.materials.append(PAINT); parts.append(roof)
for o in parts: o.parent = tank
# failing plates: individual curved panels (2 courses x N), hinged on their far edge, peel outward
PLATES = []
na = 4; da = (FAIL_A[1] - FAIL_A[0]) / na
for c in range(1):
    for i in range(na):
        a0 = FAIL_A[0] + i * da; a1 = a0 + da; z0 = 0.0; z1 = FAIL_Z
        p = ring_wall(f'plate_{c}_{i}', a0 - 0.002, a1 + 0.002, z0, z1, seg=240, th=0.025)
        am = (a0 + a1) / 2
        hinge = Vector((TR * math.cos(a1 if i >= na // 2 else a0), TR * math.sin(a1 if i >= na // 2 else a0), z0))
        piv = bpy.data.objects.new(f'piv_{c}_{i}', None); sc.collection.objects.link(piv); piv.parent = tank; piv.location = hinge
        p.parent = piv; p.location = -hinge
        bd = p.modifiers.new('bend', 'SIMPLE_DEFORM'); bd.deform_method = 'BEND'; bd.deform_axis = 'Z'; bd.angle = 0.0
        ax = bpy.data.objects.new(f'bax_{i}', None); sc.collection.objects.link(ax); ax.parent = piv; ax.location = (0, 0, 0)
        ax.rotation_euler = (math.pi / 2, 0, 0); bd.origin = ax
        PLATES.append(dict(o=p, piv=piv, c=c, i=i, am=am, side=1 if i >= na // 2 else -1, bend=bd))
# manhole (riveted ring + cover) on the lowest failing course
bpy.ops.mesh.primitive_torus_add(major_radius=0.45, minor_radius=0.06, location=(TR * math.cos(-math.pi / 2) - 0.02, TR * math.sin(-math.pi / 2) - 0.05, 0.85),
                                 rotation=(math.pi / 2, 0, 0)); mh = bpy.context.object; mh.data.materials.append(IRON)
mh.parent = next(p['o'] for p in PLATES if p['c'] == 0 and p['i'] == na // 2 - 1); mh.matrix_parent_inverse = mh.parent.matrix_world.inverted()
# rivets that pop (real geometry along the failing horizontal seam, near the camera)
RIVETS = []
bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=6, radius=0.012); rv = bpy.context.object; rv.data.materials.append(IRON); rv.hide_render = True
random.seed(5)
rv.scale = (1.8, 1.8, 1.8)
zc = 0.15
while zc < FAIL_Z:                                       # centre vertical seam: rivets fail from the bottom up
    for da_ in (-0.06 / TR, 0.06 / TR):
        a = -math.pi / 2 + da_
        o = bpy.data.objects.new('rivet', rv.data); sc.collection.objects.link(o); o.parent = tank; o.scale = (1.8, 1.8, 1.8)
        o.location = ((TR + 0.02) * math.cos(a), (TR + 0.02) * math.sin(a), zc)
        RIVETS.append(dict(o=o, a=a, z=zc, t0=26 + zc / FAIL_Z * 16 + random.uniform(-1.5, 1.5),
                           v=Vector((random.uniform(-2, 2), -random.uniform(3, 7), random.uniform(0.5, 3)))))
    zc += 0.2

# ---------------- surroundings ----------------
lib.box('yard', -80, 80, -6, 120, -0.3, 0.0, GROUND)
lib.box('street', -80, 80, -26, -6, -0.29, 0.005, COB)
water = lib.box('harbor', -200, 200, 40, 400, -1.5, -0.4, lib.flat('water', (0.02, 0.05, 0.06), rough=0.05))
mb = MB('wharf', [PLANK]); mb.box(-80, 80, 36, 40, -0.6, 0.05, 0); mb.done()
# elevated railway along the street (foreground), columns frame the tank
mb = MB('el', [STEEL, IRON])
for k in range(-6, 7):
    x = k * 11.0
    for y in (-15.5, -10.0):
        mb.box(x - 0.18, x + 0.18, y - 0.18, y + 0.18, 0.0, 5.6, 0)
    mb.box(x - 0.25, x + 0.25, -16.0, -9.6, 5.6, 6.4, 0)
for y in (-14.7, -10.8):
    mb.box(-80, 80, y - 0.15, y + 0.15, 6.4, 7.9, 0)
mb.done()
# a red wooden freight shed and a brick warehouse beside the tank, pipeline to the pier
mb = MB('shed', [WOODR]); mb.box(18, 30, 6, 16, 0, 6.5, 0); mb.done()
mb = MB('warehouse', [BRICK]); mb.box(-42, -20, 2, 30, 0, 13, 0); mb.done()
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.25, depth=22, location=(6, 31.5 + 4, 1.2), rotation=(math.pi / 2, 0, 0)); pipe = bpy.context.object; pipe.data.materials.append(STEEL)

# ---------------- animation ----------------
cam, tgt = lib.camera(24)
W.front_path = lambda f: 1e9                              # set per shot
wave = None
if SHOT == 'tank':
    # f0-30 strain (vibration + groan), f28-44 rivets pop, f40-60 plates peel, f50+ the wave bursts toward camera
    def vib(f):
        a = 0.004 * min(1, f / 30) * (0 if f > 70 else 1)
        return Vector((a * math.sin(f * 2.1), a * math.cos(f * 2.7), 0))
    for f in range(0, 103):
        tank.location = TC + vib(f); tank.keyframe_insert('location', frame=f)
        for r in RIVETS:
            tt = (f - r['t0']) / 30
            p0 = Vector(((TR + 0.02) * math.cos(r['a']), (TR + 0.02) * math.sin(r['a']), r['z']))
            r['o'].location = p0 if tt < 0 else p0 + r['v'] * tt + Vector((0, 0, -4.9 * tt * tt))
            r['o'].keyframe_insert('location', frame=f)
        for p in PLATES:
            t0 = 44 + abs(p['i'] - (na - 1) / 2) * 3                    # tear starts at the centre seam, spreads outward
            u = max(0.0, min(1.0, (f - t0) / 18)); u = u * u * (3 - 2 * u)
            p['piv'].rotation_euler = (math.radians(-12) * u, 0, p['side'] * math.radians(70) * u)
            p['piv'].keyframe_insert('rotation_euler', frame=f)
            p['bend'].angle = p['side'] * math.radians(-55) * u; p['bend'].keyframe_insert('angle', frame=f)
    # molasses bursts out of the opening toward the street (-Y): a wave rotated to face -Y, front from the wall outward
    W.HS = 2.1
    wave = W.Wave(MOL, debris=False)
    root = bpy.data.objects.new('wave_root', None); sc.collection.objects.link(root)
    root.scale = (0.8, 1, 1)                                # opening is ~11.5 m wide
    wave.o.parent = root
    for b in wave.blobs + wave.strands: b['o'].parent = root
    W.front_path = lambda f: (TC.y - TR + 3.4) - (0 if f < 52 else 8.0 * ((f - 52) / 30) ** 1.15)
    lib.key(cam, 'location', [(0, (-7.0, -12.0, 1.6)), (48, (-4.2, -6.0, 1.5)), (102, (-6.5, -13.5, 2.6))])
    lib.key(tgt, 'location', [(0, (0.0, TC.y, 9.5)), (48, (0.0, TC.y - TR, 2.4)), (102, (0.0, TC.y - TR - 4, 3.2))])
    cam.data.lens = 22
    lib.shake(cam, 0.003, 14, 7)

cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 5.6
if wave: bpy.app.handlers.frame_change_pre.append(lambda s, d=None: wave.update(s.frame_current))


def frames(s):
    if ',' in s: return [int(x) for x in s.split(',')]
    a, _, b = s.partition('-'); return list(range(int(a), int(b or a) + 1))


os.makedirs(OUT, exist_ok=True)
for f in frames(FR):
    p = f'{OUT}/f_{f:04d}.jpg'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    print('FRAME', f, flush=True)
