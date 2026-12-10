"""Windlass reel: the whole 71 s animation as one Blender scene.
usage: blender -b --python anim.py -- build OUT.blend          (build + bake every key, save with packed images)
then render with blender -b OUT.blend -o //frames/f_#### -a  (or -f N for test frames)
Timeline comes from vo/vo.mp3.words.json via vo/sentences.txt (seconds). Story/shot plan: script.md."""
import bpy, sys, os, math, random, json
from mathutils import Vector, Matrix, Euler, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
TOOLS = os.path.abspath(os.path.join(HERE, '../../../tools3d')); sys.path.insert(0, TOOLS)
import tractor_example as TRX, human, mocap
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
PH = os.path.abspath(os.path.join(TOOLS, '../.toolchain/ph')); MOCAP = os.path.abspath(os.path.join(TOOLS, '../.toolchain/mocap'))
FPS = 24
random.seed(11)

# ------------------------------------------------------------------ timeline (seconds, from the VO)
SENT = [float(l.split()[0]) for l in open(f'{ROOT}/vo/sentences.txt') if l.strip()]
VO_END = SENT[-1] + 2.42
END = VO_END + 1.6
S = dict(hook=0.0, rain=SENT[2], gas=SENT[3], deeper=SENT[4] + 0.55, no2=SENT[5], winch=SENT[6], truck=SENT[7], quit=SENT[8],
         rope=SENT[9], tree=SENT[10], post=SENT[11], bar=SENT[12], crazy=SENT[13], walk=SENT[15], twist=SENT[16], tension=SENT[17],
         lever=SENT[18], muscle=SENT[19], pull=SENT[20], sudden=SENT[21], move=SENT[22], same=SENT[23], dragged=SENT[24],
         windlass=SENT[25], oldschool=SENT[26], toughest=SENT[27], end=END)
NF = int(round(END * FPS))
SLOW = (S['lever'], S['sudden'], 0.5)             # slow-motion window: story time runs at 0.5x


def story(t):
    a, b, k = SLOW
    if t <= a: return t
    if t <= b: return a + (t - a) * k
    return a + (b - a) * k + (t - b)


def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def ramp(t, a, b): return ease((t - a) / (b - a)) if b > a else float(t >= a)


# ------------------------------------------------------------------ scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
sc.cycles.max_bounces = 6; sc.cycles.transparent_max_bounces = 16
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '8'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = math.radians(60)
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(f'{PH}/hdri/farmland_overcast_4k.hdr')
bg = nt.nodes.new('ShaderNodeBackground'); o = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], o.inputs[0])


def wet_mud(name, folder, scale, disp):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; out = t.nodes['Material Output']
    tc = t.nodes.new('ShaderNodeTexCoord'); mpn = t.nodes.new('ShaderNodeMapping'); mpn.inputs['Scale'].default_value = (scale,) * 3; t.links.new(tc.outputs['UV'], mpn.inputs[0])
    def img(fn, cs):
        n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(f'{folder}/{fn}', check_existing=True); n.image.colorspace_settings.name = cs; t.links.new(mpn.outputs[0], n.inputs[0]); return n
    dif = img('Diffuse.jpg', 'sRGB'); rou = img('Rough.jpg', 'Non-Color'); dsp = img('Displacement.png', 'Non-Color')
    nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35; nz.inputs['Detail'].default_value = 3; t.links.new(tc.outputs['Object'], nz.inputs[0])
    sub = t.nodes.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; t.links.new(nz.outputs[0], sub.inputs[0]); t.links.new(dsp.outputs[0], sub.inputs[1])
    ramp_ = t.nodes.new('ShaderNodeValToRGB'); ramp_.color_ramp.elements[0].position = 0.24; ramp_.color_ramp.elements[1].position = 0.28; t.links.new(sub.outputs[0], ramp_.inputs[0])
    dark = t.nodes.new('ShaderNodeMix'); dark.data_type = 'RGBA'; dark.blend_type = 'MULTIPLY'; dark.inputs['Factor'].default_value = 1
    t.links.new(dif.outputs[0], dark.inputs[6]); dark.inputs[7].default_value = (0.62, 0.42, 0.26, 1)
    col = t.nodes.new('ShaderNodeMix'); col.data_type = 'RGBA'; t.links.new(ramp_.outputs[0], col.inputs['Factor'])
    t.links.new(dark.outputs[2], col.inputs[6]); col.inputs[7].default_value = (0.05, 0.04, 0.03, 1); t.links.new(col.outputs[2], b.inputs['Base Color'])
    rr = t.nodes.new('ShaderNodeMapRange'); rr.inputs[3].default_value = 0.3; rr.inputs[4].default_value = 0.8; t.links.new(rou.outputs[0], rr.inputs[0])
    rm = t.nodes.new('ShaderNodeMix'); rm.data_type = 'FLOAT'; t.links.new(ramp_.outputs[0], rm.inputs['Factor']); t.links.new(rr.outputs[0], rm.inputs[2]); rm.inputs[3].default_value = 0.02
    t.links.new(rm.outputs[0], b.inputs['Roughness'])
    nm = t.nodes.new('ShaderNodeNormalMap'); t.links.new(img('nor_gl.jpg', 'Non-Color').outputs[0], nm.inputs[1])
    nmix = t.nodes.new('ShaderNodeMix'); nmix.data_type = 'VECTOR'; t.links.new(ramp_.outputs[0], nmix.inputs['Factor'])
    t.links.new(nm.outputs[0], nmix.inputs[4]); t.links.new(tc.outputs['Normal'], nmix.inputs[5]); t.links.new(nmix.outputs[1], b.inputs['Normal'])
    if disp:
        dn = t.nodes.new('ShaderNodeDisplacement'); dn.inputs['Scale'].default_value = disp; t.links.new(dsp.outputs[0], dn.inputs['Height']); t.links.new(dn.outputs[0], out.inputs['Displacement'])
        m.displacement_method = 'BOTH'
    return m


# ---- ground with real ruts dug by the wheels
REAR_X = TRX.TRACK / 2; FRONT_X = 0.62


def sstep(x, a, b): return ease((x - a) / (b - a)) if b != a else float(x >= a)


def rear_depth(y):      # depth of the rear rut along y (wheel stuck at y=0, rut ends at 1.5)
    deep = 0.44 * (sstep(y, -0.95, -0.55) * (1 - sstep(y, 0.25, 1.5)))
    trail = 0.10 * sstep(y, -5.0, -0.8) * (1 - sstep(y, -0.75, -0.55))
    return max(deep, trail)


