"""Northwest Angle 3D: a red pickup on a gravel road through boreal pine forest (Manitoba / Angle roads).
Shots: h1 wheel close-up, h2 'CANADA' sign pass, b1 border check-in booth push-in, e1 golden-hour lakeside drive home.
blender -b --python comp/scene.py -- SHOT OUTDIR PCT SPP F0 F1 [step]      (builds + renders in one process; no .blend saved)"""
import bpy, json, math, os, random, sys
from mathutils import Vector, Matrix, Euler
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PH = os.path.join(R, '..', '..', '.toolchain', 'ph'); FONT = os.path.join(R, '..', '..', '.toolchain', 'fonts', 'Oswald.ttf')
KYB = os.path.join(R, '..', 'kybend')
argv = sys.argv[sys.argv.index('--') + 1:]
SHOT, OUT, PCT, SPP, F0, F1 = argv[0], argv[1], int(argv[2]), int(argv[3]), int(argv[4]), int(argv[5]); STEP = int(argv[6]) if len(argv) > 6 else 1
random.seed(12)
FPS = 24; V = 15.0 / FPS
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 4; sc.cycles.transparent_max_bounces = 8; sc.cycles.adaptive_threshold = 0.03
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = PCT
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
sc.render.image_settings.file_format = 'PNG'; sc.cycles.use_persistent_data = True

def img(path, nc=False):
    i = bpy.data.images.load(path, check_existing=True)
    if nc: i.colorspace_settings.name = 'Non-Color'
    return i
def pbr(name, d, scale, coord='Object'):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1 / scale,) * 3
    nt.links.new(tc.outputs[coord], mp.inputs[0])
    def t(f, nc=False):
        n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(f'{d}/{f}', nc); nt.links.new(mp.outputs[0], n.inputs[0]); return n
    dif = t('Diffuse.jpg'); nt.links.new(dif.outputs[0], b.inputs['Base Color'])
    nt.links.new(t('Rough.jpg', True).outputs[0], b.inputs['Roughness'])
    nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t('nor_gl.jpg', True).outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], b.inputs['Normal'])
    return m, nt, b, dif, tc
def gltf(name):
    lite = os.path.join(R, 'work', f'lite_{name}.blend')
    if os.path.exists(lite):                                  # pre-decimated copy (the full glTF needs too much RAM)
        with bpy.data.libraries.load(lite) as (src_, dst_): dst_.objects = [n for n in src_.objects]
        objs = [o for o in dst_.objects if o]
        for o in objs: sc.collection.objects.link(o)
    else:
        bpy.ops.import_scene.gltf(filepath=f'{PH}/models/{name}/{name}.gltf'); objs = list(bpy.context.selected_objects)
    col = bpy.data.collections.new(name); sc.collection.children.link(col)
    for o in objs:
        for c in list(o.users_collection): c.objects.unlink(o)
        col.objects.link(o)
    bpy.context.view_layer.layer_collection.children[name].exclude = True
    a = f'{PH}/models/{name}/textures/alpha_1k.png'
    for o in objs:
        for s in getattr(o, 'material_slots', []):
            m = s.material
            if not m or not m.use_nodes or m.get('fix'): continue
            m['fix'] = 1; nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if not b: continue
            if os.path.exists(a) and not b.inputs['Alpha'].links:
                an = nt.nodes.new('ShaderNodeTexImage'); an.image = img(a, True)
                src = next(n for n in nt.nodes if n.type == 'TEX_IMAGE' and n is not an)
                if src.inputs[0].links: nt.links.new(src.inputs[0].links[0].from_socket, an.inputs[0])
                nt.links.new(an.outputs[0], b.inputs['Alpha'])
            if any(k in m.name for k in ('twig', 'fern', 'grass')):           # light through needles / leaves
                b.inputs['Subsurface Weight'].default_value = 0.0
                tr = nt.nodes.new('ShaderNodeBsdfTranslucent'); mx = nt.nodes.new('ShaderNodeMixShader'); mx.inputs[0].default_value = 0.3
                out_ = b.outputs[0].links[0].to_socket
                if b.inputs['Base Color'].links: nt.links.new(b.inputs['Base Color'].links[0].from_socket, tr.inputs['Color'])
                nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
                if b.inputs['Alpha'].links:
                    tp = nt.nodes.new('ShaderNodeBsdfTransparent'); m2 = nt.nodes.new('ShaderNodeMixShader')
                    nt.links.new(b.inputs['Alpha'].links[0].from_socket, m2.inputs[0]); nt.links.new(tp.outputs[0], m2.inputs[1]); nt.links.new(mx.outputs[0], m2.inputs[2]); nt.links.new(m2.outputs[0], out_)
                else: nt.links.new(mx.outputs[0], out_)
    return col
