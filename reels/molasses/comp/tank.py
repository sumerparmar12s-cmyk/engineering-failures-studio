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
if SHOT in ('leak', 'drip', 'paint'): sun.rotation_euler = (math.radians(58), 0, math.radians(float(os.environ.get('SUNZ', 35))))   # light from the right: keeps the leak out of the figure's shadow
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

QA = None
if SHOT in ('leak', 'paint', 'drip'):
    import grip, people
    from mocap import Poser
    sc.render.fps = 15
    hold = lib.box('matkeep', 0, 0.01, 0, 0.01, -5, -4.99, MOL)
    for r in RIVETS:                                     # intact tank: rivet heads sit on the plate
        r['o'].scale = (1.0, 1.0, 0.6); a_ = r['a']; r['o'].location = ((TR + 0.004) * math.cos(a_), (TR + 0.004) * math.sin(a_), r['z'])          # keeps MOL alive through MPFB loading
    WALLY = TC.y - TR                                                       # wall face (at x ~ 0) faces -Y
    X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    def sm(u):
        u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
    def lean_spine(P, fwd, deg, neck_deg):
        a = math.radians(deg); d = Z * math.cos(a) + fwd * math.sin(a)
        for b_ in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01'): P.aim(b_, d)
        an = math.radians(neck_deg); dn = Z * math.cos(an) + fwd * math.sin(an)
        for b_ in ('neck01', 'neck02', 'neck03', 'head'): P.aim(b_, dn)
    def wall_pt(x, z, off=0.0):                     # point on the tank wall surface near the front seam
        a = -math.pi / 2 + x / TR; r = TR + off
        return Vector((r * math.cos(a), TC.y + r * math.sin(a), z))
if SHOT in ('leak', 'drip'):
    # S9 (15 fps): years before: a slow brown ribbon oozes from a seam; a local holds a tin can under it
    TINM = lib.flat('tin', (0.55, 0.55, 0.52), rough=0.35, metal=0.9)
    CR, CH = 0.065, 0.15
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=CR, depth=CH); can = bpy.context.object; can.data.materials.append(TINM)
    bm_ = bmesh.new(); bm_.from_mesh(can.data); top = [f_ for f_ in bm_.faces if f_.normal.z > 0.9]; bmesh.ops.delete(bm_, geom=top, context='FACES'); bm_.to_mesh(can.data); bm_.free()
    for pp in can.data.polygons: pp.use_smooth = abs(pp.normal.z) < 0.5          # round tin, not faceted (macro)
    sd = can.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.003
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=CR - 0.004, depth=0.004); fill = bpy.context.object; fill.data.materials.append(MOL); fill.parent = can
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=1, depth=1); ribbon = bpy.context.object; ribbon.data.materials.append(MOL); ribbon.modifiers.new('s', 'SUBSURF').levels = 1
    for pp in ribbon.data.polygons: pp.use_smooth = True
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=1); lip = bpy.context.object; lip.data.materials.append(MOL)
    SRC = wall_pt(0.02, 1.32, 0.03)                                          # seam leak point
    lip.location = SRC; lip.scale = (0.02, 0.012, 0.016)
    # glossy wet run down the wall below the leak
    bpy.ops.mesh.primitive_plane_add(size=1); run = bpy.context.object; run.data.materials.append(MOL)
    run.location = wall_pt(0.02, 0.68, 0.006); run.rotation_euler = (math.pi / 2, 0, 0); run.scale = (0.07, 1.3, 1)
    if SHOT == 'drip':                                       # macro QA: the MOL-textured run read as a wood board and hid the ribbon;
        run.hide_render = True                               # the separate seam rivets read as floating buttons
        for r in RIVETS: r['o'].hide_render = True
    loc_ = people.make('youth', name='local', subdiv=1)
    rig, ms = loc_; P = Poser(rig); body = next(o for o in ms if o.name.endswith('.body'))
    R180 = Matrix.Rotation(math.pi, 3, 'Z')
    def can_pos(f):
        t = f / 15.0
        return wall_pt(0.02, 0.0, CR + 0.012) + Vector((0, 0, 1.04 + 0.01 * math.sin(t * 1.7)))
    def pose(f):
        t = f / 15.0
        P.reset(); P.root(R180, Vector((-0.12, WALLY - 0.52, P.root_z)))
        lean_spine(P, Y, 8, 22)
        c = can_pos(f)
        can.location = c; can.rotation_euler = (0, 0, 0)
        # right palm on the can's side facing the man (-Y side of the can), fingers wrapping toward +X
        off, g = 0.017, 0.45
        for _ in range(8):                                  # measured: no finger inside the tin, palm skin touching it
            grip.place_hand(P, 'R', c + Vector((0, -(CR + off), -0.01)), X + 0.05 * Z, Y, Vector((0.9, WALLY - 1.6, 0.6)), grip=g)
            q = qa_leak(f)
            if q['n_inside'] > 0 and g > 0.12: g -= 0.06; continue
            mn = q['hand_can_min']
            if mn < -0.003: off += -mn; continue
            if mn > 0.004: off -= mn - 0.001; continue
            break
        P.ik_arm('L', Vector((-0.22, WALLY - 0.6, 0.86)), Vector((-0.9, WALLY - 1.3, 0.8)))
        # ribbon: from the leak lip down into the can mouth (gravity sag forward, thins near the can)
        topc = c + Vector((0, CR - 0.02, CH / 2)); a = SRC + Vector((0, -0.012, -0.03))
        L = (a - topc).length; mid = (a + topc) / 2
        ribbon.location = mid; ribbon.rotation_euler = Vector((0, 0, 1)).rotation_difference(a - topc).to_euler()
        rr = 0.0085 if SHOT == 'drip' else 0.0055
        ribbon.scale = (rr + 0.0008 * math.sin(t * 3), rr * 0.82, 1)
        ribbon.scale.z = L / 2 * 2
        fill.location = (0, 0, -CH / 2 + 0.01 + 0.06 * min(1, t / 5.0))
    def qa_leak(f):
        hv, cpalm = grip._hand_verts(rig, body, 'R', 0.11)
        c = can.location
        rad = [((v.x - c.x) ** 2 + (v.y - c.y) ** 2) ** 0.5 - CR for v in hv if abs(v.z - c.z) < CH / 2]
        return dict(f=f, hand_can_min=round(min(rad), 4) if rad else None, n_inside=sum(1 for r_ in rad if r_ < -0.006))
    POSE = pose; QA = qa_leak
    cam.data.lens = 32
    lib.key(cam, 'location', [(0, (1.35, WALLY - 1.25, 1.3)), (40, (1.2, WALLY - 1.05, 1.25))])
    lib.key(tgt, 'location', [(0, (0.0, WALLY - 0.25, 1.12)), (40, (0.02, WALLY - 0.25, 1.1))])
    if SHOT == 'drip':                                       # S4a: macro on the slow ribbon pouring into the tin
        for o in (cam, tgt): o.animation_data_clear()
        cam.data.lens = 70
        lib.key(cam, 'location', [(0, (0.75, WALLY - 0.75, 1.25)), (35, (0.7, WALLY - 0.68, 1.22))])
        lib.key(tgt, 'location', [(0, (0.03, WALLY - 0.06, 1.18)), (35, (0.03, WALLY - 0.06, 1.16))])
        cam.data.dof.aperture_fstop = 2.8