def front_depth(y):
    return max(0.15 * sstep(y, 1.35, 1.75) * (1 - sstep(y, 2.35, 3.6)), 0.035 * sstep(y, -3.0, 0.0) * (1 - sstep(y, 1.3, 1.6)))


def ground_h(x, y):
    h = 0.0
    for sd in (-1, 1):
        dx = abs(x - sd * REAR_X); d = rear_depth(y)
        if d > 0:
            if dx < 0.3: h -= d * math.cos(dx / 0.3 * math.pi / 2) ** 0.7
            elif dx < 0.62: h += 0.25 * d * math.sin((dx - 0.3) / 0.32 * math.pi)       # berm thrown out by the tyre
        dx = abs(x - sd * FRONT_X); d = front_depth(y)
        if d > 0 and dx < 0.14: h -= d * math.cos(dx / 0.14 * math.pi / 2)
    return h


MUD = wet_mud('mud', f'{PH}/tex/brown_mud_02', 7.0, 0.05)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=360, y_subdivisions=480, size=1, location=(0, 0, 0))
ground = bpy.context.object; ground.name = 'ground'
me = ground.data
for v in me.vertices:
    x = v.co.x * 18; y = v.co.y * 24 + 5.0
    v.co = (x, y, ground_h(x, y))
for p in me.polygons: p.use_smooth = True
me.materials.append(MUD)
uvl = me.uv_layers.new(name='UV')
for li, l in enumerate(me.loops):
    c = me.vertices[l.vertex_index].co; uvl.data[li].uv = (c.x / 18 + 0.5, (c.y - 5) / 24 + 0.5)
bpy.ops.mesh.primitive_plane_add(size=160, location=(0, 5, -0.03)); far = bpy.context.object; far.name = 'far'
far.data.materials.append(wet_mud('field', f'{PH}/tex/brown_mud_leaves_01', 40.0, 0.0))


def gltf(name, loc, rot=0, s=1.0):
    bpy.ops.import_scene.gltf(filepath=f'{PH}/models/{name}/{name}.gltf'); objs = bpy.context.selected_objects
    root = bpy.data.objects.new(name + '_root', None); sc.collection.objects.link(root)
    for ob in objs:
        if ob.parent is None: ob.parent = root
    root.location = loc; root.rotation_euler[2] = math.radians(rot); root.scale = (s, s, s); return root


POST = Vector((0.0, 7.0, 0.0)); TREE = Vector((0.25, 14.0, 0.0)); TRUNK_R = 0.24; TIE_Z = 0.9
gltf('island_tree_01', TREE + Vector((0, 0, -0.12)), 40, 1.15)
gltf('tree_stump_01', (-3.2, 10.5, 0), 0, 1.0); gltf('barrel_03', (-4.5, -2.5, 0), 15, 1.0); gltf('rock_09', (2.6, 12.0, 0), 0, 0.6)

# ---- grass (with its alpha map) away from the work area
g = gltf('grass_medium_01', (0, 0, 0)); gmesh = [c for c in g.children_recursive if c.type == 'MESH' and 'tall' not in c.name]
gcol = bpy.data.collections.new('grass'); sc.collection.children.link(gcol)
for gm in gmesh:
    mw = gm.matrix_world.copy(); gm.parent = None; gm.matrix_world = mw
    for c in list(gm.users_collection): c.objects.unlink(gm)
    gcol.objects.link(gm)
bpy.context.view_layer.layer_collection.children['grass'].exclude = True
gmat = bpy.data.materials['grass_medium_01']; gt = gmat.node_tree; gb = next(n for n in gt.nodes if n.type == 'BSDF_PRINCIPLED')
an = gt.nodes.new('ShaderNodeTexImage'); an.image = bpy.data.images.load(f'{PH}/models/grass_medium_01/textures/alpha_1k.png'); an.image.colorspace_settings.name = 'Non-Color'
uvsrc = next(n for n in gt.nodes if n.type == 'TEX_IMAGE' and n is not an)
if uvsrc.inputs[0].links: gt.links.new(uvsrc.inputs[0].links[0].from_socket, an.inputs[0])
gt.links.new(an.outputs[0], gb.inputs['Alpha'])
for k in range(5000):
    x = random.uniform(-30, 30); y = random.uniform(-25, 45)
    if abs(x) < 3.0 and -6 < y < 15.5 and random.random() < 0.95: continue
    if (Vector((x, y, 0)) - POST).length < 3.0: continue
    inst = bpy.data.objects.new('gi', None); inst.instance_type = 'COLLECTION'; inst.instance_collection = gcol; sc.collection.objects.link(inst)
    inst.location = (x, y, 0); inst.rotation_euler[2] = random.uniform(0, 6.28); s = random.uniform(0.9, 1.6); inst.scale = (s, s, s * random.uniform(0.9, 1.3))

# ------------------------------------------------------------------ tractor
T = TRX.build(PH); TR = T['root']
DARK = bpy.data.materials['dark']
for sd in (-1, 1):                 # footrests for the driver
    TRX.box(f'footrest{sd}', (0.16, 0.26, 0.03), (sd * 0.3, 0.32, 0.78), DARK, 0.01).parent = TR
HOOK_L = Vector((0, TRX.WB + 0.12, TRX.FR + 0.05)); SEAT_L = Vector((0, -0.25, 1.53))
WHEEL_C = Vector((0, 0.05, 1.7))
GRIP_L = [Vector((sd * 0.173, 0.05 + 0.077, 1.7 - 0.064)) for sd in (1, -1)]       # [+x grip, -x grip]


def tractor_y(t):
    """story position of the tractor per shot (cuts may jump: film time ellipsis)"""
    if t < S['sudden']: return 0.0
    if t < S['move']: return 0.02 * ramp(t, S['sudden'] + 0.6, S['move'])
    if t < S['same']: return 0.02 + 0.22 * ramp(t, S['move'] + 0.1, S['move'] + 0.6) + 0.05 * ramp(t, S['move'] + 0.9, S['same'])
    def steps(t, a, b, y0, y1, n):         # stick-slip: moves in n jerks
        u = (t - a) / (b - a); k = min(n - 1, int(u * n)); f = u * n - k
        return y0 + (y1 - y0) * (k + ease(min(1, f * 1.8))) / n
    if t < S['dragged']: return steps(t, S['same'], S['dragged'], 0.32, 0.62, 3)
    if t < S['windlass']: return steps(t, S['dragged'], S['windlass'], 0.66, 0.86, 3)
    if t < S['toughest']: return steps(t, S['windlass'], S['toughest'], 0.9, 1.15, 4)
    return 1.35


def engine(t):
    """0 off, 1 idle, 2 full throttle"""
    if t < S['rain']: return 2
    if t < S['gas']: return 1
    if t < S['no2'] - 0.3: return 2
    return 0