def colsize(col):
    zs = [(o.matrix_world @ Vector(c)).z for o in col.objects if o.type == 'MESH' for c in o.bound_box]; return max(zs) - min(zs)

# ------------------------------------------------------------------ light
GOLD = SHOT == 'e1'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; wn = w.node_tree
env = wn.nodes.new('ShaderNodeTexEnvironment')
env.image = img(f'{PH}/hdri/' + ('evening_road_01_puresky_2k.hdr' if GOLD else 'kloofendal_48d_partly_cloudy_puresky_2k.hdr'))
wm = wn.nodes.new('ShaderNodeMapping'); wt = wn.nodes.new('ShaderNodeTexCoord'); wn.links.new(wt.outputs['Generated'], wm.inputs[0]); wn.links.new(wm.outputs[0], env.inputs[0])
wm.inputs['Rotation'].default_value[2] = math.radians(200 if GOLD else 60)
wn.links.new(env.outputs[0], wn.nodes['Background'].inputs[0]); wn.nodes['Background'].inputs[1].default_value = 0.4 if GOLD else 0.9
if GOLD:
    mixw = wn.nodes.new('ShaderNodeMix'); mixw.data_type = 'RGBA'; mixw.blend_type = 'MULTIPLY'; mixw.inputs['Factor'].default_value = 1.0
    wn.links.new(env.outputs[0], mixw.inputs[6]); mixw.inputs[7].default_value = (1.0, 0.62, 0.38, 1); wn.links.new(mixw.outputs[2], wn.nodes['Background'].inputs[0])
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
if GOLD:
    sc.view_settings.exposure = 0.7
    sun.data.energy = 7.0; sun.data.color = (1.0, 0.6, 0.3); sun.rotation_euler = Euler((math.radians(74), 0, math.radians(180 - 215)))
else:
    sun.data.energy = 4.0; sun.data.color = (1.0, 0.93, 0.84); sun.rotation_euler = Euler((math.radians(52), 0, math.radians(180 - 215)))
sun.data.angle = math.radians(1.0)

# ------------------------------------------------------------------ road centreline (gentle curves), s = metres along the road (north = +s)
SS = [i * 1.0 for i in range(-420, 640)]
def cx(s): return 14 * math.sin(s / 110) + 6 * math.sin(s / 43 + 1)
P = [Vector((cx(s), s, 0)) for s in SS]
def at(s):
    i = max(0, min(len(SS) - 2, int(math.floor(s - SS[0])))); u = (s - SS[i]) - 0
    p = P[i].lerp(P[i + 1], u); t = (P[i + 1] - P[i]).normalized(); return p, t
def right(t): return Vector((t.y, -t.x, 0))
HW = 3.4
SIGN_S, BOOTH_S, LAKE_S1 = 260.0, 420.0, -110.0                 # lake on the right side south of LAKE_S1 (ending shot)
def lake_dist(x, y):                                          # signed distance into the lake (>0 = water)
    if y > LAKE_S1 + 40: return -1e9
    p, t = at(y); return (x - p.x) - (13 + 5 * math.sin(y / 37)) - max(0, (y - LAKE_S1)) * 0.6

# ground (forest floor, darker under trees) + lake bed
bpy.ops.mesh.primitive_plane_add(size=1400, location=(0, 100, 0)); ground = bpy.context.object
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=120); bpy.ops.object.mode_set(mode='OBJECT')
for v in ground.data.vertices:                                # ditches beside the road, lake basin
    x, y = v.co.x, v.co.y + 100; p, t = at(max(SS[0], min(SS[-1] - 1, y))); d = abs(x - p.x)
    z = 0.0
    pass
    ld = lake_dist(x, y)
    if ld > -6: z = min(z, -0.08 * (ld + 6))
    z += 0.25 * math.sin(x / 23) * math.sin(y / 31) * min(1, max(0, (d - 12) / 20))
    v.co.z = max(z, -1.6)
