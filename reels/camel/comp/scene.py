"""Camel 'vending machine' reel - all 3D shots.  $B -b --python comp/scene.py -- <shot> <out> [frames|test] [pct] [spp] [f,f,..]
Look: bright toy-real farm (pastel sky gradient, lime grass, pastel houses), soft sun, slow eased cameras."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camel as K

A = sys.argv[sys.argv.index('--') + 1:]
SHOT, OUT = A[0], A[1]; MODE = A[2] if len(A) > 2 else 'frames'
PCT = int(A[3]) if len(A) > 3 else 50; SPP = int(A[4]) if len(A) > 4 else 16
FPS = 30
NF = {'headtest': 1, 'drink': 75, 'hump': 45, 'buckets': 113, 'xray': 128, 'vend': 78, 'fire': 102}[SHOT]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.max_bounces = 4; sc.cycles.adaptive_threshold = 0.04
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1080, 1920, PCT
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = NF - 1
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'Medium Contrast'; sc.view_settings.exposure = -0.35
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 94
sc.render.film_transparent = False


def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def eio(u): u = max(0.0, min(1.0, u)); return 0.5 - 0.5 * math.cos(math.pi * u)
def lerp(a, b, u): return a + (b - a) * u


# ------------------------------------------------------------ world: pastel gradient sky + soft sun
def world():
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; t = w.node_tree; t.nodes.clear()
    o = t.nodes.new('ShaderNodeOutputWorld'); bg = t.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = 0.8
    tc = t.nodes.new('ShaderNodeTexCoord'); sep = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['Generated'], sep.inputs[0])
    cr = t.nodes.new('ShaderNodeValToRGB')
    mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -0.05; mr.inputs[2].default_value = 0.6; t.links.new(sep.outputs[2], mr.inputs[0]); t.links.new(mr.outputs[0], cr.inputs[0])
    els = cr.color_ramp.elements; els[0].position = 0.0; els[0].color = (0.85, 0.7, 0.82, 1); els[1].position = 1.0; els[1].color = (0.12, 0.3, 0.78, 1)
    e = els.new(0.3); e.color = (0.42, 0.58, 0.9, 1)
    t.links.new(cr.outputs[0], bg.inputs[0]); t.links.new(bg.outputs[0], o.inputs[0])
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy = 3.6; sun.data.angle = math.radians(8); sun.data.color = (1, 0.97, 0.92)
    sun.rotation_euler = Euler((math.radians(42), 0, math.radians(-35)))
    return sun


def M(name, col, rough=0.7, **kw): return K.mat(name, col, rough, **kw)


def box(name, c, s, m, bevel=0.02, rot=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.name = name; o.scale = s; o.rotation_euler = (0, 0, rot)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(m)
    if bevel: b = o.modifiers.new('b', 'BEVEL'); b.width = bevel; b.segments = 3
    return o


def house(x, y, w, d, h, wall, roof, rot=0.0):
    W = M('w' + str(x), wall, 0.8); R = M('r' + str(x), roof, 0.7); WH = M('trim', (0.95, 0.95, 0.95), 0.5)
    root = bpy.data.objects.new('house', None); sc.collection.objects.link(root)
    b = box('hb', (0, 0, h / 2), (w, d, h), W, 0.03); b.parent = root
    # gable roof
    bm = bmesh.new()
    pts = [(-w / 2 - 0.25, -d / 2 - 0.25, h), (w / 2 + 0.25, -d / 2 - 0.25, h), (w / 2 + 0.25, d / 2 + 0.25, h), (-w / 2 - 0.25, d / 2 + 0.25, h),
           (-w / 2 - 0.25, 0, h + d * 0.55), (w / 2 + 0.25, 0, h + d * 0.55)]
    vv = [bm.verts.new(p) for p in pts]
    for f in ((0, 1, 5, 4), (3, 4, 5, 2), (0, 4, 3), (1, 2, 5)): bm.faces.new([vv[i] for i in f])
    me = bpy.data.meshes.new('roof'); bm.to_mesh(me); bm.free(); r = bpy.data.objects.new('roof', me); sc.collection.objects.link(r); r.data.materials.append(R); r.parent = root
    s = r.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.12
    gab = bmesh.new(); g = [gab.verts.new(p) for p in ((-w / 2, -d / 2, h), (-w / 2, d / 2, h), (-w / 2, 0, h + d * 0.5))]; gab.faces.new(g)
    for sx in (-1, 1):
        me2 = bpy.data.meshes.new('gab'); gab2 = gab.copy(); gab2.to_mesh(me2); go = bpy.data.objects.new('gab', me2); sc.collection.objects.link(go)
        go.data.materials.append(W); go.parent = root; go.location.x = 0 if sx < 0 else w
    for i, wx in enumerate((-w * 0.25, w * 0.25)):
        fr = box('win', (wx, -d / 2 - 0.02, h * 0.55), (0.7, 0.06, 0.8), WH, 0.01); fr.parent = root
        gl = box('gl', (wx, -d / 2 - 0.05, h * 0.55), (0.56, 0.04, 0.66), M('glass', (0.25, 0.35, 0.45), 0.15), 0.0); gl.parent = root
        for (cx, cz, sx_, sz_) in ((wx, h * 0.55, 0.05, 0.66), (wx, h * 0.55, 0.56, 0.05)):
            bar = box('bar', (cx, -d / 2 - 0.08, cz), (sx_, 0.03, sz_), WH, 0.0); bar.parent = root
    root.location = (x, y, 0); root.rotation_euler = (0, 0, rot)
    return root


def farm(ground_col=(0.3, 0.62, 0.08)):
    g = M('grass', ground_col, 0.85, noise=1.0, ncol=(0.38, 0.7, 0.12), nscale=0.15)
    bpy.ops.mesh.primitive_plane_add(size=400); gp = bpy.context.object; gp.data.materials.append(g)
    house(-9, 22, 6, 5, 3.4, (0.42, 0.55, 0.9), (0.22, 0.28, 0.5), 0.15)
    house(4, 26, 5, 4.5, 3.0, (0.98, 0.78, 0.22), (0.7, 0.28, 0.2), -0.1)
    house(14, 19, 5.5, 5, 3.2, (0.98, 0.45, 0.62), (0.25, 0.38, 0.72), -0.35)
    house(-20, 15, 5, 4, 3.0, (0.35, 0.78, 0.65), (0.9, 0.9, 0.92), 0.4)
    wood = M('wood', (0.55, 0.38, 0.24), 0.75)
    for i in range(-14, 15):
        box('post', (i * 2.0, 9.0, 0.55), (0.12, 0.12, 1.1), wood, 0.01)
    for z in (0.5, 0.9): box('rail', (0, 9.0, z), (58, 0.08, 0.14), wood, 0.01)
    r = random.Random(3); leaf = M('leaf', (0.25, 0.55, 0.18), 0.8)
    for i in range(14):
        x = r.uniform(-30, 30); y = r.uniform(12, 34)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r.uniform(0.8, 1.4), location=(x, y, 0.6)); b = bpy.context.object
        b.scale = (1.3, 1, 0.8); b.data.materials.append(leaf)
        for p in b.data.polygons: p.use_smooth = True
    return gp


def camera(lens=35):
    cd = bpy.data.cameras.new('cam'); cd.lens = lens; cd.clip_start = 0.02; cd.clip_end = 600
    c = bpy.data.objects.new('cam', cd); sc.collection.objects.link(c); sc.camera = c
    tg = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tg)
    tr = c.constraints.new('TRACK_TO'); tr.target = tg; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
    return c, tg


def cam_keys(c, tg, keys):
    """keys: (frame, pos, look, lens) - eased (bezier auto-clamped)"""
    for f, p, l, ln in keys:
        c.location = p; c.keyframe_insert('location', frame=f); tg.location = l; tg.keyframe_insert('location', frame=f)
        c.data.lens = ln; c.data.keyframe_insert('lens', frame=f)


sun = world(); farm()
C = K.build(loc=(0, 0, 0), rot=0.0); rig, B, PT = C['rig'], C['B'], C['parts']
REST = {}
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def bone_rot(bone, f, pitch=0.0, yaw=0.0, roll=0.0):
    """rotate a bone about ARMATURE axes (pitch: +nose down about Y, yaw: about Z, roll: about X); keyed as quaternion"""
    pb = rig.pose.bones[B[bone]]; pb.rotation_mode = 'QUATERNION'
    r3 = pb.bone.matrix_local.to_3x3()
    R = Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(pitch, 3, 'Y') @ Matrix.Rotation(roll, 3, 'X')
    pb.rotation_quaternion = (r3.inverted() @ R @ r3).to_quaternion(); pb.keyframe_insert('rotation_quaternion', frame=f)


NECK = ('n1', 'n2', 'n3', 'n4')


def head_pose(f, dip=0.0, yaw=0.0, nod=0.0, jaw=0.0):
    """dip: 0 = head up, 1 = mouth down at ground level (drinking); yaw turns head (to camera); jaw opens mouth"""
    w = (0.12, 0.38, 0.32, 0.18)
    for bn, k in zip(NECK, w): bone_rot(bn, f, pitch=dip * 1.55 * k, yaw=yaw * k)
    bone_rot('chest', f, pitch=dip * 0.12)
    bone_rot('skull', f, pitch=nod - dip * 0.35)
    bone_rot('snout', f, pitch=0.0)
    j = PT['jaw']; j.rotation_mode = 'XYZ'
    if 'j0' not in j: j['j0'] = j.matrix_basis.copy(); j['loc0'] = list(j.location)
    j.location = Vector(j['loc0']) + Vector((0, 0, -0.07 * jaw)); j.keyframe_insert('location', frame=f)
    m = PT['mouth']
    if 'loc0' not in m: m['loc0'] = list(m.location); m['sc0'] = list(m.scale)
    m.location = Vector(m['loc0']) + Vector((0, 0, -0.035 * jaw)); m.keyframe_insert('location', frame=f)
    sc = Vector(m['sc0']); m.scale = (sc.x, sc.y, sc.z * (1 + 3.5 * jaw)); m.keyframe_insert('scale', frame=f)


def sphere(name, loc, r, m, scale=(1, 1, 1), seg=24):
    return K.sphere(name, loc, r, m, scale, seg)


GLASS = K.mat('bub', (0.9, 0.97, 1.0), 0.05)
GLASS.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value = 1.0
GLASS.node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 1.2


def bubbles(n, src, spread, f0, f1, rise=(0.6, 1.6), seed=1, size=(0.015, 0.05)):
    r = random.Random(seed); out = []
    for i in range(n):
        b = sphere('bub', (0, 0, -50), r.uniform(*size), GLASS, seg=12); b.hide_render = False
        t0 = r.randint(f0, f1 - 8); life = r.randint(10, 26); v = r.uniform(*rise); dx = r.uniform(-spread, spread); dy = r.uniform(-spread, spread)
        b.scale = (0.001,) * 3; b.keyframe_insert('scale', frame=max(0, t0 - 1)); b.location = src + Vector((dx, dy, 0)); b.keyframe_insert('location', frame=max(0, t0 - 1))
        for k in range(life + 1):
            f = t0 + k; u = k / life
            b.location = src + Vector((dx + 0.08 * math.sin(k * 0.7 + i), dy, v * u)); b.keyframe_insert('location', frame=f)
            s = 1.0 if u < 0.85 else (1 - u) / 0.15 * 1.4; b.scale = (max(0.001, s),) * 3; b.keyframe_insert('scale', frame=f)
        out.append(b)
    return out


def bottle(loc, h=1.6, r=0.32):
    pet = K.mat('pet', (0.75, 0.95, 0.8), 0.04); bp = pet.node_tree.nodes['Principled BSDF']; bp.inputs['Transmission Weight'].default_value = 0.92; bp.inputs['IOR'].default_value = 1.35
    cola = K.mat('cola', (0.22, 0.06, 0.02), 0.08); cp = cola.node_tree.nodes['Principled BSDF']; cp.inputs['Transmission Weight'].default_value = 0.4
    red = K.mat('label', (0.9, 0.08, 0.06), 0.35, coat=0.6); cap = K.mat('cap', (0.95, 0.75, 0.05), 0.35, coat=0.5)
    prof = [(0, 0), (r * 0.85, 0), (r, 0.06), (r, h * 0.62), (r * 0.9, h * 0.7), (r * 0.42, h * 0.86), (r * 0.17, h * 0.94), (r * 0.17, h), (0, h)]
    me = bpy.data.meshes.new('bot'); bm = bmesh.new(); seg = 48; rings = []
    for rr, z in prof: rings.append([bm.verts.new((rr * math.cos(2 * math.pi * i / seg), rr * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for k in range(len(rings) - 1):
        for i in range(seg): bm.faces.new((rings[k][i], rings[k][(i + 1) % seg], rings[k + 1][(i + 1) % seg], rings[k + 1][i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('bottle', me); sc.collection.objects.link(o); o.data.materials.append(pet)
    for p_ in me.polygons: p_.use_smooth = True
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r * 0.96, depth=h * 0.6, location=(0, 0, h * 0.31)); liq = bpy.context.object; liq.data.materials.append(cola); liq.parent = o
    for p_ in liq.data.polygons: p_.use_smooth = abs(p_.normal.z) < 0.5
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r * 1.01, depth=h * 0.24, location=(0, 0, h * 0.36)); lab = bpy.context.object; lab.data.materials.append(red); lab.parent = o
    for p_ in lab.data.polygons: p_.use_smooth = abs(p_.normal.z) < 0.5
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r * 0.2, depth=0.07, location=(0, 0, h + 0.02)); cp_ = bpy.context.object; cp_.data.materials.append(cap); cp_.parent = o
    bpy.ops.object.text_add(location=(0, -r * 1.04, h * 0.33)); tx = bpy.context.object; tx.data.body = 'FIZZ'; tx.data.align_x = 'CENTER'; tx.data.size = 0.2
    tx.data.extrude = 0.004; tx.rotation_euler = (math.pi / 2, 0, 0); tx.data.materials.append(K.mat('txt', (1, 1, 1), 0.4)); tx.parent = o
    o.location = loc
    return o, liq


def straw(p0, p1, mid):
    cu = bpy.data.curves.new('straw', 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY'); n = 24; sp.points.add(n)
    for i in range(n + 1):
        u = i / n; q = p0 * (1 - u) ** 2 + mid * 2 * u * (1 - u) + p1 * u * u; sp.points[i].co = (*q, 1)
    cu.bevel_depth = 0.022; cu.bevel_resolution = 6
    o = bpy.data.objects.new('straw', cu); sc.collection.objects.link(o)
    m = bpy.data.materials.new('strawm'); m.use_nodes = True; t = m.node_tree; bsdf = t.nodes['Principled BSDF']; bsdf.inputs['Roughness'].default_value = 0.3
    tc = t.nodes.new('ShaderNodeTexCoord'); wv = t.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 6; wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'
    t.links.new(tc.outputs['Object'], wv.inputs['Vector']); cr = t.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'
    cr.color_ramp.elements[0].color = (0.95, 0.95, 0.95, 1); cr.color_ramp.elements[1].position = 0.5; cr.color_ramp.elements[1].color = (0.9, 0.1, 0.1, 1)
    t.links.new(wv.outputs['Fac'], cr.inputs[0]); t.links.new(cr.outputs[0], bsdf.inputs['Base Color']); cu.materials.append(m)
    return o


def mouth_pos():
    """world position of the snout tip (rest pose, used for props)"""
    return Vector(K.P['snout']) + Vector((0.12, 0, -0.06))


def shot_drink():
    """HOOK: big close-up, the camel sucks a giant soda bottle flat through a striped straw; bubbles; blinks"""
    for f in range(0, NF, 3): head_pose(f, dip=0.2, nod=0.12 + 0.012 * math.sin(f * 0.9), jaw=0.15)
    K.blink([PT['lidL'], PT['lidR']], [30])
    bpy.context.view_layer.update(); sc.frame_set(0)
    tip = PT['mouth'].matrix_world.translation + Vector((0.07, 0, -0.01))
    print('MOUTH', tip)
    bx = tip.x + 0.5; bot, liq = bottle(Vector((bx, -0.12, 0)), 1.45, 0.3)
    top = Vector((bx, -0.12, 1.45 + 0.02))
    straw(top, tip, (top + tip) * 0.5 + Vector((0.12, 0, 0.32)))
    # crumple: squeeze x/y with a wobble, liquid drops
    dz = bot.modifiers.new('crumple', 'DISPLACE'); tx = bpy.data.textures.new('cr', 'VORONOI'); tx.noise_scale = 0.18; dz.texture = tx; dz.texture_coords = 'OBJECT'
    for f in range(0, NF, 2):
        u = f / (NF - 1); sq = 1 - 0.42 * ease(u * 1.15) + 0.03 * math.sin(f * 1.3)
        bot.scale = (sq, sq * (1 - 0.1 * u), 1 - 0.05 * u); bot.keyframe_insert('scale', frame=f)
        dz.strength = -0.06 * ease(u * 1.3); dz.keyframe_insert('strength', frame=f)
        liq.scale.z = max(0.05, 1 - 0.85 * u); liq.location.z = 0.93 * 0.31 * liq.scale.z * 1.0 * 1.55 / 0.93; liq.keyframe_insert('scale', frame=f); liq.keyframe_insert('location', frame=f)
    bubbles(40, Vector((bx, -0.12, 0.2)), 0.14, 0, NF, rise=(0.6, 1.0), seed=2, size=(0.012, 0.035))
    c, tg = camera(40)
    cam_keys(c, tg, [(0, Vector((3.6, -3.3, 1.75)), Vector((2.1, -0.1, 1.45)), 40), (NF - 1, Vector((3.4, -3.0, 1.8)), Vector((2.1, -0.1, 1.5)), 42)])


def wobble(o, f0, f1, amp=0.12, freq=0.9, decay=3.0):
    s0 = o.scale.copy()
    for f in range(f0, f1):
        t = (f - f0) / FPS; k = amp * math.exp(-decay * t) * math.sin(2 * math.pi * freq * (f - f0) / 6)
        o.scale = (s0.x * (1 - k * 0.5), s0.y * (1 - k * 0.5), s0.z * (1 + k)); o.keyframe_insert('scale', frame=f)


def shot_hump():
    """the hump jiggles like jelly and fizzes: bubbles stream out of its top"""
    for f in (0, NF - 1): head_pose(f, dip=0.0, nod=0.05)
    wobble(PT['hump'], 0, NF, amp=0.16, freq=1.3, decay=0.8)
    bubbles(60, Vector((-0.12, 0, 2.3)), 0.28, 4, NF, rise=(0.8, 1.8), seed=5, size=(0.02, 0.06))
    c, tg = camera(34)
    cam_keys(c, tg, [(0, Vector((-0.4, -4.4, 2.0)), Vector((-0.1, 0, 1.85)), 34), (NF - 1, Vector((-0.3, -3.9, 2.05)), Vector((-0.1, 0, 1.9)), 36)])


def shot_buckets():
    """conveyor of buckets slides past; the camel dips and drains each one (counter + clock in the edit)"""
    belt_m = K.mat('belt', (0.18, 0.2, 0.24), 0.6); steel = K.mat('steel', (0.75, 0.78, 0.82), 0.25, metal=1.0); pail = K.mat('pail', (0.1, 0.55, 0.95), 0.3, coat=0.5)
    water = K.mat('water', (0.55, 0.85, 1.0), 0.05, coat=1.0)
    bx = 2.05
    box('belt', (bx, 0, 0.35), (0.7, 30, 0.12), belt_m, 0.02)
    for yy in range(-15, 16): box('leg', (bx, yy, 0.15), (0.6, 0.06, 0.3), steel, 0.01)
    period = 11                               # frames per bucket (~2.7 per second)
    speed = 0.9 / period                     # m per frame, buckets 0.9 m apart
    for i in range(16):
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.2, depth=0.32); bk = bpy.context.object; bk.data.materials.append(pail)
        bm = bmesh.new(); bm.from_mesh(bk.data); bmesh.ops.delete(bm, geom=[fc for fc in bm.faces if fc.normal.z > 0.9], context='FACES'); bm.to_mesh(bk.data); bm.free()
        sl = bk.modifiers.new('s', 'SOLIDIFY'); sl.thickness = 0.015
        for p_ in bk.data.polygons: p_.use_smooth = abs(p_.normal.z) < 0.5
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.185, depth=0.02); wt = bpy.context.object; wt.data.materials.append(water); wt.parent = bk
        y0 = -0.9 * i + 0.9 * 3
        for f in range(NF):
            y = y0 + speed * f; bk.location = (bx, y, 0.57); bk.keyframe_insert('location', frame=f)
            # drained when it passes the mouth (y ~ 0)
            lvl = 1.0 if y < -0.15 else (0.05 if y > 0.25 else 1 - 0.95 * (y + 0.15) / 0.4)
            wt.location = (0, 0, -0.14 + 0.27 * lvl); wt.keyframe_insert('location', frame=f)
        for fc in bk.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
    for f in range(NF):           # dip the head into each bucket
        ph = (f % period) / period; d = 0.82 + 0.18 * math.sin(2 * math.pi * ph)
        head_pose(f, dip=d, nod=0.05)
    c, tg = camera(30)
    cam_keys(c, tg, [(0, Vector((4.8, -3.4, 2.7)), Vector((1.3, 0.2, 0.9)), 30), (NF - 1, Vector((5.0, -2.5, 2.8)), Vector((1.3, 0.2, 0.95)), 31)])


def xray_material(o, f_on):
    """hump fur -> clear glass (keyed mix) for the x-ray beat"""
    m = o.data.materials[0].copy(); o.data.materials[0] = m; t = m.node_tree
    fur = t.nodes['Principled BSDF']; out = t.nodes['Material Output']
    gl = t.nodes.new('ShaderNodeBsdfPrincipled'); gl.inputs['Base Color'].default_value = (0.75, 0.9, 1.0, 1); gl.inputs['Roughness'].default_value = 0.08
    gl.inputs['Transmission Weight'].default_value = 1.0; gl.inputs['IOR'].default_value = 1.05; gl.inputs['Alpha'].default_value = 1.0
    tr = t.nodes.new('ShaderNodeBsdfTransparent'); mg = t.nodes.new('ShaderNodeMixShader'); mg.inputs[0].default_value = 0.55
    t.links.new(gl.outputs[0], mg.inputs[1]); t.links.new(tr.outputs[0], mg.inputs[2])
    lw = t.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.25
    rim = t.nodes.new('ShaderNodeEmission'); rim.inputs[0].default_value = (0.55, 0.85, 1.0, 1); rim.inputs[1].default_value = 2.5
    mr = t.nodes.new('ShaderNodeMixShader'); t.links.new(lw.outputs['Facing'], mr.inputs[0]); t.links.new(mg.outputs[0], mr.inputs[1]); t.links.new(rim.outputs[0], mr.inputs[2])
    mx = t.nodes.new('ShaderNodeMixShader'); t.links.new(fur.outputs[0], mx.inputs[1]); t.links.new(mr.outputs[0], mx.inputs[2]); t.links.new(mx.outputs[0], out.inputs['Surface'])
    v = mx.inputs[0]
    for f, val in ((0, 0.0), (f_on, 0.0), (f_on + 9, 1.0)): v.default_value = val; v.keyframe_insert('default_value', frame=f)
    return m


def shot_xray():
    """side view: the hump turns to glass; a water drop pops in and bursts (no water!), golden fat cubes drop in and stack"""
    hump = PT['hump']; f_on = 6
    xray_material(hump, f_on)
    for f in (0, 90, 102, NF - 1): head_pose(f, yaw=(0.0 if f < 95 else -0.75), nod=0.05)
    K.blink([PT['lidL'], PT['lidR']], [112])
    # water drop: appears 16, wobbles, pops at 34
    wm = K.mat('drop', (0.2, 0.55, 1.0), 0.05, coat=1.0)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.16, location=(-0.1, 0, 2.08)); d = bpy.context.object; d.data.materials.append(wm)
    for v in d.data.vertices:
        if v.co.z > 0: v.co.x *= 1 - v.co.z / 0.22; v.co.y *= 1 - v.co.z / 0.22; v.co.z *= 1.5
    for p_ in d.data.polygons: p_.use_smooth = True
    for f, s_ in ((0, 0.001), (15, 0.001), (21, 1.15), (25, 0.95), (32, 1.0), (34, 1.3), (36, 0.001)): d.scale = (s_,) * 3; d.keyframe_insert('scale', frame=f)
    bubbles(18, Vector((-0.12, 0, 2.0)), 0.12, 34, 46, rise=(0.2, 0.5), seed=9, size=(0.015, 0.04))
    # fat cubes inside the hump ellipsoid (centre -0.12,0,1.98; radii 0.55,0.4,0.4)
    fat = K.mat('fat', (1.0, 0.78, 0.18), 0.35, coat=0.6)
    cells = []
    s_ = 0.11
    for iz in range(4):
        for ix in range(-5, 6):
            for iy in range(-3, 4):
                p_ = Vector((-0.1 + ix * s_, iy * s_, 1.98 + iz * s_))
                q = Vector(((p_.x + 0.1) / 0.64, p_.y / 0.4, (p_.z - 1.9) / 0.4))
                if q.length < 0.9: cells.append(p_)
    cells.sort(key=lambda p_: (p_.z, abs(p_.y), p_.x)); r = random.Random(4)
    f0, f1 = 40, 86
    for i, p_ in enumerate(cells):
        cb = box('fat', p_, (s_ * 0.9, s_ * 0.9, s_ * 0.9), fat, 0.02); cb.rotation_euler = (0, 0, r.uniform(-0.2, 0.2))
        ft = int(f0 + (f1 - f0) * i / len(cells)); top = p_ + Vector((0, 0, 0.7))
        cb.scale = (0.001,) * 3; cb.keyframe_insert('scale', frame=ft - 1)
        for k in range(9):
            u = k / 8; z = top.z + (p_.z - top.z) * (u * u); cb.location = (p_.x, p_.y, z); cb.keyframe_insert('location', frame=ft + k)
            cb.scale = (1, 1, 1) if k else (1, 1, 1); cb.keyframe_insert('scale', frame=ft + k)
        cb.location = (p_.x, p_.y, p_.z - 0.02); cb.scale = (1.08, 1.08, 0.85); cb.keyframe_insert('location', frame=ft + 9); cb.keyframe_insert('scale', frame=ft + 9)
        cb.location = p_; cb.scale = (1, 1, 1); cb.keyframe_insert('location', frame=ft + 12); cb.keyframe_insert('scale', frame=ft + 12)
    c, tg = camera(30)
    cam_keys(c, tg, [(0, Vector((0.2, -5.4, 1.75)), Vector((0.15, 0, 1.6)), 30), (NF - 1, Vector((0.0, -4.5, 1.9)), Vector((0.05, 0, 1.75)), 32)])


def vending_insides():
    """open the hump: door patch on the camera side swings out; shelves with cans + buttons + price inside"""
    hump = PT['hump']
    # cut the door faces out of the hump into their own object
    bpy.ops.object.select_all(action='DESELECT'); hump.select_set(True); bpy.context.view_layer.objects.active = hump
    mw = hump.matrix_world.copy()
    bm = bmesh.new(); bm.from_mesh(hump.data)
    door_f = [f_ for f_ in bm.faces if (mw @ f_.calc_center_median()).y < -0.24 and abs((mw @ f_.calc_center_median()).x + 0.1) < 0.36 and 1.96 < (mw @ f_.calc_center_median()).z < 2.26]
    dm = bmesh.new()
    vm = {}
    for f_ in door_f:
        vs = []
        for v in f_.verts:
            if v.index not in vm: vm[v.index] = dm.verts.new(v.co)
            vs.append(vm[v.index])
        dm.faces.new(vs)
    bmesh.ops.delete(bm, geom=door_f, context='FACES'); bm.to_mesh(hump.data); bm.free()
    me = bpy.data.meshes.new('door'); dm.to_mesh(me); dm.free()
    door = bpy.data.objects.new('door', me); sc.collection.objects.link(door); door.data.materials.append(hump.data.materials[0])
    for p_ in me.polygons: p_.use_smooth = True
    door.matrix_world = mw; sd = door.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.03
    # hinge: front edge of the door (largest x)
    hx = max((mw @ v.co).x for v in me.vertices)
    pivot = bpy.data.objects.new('hinge', None); sc.collection.objects.link(pivot); pivot.location = (hx, -0.38, 2.1)
    door.parent = pivot; door.matrix_parent_inverse = Matrix.Translation(pivot.location).inverted()
    # cabinet inside
    navy = K.mat('cab', (0.08, 0.1, 0.18), 0.5); shelf = K.mat('shelf', (0.85, 0.87, 0.9), 0.3, metal=0.8)
    box('cab', (-0.1, 0.0, 2.1), (0.74, 0.24, 0.36), navy, 0.02)
    cols = [(0.88, 0.08, 0.06), (0.1, 0.45, 0.9), (0.98, 0.62, 0.05), (0.15, 0.7, 0.25)]
    for row, z in enumerate((2.03, 2.16)):
        box('shelf', (-0.12, -0.2, z - 0.055), (0.56, 0.16, 0.01), shelf, 0.0)
        for i in range(5):
            cn = K.soda_can(f'can{row}{i}', cols[(i + row) % 4]); cn.location = (-0.34 + i * 0.085, -0.2, z); cn.scale = (0.8,) * 3
    for i, colr in enumerate(((1, 0.2, 0.2), (0.2, 1, 0.4), (0.3, 0.6, 1))):
        bt = sphere('btn', (0.15, -0.26, 2.02 + i * 0.045), 0.016, K.mat(f'btn{i}', colr, 0.3, emit=(colr, 3.0)), scale=(1, 0.5, 1), seg=12)
    bpy.ops.object.text_add(location=(0.15, -0.27, 2.17)); tx = bpy.context.object; tx.data.body = '$1.50'; tx.data.align_x = 'CENTER'; tx.data.size = 0.05
    tx.rotation_euler = (math.pi / 2, 0, 0); tx.data.materials.append(K.mat('led', (0.3, 1.0, 0.4), 0.3, emit=((0.3, 1.0, 0.4), 4.0)))
    for p_ in ('cab',): pass
    return pivot


def coin(path_keys):
    gold = K.mat('gold', (1.0, 0.72, 0.15), 0.2, metal=1.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.05, depth=0.008); c = bpy.context.object; c.data.materials.append(gold)
    bv = c.modifiers.new('b', 'BEVEL'); bv.width = 0.002; bv.segments = 2
    for f, p_, spin in path_keys:
        c.location = p_; c.rotation_euler = (math.pi / 2, spin, 0); c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_euler', frame=f)
    return c


def shot_vend():
    """the hump opens like a vending machine; a coin flips through the air into the camel's ear (ear twitches)"""
    pivot = vending_insides()
    for f, a_ in ((0, 0.0), (8, 0.0), (22, 1.75), (26, 1.6), (30, 1.68)): pivot.rotation_euler = (0, 0, a_); pivot.keyframe_insert('rotation_euler', frame=f)
    for f in (0, NF - 1): head_pose(f, yaw=-0.35, nod=0.05)
    ear = PT['earR']; e0 = ear.rotation_euler.copy()
    ear_p = Vector(K.P['skull']) + Vector((-0.08, -0.13, 0.2))
    coin([(36, ear_p + Vector((1.6, -1.8, 0.9)), 0.0), (44, ear_p + Vector((0.8, -0.95, 0.75)), 6.0), (52, ear_p + Vector((0.05, -0.06, 0.08)), 12.0), (54, ear_p, 13.0), (55, ear_p + Vector((0, 0, -0.3)), 13.0)])
    for f, k in ((0, 0), (54, 0), (56, 0.5), (58, -0.3), (60, 0.2), (63, 0)):
        ear.rotation_euler = (e0.x + k, e0.y, e0.z); ear.keyframe_insert('rotation_euler', frame=f)
    K.blink([PT['lidL'], PT['lidR']], [57])
    c, tg = camera(30)
    cam_keys(c, tg, [(0, Vector((1.2, -3.6, 2.3)), Vector((0.25, 0, 2.0)), 30), (34, Vector((1.4, -3.4, 2.3)), Vector((0.4, 0, 2.02)), 31), (NF - 1, Vector((2.0, -3.2, 2.4)), Vector((0.9, 0, 2.1)), 32)])