def tractor_M(t, f):
    y = tractor_y(t); hr = -rear_depth(y) - 0.03; hf = -front_depth(y + TRX.WB) - 0.01
    pitch = math.atan2(hf - hr, TRX.WB); e = engine(t)
    rnd = random.Random(f)
    j = (0.0, 0.0025, 0.006)[e]
    jit = Vector((rnd.uniform(-j, j) * 0.4, rnd.uniform(-j, j) * 0.4, rnd.uniform(-j, j)))
    roll = rnd.uniform(-1, 1) * (0, 0.15, 0.5)[e]
    # lurch when it first breaks free
    lurch = 0.0
    if S['move'] <= t < S['move'] + 0.8: lurch = math.sin((t - S['move']) / 0.8 * math.pi) * 1.4
    if S['sudden'] + 0.5 <= t < S['move']: roll += math.sin(t * 40) * 0.25
    loc = Vector((0, y, hr)) + jit
    return Matrix.Translation(loc) @ Euler((pitch + math.radians(lurch * 0.6), math.radians(roll), 0)).to_matrix().to_4x4(), y


wheel_ang = 0.0; prev_y = 0.0; spin = 0.0
for f in range(1, NF + 1):
    t = (f - 1) / FPS
    M, y = tractor_M(t, f)
    TR.matrix_world = M; TR.keyframe_insert('location', frame=f); TR.keyframe_insert('rotation_euler', frame=f)
    e = engine(t)
    target_spin = (0, 0.0, 2.6)[e] * 2 * math.pi       # rad/s of wheel slip
    spin += (target_spin - spin) * 0.18
    dy = y - prev_y if abs(y - prev_y) < 0.3 else 0.0; prev_y = y
    wheel_ang -= spin / FPS + dy / TRX.RR
    for wh in T['rear']:
        wh.rotation_euler = (wheel_ang, 0, 0); wh.keyframe_insert('rotation_euler', frame=f)
    for wh in T['front']:
        wh.rotation_euler = (-y / TRX.FR, 0, 0); wh.keyframe_insert('rotation_euler', frame=f)
for fc in TR.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

# ---- mud thrown by the spinning rear tyres (two bursts: hook + full throttle)
clod_mat = TRX.flat('clod', (0.09, 0.06, 0.04), 0.35)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=(0, 0, -50)); clod = bpy.context.object; clod.name = 'clod'
clod.data.materials.append(clod_mat); dm = clod.modifiers.new('d', 'DISPLACE'); ct = bpy.data.textures.new('cl', 'CLOUDS'); ct.noise_scale = 0.6; dm.texture = ct; dm.strength = 0.5
for sd in (-1, 1):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); em = bpy.context.object; em.name = f'mudemit{sd}'
    em.scale = (0.32, 0.18, 1); em.parent = TR; em.location = (sd * REAR_X, -0.62, 0.28); em.rotation_euler = (math.radians(55), 0, 0)
    for k, (a, b) in enumerate(((S['hook'], S['rain'] - 0.2), (S['gas'] + 0.3, S['no2'] - 0.4))):
        ps = em.modifiers.new(f'ps{k}', 'PARTICLE_SYSTEM').particle_system; st = ps.settings
        st.count = int((b - a) * 140); st.frame_start = a * FPS + 1; st.frame_end = b * FPS + 1; st.lifetime = 30; st.lifetime_random = 0.5
        st.normal_factor = 3.6; st.factor_random = 1.6
        st.render_type = 'OBJECT'; st.instance_object = clod; st.particle_size = 0.028; st.size_random = 0.7
        st.use_rotations = True; st.rotation_factor_random = 1.0; st.angular_velocity_mode = 'RAND'; st.angular_velocity_factor = 8
        st.effector_weights.gravity = 1.0; st.emit_from = 'FACE'; st.use_emit_random = True
        ps.seed = 7 + k * 3 + (sd > 0)
    em.show_instancer_for_render = False

# ------------------------------------------------------------------ post, bar, ropes
WOOD = TRX.pbr_box('wood', f'{PH}/tex/bark_brown_02', 3.0)
POST_R = 0.08; POST_H = 1.5; BAR_Z = 1.32; BAR_LONG = 2.05; BAR_SHORT = 0.55
post = TRX.cyl('post', POST_R, POST_H, (0, 0, POST_H / 2), WOOD, v=24)
post_piv = bpy.data.objects.new('post_pivot', None); sc.collection.objects.link(post_piv); post.parent = post_piv
bar = TRX.cyl('bar', 0.042, BAR_LONG + BAR_SHORT, ((BAR_LONG - BAR_SHORT) / 2, 0, BAR_Z), WOOD, rot=(0, math.pi / 2, 0), v=16)
bar_slide = bpy.data.objects.new('bar_slide', None); sc.collection.objects.link(bar_slide); bar_slide.parent = post_piv; bar.parent = bar_slide

ROPE_R = 0.017