FG, fnt, fb, fdif, ftc = pbr('forest', f'{PH}/tex/forest_ground_04', 3.0)
nz = fnt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.08; fnt.links.new(ftc.outputs['Object'], nz.inputs[0])
lv = pbr('leaves', f'{PH}/tex/forest_leaves_02', 2.5)
mixc = fnt.nodes.new('ShaderNodeMix'); mixc.data_type = 'RGBA'; fnt.links.new(nz.outputs['Fac'], mixc.inputs['Factor'])
fnt.links.new(fdif.outputs[0], mixc.inputs[6]); mixc.inputs[7].default_value = (0.055, 0.075, 0.03, 1); fnt.links.new(mixc.outputs[2], fb.inputs['Base Color'])
ground.data.materials.append(FG)
# road: gravel road strip with a slight crown, gravel shoulders
GR, gnt, gb, gdif, gtc = pbr('gravelroad', f'{PH}/tex/gravel_road', 4.0)
verts, faces = [], []
ACROSS = [-1.7, -1.25, -1.0, -0.5, 0.0, 0.5, 1.0, 1.25, 1.7]
for s in SS:
    p, t = at(s); r = right(t)
    for f in ACROSS:
        z = 0.06 * (1 - min(1, abs(f)) ** 2) + (0.03 if abs(f) <= 1 else (0.012 if abs(f) < 1.5 else -0.02))
        verts.append(p + r * (f * HW) + Vector((0, 0, z)))
n = len(ACROSS)
for j in range(len(SS) - 1):
    for c in range(n - 1): faces.append((j * n + c, j * n + c + 1, (j + 1) * n + c + 1, (j + 1) * n + c))
hs = gnt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Saturation'].default_value = 0.45; hs.inputs['Value'].default_value = 0.5
gnt.links.new(gdif.outputs[0], hs.inputs['Color']); gnt.links.new(hs.outputs[0], gb.inputs['Base Color'])
me = bpy.data.meshes.new('road'); me.from_pydata(verts, [], faces); road = bpy.data.objects.new('road', me); sc.collection.objects.link(road); me.materials.append(GR)
# tyre tracks: slightly darker, smoother bands
attr = gnt.nodes.new('ShaderNodeSeparateXYZ'); gnt.links.new(gtc.outputs['Object'], attr.inputs[0])
# lake
if GOLD:
    bpy.ops.mesh.primitive_plane_add(size=900, location=(300, -300, -0.18)); lake = bpy.context.object
    wmat = bpy.data.materials.new('water'); wmat.use_nodes = True; wt_ = wmat.node_tree; wb = wt_.nodes['Principled BSDF']
    wb.inputs['Base Color'].default_value = (0.008, 0.02, 0.025, 1); wb.inputs['Roughness'].default_value = 0.035; wb.inputs['IOR'].default_value = 1.33
    wv = wt_.nodes.new('ShaderNodeTexNoise'); wv.inputs['Scale'].default_value = 1.2; wv.inputs['Detail'].default_value = 8
    wmap = wt_.nodes.new('ShaderNodeMapping'); wmap.inputs['Scale'].default_value = (0.4, 1.6, 1); wco = wt_.nodes.new('ShaderNodeTexCoord')
    wt_.links.new(wco.outputs['Object'], wmap.inputs[0]); wt_.links.new(wmap.outputs[0], wv.inputs[0])
    bm_ = wt_.nodes.new('ShaderNodeBump'); bm_.inputs['Strength'].default_value = 0.12; wt_.links.new(wv.outputs['Fac'], bm_.inputs['Height']); wt_.links.new(bm_.outputs[0], wb.inputs['Normal'])
    lake.data.materials.append(wmat)