elif SHOT == 'paint':
    # S10 (15 fps): a painter on the ground brushes brown paint up the wall over the leak streaks (long-handled brush)
    FRESH = lib.flat('freshpaint', (0.2, 0.095, 0.052), rough=0.22)            # same brown as the tank, but wet (glossier)
    STRK = lib.flat('leakstreak', (0.09, 0.04, 0.016), rough=0.18)
    PR, PL = 0.016, 2.4                                                     # pole radius, length
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=PR, depth=PL); pole = bpy.context.object
    pole.data.materials.append(lib.flat('polewood', (0.33, 0.22, 0.12), rough=0.6))
    bpy.ops.mesh.primitive_cube_add(size=1); brush = bpy.context.object; brush.scale = (0.2, 0.05, 0.1); brush.data.materials.append(FRESH)
    patch_me = bpy.data.meshes.new('patch'); patch = bpy.data.objects.new('patch', patch_me); sc.collection.objects.link(patch); patch_me.materials.append(FRESH); patch.visible_shadow = False   # a 12 mm offset sheet cast a board-like shadow line
    for k_, (xo, z0, z1) in enumerate(((0.02, 0.4, 3.9), (0.13, 0.9, 3.2), (0.27, 0.3, 2.6))):   # dark leak streaks being painted over
        bpy.ops.mesh.primitive_plane_add(size=1); st_ = bpy.context.object; st_.data.materials.append(STRK); st_.visible_shadow = False
        st_.location = wall_pt(xo, (z0 + z1) / 2, 0.003); st_.rotation_euler = (math.pi / 2, 0, xo / TR); st_.scale = (0.07 + 0.015 * k_, z1 - z0, 1)
    rig, ms = people.make('painter', name='painter', subdiv=1)
    P = Poser(rig); body = next(o for o in ms if o.name.endswith('.body'))
    R180 = Matrix.Rotation(math.pi, 3, 'Z')
    BX = 0.15
    def hand_pole(s_):
        bpy.context.view_layer.update()
        hv, _ = grip._hand_verts(rig, body, s_, 0.11)
        c = pole.matrix_world.translation; d = (pole.matrix_world.to_3x3() @ Z).normalized()
        dist = [((v - c) - (v - c).dot(d) * d).length - PR for v in hv if abs((v - c).dot(d)) < pole.scale.z * PL / 2]
        return (min(dist), sum(1 for x_ in dist if x_ < -0.006)) if dist else (9.0, 0)
    def brush_z(t):                                                          # up-down strokes, each one a bit higher
        k = t / 1.3; base = 1.6 + 0.35 * math.floor(k); ph = k - math.floor(k)
        return base + 1.0 * (0.5 - 0.5 * math.cos(2 * math.pi * ph)), base
    def pose(f):
        t = f / 15.0
        P.reset(); hip = Vector((0.45, WALLY - 1.45, P.root_z)); P.root(R180, hip)
        bz, base = brush_z(t)
        tip = wall_pt(BX, bz, 0.027)                                         # brush face touching the wall
        sp = (bz - base) / 1.0                                              # 0 bottom of stroke .. 1 top
        HR = hip + Vector((0.12, 0.36, 0.08 + 0.32 * sp))                    # right hand: drives the pole up and down
        d0 = (tip - HR).normalized(); butt = HR - d0 * 0.3                   # pole passes through the right hand
        Lp = (tip - butt).length; d = (tip - butt).normalized()
        pole.location = (butt + tip) / 2; pole.rotation_euler = Z.rotation_difference(d).to_euler(); pole.scale = (1, 1, Lp / PL)
        brush.location = tip + Vector((0, 0.0, 0)); brush.rotation_euler = (0, 0, 0)
        lean_spine(P, Y, 6, -10)
        # hands on the pole: palms against the pole, fingers wrap around it
        for s_, kk in (('R', 0.3), ('L', 0.56 + 0.16 * sp)):
            on = butt + d * kk
            side = (d.cross(Z)).normalized() * (1 if s_ == 'R' else -1)
            nrm = (-Z + 0.0 * side); nrm = (nrm - nrm.dot(d) * d).normalized()            # palm faces the pole from below
            fdir = side.cross(d).normalized() if s_ == 'R' else -side.cross(d).normalized()
            off, g = 0.016, 0.6
            for _ in range(10):                             # measured: fingers wrap the pole without passing through it
                err = grip.place_hand(P, s_, on - nrm * (PR + off), fdir, nrm, hip + Vector((0.6 if s_ == 'R' else -0.6, -0.6, -0.4)), grip=g)
                mn, nin = hand_pole(s_)
                if os.environ.get('DBG'):
                    hv_, _ = grip._hand_verts(rig, body, s_); cen = sum(hv_, Vector()) / max(1, len(hv_)); print('HV', len(hv_), [round(x, 3) for x in cen], [round(x, 3) for x in grip.palm(P, s_)[0]])
                    pcn = grip.palm(P, s_)[0]; cc = pole.matrix_world.translation; dd = pole.matrix_world.to_3x3() @ Z; dd.normalize()
                    print('DBG', f, s_, round(err, 4), round(off, 4), round(g, 2), round(mn, 4), nin, 'palm-axis', round(((pcn - cc) - (pcn - cc).dot(dd) * dd).length, 4), 'on-axis', round(((on - cc) - (on - cc).dot(dd) * dd).length, 4))
                if mn < -0.003: off += min(0.01, -mn); continue
                if mn > 0.004 and err < 0.01: off -= min(0.01, mn - 0.001); continue
                break
        # painted patch grows up to the highest stroke so far
        hmax = max(1.5, max(brush_z(tt / 15.0)[0] for tt in range(0, f + 1))) + 0.05
        patch_me.clear_geometry(); bmp = bmesh.new(); n = 12; rows = []
        for z in (0.3, hmax):                                                # ragged brushed edge at the top
            rows.append([bmp.verts.new(wall_pt(BX - 0.22 + 0.44 * i / n, z + (0.06 * math.sin(i * 2.3) * (z > 0.5)), 0.005)) for i in range(n + 1)])
        for i in range(n): bmp.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
        bmp.to_mesh(patch_me); bmp.free()
    def qa_paint(f):
        out = {s_: tuple(round(x_, 4) for x_ in hand_pole(s_)) for s_ in ('R', 'L')}
        tip = brush.location; out['brush_wall'] = round(((tip.x) ** 2 + (tip.y - TC.y) ** 2) ** 0.5 - TR - 0.025, 4)
        return dict(f=f, **out)
    POSE = pose; QA = qa_paint
    cam.data.lens = 28
    lib.key(cam, 'location', [(0, (2.5, WALLY - 2.9, 1.35)), (63, (2.2, WALLY - 2.5, 1.5))])
    lib.key(tgt, 'location', [(0, (0.25, WALLY - 0.5, 2.0)), (63, (0.25, WALLY - 0.5, 2.4))])
if os.environ.get('QACAM'):
    q_ = [float(v) for v in os.environ['QACAM'].split(',')]
    for o in (cam, tgt):
        if o.animation_data: o.animation_data_clear()
    cam.location = q_[:3]; tgt.location = q_[3:6]; cam.data.lens = q_[6] if len(q_) > 6 else 50
if QA:
    bpy.app.handlers.frame_change_pre.append(lambda s, d=None: POSE(s.frame_current))
    if os.environ.get('QAONLY'):
        worst = []
        for f in range(0, int(os.environ.get('QAN', '60')), 3):
            sc.frame_set(f); q = QA(f); print('QA', q, flush=True)
        sys.exit(0)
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