def rope_mat():
    m = bpy.data.materials.new('rope'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    tcn = t.nodes.new('ShaderNodeTexCoord'); wv = t.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'
    wv.inputs['Scale'].default_value = 60; wv.inputs['Distortion'].default_value = 2; t.links.new(tcn.outputs['Object'], wv.inputs[0])
    mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; t.links.new(wv.outputs[1], mx.inputs['Factor'])
    mx.inputs[6].default_value = (0.30, 0.22, 0.12, 1); mx.inputs[7].default_value = (0.48, 0.38, 0.22, 1); t.links.new(mx.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.8; t.links.new(wv.outputs[1], bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


ROPE = rope_mat()


def rope_obj(name, n):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = ROPE_R; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(n - 1); sp.use_smooth = True
    ob = bpy.data.objects.new(name, cu); sc.collection.objects.link(ob); ob.data.materials.append(ROPE); return ob


NR = 48
ropeA = rope_obj('ropeA', NR); ropeB = rope_obj('ropeB', NR)
# coil wound on the post (parented to it so it turns with it); grows with the turns
COIL_TURNS = 4.0; coil_pts = []
for i in range(int(COIL_TURNS * 40) + 1):
    a = i / 40 * 2 * math.pi; coil_pts.append(((POST_R + ROPE_R) * math.cos(a - math.pi / 2), (POST_R + ROPE_R) * math.sin(a - math.pi / 2), -0.25 + 0.05 * a / (2 * math.pi)))
cu = bpy.data.curves.new('coil', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = ROPE_R; cu.bevel_resolution = 3
sp = cu.splines.new('POLY'); sp.points.add(len(coil_pts) - 1)
for p, q in zip(sp.points, coil_pts): p.co = (*q, 1)
coil = bpy.data.objects.new('coil', cu); sc.collection.objects.link(coil); coil.data.materials.append(ROPE); coil.parent = post
# loop around the tree trunk
cu = bpy.data.curves.new('treeloop', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = ROPE_R; cu.bevel_resolution = 3
sp = cu.splines.new('POLY'); pts = [(TREE.x + (TRUNK_R + 0.03) * math.cos(a), TREE.y + (TRUNK_R + 0.03) * math.sin(a), TIE_Z + 0.015 * math.sin(3 * a)) for a in [i * 0.2 for i in range(34)]]
sp.points.add(len(pts) - 1)
for p, q in zip(sp.points, pts): p.co = (*q, 1)
treeloop = bpy.data.objects.new('treeloop', cu); sc.collection.objects.link(treeloop); treeloop.data.materials.append(ROPE)

# ------------------------------------------------------------------ arrows (lever explanation)
YEL = bpy.data.materials.new('arrow'); YEL.use_nodes = True; yb = YEL.node_tree.nodes['Principled BSDF']
yb.inputs['Base Color'].default_value = (1, 0.78, 0.05, 1); yb.inputs['Emission Color'].default_value = (1, 0.78, 0.05, 1); yb.inputs['Emission Strength'].default_value = 2.5


def arrow(name, length, r):
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    a = TRX.cyl(name + '_s', r, length * 0.72, (0, length * 0.36, 0), YEL, rot=(-math.pi / 2, 0, 0), v=20); a.parent = root
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=r * 2.4, depth=length * 0.28, location=(0, length * 0.86, 0), rotation=(-math.pi / 2, 0, 0))
    c = bpy.context.object; c.data.materials.append(YEL); c.parent = root
    return root


arrow_push = arrow('arrow_push', 0.55, 0.025)
arrow_pull = [arrow(f'arrow_pull{k}', 1.3, 0.05) for k in range(2)]

# ------------------------------------------------------------------ the farmer
rig, meshes = human.make('man', subdiv=1)
P = mocap.Poser(rig)
clip = mocap.Clip(f'{MOCAP}/07_05.bvh')
RATIO = P.leg / (clip.frames[0]['LeftUpLeg'][0] - clip.frames[0]['LeftFoot'][0]).length
WALK_K = 0.62                          # heavy, deliberate steps while pushing
for o in meshes: o.hide_viewport = True
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE')


def Rz(a): return Matrix.Rotation(a, 3, 'Z')


def body_dirs(yaw, R=None):
    """helpers: local (forward=-Y) -> world"""
    R = R or Rz(yaw)
    return lambda v: R @ Vector(v)


def stand(pos, yaw, t, look=(0, -1, 0), arms=None, lean=0.0, crouch=0.0):
    """standing pose with breathing; arms: dict side->(target, pole) for IK, else relaxed"""
    L = body_dirs(yaw); br = math.sin(t * 2 * math.pi / 3.6)
    P.root(Rz(yaw), Vector((pos.x, pos.y, P.root_z - crouch + 0.004 * br)))
    for i, b in enumerate(['spine05', 'spine04', 'spine03', 'spine02', 'spine01']):
        a = math.radians(lean * (0.4 + 0.15 * i) + 0.6 * br)
        P.aim(b, L((0, -math.sin(a), math.cos(a))))
    lk = Vector(look).normalized()
    P.aim('neck01', (L((0, -0.12, 1)) + lk * 0.2)); P.aim('neck02', (L((0, -0.1, 1)) + lk * 0.3)); P.aim('neck03', L((0, -0.05, 1)) + lk * 0.3)
    P.aim('head', Vector((0, 0, 1)) + lk * 0.25)
    for s, sd in (('L', 1), ('R', -1)):
        k = crouch * 1.6
        P.aim(f'upperleg01.{s}', L((0.05 * sd, -k * 0.5, -1))); P.aim(f'upperleg02.{s}', L((0.05 * sd, -k * 0.5, -1)))
        P.aim(f'lowerleg01.{s}', L((0.02 * sd, k * 0.5, -1))); P.aim(f'lowerleg02.{s}', L((0.02 * sd, k * 0.5, -1)))
        P.aim(f'foot.{s}', L((0.08 * sd, -1, -0.25)))
        if arms and s in arms:
            tgt, pole = arms[s]; P.ik_arm(s, tgt, pole); P.aim(f'wrist.{s}', tgt - P.head(f'lowerarm02.{s}')); P.grip(s, 1.0)
        else:
            P.aim(f'upperarm01.{s}', L((0.18 * sd, 0.02, -1))); P.aim(f'upperarm02.{s}', L((0.18 * sd, 0.02, -1)))
            P.aim(f'lowerarm01.{s}', L((0.1 * sd, -0.25, -1))); P.aim(f'lowerarm02.{s}', L((0.1 * sd, -0.25, -1))); P.aim(f'wrist.{s}', L((0.05 * sd, -0.2, -1))); P.grip(s, 0.35)


def seated(t, f):
    M, _ = tractor_M(t, f); R = M.to_3x3() @ Rz(math.pi)    # faces +Y with the tractor
    W = lambda p: M @ p
    e = engine(t); jolt = (0, 0.002, 0.007)[e] * random.Random(f * 7).uniform(-1, 1)
    P.root(R, W(SEAT_L) + Vector((0, 0, jolt)))
    L = lambda v: R @ Vector(v)
    lean = 14 if e == 2 else 6
    for i, b in enumerate(['spine05', 'spine04', 'spine03', 'spine02', 'spine01']):
        a = math.radians(lean * (0.3 + 0.2 * i)); P.aim(b, L((0, -math.sin(a), math.cos(a))))
    # looks forward, then over his shoulder at the spinning wheel while on the gas
    lookback = ramp(t, S['deeper'] - 0.4, S['deeper'] + 0.4) * (1 - ramp(t, S['no2'] - 0.6, S['no2']))
    yawh = math.radians(-70 * lookback); hv = L((math.sin(yawh) * 0.6, -math.cos(yawh) * 0.3, 1))
    P.aim('neck01', L((0, -0.1, 1))); P.aim('neck02', hv); P.aim('neck03', hv); P.aim('head', L((math.sin(yawh), -math.cos(yawh) * 0.2 - 0.1, 0.9)))
    for s, sd, gi in (('L', 1, 1), ('R', -1, 0)):          # facing +Y: his left is -X
        hip = P.head(f'upperleg01.{s}')
        P.ik_leg(s, W(Vector((-sd * 0.3, 0.32, 0.86))), hip + L((0.1 * sd, -1.0, 0.6)))
        P.aim(f'foot.{s}', L((0.05 * sd, -1, -0.2)))
        g = W(GRIP_L[gi])
        sh = P.head(f'upperarm01.{s}')
        P.ik_arm(s, g, sh + L((0.5 * sd, 0.2, -0.8))); P.aim(f'wrist.{s}', g - P.head(f'lowerarm02.{s}')); P.grip(s, 1.0)


def bar_points(theta, slide=0.0):
    """world points on the bar at radii (hand grips), bar direction (cos, sin)"""
    d = Vector((math.cos(theta), math.sin(theta), 0))
    return lambda r: POST + d * (r + slide) + Vector((0, 0, BAR_Z - post_down_now[0]))


post_down_now = [0.0]


def post_sink(t):
    """post bottom height: starts 0.45 above the final depth, jammed down in three blows"""
    if t < S['post']: return 0.45
    blows = [S['post'] + 0.45, S['post'] + 1.25, S['post'] + 2.05]
    d = 0.45
    for k, b in enumerate(blows):
        d -= 0.15 * ramp(t, b, b + 0.12)
    return d


# walking: one continuous lap from S['walk'] (story time); theta = angle of the bar around the post (CCW from +X)
TH0 = math.radians(-62); RB = 1.75; BEHIND = 0.42; RBODY = math.hypot(RB, BEHIND); DTH = math.atan2(BEHIND, RB)


def walk_state(t):
    ts = story(t) - story(S['walk'])
    d, hips = clip.sample(max(0.0, ts) * WALK_K)
    s = -hips.y * RATIO                 # distance walked
    th_body = TH0 - DTH + s / RBODY
    return d, hips, th_body, th_body + DTH


def theta_bar(t):
    if t < S['walk']: return TH0
    if t >= S['toughest']: return walk_state(S['toughest'] - 1 / FPS)[3]
    return walk_state(t)[3]


def rope_height_at(p, tt):
    """height of the rope above ground at horizontal point p (for stepping over it)"""
    best = 9.0
    for a, b in ((rope_endA[0], POST + Vector((0, -0.1, 0.3))), (POST + Vector((0, 0.1, 0.35)), TREE + Vector((0, -TRUNK_R, TIE_Z)))):
        ab = (b - a); ab2 = Vector((ab.x, ab.y)).length_squared
        u = max(0, min(1, ((p.x - a.x) * ab.x + (p.y - a.y) * ab.y) / ab2)); q = a + ab * u
        dist = math.hypot(p.x - q.x, p.y - q.y)
        if dist < best: best, hq = dist, q.z
    return best, hq


rope_endA = [HOOK_L.copy()]


def pushing(t, f):
    d, hips, thb, thbar = walk_state(t)
    R = Rz(thb + math.pi)           # canonical clip faces -Y -> tangent direction
    c = POST + Vector((math.cos(thb), math.sin(thb), 0)) * RBODY
    # clip lateral sway (x) applied radially, small
    radial = Vector((math.cos(thb), math.sin(thb), 0))
    pos = c + radial * (hips.x * RATIO * 0.5); pos.z = P.root_z + (hips.z - clip.hips_z) * RATIO - 0.03
    dd = {m: (R @ h, R @ tl) for m, (h, tl) in d.items()}
    P.from_clip(dd, hips_pos=pos)
    # lean into the bar
    tang = Vector((-math.sin(thb), math.cos(thb), 0)); lat = tang.cross(Vector((0, 0, 1)))
    Rl = Matrix.Rotation(math.radians(-17), 3, lat)        # positive would lean him backwards
    chain = ['spine05', 'spine04', 'spine03', 'spine02', 'spine01', 'neck01', 'neck02', 'neck03', 'head']
    orig = {b: (rig.pose.bones[b].tail - rig.pose.bones[b].head).copy() for b in chain}
    for b in chain: P.aim(b, Rl @ orig[b])
    # step over the rope
    for s in ('L', 'R'):
        ank = P.head(f'foot.{s}'); dist, hz = rope_height_at(ank, t)
        # only the SWINGING foot steps over the rope; a planted foot stays on the ground (rope passes above it)
        sw = max(0.0, min(1.0, (ank.z - ground_h(ank.x, ank.y) - 0.085) / 0.05))
        lift = max(0.0, (hz - ground_h(ank.x, ank.y) + 0.12) * (1 - dist / 0.32)) * sw if dist < 0.32 else 0.0
        if lift > 0.01:
            hip = P.head(f'upperleg01.{s}')
            P.ik_leg(s, ank + Vector((0, 0, lift)), hip + tang * 1.0 + Vector((0, 0, 0.3)))
            P.aim(f'foot.{s}', tang + Vector((0, 0, -0.3)))
    # hands on the bar
    bp = bar_points(thbar)
    for s, r in (('L', RB - 0.28), ('R', RB + 0.22)):      # post is on his left (CCW)
        tgt = bp(r) + Vector((0, 0, 0.035)) - tang * 0.03
        sh = P.head(f'upperarm01.{s}')
        P.ik_arm(s, tgt, sh + Vector((0, 0, -0.9)) - tang * 0.3); P.aim(f'wrist.{s}', tgt - P.head(f'lowerarm02.{s}') + tang * 0.2); P.grip(s, 1.0)
    return thbar


def hold_bar(t, thbar, slide=0.0, effort=0.0):
    thb = thbar - DTH; c = POST + Vector((math.cos(thb), math.sin(thb), 0)) * RBODY
    tang = Vector((-math.sin(thb), math.cos(thb), 0)); yaw = math.atan2(tang.x, -tang.y)
    bp = bar_points(thbar, slide)
    arms = {}
    for s, r in (('L', RB - 0.28), ('R', RB + 0.22)):
        tgt = bp(r) + Vector((0, 0, 0.035)) - tang * 0.03
        arms[s] = (tgt, c + Vector((0, 0, 0.6)) - tang * 0.4)
    stand(c, yaw, t, look=tang + Vector((0, 0, -0.15)), arms=arms, lean=10 + 8 * effort, crouch=0.03 + 0.02 * effort)


# rope state ------------------------------------------------------------------
def slack_line(a, b, n, slack, seed, lift_ends=True):
    """rope lying on the ground between a and b with lazy S-bends"""
    rnd = random.Random(seed); ph = rnd.uniform(0, 6); out = []
    ab = b - a; side = Vector((-ab.y, ab.x, 0)).normalized()
    for i in range(n):
        u = i / (n - 1); p = a.lerp(b, u)
        wig = slack * (math.sin(u * 7.0 + ph) * 0.6 + math.sin(u * 13 + ph * 2) * 0.25) * math.sin(math.pi * u)
        q = p + side * wig
        gz = ground_h(q.x, q.y) + ROPE_R * 0.8
        # ends stay at their tie points; rope drops to the ground quickly
        za = a.z; zb = b.z
        k1 = max(0.0, 1 - u * (ab.length / 0.9)); k2 = max(0.0, 1 - (1 - u) * (ab.length / 0.9))
        z = gz + (za - gz) * k1 ** 1.6 + (zb - gz) * k2 ** 1.6
        out.append(Vector((q.x, q.y, z)))
    return out


def taut_line(a, b, n, sag, vib, t, seed):
    out = []; ab = b - a; side = Vector((-ab.y, ab.x, 0)).normalized()
    for i in range(n):
        u = i / (n - 1); p = a.lerp(b, u); s = math.sin(math.pi * u)
        p = p + Vector((0, 0, -sag * s)) + side * (vib * s * math.sin(t * 2 * math.pi * 11 + seed) ) + Vector((0, 0, vib * 0.6 * s * math.sin(t * 2 * math.pi * 7 + seed)))
        p.z = max(p.z, ground_h(p.x, p.y) + ROPE_R)
        out.append(p)
    return out


def set_rope(ob, pts, f):
    sp = ob.data.splines[0]
    for p, q in zip(sp.points, pts):
        p.co = (q.x, q.y, q.z, 1); p.keyframe_insert('co', frame=f)


def key_vis(ob, f, vis):
    ob.hide_render = not vis; ob.keyframe_insert('hide_render', frame=f)


# ------------------------------------------------------------------ per-frame bake
prev_vis = {}


def vis(ob, f, v):
    if prev_vis.get(ob.name) != v:
        key_vis(ob, f, v); prev_vis[ob.name] = v


bpy.context.view_layer.update()
import time as _time
_t0 = _time.time()
NBAKE = int(os.environ.get('NBAKE', NF))
BAKE = [int(x) for x in os.environ['FRAMES'].split(',')] if os.environ.get('FRAMES') else range(1, NBAKE + 1)
for f in BAKE:
    t = (f - 1) / FPS
    M, ty = tractor_M(t, f)
    hook = M @ HOOK_L; rope_endA[0] = hook
    # --- post + bar
    sink = post_sink(t); post_down_now[0] = 0.0
    post_piv.location = POST + Vector((0, 0, sink - 0.3)); post_piv.keyframe_insert('location', frame=f)
    thb = theta_bar(t)
    post_piv.rotation_euler = (0, 0, thb); post_piv.keyframe_insert('rotation_euler', frame=f)
    post_top_z = post_piv.location.z + POST_H
    slide = -1.6 * (1 - ramp(t, S['bar'] + 0.25, S['bar'] + 1.5))
    bar_slide.location = (slide, 0, 0); bar_slide.keyframe_insert('location', frame=f)
    vis(post, f, t >= S['post']); vis(bar, f, t >= S['bar'])
    # bar world height follows the post
    post_down_now[0] = -(post_piv.location.z)          # bar_points adds POST + BAR_Z - post_down -> real bar height
    # --- ropes
    tension = ramp(story(t), story(S['walk']) + 0.5, story(S['tension']) + 1.2)
    turns = max(0.0, (thb - TH0)) / (2 * math.pi)
    coil.data.bevel_factor_end = min(1.0, 0.08 + turns / COIL_TURNS * 1.0 + 0.04 * tension); coil.data.keyframe_insert('bevel_factor_end', frame=f)
    vis(coil, f, t >= S['post'] + 2.2)
    vib = 0.004 * tension * (1 + (S['sudden'] <= t < S['move'] + 1.0) * 1.5)
    pz = post_piv.location.z + 0.75
    if t < S['rope']:
        vis(ropeA, f, False); vis(ropeB, f, False); vis(treeloop, f, False)
    elif t < S['tree']:
        # rope from the hook to Mike's right hand while he walks it out
        hand = rig.pose.bones['wrist.R'].tail.copy() if f > 1 else hook
        vis(ropeA, f, True); vis(ropeB, f, False); vis(treeloop, f, False)
        pts = slack_line(hook, hand, NR, 0.25, 3); set_rope(ropeA, pts, f)
    else:
        vis(ropeA, f, True); vis(ropeB, f, True); vis(treeloop, f, True)
        tie = TREE + Vector((-0.02, -TRUNK_R - 0.02, TIE_Z))
        if t < S['post'] + 2.2:
            mid = POST + Vector((0.05, 0, ground_h(0.05, POST.y) + ROPE_R))
            a_end = mid; b_start = mid
        else:
            cz = post_piv.location.z + POST_H / 2 - 0.25
            a_end = POST + Vector((0.0, -(POST_R + ROPE_R), cz)); b_start = POST + Vector((0.0, POST_R + ROPE_R, cz + 0.025 + 0.05 * turns))
        if tension < 0.999:
            sa = slack_line(hook, a_end, NR, 0.22 * (1 - tension), 5); sb = slack_line(b_start, tie, NR, 0.3 * (1 - tension), 9)
            ta = taut_line(hook, a_end, NR, 0.05, 0, t, 1); tb = taut_line(b_start, tie, NR, 0.06, 0, t, 2)
            k = ease(tension)
            set_rope(ropeA, [p.lerp(q, k) for p, q in zip(sa, ta)], f); set_rope(ropeB, [p.lerp(q, k) for p, q in zip(sb, tb)], f)
        else:
            set_rope(ropeA, taut_line(hook, a_end, NR, 0.015, vib, t, 1), f); set_rope(ropeB, taut_line(b_start, tie, NR, 0.02, vib, t, 2), f)
    # --- arrows (lever beat)
    show_push = S['muscle'] <= t < S['sudden']; show_pull = S['pull'] <= t < S['sudden']
    bp = bar_points(thb)
    tang = Vector((-math.sin(thb), math.cos(thb), 0))
    arrow_push.location = bp(BAR_LONG + 0.1) + Vector((0, 0, 0.12)) - tang * 0.25
    arrow_push.rotation_euler = (0, 0, math.atan2(-tang.x, tang.y))
    sp_ = ramp(t, S['muscle'], S['muscle'] + 0.25) * (1 - ramp(t, S['sudden'] - 0.25, S['sudden']))
    arrow_push.scale = (max(sp_, 0.001),) * 3
    arrow_push.keyframe_insert('location', frame=f); arrow_push.keyframe_insert('rotation_euler', frame=f); arrow_push.keyframe_insert('scale', frame=f)
    spl = ramp(t, S['pull'], S['pull'] + 0.3) * (1 - ramp(t, S['sudden'] - 0.25, S['sudden']))
    for k, ar in enumerate(arrow_pull):
        a = hook.lerp(POST, 0.25 + 0.35 * k) + Vector((0.28, 0, 0.35))
        dirv = (POST - hook); ar.location = a; ar.rotation_euler = (0, 0, math.atan2(-dirv.x, dirv.y)); ar.scale = (max(spl, 0.001),) * 3
        ar.keyframe_insert('location', frame=f); ar.keyframe_insert('rotation_euler', frame=f); ar.keyframe_insert('scale', frame=f)
    # --- the farmer
    P.reset()
    if t < S['no2']:
        seated(t, f)
    elif t < S['rope']:
        pos = Vector((-1.75, 0.5, 0)); look_seq = [(S['no2'], (1, 0.3, -0.3)), (S['winch'], (0.4, 1, -0.05)), (S['truck'], (-0.6, -1, 0)), (S['quit'], (0.1, 1, 0.05))]
        lk = look_seq[0][1]
        for ts_, v in look_seq:
            if t >= ts_: lk = v
        stand(pos, math.pi / 2, t, look=lk)
    elif t < S['tree']:
        # walks the rope out towards the tree (facing +Y)
        d, hips = clip.sample((t - S['rope']) * 0.95)
        R = Rz(math.pi); pos = Vector((-0.45, 2.75, 0)) + R @ Vector((hips.x, hips.y, 0)) * RATIO
        pos.z = P.root_z + (hips.z - clip.hips_z) * RATIO - 0.02
        P.from_clip({m: (R @ h, R @ tl) for m, (h, tl) in d.items()}, hips_pos=pos)
        sh = P.head('upperarm01.R'); P.ik_arm('R', sh + Vector((-0.12, -0.25, -0.55)), sh + Vector((-0.3, 0, -0.3))); P.grip('R', 1.0)
    elif t < S['post']:
        tie = TREE + Vector((-0.02, -TRUNK_R - 0.05, TIE_Z))
        wob = 0.03 * math.sin(t * 7)
        arms = {'R': (tie + Vector((0.09 + wob, -0.02, 0.02)), Vector((1.0, 12.6, 0.8))), 'L': (tie + Vector((-0.08, -0.03, -0.01 - wob)), Vector((-0.6, 12.6, 0.8)))}
        stand(Vector((0.18, 12.98, 0)), math.pi, t, look=(0, 1, -0.5), arms=arms, lean=9, crouch=0.08)
    elif t < S['bar']:
        top = POST + Vector((0, 0, post_piv.location.z + POST_H))
        push = 0.0
        for b_ in (S['post'] + 0.45, S['post'] + 1.25, S['post'] + 2.05):
            push += math.exp(-((t - b_ - 0.05) / 0.12) ** 2)
        zg = min(top.z - 0.07, 1.12)           # grip the post at chest height (hands never above the head)
        arms = {'R': (Vector((POST.x + POST_R + 0.03, POST.y + 0.06, zg)), Vector((0.9, 7.6, 0.6))), 'L': (Vector((POST.x + POST_R + 0.03, POST.y - 0.06, zg - 0.16)), Vector((0.9, 6.4, 0.6)))}
        stand(Vector((0.52, 7.0, 0)), -math.pi / 2, t, look=(-1, 0, -0.6), arms=arms, lean=22 + 8 * push, crouch=0.05 + 0.06 * push)
    elif t < S['walk']:
        sl = bar_slide.location.x
        hold_bar(t, TH0, slide=sl, effort=1.0 if t < S['bar'] + 1.5 else 0.2)
    elif t < S['toughest']:
        pushing(t, f)
    else:
        hold_bar(t, theta_bar(t), effort=0.0)
    P.key(f)
    if os.environ.get('DEBUG'):
        print('DBG', f, round(t, 2), tuple(round(x, 2) for x in P.head('root')), 'foot', tuple(round(x, 2) for x in (P.tail('foot.L') - P.head('foot.L')).normalized()), flush=True)
    if f % 24 == 0: print('baked', f, '/', NF, round(_time.time() - _t0, 1), flush=True)

bpy.ops.object.mode_set(mode='OBJECT')
for o in meshes: o.hide_viewport = False
for ob in (ropeA, ropeB):
    if ob.data.animation_data:
        for fc in ob.data.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'

# ------------------------------------------------------------------ cameras (one per shot, bound with markers)
mann = lambda: rig.pose.bones


def cam_shot(name, t0, t1, p0, p1, q0, q1, lens, fstop=4.0, focus=None, shake=1.0):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36
    cd.dof.use_dof = fstop < 20; cd.dof.aperture_fstop = fstop
    cam = bpy.data.objects.new(name, cd); sc.collection.objects.link(cam)
    f0, f1 = int(t0 * FPS) + 1, int(t1 * FPS) + 1
    for f in range(f0, f1 + 1):
        u = ease((f - f0) / max(1, f1 - f0)) if True else 0
        p = Vector(p0).lerp(Vector(p1), u); q = Vector(q0).lerp(Vector(q1), u)
        tt = (f - 1) / FPS
        p = p + Vector((math.sin(tt * 1.3 + 1), math.sin(tt * 1.7 + 2), math.sin(tt * 1.1)) ) * 0.006 * shake
        cam.location = p; cam.rotation_euler = (q - p).to_track_quat('-Z', 'Y').to_euler()
        cam.rotation_euler.x += math.sin(tt * 2.3) * 0.0025 * shake; cam.rotation_euler.z += math.sin(tt * 1.9 + 0.5) * 0.0025 * shake
        cd.dof.focus_distance = ((Vector(focus(tt)) if focus else q) - p).length
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cd.keyframe_insert('dof.focus_distance', frame=f)
    mk = sc.timeline_markers.new(name, frame=f0); mk.camera = cam
    return cam


def at(t): return t


def mike_chest(tt):
    f = int(tt * FPS) + 1; sc.frame_set(f); return rig.matrix_world @ rig.pose.bones['spine01'].head


SH = []
X = S
SH.append(('c00_hook', X['hook'], X['rain'], (-2.7, -1.4, 0.32), (-2.35, -0.95, 0.38), (-0.75, 0.05, 0.42), (-0.75, 0.05, 0.5), 24, 4.0))
SH.append(('c01_wide', X['rain'], X['gas'], (7.5, -6.5, 4.8), (5.6, -4.6, 2.6), (0, 2.0, 0.6), (0, 1.6, 0.9), 26, 8.0))
SH.append(('c02_gas', X['gas'], X['deeper'], (1.9, 3.1, 1.85), (1.7, 2.8, 1.8), (0, -0.25, 1.75), (0, -0.25, 1.72), 38, 2.8))
SH.append(('c03_deeper', X['deeper'], X['no2'], (1.75, -2.9, 0.45), (1.55, -2.5, 0.42), (0.72, 0.0, 0.45), (0.72, 0.0, 0.42), 26, 4.0))
SH.append(('c04_no2', X['no2'], X['winch'], (-7.5, 7.5, 3.6), (-7.0, 6.8, 3.2), (-0.8, 0.5, 0.7), (-0.8, 0.5, 0.7), 24, 11.0))
SH.append(('c05_winch', X['winch'], X['truck'], (1.35, 3.85, 0.65), (1.2, 3.7, 0.62), (0, 2.2, 0.48), (0, 2.2, 0.48), 35, 3.2))
SH.append(('c06_truck', X['truck'], X['quit'], (4.5, -15.0, 1.7), (3.0, -15.0, 1.7), (0, 0.5, 1.0), (-0.6, 0.5, 1.0), 50, 16.0))
SH.append(('c07_quit', X['quit'], X['rope'], (-0.55, 2.05, 1.62), (-0.75, 1.8, 1.6), (-1.75, 0.5, 1.6), (-1.75, 0.5, 1.6), 50, 2.8))
SH.append(('c08_rope', X['rope'], X['tree'], (2.6, 2.0, 1.25), (2.6, 4.6, 1.25), (-0.4, 3.4, 0.9), (-0.4, 6.0, 0.9), 26, 5.6))
SH.append(('c09_tree', X['tree'], X['post'], (2.4, 11.85, 1.0), (2.25, 12.0, 1.0), (0.2, 13.6, 0.85), (0.2, 13.6, 0.85), 28, 4.0))
SH.append(('c10_post', X['post'], X['bar'], (-1.45, 5.65, 0.85), (-1.3, 5.8, 0.85), (0.15, 7.0, 0.7), (0.15, 7.0, 0.7), 30, 4.0))
SH.append(('c11_bar', X['bar'], X['crazy'], (1.35, 8.1, 1.35), (1.2, 7.95, 1.3), (0.2, 6.6, 1.0), (0.1, 6.8, 1.0), 34, 4.0))
SH.append(('c12_crazy', X['crazy'], X['walk'], (7.0, 2.5, 5.2), (6.2, 10.5, 4.8), (0, 6.0, 0.4), (0, 6.5, 0.4), 22, 11.0))
SH.append(('c13_walk', X['walk'], X['twist'], (4.3, 9.1, 0.55), (4.1, 9.4, 0.6), (0.3, 5.0, 0.85), (0.2, 5.3, 0.85), 20, 6.0))
SH.append(('c14_twist', X['twist'], X['tension'], (0.95, 7.75, 0.42), (0.85, 7.7, 0.45), (0, 7.0, 0.42), (0, 7.0, 0.45), 50, 3.2))
SH.append(('c15_tension', X['tension'], X['lever'], (0.32, 3.75, 0.28), (0.3, 3.9, 0.3), (0, 7.0, 0.55), (0, 7.0, 0.55), 35, 8.0))
SH.append(('c16_lever', X['lever'], X['sudden'], (3.2, 4.2, 6.2), (3.6, 5.6, 6.4), (0.1, 7.0, 0.3), (0.1, 7.0, 0.3), 24, 16.0))
SH.append(('c17_sudden', X['sudden'], X['move'], (-2.0, 1.6, 0.42), (-1.9, 1.5, 0.42), (-0.72, -0.05, 0.42), (-0.72, -0.05, 0.42), 28, 4.0))
SH.append(('c18_move', X['move'], X['same'], (0.15, -3.6, 0.55), (0.1, -3.3, 0.6), (0, 1.0, 0.8), (0, 1.3, 0.8), 28, 8.0))
SH.append(('c19_same', X['same'], X['dragged'], (5.8, 1.0, 1.15), (5.8, 1.9, 1.2), (0, 1.6, 0.8), (0, 2.3, 0.8), 24, 11.0))
SH.append(('c20_dragged', X['dragged'], X['windlass'], None, None, None, None, 26, 4.0))
SH.append(('c21_windlass', X['windlass'], X['toughest'], (3.1 * math.cos(math.radians(190)), 7 + 3.1 * math.sin(math.radians(190)), 1.5),
           (3.1 * math.cos(math.radians(250)), 7 + 3.1 * math.sin(math.radians(250)), 1.25), (0, 7, 0.6), (0, 7, 0.55), 30, 5.6))
SH.append(('c22_end', X['toughest'], X['end'], (4.8, 11.8, 1.0), (6.4, 13.4, 4.2), (-0.45, 6.0, 0.8), (-0.35, 5.4, 0.5), 24, 11.0))
for name, t0, t1, p0, p1, q0, q1, lens, fs in SH:
    if p0 is None:      # heroic low shot travelling ahead of Mike
        f0, f1 = int(t0 * FPS) + 1, int(t1 * FPS) + 1
        cd = bpy.data.cameras.new(name); cd.lens = lens; cd.dof.use_dof = True; cd.dof.aperture_fstop = fs
        cam = bpy.data.objects.new(name, cd); sc.collection.objects.link(cam)
        for f in range(f0, f1 + 1):
            tt = (f - 1) / FPS; _, _, thb, _ = walk_state(tt)
            c = POST + Vector((math.cos(thb), math.sin(thb), 0)) * RBODY
            a2 = thb + 0.95; p = POST + Vector((math.cos(a2), math.sin(a2), 0)) * 3.2 + Vector((0, 0, 0.42))
            q = c + Vector((0, 0, 1.15))
            cam.location = p; cam.rotation_euler = (q - p).to_track_quat('-Z', 'Y').to_euler(); cd.dof.focus_distance = (q - p).length
            cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cd.keyframe_insert('dof.focus_distance', frame=f)
        mk = sc.timeline_markers.new(name, frame=f0); mk.camera = cam
    else:
        cam_shot(name, t0, t1, p0, p1, q0, q1, lens, fs)
sc.camera = bpy.data.objects['c00_hook']

# shots + timeline for the editor/audio scripts
json.dump(dict(fps=FPS, frames=NF, S=S, slow=SLOW, shots=[(n, t0, t1) for n, t0, t1, *_ in SH]), open(f'{ROOT}/work/timeline.json', 'w'), indent=1)

if argv and argv[0] == 'test':          # render the baked test frames: test OUTDIR PCT SAMPLES
    sc.render.resolution_percentage = int(argv[2]); sc.cycles.samples = int(argv[3])
    for f in BAKE:
        sc.frame_set(f); sc.render.filepath = os.path.join(argv[1], f't_{f:04d}.png'); bpy.ops.render.render(write_still=True)
if argv and argv[0] == 'build':
    out = os.path.abspath(argv[1])
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
    print('SAVED', out, NF)