# ------------------------------------------------------------------ vegetation
PINE = gltf('pine_tree_01'); FIR = gltf('fir_tree_01'); FS = gltf('fir_sapling_medium'); PS = gltf('pine_sapling_medium')
FERN = gltf('fern_02'); GRASS = gltf('grass_medium_01'); ROCK = gltf('rock_moss_set_01'); DEAD = gltf('dead_tree_trunk')
print('sizes', {c.name: round(colsize(c), 1) for c in (PINE, FIR, FS, PS, FERN, GRASS)})
HP, HF = colsize(PINE), colsize(FIR)
def pts_for(name, items, col, s_min, s_max, zs=1.0):
    """items: list of (x, y, rot, scale) -> one point cloud instanced by geometry nodes"""
    me_ = bpy.data.meshes.new(name); me_.from_pydata([(x, y, z) for x, y, z, r, s in items], [], []); ob = bpy.data.objects.new(name, me_); sc.collection.objects.link(ob)
    ra = me_.attributes.new('rot', 'FLOAT', 'POINT'); sa = me_.attributes.new('scl', 'FLOAT', 'POINT')
    for i, (x, y, z, r, s) in enumerate(items): ra.data[i].value = r; sa.data[i].value = s
    ng = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N, L = ng.nodes, ng.links; gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    ci = N.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = col; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    io = N.new('GeometryNodeInstanceOnPoints'); io.inputs['Pick Instance'].default_value = True
    ri = N.new('FunctionNodeRandomValue'); ri.data_type = 'INT'; ri.inputs['Min'].default_value = 0; ri.inputs['Max'].default_value = 40
    nr = N.new('GeometryNodeInputNamedAttribute'); nr.data_type = 'FLOAT'; nr.inputs['Name'].default_value = 'rot'
    ns = N.new('GeometryNodeInputNamedAttribute'); ns.data_type = 'FLOAT'; ns.inputs['Name'].default_value = 'scl'
    rc = N.new('ShaderNodeCombineXYZ'); L.new(nr.outputs['Attribute'], rc.inputs[2])
    L.new(gi.outputs[0], io.inputs['Points']); L.new(ci.outputs[0], io.inputs['Instance']); L.new(ri.outputs[2], io.inputs['Instance Index'])
    L.new(rc.outputs[0], io.inputs['Rotation']); L.new(ns.outputs['Attribute'], io.inputs['Scale']); L.new(io.outputs[0], go.inputs[0])
    ob.modifiers.new(name, 'NODES').node_group = ng; return ob
def ground_z(x, y):
    p, t = at(max(SS[0], min(SS[-1] - 1, y))); d = abs(x - p.x)
    return 0.0
KEEP = []                                                       # (point, radius) clear zones (cameras, booth pad)
def clear(x, y): return all((Vector((x, y, 0)) - p).length > r for p, r in KEEP)
pb, sb = at(BOOTH_S); KEEP.append((pb + right(sb) * 10, 13))
pg, sg = at(SIGN_S - 10); KEEP.append((pg + right(sg) * 4.6, 2.2))
big, small, ferns, grass, rocks, deads = [], [], [], [], [], []
S_RANGES = {'h1': (40, 260), 'h2': (150, 420), 'b1': (330, 600), 'e1': (-400, -40)}
s0, s1 = S_RANGES[SHOT]
for s in range(int(s0), int(s1), 2):
    p, t = at(s); r = right(t)
    for side in (-1, 1):
        for k in range(9):                                       # tall forest from 9 m out to 160 m
            d = 9 + random.random() ** 1.5 * 150; q = p + r * side * d + t * random.uniform(-1, 1)
            if lake_dist(q.x, q.y) > -3 or not clear(q.x, q.y): continue
            if random.random() < 0.55: big.append((q.x, q.y, 0, random.uniform(0, 6.283), random.uniform(0.75, 1.15)))
        for k in range(3):                                       # saplings at the forest edge
            d = HW + 4.5 + random.random() * 7; q = p + r * side * d + t * random.uniform(-1, 1)
            if lake_dist(q.x, q.y) > -2 or not clear(q.x, q.y): continue
            if random.random() < 0.5: small.append((q.x, q.y, ground_z(q.x, q.y), random.uniform(0, 6.283), random.uniform(0.7, 1.3)))
        for k in range(34):                                      # ditch grass
            d = HW + 1.0 + random.random() ** 1.1 * 8; q = p + r * side * d + t * random.uniform(-1, 1)
            if lake_dist(q.x, q.y) > -1 or not clear(q.x, q.y): continue
            grass.append((q.x, q.y, ground_z(q.x, q.y), random.uniform(0, 6.283), random.uniform(2.0, 3.6)))
        for k in range(6):
            d = HW + 4 + random.random() * 12; q = p + r * side * d + t * random.uniform(-1, 1)
            if lake_dist(q.x, q.y) > -2 or not clear(q.x, q.y): continue
            ferns.append((q.x, q.y, ground_z(q.x, q.y), random.uniform(0, 6.283), random.uniform(0.8, 1.4)))
        if random.random() < 0.08:
            d = HW + 6 + random.random() * 15; q = p + r * side * d
            if lake_dist(q.x, q.y) < -2 and clear(q.x, q.y): rocks.append((q.x, q.y, 0, random.uniform(0, 6.283), random.uniform(0.6, 1.3)))