def shot_fire():
    """wide: cans shoot out of the mouth like a machine gun, the meerkat gets bonked and flops over; then a deadpan burp"""
    pivot = vending_insides(); pivot.rotation_euler = (0, 0, 1.68)
    mk = K.meerkat((3.3, -0.15, 0), rot=math.pi); mk.scale = (1.6,) * 3
    fi0, fi1, per = 8, 44, 4
    for f in range(NF):
        firing = fi0 <= f <= fi1
        burp = 1.0 if 78 <= f <= 92 else 0.0
        head_pose(f, dip=0.08 + (0.03 * math.sin(f * 2.1) if firing else 0), nod=(-0.25 * ease((f - 76) / 4) * (1 - ease((f - 92) / 6))), jaw=(0.8 if firing else 0.15 * (math.sin(f * 0.9) > 0.3) if 50 < f < 76 else burp))
    cols = [(0.88, 0.08, 0.06), (0.1, 0.45, 0.9), (0.98, 0.62, 0.05), (0.15, 0.7, 0.25)]
    mouth = Vector(K.P['snout']) + Vector((0.2, 0, -0.1)); r = random.Random(8)
    hit_f = None
    for i, f0 in enumerate(range(fi0, fi1, per)):
        cn = K.soda_can(f'shot{i}', cols[i % 4]); cn.rotation_mode = 'XYZ'
        tgt = Vector((3.25 + r.uniform(-0.1, 0.1), -0.15 + r.uniform(-0.15, 0.15), 0.6 + r.uniform(-0.15, 0.2)))
        T = 7; land = Vector((tgt.x + r.uniform(0.2, 1.2), tgt.y + r.uniform(-0.8, 0.8), 0.035))
        cn.scale = (0.001,) * 3; cn.location = mouth; cn.keyframe_insert('scale', frame=f0 - 1); cn.keyframe_insert('location', frame=f0 - 1)
        for k in range(T + 1):
            u = k / T; p_ = mouth.lerp(tgt, u) + Vector((0, 0, 0.35 * math.sin(math.pi * u)))
            cn.location = p_; cn.scale = (1.9,) * 3; cn.rotation_euler = (math.pi / 2 + 3 * u, 0, 0.3 * i)
            cn.keyframe_insert('location', frame=f0 + k); cn.keyframe_insert('scale', frame=f0 + k); cn.keyframe_insert('rotation_euler', frame=f0 + k)
        for k in range(1, 13):
            u = k / 12; p_ = tgt.lerp(land, u) + Vector((0, 0, 0.5 * math.sin(math.pi * u) * (1 - u)))
            p_.z = max(0.035 * 1.4, p_.z); cn.location = p_; cn.rotation_euler = (math.pi / 2, 0, 0.3 * i + 4 * u)
            cn.keyframe_insert('location', frame=f0 + T + k); cn.keyframe_insert('rotation_euler', frame=f0 + T + k)
        if hit_f is None: hit_f = f0 + T
    # meerkat: stands alert, gets bonked, tips over backwards (pivot at feet), legs up, little bounce
    mk.rotation_mode = 'XYZ'
    for f, a_ in ((0, 0.0), (hit_f, 0.0), (hit_f + 3, -0.6), (hit_f + 7, -1.62), (hit_f + 9, -1.45), (hit_f + 12, -1.57)):
        mk.rotation_euler = (0, a_, math.pi); mk.keyframe_insert('rotation_euler', frame=f)
    mk.location = (3.3, -0.15, 0); mk.keyframe_insert('location', frame=0); mk.keyframe_insert('location', frame=hit_f)
    mk.location = (3.6, -0.15, 0.08); mk.keyframe_insert('location', frame=hit_f + 7)
    c, tg = camera(28)
    cam_keys(c, tg, [(0, Vector((2.7, -4.3, 1.55)), Vector((2.45, 0, 1.15)), 26), (60, Vector((2.9, -4.1, 1.55)), Vector((2.6, 0, 1.1)), 26),
                     (76, Vector((1.95, -3.4, 2.15)), Vector((1.5, 0, 1.95)), 34), (NF - 1, Vector((1.95, -3.2, 2.2)), Vector((1.5, 0, 2.0)), 35)])


