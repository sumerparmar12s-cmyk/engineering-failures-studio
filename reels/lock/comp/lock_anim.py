"""Animated pin-tumbler lock (self-made 3D, Blender EEVEE). Renders transparent RGBA PNGs per shot.
usage: blender -b --python lock_anim.py -- SHOT [f0 f1] [samples]
shots: intro, explode, jam, wrong, right, turn   (30 fps, frame numbers from 0)"""
import bpy, math, sys, os
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHOT = argv[0]
LEN = dict(intro=80, explode=74, jam=110, wrong=137, right=108, turn=78)
F0 = int(argv[1]) if len(argv) > 1 else 0; F1 = int(argv[2]) if len(argv) > 2 else LEN[SHOT]
SAMPLES = int(argv[3]) if len(argv) > 3 else 16
OUT = f'{R}/work/3d/{SHOT}'; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE_NEXT'; ee = sc.eevee
ee.taa_render_samples = SAMPLES; ee.use_raytracing = False; ee.ray_tracing_options.resolution_scale = '1'
ee.use_shadows = True; ee.shadow_ray_count = 1; ee.use_gtao = True
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.film_transparent = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
# ---------- world: studio HDRI (lighting + reflections only; background is composited later) ----------
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(f'{R}/hdri/studio.hdr')
bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = 1.3; o = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(env.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], o.inputs[0])
def area(loc, energy, size, col=(1, 1, 1)):
    bpy.ops.object.light_add(type='AREA', location=loc); L = bpy.context.object; L.data.energy = energy; L.data.size = size; L.data.color = col
    L.rotation_euler = (Vector((0, 0, 0.5)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return L
area((-4, -6, 7), 900, 5); area((6, 3, 4), 500, 4, (0.8, 0.9, 1.0)); area((0, -8, -2), 200, 6, (1, 0.95, 0.85))
# ---------- materials ----------
def principled(name, col, metal=0.0, rough=0.3, emit=None, es=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = metal; b.inputs['Roughness'].default_value = rough
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = es
    return m
def glass(name, tint=(1, 1, 1), body=0.06):
    """clear acrylic look: fresnel-weighted glossy edges over a nearly transparent body"""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); m.surface_render_method = 'BLENDED'; m.use_backface_culling = False
    out = t.nodes.new('ShaderNodeOutputMaterial'); lw = t.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.25
    gl = t.nodes.new('ShaderNodeBsdfPrincipled'); gl.inputs['Base Color'].default_value = (*tint, 1); gl.inputs['Roughness'].default_value = 0.04; gl.inputs['Coat Weight'].default_value = 1.0
    tr = t.nodes.new('ShaderNodeBsdfTransparent'); tr.inputs[0].default_value = (*tint, 1)
    mx = t.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'; mx.inputs[1].default_value = 0.55; mx.inputs[2].default_value = body
    t.links.new(lw.outputs['Fresnel'], mx.inputs[0])
    mix = t.nodes.new('ShaderNodeMixShader'); t.links.new(mx.outputs[0], mix.inputs[0]); t.links.new(tr.outputs[0], mix.inputs[1]); t.links.new(gl.outputs[0], mix.inputs[2])
    t.links.new(mix.outputs[0], out.inputs[0]); return m
BRASS = principled('brass', (0.92, 0.66, 0.28), 1.0, 0.17)
GOLDPIN = principled('goldpin', (0.95, 0.7, 0.3), 1.0, 0.15)
STEEL = principled('steel', (0.86, 0.87, 0.9), 1.0, 0.17)
SPRINGM = principled('spring', (0.82, 0.83, 0.86), 1.0, 0.22)
KEYM = principled('key', (0.93, 0.7, 0.3), 1.0, 0.2)
RED = principled('redpin', (0.95, 0.35, 0.3), 1.0, 0.25, emit=(1.0, 0.08, 0.05), es=6.0)
LINE = principled('line', (1, 0.85, 0.2), 0.0, 0.5, emit=(1.0, 0.78, 0.1), es=0.0)
SHELL = glass('shell', (0.92, 0.97, 1.0), 0.015); PLUGG = glass('plugg', (1.0, 0.86, 0.55), 0.04)
def fin(o, m, smooth=True, bevel=0.0):
    o.data.materials.append(m)
    if smooth and hasattr(o.data, 'polygons'):
        for p in o.data.polygons: p.use_smooth = True
    if bevel: md = o.modifiers.new('b', 'BEVEL'); md.width = bevel; md.segments = 3; md.limit_method = 'ANGLE'
    return o
def cyl(loc, r, d, m, rot=(0, 0, 0), v=48, bevel=0.0, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot); o = fin(bpy.context.object, m, True, bevel)
    if parent: o.parent = parent
    return o
def box(loc, size, m, bevel=0.0, parent=None):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.scale = [s / 2 for s in size]; bpy.ops.object.transform_apply(scale=True)
    fin(o, m, False, bevel)
    if parent: o.parent = parent
    return o
# ---------- lock geometry (units ~ cm, plug axis = X, key enters from -X) ----------
PX = [-1.0, -0.5, 0.0, 0.5, 1.0]
CUT = [0.18, -0.06, 0.26, 0.04, -0.12]           # right key: blade top under each pin
WRONG = [0.18, 0.30, -0.10, 0.04, 0.22]          # wrong key
RP, SHEAR, TOP, FLOOR = 0.62, 0.62, 2.1, -0.30
LK = [SHEAR - h - 0.1 for h in CUT]                     # key pin lengths (cut to match the right key)
DL = 0.5                                          # driver pin length
plug = bpy.data.objects.new('plug', None); sc.collection.objects.link(plug)
cyl((0, 0, 0), 0.97, 3.4, SHELL, rot=(0, math.pi / 2, 0), v=96)                     # housing body
box((0, 0, 1.42), (2.9, 1.05, 1.9), SHELL, bevel=0.14)                              # tower over the pins
for px in PX: cyl((px, 0, 1.45), 0.15, 1.65, SHELL, v=32)                           # pin chambers
cyl((0, 0, 0), RP, 3.3, PLUGG, rot=(0, math.pi / 2, 0), v=96, parent=plug)          # plug (core)
# brass front ring with keyway, and back cam
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=0.99, depth=0.16, location=(-1.78, 0, 0), rotation=(0, math.pi / 2, 0)); ring = fin(bpy.context.object, BRASS, True, 0.03)
cut_ = box((-1.78, 0, 0), (0.5, 1.26, 1.26), BRASS); ring_b = ring.modifiers.new('h', 'BOOLEAN'); ring_b.object = cut_; cut_.hide_render = True; cut_.hide_viewport = True
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=RP, depth=0.12, location=(-1.76, 0, 0), rotation=(0, math.pi / 2, 0)); face = fin(bpy.context.object, BRASS, True, 0.02); face.parent = plug
kw = box((-1.76, 0, 0.02), (0.4, 0.17, 0.82), BRASS); fb = face.modifiers.new('kw', 'BOOLEAN'); fb.object = kw; kw.hide_render = True; kw.hide_viewport = True
# mounting plate (door side) and bolt
plate = box((2.05, 0, 0), (0.16, 2.6, 5.2), BRASS, bevel=0.05)
for z in (1.9, -1.9): cyl((1.96, 0, z), 0.16, 0.06, STEEL, rot=(0, math.pi / 2, 0), v=32, bevel=0.02)
cam_arm = box((1.82, 0, -0.75), (0.12, 0.32, 1.1), STEEL, bevel=0.03, parent=plug)
bolt = box((2.45, 0.9, -1.55), (0.6, 2.2, 0.55), BRASS, bevel=0.06)
BOLT_Y0 = 0.9
# shear line glow (thin bar along the gap between plug and housing, at the pin side)
shear = cyl((0, 0, SHEAR + 0.005), 0.018, 2.9, LINE, rot=(0, math.pi / 2, 0), v=16)
# ---------- key: extruded blade + bow, built in key coordinates (x = 0 when fully in) ----------
def blade_profile(cuts):
    pts = [(-1.75, -0.40), (-1.75, 0.42), (-1.35, 0.42)]
    for i, (px, h) in enumerate(zip(PX, cuts)):
        pts.append((px - 0.16, h + 0.0)); pts.append((px + 0.04, h))
        nxt = cuts[i + 1] if i + 1 < len(cuts) else -0.05
        if i + 1 < len(cuts): pts.append((px + 0.25, max(h, nxt) + 0.14))
    pts += [(1.32, 0.25), (1.62, -0.12), (1.62, -0.40)]
    return pts