TALL = bpy.data.collections.new('tall'); [TALL.objects.link(o) for c in (PINE, FIR) for o in c.objects if o.type == 'MESH']
SMALL = bpy.data.collections.new('small'); [SMALL.objects.link(o) for c in (FS, PS) for o in c.objects if o.type == 'MESH']
pts_for('forest', big, TALL, s0, s1); pts_for('saplings', small, SMALL, s0, s1); pts_for('grass', grass, GRASS, s0, s1)
pts_for('ferns', ferns, FERN, s0, s1); pts_for('rocks', rocks, ROCK, s0, s1)
print('trees', len(big), 'saplings', len(small), 'grass', len(grass))

# ------------------------------------------------------------------ signs, booth
def mat(name, col, rough=0.5, metal=0.0, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = col; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = emit[0]; b.inputs['Emission Strength'].default_value = emit[1]
    return m
GREEN = mat('green', (0.0, 0.16, 0.07, 1), 0.35); WHITE = mat('white', (0.92, 0.92, 0.9, 1), 0.3); GALV = mat('galv', (0.55, 0.56, 0.57, 1), 0.45, 1.0)
def box(size, loc, m, parent, rot=None):
    bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = size; o.location = loc; o.data.materials.append(m); o.parent = parent
    if rot: o.rotation_euler = rot
    return o
def text(body, size, loc, m, parent, align='CENTER'):
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = body; cu.font = bpy.data.fonts.load(FONT, check_existing=True); cu.size = size; cu.align_x = align; cu.extrude = 0.004
    o = bpy.data.objects.new('txt', cu); sc.collection.objects.link(o); o.data.materials.append(m); o.location = loc; o.rotation_euler[0] = math.pi / 2; o.parent = parent; return o
def sign(t1, t2, s_, side, Wd=2.3, Hs=1.3):
    p, t = at(s_); r = right(t); root = bpy.data.objects.new('sign', None); sc.collection.objects.link(root); root.location = p + r * side * 5.2
    root.rotation_euler[2] = math.atan2(t.y, t.x) - math.pi / 2 + (math.pi if side < 0 else 0)
    Z0 = 1.6; pn = box((Wd, 0.03, Hs), (0, 0, Z0 + Hs / 2), GREEN, root)
    for x in (-0.6, 0.6): box((0.065, 0.065, Z0 + Hs + 0.3), (x, 0.05, (Z0 + Hs) / 2 - 0.3), GALV, root)
    for (sx, sz, x, z) in ((Wd - 0.12, 0.035, 0, Z0 + Hs - 0.06), (Wd - 0.12, 0.035, 0, Z0 + 0.06), (0.035, Hs - 0.12, -Wd / 2 + 0.06, Z0 + Hs / 2), (0.035, Hs - 0.12, Wd / 2 - 0.06, Z0 + Hs / 2)):
        box((sx, 0.01, sz), (x, -0.02, z), WHITE, root)
    text(t1, 0.46, (0, -0.022, Z0 + 0.66), WHITE, root); text(t2, 0.22, (0, -0.022, Z0 + 0.22), WHITE, root)
    return root
sign('CANADA', 'BORDER AHEAD', SIGN_S, +1)
if GOLD: sign('ANGLE INLET', 'NORTHWEST ANGLE', -200.0, +1)
# check-in booth on a gravel pad, right side of the road
SCREENS = [os.path.join(R, 'work', 'screen_a.png'), os.path.join(R, 'work', 'screen_b.png')]
p, t = at(BOOTH_S); r = right(t); BOOTH = bpy.data.objects.new('booth', None); sc.collection.objects.link(BOOTH)
BOOTH.location = p + r * 11.0; BOOTH.rotation_euler[2] = math.atan2(t.y, t.x) + math.pi / 2 + math.pi       # front faces the road
pad = GR.copy(); bpy.ops.mesh.primitive_plane_add(size=1); padm = bpy.context.object; padm.scale = (16, 12, 1); padm.location = p + r * 9 + Vector((0, 0, 0.025))
padm.rotation_euler[2] = math.atan2(t.y, t.x); padm.data.materials.append(GR)
SIDING = mat('siding', (0.78, 0.8, 0.8, 1), 0.55); ROOF = mat('roof', (0.06, 0.07, 0.08, 1), 0.6, 0.6); TRIM = mat('trim', (0.05, 0.16, 0.36, 1), 0.4)
box((2.4, 2.0, 2.4), (0, 0.4, 1.2), SIDING, BOOTH)
box((2.8, 2.6, 0.12), (0, 0.4, 2.5), ROOF, BOOTH, Euler((math.radians(-6), 0, 0)))
box((2.42, 0.04, 0.35), (0, -0.62, 2.2), TRIM, BOOTH)
text('ALL TRAVELERS REPORT HERE', 0.17, (0, -0.65, 2.12), WHITE, BOOTH)
box((0.62, 0.22, 0.95), (0.45, -0.7, 1.35), mat('boxgrey', (0.12, 0.13, 0.14, 1), 0.35, 0.7), BOOTH)          # the call box
scr = bpy.data.materials.new('screen'); scr.use_nodes = True; snt = scr.node_tree; sb_ = snt.nodes['Principled BSDF']
ta = snt.nodes.new('ShaderNodeTexImage'); ta.image = img(SCREENS[0]); tb = snt.nodes.new('ShaderNodeTexImage'); tb.image = img(SCREENS[1])
sm_ = snt.nodes.new('ShaderNodeMix'); sm_.data_type = 'RGBA'; snt.links.new(ta.outputs[0], sm_.inputs[6]); snt.links.new(tb.outputs[0], sm_.inputs[7])
snt.links.new(sm_.outputs[2], sb_.inputs['Base Color']); snt.links.new(sm_.outputs[2], sb_.inputs['Emission Color']); sb_.inputs['Emission Strength'].default_value = 2.2; sb_.inputs['Roughness'].default_value = 0.15
bpy.ops.mesh.primitive_plane_add(size=1); so = bpy.context.object; so.scale = (0.46, 0.34, 1); so.rotation_euler = (math.pi / 2, 0, 0); so.location = (0.45, -0.815, 1.55); so.parent = BOOTH; so.data.materials.append(scr)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
lt = bpy.data.objects.new('lamp', bpy.data.lights.new('lamp', 'POINT')); lt.data.energy = 25; lt.data.color = (1, 0.85, 0.6); lt.location = (0.45, -1.1, 2.1); lt.parent = BOOTH; sc.collection.objects.link(lt)
SCREEN_MIX = sm_

# ------------------------------------------------------------------ truck (CC-BY Tundra from the Kentucky Bend reel)
with bpy.data.libraries.load(f'{KYB}/work/truck.blend') as (src_, dst):
    dst.objects = [n for n in src_.objects]
for o in dst.objects:
    if o: sc.collection.objects.link(o)
TR = bpy.data.objects['truck']; BODY = bpy.data.objects['truck_body']
WH = {g: bpy.data.objects['truck_' + g] for g in ('FL', 'FR', 'RL', 'RR')}
WL0 = {g: o.location.copy() for g, o in WH.items()}
WB = WL0['FL'].y - WL0['RL'].y; RW = 0.429; LANE = 1.5
for o in [TR, BODY] + list(WH.values()): o.animation_data_clear(); o.rotation_mode = 'XYZ'   # blend stores QUATERNION -> euler keys were ignored (wheels froze)
CAPM = bpy.data.materials.new('hubcap'); CAPM.use_nodes = True
_cb = CAPM.node_tree.nodes['Principled BSDF']; _cb.inputs['Base Color'].default_value = (0.03, 0.03, 0.032, 1); _cb.inputs['Metallic'].default_value = 0.6; _cb.inputs['Roughness'].default_value = 0.35
for g, o in WH.items():                                       # plain cap over the hub badge (outer side of each wheel)
    hub = [v.co for v in o.data.vertices if (v.co.y ** 2 + v.co.z ** 2) ** 0.5 < 0.07]
    xo = max(hub, key=lambda c: c.x).x if WL0[g].x > 0 else min(hub, key=lambda c: c.x).x
    bpy.ops.mesh.primitive_cylinder_add(radius=0.062, depth=0.012, vertices=32, rotation=(0, math.pi / 2, 0))
    cap = bpy.context.object; cap.data.materials.append(CAPM); cap.parent = o; cap.location = (xo + (0.004 if xo > 0 else -0.004), 0, 0)
def pose(srear, north=True):
    sg_ = 1 if north else -1
    pr, tr = at(srear); pf, tf = at(srear + sg_ * WB)
    off = right(tr) * LANE * sg_; pr = pr + off; pf = pf + right(tf) * LANE * sg_
    fwd = (pf - pr).normalized(); mid = (pr + pf) / 2; tn = tf * sg_
    yaw = math.atan2(fwd.y, fwd.x) - math.pi / 2
    steer = math.atan2(fwd.x * tn.y - fwd.y * tn.x, fwd.dot(tn)); return mid, yaw, steer, fwd
def key_truck(f, srear, dist, north=True, idle=False):
    mid, yaw, steer, fwd = pose(srear, north); t = f / FPS
    TR.location = mid; TR.rotation_euler = (0, 0, yaw); TR.keyframe_insert('location', frame=f); TR.keyframe_insert('rotation_euler', frame=f)
    if idle: bob = 0.0015 * math.sin(t * 2 * math.pi * 11); rl = 0.0008 * math.sin(t * 2 * math.pi * 11 + 1)
    else:
        bob = 0.008 * math.sin(t * 2 * math.pi * 1.9 + 0.4) + 0.005 * math.sin(t * 2 * math.pi * 5.3) + 0.004 * math.sin(t * 2 * math.pi * 9.1 + 1)   # gravel: busier
        rl = 0.004 * math.sin(t * 2 * math.pi * 1.3) + 0.002 * math.sin(t * 2 * math.pi * 6.7)
    BODY.location = (0, 0, bob); BODY.rotation_euler = (0.003 * math.sin(t * 7.7 + 2), rl, 0)
    BODY.keyframe_insert('location', frame=f); BODY.keyframe_insert('rotation_euler', frame=f)
    for g, o in WH.items():
        o.location = WL0[g] + Vector((0, 0, 0 if idle else 0.004 * math.sin(t * 2 * math.pi * 7 + hash(g) % 7)))
        o.rotation_euler = (-dist / RW, 0, steer if g[0] == 'F' else 0.0)
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    return mid, fwd
def cam(lens, fstop=None):
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(c); c.data.lens = lens; c.data.sensor_fit = 'VERTICAL'; c.data.sensor_height = 24
    c.data.clip_start = 0.05; c.data.clip_end = 3000
    if fstop: c.data.dof.use_dof = True; c.data.dof.aperture_fstop = fstop
    return c
def look(c, p, tgt, f, focus=None):
    c.location = p; c.rotation_euler = (tgt - p).to_track_quat('-Z', 'Y').to_euler(); c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_euler', frame=f)
    if focus: c.data.dof.focus_distance = focus; c.data.dof.keyframe_insert('focus_distance', frame=f)
def shake(f, a): return Vector((a * math.sin(f * 0.83) * math.sin(f * 0.31 + 1), a * math.sin(f * 0.57 + 2), a * 0.6 * math.sin(f * 1.13)))

C = None
if SHOT == 'h1':                      # wheel close-up: camera rig on the truck's front-right, low, the verge and pines whipping past
    NF = 48; C = cam(18, 2.8)
    for f in range(1, NF + 1):
        s = 120 + V * (f - 1); mid, fwd = key_truck(f, s, s); u = (f - 1) / (NF - 1)
        M = Matrix.Translation(mid) @ Matrix.Rotation(math.atan2(fwd.y, fwd.x) - math.pi / 2, 4, 'Z')
        p = M @ Vector((3.0, 4.6 - 0.9 * u, 0.40)) + shake(f, 0.014); tgt = M @ Vector((0.5, 0.9 - 0.3 * u, 0.72))
        look(C, p, tgt, f, (tgt - p).length)
elif SHOT == 'h2':                    # static low camera beside the CANADA sign, truck passes it
    NF = 30; C = cam(18, 4.0); pS, tS = at(SIGN_S); rS = right(tS); P2 = pS - tS * 10.0 + rS * 4.6 + Vector((0, 0, 0.7))
    for f in range(1, NF + 1):
        s = SIGN_S - 14 + V * (f - 12); mid, fwd = key_truck(f, s, s); u = (f - 1) / (NF - 1)
        tgt = pS + tS * 30 + rS * (-1.0 - 0.8 * u) + Vector((0, 0, 1.9)); look(C, P2 + shake(f, 0.004), tgt, f, max(4, min(40, (mid - P2).length)))
elif SHOT == 'b1':                    # parked truck, camera pushes in on the call-box screen, which switches to CONNECTING
    NF = 60; C = cam(24, 2.8)
    pb, tb_ = at(BOOTH_S); rb = right(tb_); spark = BOOTH_S - 6
    for f in range(1, NF + 1):
        mid, fwd = key_truck(f, spark, 0.0, idle=True)
    TR.location = pose(spark)[0] + rb * 4.2; TR.keyframe_insert('location', frame=1)
    for fc in TR.animation_data.action.fcurves:
        if fc.data_path == 'location':
            for kp in fc.keyframe_points: kp.co[1] = (TR.location[fc.array_index])
    BM = BOOTH.matrix_world.copy(); bpy.context.view_layer.update(); BM = BOOTH.matrix_world.copy()
    scr_w = BM @ Vector((0.45, -0.82, 1.55))
    for f in range(1, NF + 1):
        u = (f - 1) / (NF - 1); e = u * u * (3 - 2 * u)
        p0 = BM @ Vector((-3.2, -8.5, 1.45)); p1 = BM @ Vector((0.2, -2.5, 1.5))
        p = p0.lerp(p1, e) + shake(f, 0.006); tgt = scr_w.lerp(scr_w, 1) + Vector((0, 0, -0.02))
        tgt = (BM @ Vector((-0.3, -0.7, 1.4))).lerp(scr_w, e)
        look(C, p, tgt, f, (scr_w - p).length)
    SCREEN_MIX.inputs['Factor'].default_value = 0.0; SCREEN_MIX.inputs['Factor'].keyframe_insert('default_value', frame=34)
    SCREEN_MIX.inputs['Factor'].default_value = 1.0; SCREEN_MIX.inputs['Factor'].keyframe_insert('default_value', frame=36)
elif SHOT == 'e1':                    # golden hour, lakeside: low chase from behind-left, the ANGLE INLET sign slides past
    NF = 72; C = cam(20, 4.0); SIGN_E = -200.0; S0 = SIGN_E - WB - V * 39
    for f in range(1, NF + 1):
        s = S0 + V * (f - 1); mid, fwd = key_truck(f, s, s - S0); u = (f - 1) / (NF - 1)
        pc, tc = at(S0 - 7.0 + V * 0.92 * (f - 1)); p = pc - right(tc) * (LANE + 2.3) + Vector((0, 0, 1.0 + 1.2 * u * u))
        tgt = mid + fwd * (2.0 + 5.0 * u) + right(fwd) * (1.5 + 2.5 * u) + Vector((0, 0, 1.15 + 0.4 * u)); look(C, p, tgt, f, (mid - p).length)
for ob in [TR, BODY, C] + list(WH.values()):
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
sc.camera = C; sc.frame_start = 1; sc.frame_end = NF
os.makedirs(OUT, exist_ok=True)
for f in range(F0, min(F1, NF) + 1, STEP):
    fp = os.path.join(OUT, f'{SHOT}_{f:04d}.png')
    if os.path.exists(fp) and os.path.getsize(fp) > 0: continue
    sc.frame_set(f); sc.render.filepath = fp; bpy.ops.render.render(write_still=True); print('RENDERED', fp, flush=True)