def shot_headtest():
    head_pose(0, jaw=0.0); c, tg = camera(50); cam_keys(c, tg, [(0, Vector((2.6, -1.6, 2.3)), Vector((1.75, 0, 2.15)), 50)])


{'headtest': shot_headtest, 'drink': shot_drink, 'hump': shot_hump, 'buckets': shot_buckets, 'xray': shot_xray, 'vend': shot_vend, 'fire': shot_fire}[SHOT]()
if SHOT not in ('drink', 'xray', 'vend'): K.blink([PT['lidL'], PT['lidR']], [25, 75])

if os.environ.get('DBG'): exec(open(os.environ['DBG']).read()); sys.exit()
os.makedirs(OUT, exist_ok=True)
fr = [int(x) for x in A[5].split(',')] if (MODE == 'test' and len(A) > 5) else ([0] if MODE == 'test' else list(range(NF)))
for f in fr:
    p = f'{OUT}/{f:04d}.jpg'
    if MODE != 'test' and os.path.exists(p) and os.path.getsize(p) > 0: continue
    sc.frame_set(f); sc.render.filepath = p
    if os.environ.get('PZ'): print('PZ', f, [round(o.matrix_world.translation.z, 2) for o in bpy.data.objects if o.name.startswith('fat')][:5], sc.camera.matrix_world.translation)
    bpy.ops.render.render(write_still=True)
print('DONE', SHOT, len(fr))
