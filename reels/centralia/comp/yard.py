"""Backyard collapse (1981): a boy steps on the lawn, the ground gives way, he hangs on a root, his cousin pulls him out.
usage: blender -b --python yard.py -- SHOT OUTDIR F0 F1 [PCT SPP]
SHOT = fall  (0-3.1 s, 93 fr)   low camera at his feet, ground drops, camera follows into the hole
       hang  (3.1-5.7 s, 78 fr) looking down the smoking hole: he hangs on a root
       pull  (5.7-8.8 s, 93 fr) cousin grabs his wrist and pulls him out
       after (28.2-36 s, 234 fr) same yard today: empty, overgrown, smoke from the ground"""
import bpy, bmesh, sys, os, math, random, addon_utils
from mathutils import Vector, Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '../../../tools3d'))
import lib
A = lib.args(); SHOT = A[0]; OUT = A[1]; FR = [int(x) for x in A[2].split(',')] if ',' in A[2] else list(range(int(A[2]), int(A[3]) + 1)); F0, F1 = FR[0], FR[-1]; PCT = int(A[4]) if len(A) > 4 else 50; SPP = int(A[5]) if len(A) > 5 else 16
sc = lib.setup(PCT, SPP); random.seed(5)
AFTER = SHOT == 'after'
if AFTER: lib.world('farmland_overcast_4k.hdr', 0.9, 200)
else: lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 1.0, 120)
R = 0.62                     # hole radius (about 4 ft across)
DEEP = 14.0                  # visible shaft depth (the rest is darkness)

LAWN = lib.pbr('lawn', 'sparse_grass', 0.5, tint=(0.62, 0.86, 0.45) if not AFTER else (0.8, 0.75, 0.6))
SOIL = lib.pbr('soil', 'excavated_soil_wall', 0.8, tint=(0.8, 0.68, 0.56))
SOILD = lib.pbr('soild', 'excavated_soil_wall', 0.5, tint=(0.42, 0.36, 0.3))

# ---------- lawn with a hole ----------
ground = lib.box('ground', -20, 20, -20, 30, -0.35, 0.0, LAWN)
cutter = bpy.data.objects.new('hc', bpy.data.meshes.new('hc')); sc.collection.objects.link(cutter)
bpy.ops.mesh.primitive_cylinder_add(radius=R, depth=2, vertices=72, location=(0, 0, 0)); hc = bpy.context.object
if not AFTER: lib.cut(ground, hc)      # (years later the hole is filled in)
else: hc.hide_render = True
if not AFTER: hc.data.materials.append(SOIL); ground.modifiers['cut'].material_mode = 'TRANSFER'      # cut wall = soil, not grass
# the shaft (inside faces) + a far glow at the bottom
bpy.ops.mesh.primitive_cylinder_add(radius=R * 1.02, depth=DEEP, vertices=48, location=(0, 0, -DEEP / 2 - 0.3), end_fill_type='NOTHING'); shaft = bpy.context.object
shaft.data.materials.append(SOILD); shaft.hide_render = AFTER
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.flip_normals(); bpy.ops.object.mode_set(mode='OBJECT')
d = shaft.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('sh', 'CLOUDS'); tx.noise_scale = 0.25; d.texture = tx; d.strength = 0.12
sub = shaft.modifiers.new('s', 'SUBSURF'); sub.levels = sub.render_levels = 2; shaft.modifiers.move(1, 0)
if not AFTER:
    lib.flicker_light('deep', (0, 0, -DEEP), 900, 1300, 0.5, seed=1, strength=0.4, scale=6)
    lib.flicker_light('deep2', (0.2, -0.1, -DEEP * 0.6), 45, 1400, 0.4, seed=2, strength=0.4, scale=5)

if not AFTER and SHOT != 'pull':      # (in 'pull' the boy passes through this plane: it would blow him out)
    sk = bpy.data.lights.new('holesky', 'AREA'); sk.energy = 25; sk.size = 1.0; sk.color = (0.85, 0.9, 1.0)
    sko = bpy.data.objects.new('holesky', sk); sc.collection.objects.link(sko); sko.location = (0, 0, 0.05); sko.visible_camera = False; sko.visible_glossy = False