def top_at(cuts, x):
    """blade top height at key-x (None outside the blade)"""
    pts = blade_profile(cuts)[1:-1]
    if x < -1.75 or x > 1.62: return None
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        if x0 <= x <= x1 and x1 > x0: return z0 + (z1 - z0) * (x - x0) / (x1 - x0)
    return -0.4
def make_key(name, cuts):
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root); root.parent = plug
    pts = blade_profile(cuts); me = bpy.data.meshes.new(name + 'b'); n = len(pts); vs = []
    for y in (-0.075, 0.075): vs += [(x, y, z) for x, z in pts]
    faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    me.from_pydata(vs, [], faces); me.update(); b = bpy.data.objects.new(name + 'b', me); sc.collection.objects.link(b); fin(b, KEYM, False, 0.025); b.parent = root
    b.modifiers.new('wn', 'WEIGHTED_NORMAL')
    g = box((-1.65, 0, 0.0), (0.06, 0.2, 0.75), KEYM, bevel=0.02, parent=root)                       # groove rib look
    box((-2.1, 0, 0.0), (0.7, 0.16, 0.95), KEYM, bevel=0.05, parent=root)                          # neck
    bow = cyl((-3.05, 0, 0.0), 0.95, 0.17, KEYM, rot=(math.pi / 2, 0, 0), v=96, bevel=0.05, parent=root)
    h = cyl((-3.35, 0, 0.0), 0.28, 0.4, KEYM, rot=(math.pi / 2, 0, 0), v=48); hb = bow.modifiers.new('hole', 'BOOLEAN'); hb.object = h; h.hide_render = True; h.hide_viewport = True
    return root