# ---------- grass blades (Poly Haven clump, instanced) ----------
def grass_col(name):
    bpy.ops.import_scene.gltf(filepath=f'{lib.PH}/models/{name}/{name}.gltf'); objs = list(bpy.context.selected_objects)
    # NOTE: the model file lays its clumps out in a ROW along X (offsets up to +-2.4 m before scaling). scatter() checks
    # every clump of the row against the hole, so no clump lands over it.
    col = bpy.data.collections.new(name); sc.collection.children.link(col); offs = []
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
        if o.type == 'MESH': offs.append(o.matrix_world.translation.x)
        for sl in getattr(o, 'material_slots', []):
            m = sl.material
            if m and m.use_nodes and not m.get('fx'):
                m['fx'] = 1; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
                a = f'{lib.PH}/models/{name}/textures/alpha_1k.png'
                if os.path.exists(a):
                    an = nt.nodes.new('ShaderNodeTexImage'); an.image = bpy.data.images.load(a); an.image.colorspace_settings.name = 'Non-Color'
                    src = next(n for n in nt.nodes if n.type == 'TEX_IMAGE' and n is not an)
                    if src.inputs[0].links: nt.links.new(src.inputs[0].links[0].from_socket, an.inputs[0])
                    nt.links.new(an.outputs[0], b.inputs['Alpha'])
                if AFTER:   # dry, yellowed
                    hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Hue'].default_value = 0.47; hs.inputs['Saturation'].default_value = 0.7; hs.inputs['Value'].default_value = 0.85
                    l = b.inputs['Base Color'].links
                    if l: nt.links.new(l[0].from_socket, hs.inputs['Color']); nt.links.new(hs.outputs[0], b.inputs['Base Color'])
    col['offs'] = offs
    bpy.context.view_layer.layer_collection.children[name].exclude = True
    return col


G1 = grass_col('grass_medium_01'); G2 = grass_col('grass_medium_02')
PIECE_GRASS = []


def scatter(n, x0, x1, y0, y1, smin, smax, hole_skip=True, parent=None, zs=(0.75, 1.0), cols=(G1, G2), keep=None):
    rr = R + {'hang': 0.35}.get(SHOT, 0.06)
    for k in range(n):
        x = random.uniform(x0, x1); y = random.uniform(y0, y1); col = random.choice(cols); s = random.uniform(smin, smax)
        if keep and not keep(x, y): continue
        for tries in range(10):      # turn the row until none of its clumps is over the hole
            rot = random.uniform(0, 6.28); ca, sa = math.cos(rot), math.sin(rot)
            pts = [(x + ca * o * s, y + sa * o * s) for o in col['offs']]
            if not hole_skip or all(px * px + py * py > rr * rr for px, py in pts): break
        else:
            continue
        inst = bpy.data.objects.new('gi', None); inst.instance_type = 'COLLECTION'; inst.instance_collection = col; sc.collection.objects.link(inst)
        inst.location = (x, y, 0); inst.rotation_euler[2] = rot; inst.scale = (s, s, s * random.uniform(*zs))
        if parent: inst.parent = parent; inst.matrix_parent_inverse = parent.matrix_world.inverted()


if AFTER:      # overgrown lot; clear patches at the smoking vents and the old foundation
    VENTS = ((1.5, 2.4), (-2.3, 5.6), (2.0, 7.2), (-1.0, 2.9), (0.9, 6.6))
    def clear(x, y):
        if any((x - vx) ** 2 + (y - vy) ** 2 < 0.95 ** 2 for vx, vy in VENTS): return False
        return not (-1.7 < x < 1.7 and 3.4 < y < 5.4)      # around the old front steps
    scatter(3600, -3.5, 3.5, -1.5, 9.5, 0.45, 0.95, False, zs=(0.8, 1.4), keep=clear)
    scatter(2200, -10, 10, 9.5, 20, 0.7, 1.3, False, keep=clear)
else:
    scatter(4200, -2.8, 2.8, -2.4, 3.5, 0.16, 0.24, zs=(0.6, 0.9))      # mown lawn near the camera
    scatter(4500, -9, 9, 3.5, 13, 0.22, 0.32, zs=(0.6, 0.9))

# ---------- background: house, fence, trees ----------
SID = lib.pbr('siding', 'weathered_plank_siding', 0.5, paint=(0.82, 0.8, 0.74))
ROOF = lib.pbr('roof', 'dark_planks', 0.5, tint=(0.25, 0.22, 0.21)); WIN = lib.flat('win', (0.04, 0.05, 0.06), 0.08); TRIM = lib.flat('trim', (0.86, 0.86, 0.83), 0.5)
if not AFTER:
    lib.house('home', -1.5, 13.5, 7.0, 7.0, 5.8, SID, ROOF, TRIM, WIN, 180)
    lib.house('home2', 8.5, 16.0, 6.5, 7.0, 5.6, lib.pbr('siding2', 'weathered_plank_siding', 0.5, paint=(0.45, 0.55, 0.65)), ROOF, TRIM, WIN, 180)
    FENCE = lib.pbr('fence', 'weathered_plank_siding', 1.0, tint=(0.7, 0.62, 0.5))
    for k in range(30):
        x = -9 + k * 0.6; lib.box('fp', x - 0.05, x + 0.05, 8.4, 8.45, 0, 1.2, FENCE)
    lib.box('fr', -9, 9, 8.36, 8.4, 0.85, 0.95, FENCE)