KEY_R = make_key('keyR', CUT); KEY_W = make_key('keyW', WRONG)
# ---------- pins + springs ----------
KP, DR, SP = [], [], []
for i, px in enumerate(PX):
    kp = cyl((px, 0, 0), 0.115, LK[i], GOLDPIN, v=40, bevel=0.035); KP.append(kp)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=0.02, radius2=0.115, depth=0.1, location=(px, 0, -LK[i] / 2 - 0.05)); tipc = fin(bpy.context.object, GOLDPIN); tipc.parent = kp; tipc.matrix_parent_inverse = kp.matrix_world.inverted()
    DR.append(cyl((px, 0, 0), 0.115, DL, STEEL, v=40, bevel=0.035))
    cu = bpy.data.curves.new('spr', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.017; cu.bevel_resolution = 4; s = cu.splines.new('POLY'); N = 10 * 20; s.points.add(N - 1)
    for j in range(N):
        a = j / 20 * 2 * math.pi; s.points[j].co = (0.097 * math.cos(a), 0.097 * math.sin(a), -j / (N - 1), 1)   # unit height, hangs down from origin
    so = bpy.data.objects.new('spring', cu); sc.collection.objects.link(so); so.data.materials.append(SPRINGM); so.location = (px, 0, TOP); SP.append(so)
# ---------- camera ----------
cd = bpy.data.cameras.new('cam'); cd.lens = 50; cd.dof.use_dof = True; cd.dof.aperture_fstop = 5.6; cd.clip_start = 0.1
CAM = bpy.data.objects.new('cam', cd); sc.collection.objects.link(CAM); sc.camera = CAM
def look(pos, tgt, lens):
    CAM.location = pos; CAM.rotation_euler = (Vector(tgt) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens; cd.dof.focus_distance = (Vector(tgt) - Vector(pos)).length
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, u): return [p + (q - p) * u for p, q in zip(a, b)]
# ---------- state ----------
def set_state(key=None, kin=0.0, turn=0.0, explode=0.0, focus=None, jig=0.0, line=0.0, red=None):
    """kin 0..1 key insertion; turn degrees; explode 0..1 separates pin stack `focus`"""
    for k in (KEY_R, KEY_W):
        on = k is key; k.hide_render = not on
        for c in k.children_recursive: c.hide_render = not on
    cuts = CUT if key is KEY_R else WRONG; off = -(1 - kin) * 4.2
    if key is not None: key.location = (off, 0, 0)
    plug.rotation_euler = (math.radians(turn + jig), 0, 0)
    for i, px in enumerate(PX):
        zb = FLOOR
        if key is not None:
            h = top_at(cuts, px - off)
            if h is not None: zb = max(FLOOR, h)
        e = explode if focus == i else 0.0
        zk = zb + 0.1 + LK[i] / 2 - 0.25 * e; zd = zb + 0.1 + LK[i] + DL / 2 + 0.005 + 0.45 * e
        KP[i].location = (px, 0, zk); DR[i].location = (px, 0, zd)
        KP[i].data.materials[0] = RED if red == i else GOLDPIN
        for c in KP[i].children: c.data.materials[0] = RED if red == i else GOLDPIN
        if turn > 0.5:                                    # key pins ride with the turning plug
            a = math.radians(turn); KP[i].location = (px, -math.sin(a) * zk, math.cos(a) * zk); KP[i].rotation_euler = (a, 0, 0)
        else: KP[i].rotation_euler = (0, 0, 0)
        top_d = zd + DL / 2 + 0.6 * e; SP[i].scale = (1, 1, max(0.2, TOP - top_d))
    LINE.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = line
    by = BOLT_Y0 - 1.0 * clamp(turn / 90); bolt.location = (2.45, by, -1.55)
def render(f):
    sc.render.filepath = f'{OUT}/{f:04d}.png'; bpy.ops.render.render(write_still=True)
# ---------- shots ----------
for f in range(F0, F1):
    u = f / max(1, LEN[SHOT] - 1); t = f / 30
    if SHOT == 'intro':      # slow orbit, no key, pins resting down
        set_state(None); a = math.radians(-120 + 50 * ease(u)); r = 8.6
        look((math.cos(a) * r * 0.5 + 0.3, math.sin(a) * r, 2.6 - 0.6 * u), (0.1, 0, 0.75), 30)
    elif SHOT == 'explode':  # one pin stack separates: gold key pin, silver driver pin, spring
        set_state(None, explode=ease((t - 0.2) / 1.0), focus=2)
        look(lerp((-1.6, -6.4, 1.6), (-0.9, -5.6, 1.2), ease(u)), (0, 0, 0.95), 45)
    elif SHOT == 'jam':      # no key: drivers cross the gap, core tries to turn and stops
        jig = 4 * math.sin(max(0, t - 1.4) * 16) * clamp((t - 1.4) / 0.2) if t > 1.4 else 0
        set_state(None, jig=jig, line=6 * (0.6 + 0.4 * math.sin(t * 7)) if t > 0.3 else 0)
        LINE.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, 0.1, 0.05, 1)
        look(lerp((-2.4, -7.2, 1.3), (-1.2, -6.4, 1.0), ease(u)), (-0.1, 0, 0.55), 34)
    elif SHOT == 'wrong':    # wrong key slides in, one pin too high, core will not turn
        kin = ease(t / 1.6); jig = 3.5 * math.sin((t - 2.4) * 16) * clamp((t - 2.4) / 0.2) if t > 2.4 else 0
        set_state(KEY_W, kin=kin, jig=jig, red=1 if t > 1.7 else None)
        look(lerp((-4.0, -7.6, 2.2), (-2.6, -6.6, 1.4), ease(u)), (-0.6, 0, 0.45), 30)
    elif SHOT == 'right':    # right key slides in, pins ride the teeth and settle on one line
        kin = ease(t / 2.0); set_state(KEY_R, kin=kin, line=8 * clamp((t - 2.05) / 0.3))
        LINE.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, 0.8, 0.1, 1)
        look(lerp((-1.0, -7.8, 1.4), (0.4, -6.8, 1.0), ease(u)), (0.0, 0, 0.5), 32)
    elif SHOT == 'turn':     # the core and key turn 90 degrees, cam pulls the bolt back
        turn = 90 * ease((t - 0.25) / 1.2); set_state(KEY_R, kin=1.0, turn=turn, line=3)
        LINE.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, 0.8, 0.1, 1)
        look(lerp((-5.5, -6.4, 2.4), (-4.2, -7.2, 0.6), ease(u)), (0.4, 0, -0.2), 26)
    render(f)
print('SHOT_DONE', SHOT, F0, F1)