else:
    # house gone: only a few foundation stones and steps left
    STONE = lib.pbr('stone', 'rock_face_03', 0.8, tint=(0.55, 0.53, 0.5))
    CONC = lib.pbr('conc', 'rock_face_03', 1.2, tint=(0.62, 0.6, 0.57))
    for k, (y0, z1) in enumerate(((4.0, 0.2), (4.3, 0.4), (4.6, 0.6))):          # three front steps leading to nothing
        lib.box(f'step{k}', -0.65, 0.65, y0, 5.0, 0.0, z1, CONC, 0.015)
    RAIL = lib.pbr('rail', 'rusty_painted_metal', 1.0, tint=(0.35, 0.3, 0.27))      # a bent iron handrail, the house long gone
    for (x, y0, z0, y1, z1) in ((0.6, 4.0, 0.2, 4.0, 1.05), (0.6, 4.95, 0.6, 4.95, 1.4)):
        lib.box('post', x - 0.02, x + 0.02, y0 - 0.02, y0 + 0.02, z0, z1, RAIL)
    cu = bpy.data.curves.new('hr', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.02
    sp = cu.splines.new('POLY'); sp.points.add(2)
    for pt, co in zip(sp.points, ((0.6, 3.85, 0.98), (0.6, 4.95, 1.38), (0.66, 5.3, 1.25))): pt.co = (*co, 1)
    hr = bpy.data.objects.new('hr', cu); sc.collection.objects.link(hr); cu.materials.append(RAIL)
    for k in range(9): lib.box('fnd', -4.5 + k * 1.0, -3.6 + k * 1.0, 5.0, 5.3, 0.0, random.uniform(0.1, 0.25), STONE, 0.02)
for x, y, s in ((-7.5, 11, 1.4), (6.0, 10.0, 1.2), (12.5, 13, 1.5), (-12, 15, 1.6)):
    lib.gltf_inst('tree_small_02' if not AFTER else 'tree_small_02', (x, y, 0), random.uniform(0, 360), s)
if AFTER:
    lib.gltf('dead_tree_trunk', (3.2, 8.5, 0), 40, 1.0)
    for k in range(9): lib.gltf_inst('tree_small_02', (-14 + k * 3.5 + random.uniform(-1, 1), random.uniform(19, 26), 0), random.uniform(0, 360), random.uniform(1.4, 2.0))
    for k in range(10): lib.gltf_inst('shrub_01', (random.uniform(-6, 6), random.uniform(3, 10), 0), random.uniform(0, 360), random.uniform(0.7, 1.3))

sun = bpy.data.lights.new('sun', 'SUN'); sun.energy = 3.2 if not AFTER else 1.3; sun.angle = math.radians(2); sun.color = (1.0, 0.94, 0.86)
so = bpy.data.objects.new('sun', sun); sc.collection.objects.link(so); so.rotation_euler = (math.radians(55), 0, math.radians(-140))

# ---------- the pieces of lawn that drop ----------
PIECES = []


def build_pieces():
    rings = [0.0, 0.24, 0.45, R]; nsec = [1, 6, 9, 9]
    pts = {}
    def P(ri, si, ns):
        key = (ri, si % ns)
        if key not in pts:
            r = rings[ri]; a = (si % ns) / ns * 2 * math.pi + ri * 0.4
            if 0 < ri < len(rings) - 1: r += random.uniform(-0.04, 0.04); a += random.uniform(-0.12, 0.12)
            pts[key] = Vector((r * math.cos(a), r * math.sin(a), 0))
        return pts[key]
    cells = []
    for ri in range(1, len(rings)):
        ns = nsec[ri]
        for si in range(ns):
            outer = [P(ri, si, ns)]
            # arc points between outer corners
            a0 = math.atan2(P(ri, si, ns).y, P(ri, si, ns).x); a1 = math.atan2(P(ri, si + 1, ns).y, P(ri, si + 1, ns).x)
            if a1 < a0: a1 += 2 * math.pi
            for k in range(1, 4):
                aa = a0 + (a1 - a0) * k / 4; rr = rings[ri] if ri == len(rings) - 1 else (P(ri, si, ns).length + P(ri, si + 1, ns).length) / 2
                outer.append(Vector((rr * math.cos(aa), rr * math.sin(aa), 0)))
            outer.append(P(ri, si + 1, ns))
            if ri == 1:
                inner = [Vector((0, 0, 0))]
            else:
                pn = nsec[ri - 1]
                # inner boundary: the previous ring between the same angles
                inner = []
                for k in range(4, -1, -1):
                    aa = a0 + (a1 - a0) * k / 4; rr = rings[ri - 1]
                    inner.append(Vector((rr * math.cos(aa), rr * math.sin(aa), 0)))
            cells.append(outer + inner)
    for i, poly in enumerate(cells):
        me = bpy.data.meshes.new(f'pc{i}'); bm = bmesh.new(); th = random.uniform(0.22, 0.34)
        top = [bm.verts.new(p) for p in poly]; bot = [bm.verts.new(p + Vector((0, 0, -th))) for p in poly]
        ft = bm.faces.new(top); bm.faces.new(list(reversed(bot)))
        for k in range(len(poly)):
            f = bm.faces.new((top[k], top[(k + 1) % len(poly)], bot[(k + 1) % len(poly)], bot[k])); f.material_index = 1
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        uv = bm.loops.layers.uv.new()
        for f in bm.faces:
            for l in f.loops: l[uv].uv = (l.vert.co.x, l.vert.co.y)
        bm.to_mesh(me); bm.free()
        c = sum(poly, Vector()) / len(poly)
        o = bpy.data.objects.new(f'pc{i}', me); sc.collection.objects.link(o)
        me.materials.append(LAWN_UV); me.materials.append(SOIL)
        # origin at the centroid so it tumbles around itself
        me.transform(Matrix.Translation(-c)); o.location = c
        PIECES.append(o)


LAWN_UV = lib.pbr('lawnuv', 'sparse_grass', 0.5, tint=(0.62, 0.86, 0.45), box=False)
if SHOT == 'fall':
    build_pieces()
    for p in PIECES:   # grass rides on the pieces
        bb = [p.matrix_world @ v.co for v in p.data.vertices]
        xs = [v.x for v in bb]; ys = [v.y for v in bb]
        from mathutils.geometry import intersect_point_tri_2d
        poly = [Vector((v.x, v.y)) for v in bb if abs(v.z) < 1e-4]
        def inside(x, y, poly=poly, c=p.location):
            q = Vector((x, y)); n = len(poly)
            return any(intersect_point_tri_2d(q, Vector((c.x, c.y)), poly[k], poly[(k + 1) % n]) for k in range(n))
        scatter(70, min(xs), max(xs), min(ys), max(ys), 0.16, 0.24, False, parent=p, zs=(0.6, 0.9), keep=inside)

# ---------- smoke from the hole ----------
SMOKE = []
if not AFTER:
    SMOKE.append(lib.volume('holesmoke', (0, 0, -6.5), (1.3, 1.3, 13.0), 'smoke', dens=1.4, speed=1.4, scale=2.2, seed=3, smoke_col=(0.42, 0.4, 0.38)))
    SMOKE.append(lib.volume('plume', (0.15, 0.2, 1.6), (2.4, 2.4, 3.4), 'smoke', dens=0.35, speed=1.0, scale=1.4, seed=7, smoke_col=(0.55, 0.53, 0.5)))
else:
    for i, (x, y) in enumerate(VENTS):
        SMOKE.append(lib.volume(f'vent{i}', (x, y, 1.6), (2.6, 2.6, 3.4), 'smoke', dens=0.8, speed=0.5, scale=1.8, seed=11 + i, smoke_col=(0.66, 0.64, 0.62), stretch=2.0, edge=0.42))
    # cracked, scorched ground at the vents
    BURN = lib.pbr('burn', 'burned_ground_01', 0.7, tint=(0.42, 0.4, 0.37))
    for (x, y) in VENTS:
        bpy.ops.mesh.primitive_circle_add(radius=0.7, fill_type='NGON', location=(x, y, 0.004)); c = bpy.context.object; c.data.materials.append(BURN)
        c.scale = (1.3, 0.8, 1); c.rotation_euler[2] = random.uniform(0, 3)

# ---------- people (MakeHuman, CC0) ----------
def make_kid(name, age, height, skin, shirt, pants, shoes, hair):
    addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    info = HumanService._create_default_human_info_dict()
    info['phenotype'].update(gender=1.0, age=age, muscle=0.5, weight=0.45, height=height, proportions=0.5, race=dict(asian=0.0, caucasian=1.0, african=0.0))
    info.update(skin_mhmat=skin, skin_material_type='ENHANCED_SSS', eyes='high-poly/high-poly.mhclo', eyebrows='eyebrow010/eyebrow010.mhclo',
                eyelashes='eyelashes01/eyelashes01.mhclo', hair=hair, clothes=[c for c in (shirt, pants, shoes) if c], rig='default', alternative_materials={}, name=name, targets=[])
    st = HumanService.get_default_deserialization_settings(); st['subdiv_levels'] = 1
    before = set(bpy.data.objects)
    base = HumanService.deserialize_from_dict(info, st)
    rig = base.parent if base.parent and base.parent.type == 'ARMATURE' else next(o for o in bpy.data.objects if o.type == 'ARMATURE' and o not in before)
    return rig


if not AFTER:
    import mocap
    BOY = make_kid('boy', 0.19, 0.3, 'young_caucasian_male/young_caucasian_male.mhmat', None,
                   'male_casualsuit06/male_casualsuit06.mhclo', 'shoes02/shoes02.mhclo', 'short04/short04.mhclo')
    PB = mocap.Poser(BOY)
    if SHOT == 'pull':
        COUS = make_kid('cousin', 0.24, 0.55, 'young_caucasian_male2/young_caucasian_male2.mhmat', None,
                        'male_casualsuit03/male_casualsuit03.mhclo', 'shoes01/shoes01.mhclo', 'short02/short02.mhclo')
        PC = mocap.Poser(COUS)

FOOT_Z = None


def boy_pose(hips, lf, rf, arms='down', lean=0.0, t=0.0, grip=0.0, hand_tg=None):
    """hips: world pos of the root bone head; lf/rf: ankle targets; arms: 'down' | 'up' (falling) | 'hang' (hand targets)"""
    P = PB; P.reset(); P.upd()
    rot = Matrix.Rotation(math.radians(lean), 3, 'X')
    P.root(rot, Vector(hips))
    for i, b in enumerate(['spine05', 'spine04', 'spine03', 'spine02', 'spine01']):
        pass
    P.ik_leg('L', lf, Vector(lf) + Vector((0, -1.0, 0.4)))
    P.ik_leg('R', rf, Vector(rf) + Vector((0, -1.0, 0.4)))
    P.aim('foot.L', (0, -1, -0.1)); P.aim('foot.R', (0, -1, -0.1))
    if arms == 'down':
        for s, sd in (('L', 1), ('R', -1)):
            sw = math.sin(t) * 0.25 * sd
            P.aim(f'upperarm01.{s}', (0.18 * sd, sw, -1)); P.aim(f'upperarm02.{s}', (0.18 * sd, sw, -1))
            P.aim(f'lowerarm01.{s}', (0.12 * sd, -0.25 + sw, -1)); P.aim(f'lowerarm02.{s}', (0.12 * sd, -0.25 + sw, -1)); P.aim(f'wrist.{s}', (0.1 * sd, -0.2, -1))
        P.grip('L', 0.35); P.grip('R', 0.35)
    elif arms == 'up':
        for s, sd in (('L', 1), ('R', -1)):
            P.aim(f'upperarm01.{s}', (0.55 * sd, -0.2, 0.8)); P.aim(f'upperarm02.{s}', (0.55 * sd, -0.2, 0.8))
            P.aim(f'lowerarm01.{s}', (0.3 * sd, -0.3, 1)); P.aim(f'lowerarm02.{s}', (0.3 * sd, -0.3, 1)); P.aim(f'wrist.{s}', (0.2 * sd, -0.2, 1))
        P.grip('L', 0.2); P.grip('R', 0.2)
    else:
        for s, sd in (('L', 1), ('R', -1)):
            tg = hand_tg[s]
            if tg is None: continue
            P.ik_arm(s, tg, Vector(hips) + Vector((sd * 0.6, 0.5, 0)))
            P.aim(f'wrist.{s}', (0, 0, 1)); P.grip(s, grip)
    P.aim('neck01', (0, -0.15, 1)); P.aim('head', (0, -0.1 if arms != 'hang' else 0.25, 1))


def key_boy(f): PB.key(f)


# rest measurements
if not AFTER:
    bpy.context.view_layer.update()
    rb = BOY.data.bones
    HIPZ = rb['root'].head_local.z; ANK = rb['foot.L'].head_local.z; FX = abs(rb['foot.L'].head_local.x); LEGL = PB.leg
    ARM = (rb['upperarm01.L'].head_local - rb['wrist.L'].head_local).length
    SH = rb['upperarm01.L'].head_local.z - HIPZ
    print('BOY', HIPZ, ANK, FX, LEGL, ARM, SH)

# ---------- root on the shaft wall ----------
ROOTZ = -1.15
if not AFTER:
    GRIP = {'L': Vector((-0.12, R * 0.55, ROOTZ - 0.05)), 'R': Vector((0.12, R * 0.5, ROOTZ - 0.07))}
    # a thicker, plainly visible root bar under the hands (the scanned root is thin)
    RT = lib.pbr('rootbark', 'bark_brown_02', 2.0, tint=(0.55, 0.42, 0.32))
    cu = bpy.data.curves.new('rootc', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.022; cu.bevel_resolution = 3
    spl = cu.splines.new('BEZIER'); spl.bezier_points.add(3)
    for bp, co in zip(spl.bezier_points, ((-0.35, R * 1.05, ROOTZ + 0.12), (-0.15, R * 0.6, ROOTZ - 0.02), (0.15, R * 0.45, ROOTZ - 0.08), (0.42, R * 0.2, ROOTZ - 0.3))):
        bp.co = co; bp.handle_left_type = bp.handle_right_type = 'AUTO'
    spl.bezier_points[0].radius = 1.3; spl.bezier_points[3].radius = 0.4
    rc = bpy.data.objects.new('rootc', cu); sc.collection.objects.link(rc); cu.materials.append(RT)
    # thin rootlets hanging off the main root and out of the wall
    for k in range(9):
        c2 = bpy.data.curves.new(f'rl{k}', 'CURVE'); c2.dimensions = '3D'; c2.bevel_depth = random.uniform(0.003, 0.007); c2.bevel_resolution = 1
        sp2 = c2.splines.new('NURBS'); u = random.uniform(0.0, 0.8)
        p0 = Vector((-0.35 + 0.75 * u, R * (1.0 - 0.8 * u), ROOTZ + 0.1 - 0.35 * u))
        pts = [p0 + Vector((random.uniform(-0.03, 0.03) * j, random.uniform(-0.03, 0.02) * j, -0.06 * j - random.uniform(0, 0.03) * j)) for j in range(5)]
        sp2.points.add(len(pts) - 1)
        for pt, co in zip(sp2.points, pts): pt.co = (*co, 1)
        sp2.use_endpoint_u = True; sp2.order_u = 3
        o2 = bpy.data.objects.new(f'rl{k}', c2); sc.collection.objects.link(o2); c2.materials.append(RT)

# ---------- animation per shot ----------
cam, tgt = lib.camera(30)
cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 2.8
G = 9.8


def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def lerpv(a, b, u): return Vector(a).lerp(Vector(b), u)


def campath(keys):
    for f in range(keys[0][0], keys[-1][0] + 1):
        for (fa, pa, ta, la), (fb, pb_, tb, lb) in zip(keys, keys[1:]):
            if fa <= f <= fb:
                u = ease((f - fa) / max(1, fb - fa)); cam.location = lerpv(pa, pb_, u); tgt.location = lerpv(ta, tb, u); cam.data.lens = la + (lb - la) * u
                cam.keyframe_insert('location', frame=f); tgt.keyframe_insert('location', frame=f); cam.data.keyframe_insert('lens', frame=f); break


def bump(frames, amp, f0, dur, scale=2.0):
    """impact shake on delta_rotation, decaying"""
    for f in range(f0, f0 + dur):
        k = (1 - (f - f0) / dur) ** 2
        cam.delta_rotation_euler = (amp * k * math.sin(f * 2.3), amp * k * math.sin(f * 3.1 + 1), amp * 0.5 * k * math.sin(f * 1.7))
        cam.keyframe_insert('delta_rotation_euler', frame=f)
    cam.delta_rotation_euler = (0, 0, 0); cam.keyframe_insert('delta_rotation_euler', frame=f0 + dur); cam.keyframe_insert('delta_rotation_euler', frame=f0 - 1)


if SHOT == 'fall':
    # boy walks toward -y; right foot lands near the hole centre at f14, cracks f14-26, drop at f27
    bpy.context.view_layer.objects.active = BOY; bpy.ops.object.mode_set(mode='POSE')
    LF = Vector((-FX, 0.42, ANK)); RF0 = Vector((FX, 0.62, ANK)); RF1 = Vector((FX * 0.6, -0.02, ANK))
    TDROP = 27
    for f in range(0, 93):
        if f <= 14:
            u = f / 14; rf = RF0.lerp(RF1, ease(u)); rf.z = ANK + math.sin(u * math.pi) * 0.09
            hips = Vector((0, 0.62 - 0.36 * ease(u), HIPZ - 0.02 + 0.015 * math.sin(u * math.pi)))
            boy_pose(hips, LF, rf, 'down', lean=-3, t=u * 2.2)
        elif f < TDROP:
            hips = Vector((0, 0.26, HIPZ - 0.02)); boy_pose(hips, LF, RF1, 'down', lean=-3, t=2.2)
        else:
            HANG = Vector((0, R * 0.42 - 0.12, ROOTZ - ARM - SH + 0.12))
            z0 = HIPZ - 0.02; tc = math.sqrt(2 * (z0 - HANG.z) / G); FC = TDROP + int(round(tc * 30))
            if f < FC:
                t = (f - TDROP) / 30; u = t / tc
                hips = Vector((0, 0.26 + (HANG.y - 0.26) * u, z0 - 0.5 * G * t * t))
                if u < 0.6: boy_pose(hips, hips + Vector((-FX, 0.05, -LEGL * 0.92)), hips + Vector((FX, -0.12, -LEGL * 0.85)), 'up', lean=-8)
                else:     # reaching for the root
                    k = (u - 0.6) / 0.4
                    tg = {sd: (hips + Vector((0.15 if sd == 'R' else -0.15, 0.1, SH + ARM + 0.05))).lerp(GRIP[sd], k) for sd in 'LR'}
                    boy_pose(hips, hips + Vector((-FX, 0.0, -LEGL * 0.9)), hips + Vector((FX, -0.1, -LEGL * 0.86)), 'hang', lean=4, grip=0.3 + 0.7 * k * k, hand_tg=tg)
            else:
                t = (f - FC) / 30; b = -0.06 * math.exp(-t * 6) * math.cos(t * 18)       # catch jolt, damped
                hips = HANG + Vector((0.02 * math.sin(t * 2.1), 0, b)); kick = math.sin(t * 5.0) * 0.12 * min(1, t * 2)
                boy_pose(hips, hips + Vector((-FX, -0.1 + kick, -LEGL * 0.9)), hips + Vector((FX, -0.1 - kick, -LEGL * 0.88)), 'hang', lean=8, grip=1.0, hand_tg=GRIP)
        key_boy(f)
    bpy.ops.object.mode_set(mode='OBJECT')
    # pieces: settle a little (cracks open) then drop with gravity, tumbling
    for i, p in enumerate(PIECES):
        c0 = p.location.copy(); r = c0.length
        p.rotation_mode = 'XYZ'; p.keyframe_insert('location', frame=0); p.keyframe_insert('rotation_euler', frame=0)
        s0 = 14 + int(r * 10) + random.randint(0, 3)
        p.location = c0 + Vector((0, 0, -random.uniform(0.02, 0.05))); p.rotation_euler = (random.uniform(-0.07, 0.07), random.uniform(-0.07, 0.07), 0)
        p.keyframe_insert('location', frame=s0); p.keyframe_insert('rotation_euler', frame=s0)
        td = TDROP - 3 + int(r * 6) + random.randint(0, 2)
        p.keyframe_insert('location', frame=td); p.keyframe_insert('rotation_euler', frame=td)
        tilt = (random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-0.5, 0.5))
        for f in range(td + 1, 93, 2):
            t = (f - td) / 30
            p.location = c0 + Vector((-c0.x * 0.25 * t, -c0.y * 0.25 * t, -0.02 - 0.5 * G * t * t)); p.rotation_euler = tuple(a * t * 2.5 for a in tilt)
            p.keyframe_insert('location', frame=f); p.keyframe_insert('rotation_euler', frame=f)
            if p.location.z < -2.2 and p.scale.x > 0.5:      # gone into the dark: hide (scale also hides its grass)
                p.keyframe_insert('scale', frame=f); p.scale = (0.001,) * 3; p.keyframe_insert('scale', frame=f + 1)
                for ob in [p] + list(p.children_recursive):      # really gone (scaled grass instances still rendered specks)
                    ob.hide_render = False; ob.keyframe_insert('hide_render', frame=f); ob.hide_render = True; ob.keyframe_insert('hide_render', frame=f + 1)
                break
    # dust puff from the cracks, then the smoke column comes up
    dust = lib.volume('dust', (0, 0.0, 0.3), (1.6, 1.6, 0.6), 'smoke', dens=0.0, speed=0.6, scale=3.0, seed=21, smoke_col=(0.66, 0.6, 0.52))
    pv = [n for n in dust.data.materials[0].node_tree.nodes if n.type == 'MATH' and n.operation == 'MULTIPLY'][-1]
    pv.inputs[1].default_value = 0.0; pv.inputs[1].keyframe_insert('default_value', frame=24)
    pv.inputs[1].default_value = 0.7; pv.inputs[1].keyframe_insert('default_value', frame=32)
    pv.inputs[1].default_value = 0.5; pv.inputs[1].keyframe_insert('default_value', frame=70)
    for s_ in SMOKE:
        m = [n for n in s_.data.materials[0].node_tree.nodes if n.type == 'MATH' and n.operation == 'MULTIPLY'][-1]
        v = m.inputs[1].default_value; m.inputs[1].default_value = 0.0; m.inputs[1].keyframe_insert('default_value', frame=26)
        m.inputs[1].default_value = v; m.inputs[1].keyframe_insert('default_value', frame=50)
    # camera: low at his feet, then rises and tilts to look down the hole
    campath([(0, (0.95, -0.85, 0.36), (0.05, 0.15, 0.26), 35), (26, (0.85, -0.75, 0.36), (0.05, 0.05, 0.22), 35),
             (50, (0.55, -0.6, 0.85), (0.0, 0.15, -0.9), 26), (92, (0.35, -0.5, 1.05), (0.0, 0.15, -1.35), 24)])
    bump(None, 0.05, TDROP, 22)
    lib.shake(cam, 0.004, 10)
    sc.frame_start, sc.frame_end = 0, 92

elif SHOT in ('hang', 'pull'):
    bpy.context.view_layer.objects.active = BOY; bpy.ops.object.mode_set(mode='POSE')
    for p in PIECES: p.hide_render = True
    n = 78 if SHOT == 'hang' else 93
    if SHOT == 'pull':
        bpy.context.view_layer.objects.active = COUS; bpy.ops.object.mode_set(mode='POSE')
    for f in range(n):
        t = f / 30
        if SHOT == 'hang':
            sw = math.sin(t * 2.1) * 0.03
            hips = Vector((sw, R * 0.42 - 0.12, ROOTZ - ARM - SH + 0.12 + 0.01 * math.sin(t * 4)))
            kick = math.sin(t * 5.0) * 0.12
            boy_pose(hips, hips + Vector((-FX, -0.1 + kick, -LEGL * 0.9)), hips + Vector((FX, -0.1 - kick, -LEGL * 0.88)), 'hang', lean=8, grip=1.0, hand_tg=GRIP)
            key_boy(f)
        else:
            # Boy has hauled himself up the root (left hand on it), right hand reaching up. Cousin lies flat at the rim and
            # reaches down with both hands. Hands meet at G (f18), grip settles (f18-24), then the pull f24-88.
            reach = ease(t / 0.6); up = ease((t - 0.8) / 2.13); climb = ease(t / 0.6)
            G0 = Vector((0.1, R - 0.12, -0.25)); G1 = Vector((0.1, R - 0.1, 0.1)); Gp = G0.lerp(G1, up)
            sag = 0.03 * math.exp(-max(0, t - 0.6) * 8) * math.sin(max(0, t - 0.6) * 20)          # small load jolt on contact
            Gp = Gp + Vector((0, 0, -sag))
            base = Vector((0.0, 0.22, -1.15)).lerp(Vector((0.0, 0.3, -0.85)), climb)                 # hauls himself up the root
            hips = base.lerp(Gp - Vector((0.0, 0.16, ARM * 0.8 + SH)), up)
            tgR = (hips + Vector((0.12, 0.05, SH + 0.25))).lerp(Gp, reach)
            tgL = GRIP['L'] if up < 0.08 else Gp + Vector((-0.11, 0.0, -0.06))
            kick = math.sin(t * 6.0) * 0.1 * (1 - up)
            boy_pose(hips, hips + Vector((-FX, 0.05 + kick, -LEGL * 0.88)), hips + Vector((FX, 0.1 - kick, -LEGL * 0.8)), 'hang', lean=12 - 10 * up, grip=1.0, hand_tg={'L': tgL, 'R': tgR})
            key_boy(f)
            # cousin: prone on the far rim (+y), head toward the hole, slides back while pulling
            PC.reset(); PC.upd()
            ch = Vector((0.1, R + 0.5 + 0.35 * up, 0.13))
            PC.root(Matrix.Rotation(math.radians(90), 3, 'X') @ Matrix.Rotation(math.radians(-6 * up), 3, 'X'), ch)
            PC.ik_leg('L', ch + Vector((-0.12, 0.85, -0.04)), ch + Vector((-0.1, 0.4, -1)))
            PC.ik_leg('R', ch + Vector((0.14, 0.82, -0.04)), ch + Vector((0.1, 0.4, -1)))
            PC.aim('foot.L', (0, 0.4, -1)); PC.aim('foot.R', (0, 0.4, -1))
            hand_in = ease(t / 0.6)
            rest = {'R': Vector((0.3, R + 0.3, 0.05)), 'L': Vector((-0.1, R + 0.3, 0.05))}
            for sd, off in (('R', Vector((0.04, 0.03, 0.05))), ('L', Vector((-0.07, 0.03, 0.02)))):
                tgt_ = rest[sd].lerp(Gp + off, hand_in)
                PC.ik_arm(sd, tgt_, ch + Vector((0.7 if sd == 'R' else -0.7, 0.0, 0.4))); PC.aim(f'wrist.{sd}', (0, -0.3, -1)); PC.grip(sd, 0.25 + 0.7 * ease((t - 0.5) / 0.25))
            PC.aim('neck01', (0, -0.8, 0.2)); PC.aim('head', (0, -0.6, -0.6))
            PC.key(f)
    bpy.ops.object.mode_set(mode='OBJECT')
    if SHOT == 'hang':
        campath([(0, (0.12, -0.36, 0.55), (0.0, 0.22, -1.25), 28), (77, (0.1, -0.3, 0.05), (0.0, 0.24, -1.2), 28)])
    else:
        campath([(0, (1.35, -0.55, 0.85), (0.1, 0.45, -0.35), 26), (92, (1.45, -0.7, 1.05), (0.1, 0.55, 0.05), 26)])
    lib.shake(cam, 0.003, 12)
    sc.frame_start, sc.frame_end = 0, n - 1

elif SHOT == 'after':
    campath([(0, (0.5, -2.6, 1.35), (0.0, 4.6, 0.55), 30), (233, (0.35, -0.8, 1.2), (0.0, 4.6, 0.5), 32)])      # eye level, looking over the empty lot
    cam.data.dof.aperture_fstop = 4.0
    lib.shake(cam, 0.002, 25)
    sc.frame_start, sc.frame_end = 0, 233

if OUT.endswith('.blend'):
    bpy.ops.wm.save_as_mainfile(filepath=OUT); sys.exit(0)
os.makedirs(OUT, exist_ok=True)
for f in FR:
    p = f'{OUT}/f_{f:04d}.jpg'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
