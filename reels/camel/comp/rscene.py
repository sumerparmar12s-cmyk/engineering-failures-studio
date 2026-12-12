"""Realistic camel reel - 3D shots (Blender 4.2, Cycles).  Realistic camel (comp/rcamel.py) on a US farm (comp/world.py).
usage: blender -b --python comp/rscene.py -- SHOT OUTDIR [frames|test|blend] [pct] [spp] [f,f,...]
  frames: render every frame (skip existing)   test: only the listed frames   blend: save OUTDIR/SHOT.blend (packed) for the GPU
shots: drink hump trough xray vend fire"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(HERE); sys.path.insert(0, HERE)
import rcamel as K, world as Wd
A = sys.argv[sys.argv.index('--') + 1:]
SHOT, OUT = A[0], A[1]; MODE = A[2] if len(A) > 2 else 'frames'
PCT = int(A[3]) if len(A) > 3 else 50; SPP = int(A[4]) if len(A) > 4 else 24
TESTF = [int(x) for x in A[5].split(',')] if len(A) > 5 else [0]
FPS = 30
NF = {'drink': 75, 'hump': 45, 'trough': 113, 'xray': 128, 'vend': 78, 'fire': 102}
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = NF[SHOT] - 1
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, u): return a + (b - a) * u

# ------------------------------------------------------------------ world + camel
KEEP = ((-1.8, 2.6, -0.9, 0.9),) + (((0.9, 2.5, -1.1, 1.1),) if SHOT == 'trough' else ()) + (((3.0, 5.6, -0.4, 2.6),) if SHOT == 'fire' else ())
WD = Wd.build(hdri_rot=math.radians(200), house=False, grass_n=7000 if MODE != 'test' else 4000, keep_out=KEEP)
C = K.build(fur=True, fur_count=110000 if MODE != 'test' else 60000); rig = C['rig']; body = C['body']


def mouth_world(f, rest=(1.36, 0.0, 2.097)):
    sc.frame_set(f); bpy.context.view_layer.update()
    pb = rig.pose.bones['head']; M = rig.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted()
    return M @ Vector(rest)


def bone_world(bone, rest, f):
    sc.frame_set(f); bpy.context.view_layer.update()
    pb = rig.pose.bones[bone]; return rig.matrix_world @ pb.matrix @ pb.bone.matrix_local.inverted() @ Vector(rest)


def idle(f0, f1, seed=1, ears=True, tail=True, breathe=True, blinks=()):
    """natural idle on top of the main pose: breathing (chest), ear flicks, tail swish, blinks"""
    r = random.Random(seed)
    if tail:
        for f in range(f0, f1 + 1, 6):
            a = 0.18 * math.sin(f * 0.11 + seed) + 0.06 * math.sin(f * 0.37)
            K.rot(rig, 'tail1', f, yaw=a * 0.4); K.rot(rig, 'tail2', f, yaw=a * 0.8); K.rot(rig, 'tail3', f, yaw=a)
    if breathe:
        for f in range(f0, f1 + 1, 5):
            b = 0.012 * math.sin(f / FPS * 2 * math.pi * 0.35)
            pb = rig.pose.bones['spine2']; pb.scale = (1 + b, 1 + b * 0.5, 1 + b); pb.keyframe_insert('scale', frame=f)
    if ears:
        t = f0 + r.randint(4, 20)
        while t < f1:
            s = r.choice('LR'); a = r.uniform(0.25, 0.5)
            for df, v in ((0, 0), (3, a), (7, -a * 0.3), (11, 0)): K.rot(rig, f'ear{s}', t + df, pitch=-v * 0.5, yaw=(v if s == 'L' else -v) * 0.6)
            t += r.randint(25, 45)
    for b in blinks: K.blink(C, b)


def camera(lens=32):
    cd = bpy.data.cameras.new('cam'); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = 0.05; cd.clip_end = 400
    c = bpy.data.objects.new('cam', cd); sc.collection.objects.link(c); sc.camera = c
    tg = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tg)
    k = c.constraints.new('TRACK_TO'); k.target = tg; k.track_axis = 'TRACK_NEGATIVE_Z'; k.up_axis = 'UP_Y'
    cd.dof.use_dof = True; cd.dof.focus_object = tg; cd.dof.aperture_fstop = 5.6
    return c, tg


def cam_keys(c, tg, keys, shake=0.004, seed=3):
    """keys: (frame, cam pos, target pos, lens); eased between keys + gentle handheld noise"""
    r = random.Random(seed); f_last = keys[-1][0]
    for f in range(0, NF[SHOT]):
        for i in range(len(keys) - 1):
            if keys[i][0] <= f <= keys[i + 1][0]: a, b = keys[i], keys[i + 1]; break
        else: a = b = keys[0] if f < keys[0][0] else keys[-1]
        u = ease((f - a[0]) / max(1, b[0] - a[0]))
        n = Vector((math.sin(f * 0.21 + seed), math.sin(f * 0.17 + 2 * seed), math.sin(f * 0.13 + 3 * seed))) * shake
        c.location = a[1].lerp(b[1], u) + n; tg.location = a[2].lerp(b[2], u)
        c.data.lens = lerp(a[3], b[3], u)
        c.keyframe_insert('location', frame=f); tg.keyframe_insert('location', frame=f); c.data.keyframe_insert('lens', frame=f)


def mat(name, col, rough=0.5, metal=0.0, trans=0.0, ior=1.45, coat=0.0, emit=None, es=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*col, 1); bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal
    bs.inputs['Transmission Weight'].default_value = trans; bs.inputs['IOR'].default_value = ior; bs.inputs['Coat Weight'].default_value = coat
    if emit: bs.inputs['Emission Color'].default_value = (*emit, 1); bs.inputs['Emission Strength'].default_value = es
    return m


def img_mat(name, path, rough=0.35, metal=0.0, coat=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
    nt.links.new(t.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal; bs.inputs['Coat Weight'].default_value = coat
    return m


def lathe(name, prof, segs=64, cap_top=True, cap_bot=True):
    """surface of revolution around z from [(r, z), ...]; cylindrical UVs (u around, v along the profile)"""
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
    for r_, z in prof: rings.append([bm.verts.new((r_ * math.cos(2 * math.pi * k / segs), r_ * math.sin(2 * math.pi * k / segs), z)) for k in range(segs)])
    uv = bm.loops.layers.uv.new('UVMap'); n = len(prof)
    for i in range(n - 1):
        for k in range(segs):
            k2 = (k + 1) % segs; f = bm.faces.new([rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]])
            for lp, (uu, vv) in zip(f.loops, ((k / segs, i / (n - 1)), ((k + 1) / segs, i / (n - 1)), ((k + 1) / segs, (i + 1) / (n - 1)), (k / segs, (i + 1) / (n - 1)))):
                lp[uv].uv = (uu, vv)
    if cap_bot and prof[0][0] > 0: bm.faces.new(rings[0][::-1])
    if cap_top and prof[-1][0] > 0: bm.faces.new(rings[-1])
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    return o


def coke_can(name='can'):
    prof = [(0.0, 0.0), (0.024, 0.0), (0.03, 0.004), (0.0325, 0.012), (0.0335, 0.02), (0.0335, 0.105), (0.031, 0.114), (0.027, 0.12), (0.0265, 0.1215), (0.0, 0.1215)]
    o = lathe(name, prof, 48, False, False)
    lab = img_mat('can_label', f'{R}/assets/can_label.png', 0.25, 0.6, 0.6); alu = mat('alu', (0.85, 0.86, 0.88), 0.22, 1.0)
    o.data.materials.append(alu); o.data.materials.append(lab)
    for p in o.data.polygons:
        z = sum(o.data.vertices[v].co.z for v in p.vertices) / len(p.vertices)
        if 0.018 < z < 0.108: p.material_index = 1
    # label UVs: v from 0.02..0.105
    uvl = o.data.uv_layers[0]
    for p in o.data.polygons:
        if p.material_index == 1:
            for li in p.loop_indices:
                v = o.data.vertices[o.data.loops[li].vertex_index].co; uvl.data[li].uv.y = (v.z - 0.02) / 0.085
    return o


def bubbles(n, center, spread, f0, f1, rise=(0.15, 0.4), size=(0.004, 0.012), seed=1, life=(10, 24)):
    g = mat('bubble', (1, 1, 1), 0.0, trans=1.0, ior=1.33); r = random.Random(seed); out = []
    for i in range(n):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r.uniform(*size), segments=12, ring_count=8, location=(0, 0, -50)); b = bpy.context.object
        b.data.materials.append(g); t0 = r.randint(f0, max(f0, f1 - 6)); L = r.randint(*life); v = r.uniform(*rise)
        p0 = Vector(center) + Vector((r.uniform(-spread[0], spread[0]), r.uniform(-spread[1], spread[1]), r.uniform(-spread[2], spread[2])))
        b.scale = (0.001,) * 3; b.keyframe_insert('scale', frame=max(0, t0 - 1)); b.location = p0; b.keyframe_insert('location', frame=max(0, t0 - 1))
        for k in range(0, L + 1, 2):
            u = k / L; b.location = p0 + Vector((0.01 * math.sin(k * 0.8 + i), 0, v * u)); b.keyframe_insert('location', frame=t0 + k)
            s = min(1.0, u * 5) if u < 0.85 else max(0.001, (1 - u) / 0.15); b.scale = (s,) * 3; b.keyframe_insert('scale', frame=t0 + k)
        out.append(b)
    return out


def jiggle(bone, f0, f1, amp=0.08, freq=3.2, decay=2.2):
    pb = rig.pose.bones[bone]
    for f in range(f0, f1 + 1):
        t = (f - f0) / FPS; k = amp * math.exp(-decay * t) * math.sin(2 * math.pi * freq * t)
        pb.scale = (1 - k * 0.5, 1 - k * 0.5, 1 + k); pb.keyframe_insert('scale', frame=f)


# ------------------------------------------------------------------ props
def giant_coke(loc, H=1.6):
    """oversized 'Coke' PET bottle with cola, red label, cap; returns (bottle, liquid, label)"""
    s = H / 0.33         # real 2 L bottle is ~0.33 m tall
    prof = [(0.0, 0.0), (0.035, 0.0), (0.05, 0.006), (0.054, 0.02), (0.054, 0.2), (0.05, 0.235), (0.035, 0.27), (0.02, 0.3), (0.0145, 0.31), (0.0145, 0.322)]
    prof = [(r_ * s, z * s) for r_, z in prof]
    b = lathe('coke_bottle', prof, 64, cap_top=False)
    pet = mat('pet', (0.92, 0.97, 0.95), 0.03, trans=1.0, ior=1.5); b.data.materials.append(pet)
    sol = b.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.006
    liq_prof = [(0.0, 0.004 * s), (0.051 * s, 0.006 * s), (0.051 * s, 0.2 * s), (0.0, 0.2 * s)]
    liq = lathe('cola', liq_prof, 48); cola = bpy.data.materials.new('cola'); cola.use_nodes = True; nt = cola.node_tree
    bs = nt.nodes['Principled BSDF']; bs.inputs['Transmission Weight'].default_value = 1.0; bs.inputs['Roughness'].default_value = 0.02
    bs.inputs['IOR'].default_value = 1.34; bs.inputs['Base Color'].default_value = (0.5, 0.2, 0.08, 1)
    va = nt.nodes.new('ShaderNodeVolumeAbsorption'); va.inputs['Color'].default_value = (0.35, 0.12, 0.04, 1); va.inputs['Density'].default_value = 9.0
    nt.links.new(va.outputs[0], nt.nodes['Material Output'].inputs['Volume']); liq.data.materials.append(cola)
    lab = lathe('coke_label', [(0.0548 * s, 0.11 * s), (0.0548 * s, 0.19 * s)], 64, False, False)
    lab.data.materials.append(img_mat('coke_label', f'{R}/assets/coke_label.png', 0.3, 0.0, 0.5))
    cap = lathe('cap', [(0.0, 0.318 * s), (0.017 * s, 0.318 * s), (0.017 * s, 0.336 * s), (0.0, 0.336 * s)], 32)
    cap.data.materials.append(mat('capm', (0.75, 0.02, 0.03), 0.35)); cap.location.z = -0.003 * s
    for o in (liq, lab, cap): o.parent = b
    b.location = loc
    return b, liq, lab


def straw(p0, p1, mid, r_=0.022):
    cu = bpy.data.curves.new('straw', 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY'); n = 30; sp.points.add(n)
    for i in range(n + 1):
        u = i / n; q = p0 * (1 - u) ** 2 + mid * 2 * u * (1 - u) + p1 * u * u; sp.points[i].co = (*q, 1)
    cu.bevel_depth = r_; cu.bevel_resolution = 6; cu.use_fill_caps = True
    o = bpy.data.objects.new('straw', cu); sc.collection.objects.link(o)
    m = bpy.data.materials.new('strawm'); m.use_nodes = True; t = m.node_tree; bs = t.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.25
    bs.inputs['Coat Weight'].default_value = 0.4
    tc = t.nodes.new('ShaderNodeTexCoord'); wv = t.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 7; wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'
    wv.inputs['Distortion'].default_value = 0.0; t.links.new(tc.outputs['Generated'], wv.inputs['Vector'])
    cr = t.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.interpolation = 'CONSTANT'
    cr.color_ramp.elements[0].color = (0.92, 0.92, 0.9, 1); cr.color_ramp.elements[1].position = 0.5; cr.color_ramp.elements[1].color = (0.75, 0.04, 0.05, 1)
    t.links.new(wv.outputs['Fac'], cr.inputs[0]); t.links.new(cr.outputs[0], bs.inputs['Base Color']); cu.materials.append(m)
    return o


def stock_tank(loc, L=1.0, Wd_=0.8, h=0.62):
    """rectangular galvanized livestock trough with water; returns (tank, water)"""
    gm = bpy.data.materials.new('galv'); gm.use_nodes = True; nt = gm.node_tree; bs = nt.nodes['Principled BSDF']
    bs.inputs['Metallic'].default_value = 1.0; bs.inputs['Base Color'].default_value = (0.66, 0.68, 0.7, 1)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9; nz.inputs['Detail'].default_value = 12
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.3, 0.3, 0.3, 1); cr.color_ramp.elements[1].color = (0.62, 0.62, 0.62, 1)
    nt.links.new(nz.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], bs.inputs['Roughness'])
    sp = nt.nodes.new('ShaderNodeTexNoise'); sp.inputs['Scale'].default_value = 40; mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
    mx.inputs[6].default_value = (0.66, 0.68, 0.7, 1); mx.inputs[7].default_value = (0.5, 0.5, 0.48, 1); nt.links.new(sp.outputs['Fac'], mx.inputs['Factor'])
    nt.links.new(mx.outputs[2], bs.inputs['Base Color'])
    root = bpy.data.objects.new('tank', None); sc.collection.objects.link(root); root.location = loc
    t_ = 0.02
    for nm, lo, sz in (('floor', (0, 0, 0.03), (L, Wd_, 0.04)), ('wA', (-L / 2, 0, h / 2), (t_, Wd_, h)), ('wB', (L / 2, 0, h / 2), (t_, Wd_, h)),
                       ('wC', (0, -Wd_ / 2, h / 2), (L, t_, h)), ('wD', (0, Wd_ / 2, h / 2), (L, t_, h))):
        bpy.ops.mesh.primitive_cube_add(size=1, location=lo); o = bpy.context.object; o.name = 'tank_' + nm; o.scale = sz
        bv = o.modifiers.new('bv', 'BEVEL'); bv.width = 0.008; bv.segments = 2
        o.data.materials.append(gm); o.parent = root
    for y_ in (-Wd_ / 2, Wd_ / 2):                       # rolled rim
        bpy.ops.mesh.primitive_cylinder_add(radius=0.018, depth=L + 0.02, location=(0, y_, h), rotation=(0, math.pi / 2, 0)); o = bpy.context.object
        o.data.materials.append(gm); o.parent = root
    for x_ in (-L / 2, L / 2):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.018, depth=Wd_ + 0.02, location=(x_, 0, h), rotation=(math.pi / 2, 0, 0)); o = bpy.context.object
        o.data.materials.append(gm); o.parent = root
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); w = bpy.context.object; w.name = 'water'; w.scale = (L - 0.03, Wd_ - 0.03, 1)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=20); bpy.ops.object.mode_set(mode='OBJECT')
    wm = bpy.data.materials.new('water'); wm.use_nodes = True; nt = wm.node_tree; bs = nt.nodes['Principled BSDF']
    bs.inputs['Transmission Weight'].default_value = 1.0; bs.inputs['Roughness'].default_value = 0.02; bs.inputs['IOR'].default_value = 1.333
    bs.inputs['Base Color'].default_value = (0.75, 0.88, 0.85, 1)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9; tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    nz.noise_dimensions = '4D'; vl = nt.nodes.new('ShaderNodeValue'); vl.name = 'phase'; nt.links.new(vl.outputs[0], nz.inputs['W'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.15; nt.links.new(nz.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], bs.inputs['Normal'])
    w.data.materials.append(wm); w.parent = root; w.location = (0, 0, h - 0.06)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0.052)); fl = bpy.context.object; fl.scale = (L - 0.03, Wd_ - 0.03, 1)
    fl.data.materials.append(mat('tankfloor', (0.22, 0.21, 0.17), 0.8)); fl.parent = root
    return root, w


def neck_set(f, a, hp, jaw=0.0, turn=0.0):
    for i, v in enumerate(a): K.rot(rig, f'neck{i + 1}', f, pitch=v, yaw=turn * 0.25)
    K.rot(rig, 'head', f, pitch=hp); K.rot(rig, 'jaw', f, pitch=jaw)


def trash_can(loc):
    p = f'{Wd.PH}/models/metal_trash_can/metal_trash_can.gltf'; before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p); new = [o for o in bpy.data.objects if o not in before]
    for o in list(new):
        if 'rust' not in o.name: bpy.data.objects.remove(o); new.remove(o)
    root = bpy.data.objects.new('trash', None); sc.collection.objects.link(root)
    for o in new:
        o.location.x += 0.5
        if 'lid' in o.name: o.rotation_euler = (0, 0, 0); o.location = (0, 0, 0.9)
        o.parent = root
    root.location = loc; return root, new


# ------------------------------------------------------------------ shots
def shot_drink():
    """HOOK: the camel slurps a giant Coke bottle flat through a striped straw (sucking jaw, gulps, ear flick, blink)"""
    for f in range(0, NF[SHOT] + 1, 3):
        K.neck(rig, f, dip=0.55 + 0.015 * math.sin(f * 0.5), head_pitch=0.18, jaw=0.035 + 0.025 * max(0, math.sin(f * 0.55)))
    idle(0, NF[SHOT], seed=2, blinks=(48,))
    tip = mouth_world(0); print('MOUTH', tip)
    bx = tip.x + 0.55; H = 1.25
    bot, liq, lab = giant_coke(Vector((bx, -0.1, 0)), H)
    top = Vector((bx, -0.1, H * 0.336 / 0.33 + 0.01)); tipin = tip + Vector((-0.02, 0, -0.004))
    straw(top - Vector((0, 0, 0.35)), tipin, (top + tipin) * 0.5 + Vector((0.12, 0, 0.42)))
    # crumple: squeeze + voronoi dents growing, cola level dropping
    tx = bpy.data.textures.new('dent', 'VORONOI'); tx.noise_scale = 0.22
    for o in (bot,):
        dz = o.modifiers.new('crumple', 'DISPLACE'); dz.texture = tx; dz.texture_coords = 'OBJECT'; dz.mid_level = 1.0
        if o is not bot: dz.texture_coords_object = bot
    for f in range(0, NF[SHOT] + 1, 2):
        u = f / (NF[SHOT] - 1); sq = 1 - 0.3 * ease(u * 1.2) + 0.015 * math.sin(f * 1.7)
        bot.scale = (sq, sq * (1 - 0.08 * u), 1 - 0.06 * ease(u)); bot.keyframe_insert('scale', frame=f)
        m_ = bot.modifiers['crumple']; m_.strength = 0.012 * ease(u * 1.4); m_.keyframe_insert('strength', frame=f)
        liq.scale.z = max(0.05, 1 - 0.85 * u); liq.keyframe_insert('scale', frame=f)
    bubbles(45, (bx, -0.1, 0.25), (0.15, 0.15, 0.1), 0, NF[SHOT], rise=(0.15, 0.5), size=(0.004, 0.012), seed=3)
    c, tg = camera(30)
    mid = (tip + top) * 0.5
    cam_keys(c, tg, [(0, Vector((tip.x + 1.6, -1.9, 1.2)), mid + Vector((-0.2, 0, -0.25)), 30),
                     (NF[SHOT] - 1, Vector((tip.x + 1.4, -1.65, 1.25)), mid + Vector((-0.15, 0, -0.2)), 32)])


def shot_hump():
    """the hump jiggles like jelly and fizzes; the camel turns its head back to look at it"""
    for f in (0, 14): K.neck(rig, f, dip=0.05, head_pitch=0.05)
    for f, t in ((26, 0.55), (44, 0.7)): K.neck(rig, f, dip=0.05, turn=-t, head_turn=-t * 0.6, head_pitch=0.05)
    jiggle('hump', 2, NF[SHOT], amp=0.09, freq=3.0, decay=1.4)
    idle(0, NF[SHOT], seed=5, blinks=(36,))
    bubbles(160, (-0.5, -0.08, 2.1), (0.4, 0.24, 0.04), 3, NF[SHOT], rise=(0.1, 0.45), size=(0.006, 0.022), seed=6, life=(8, 18))
    c, tg = camera(40)
    cam_keys(c, tg, [(0, Vector((0.9, -3.6, 2.75)), Vector((-0.15, 0, 1.85)), 30), (NF[SHOT] - 1, Vector((0.8, -3.3, 2.7)), Vector((-0.15, 0, 1.88)), 32)])


def shot_trough():
    """the camel drains a galvanized trough: head down in the water, gulps, water level drops (time-lapse sun + clouds)"""
    tank, water = stock_tank((1.1, 0.0, 0.0))
    P1, P2 = (1.3, 0.7, -0.3, -0.6), (1.5, 0.7, -0.3, -0.6)
    for f in range(0, NF[SHOT] + 1, 2):
        u = ease(f / (NF[SHOT] - 1)); g = 0.025 * max(0, math.sin(f * 2 * math.pi / 14))       # gulp rhythm
        neck_set(f, [lerp(a_, b_, u) + (g if i == 1 else 0) for i, (a_, b_) in enumerate(zip(P1, P2))], 0.3 + g, jaw=0.02)
    idle(0, NF[SHOT], seed=8, blinks=(60,))
    for f in range(0, NF[SHOT] + 1, 2):
        u = f / (NF[SHOT] - 1); water.location.z = lerp(0.57, 0.44, ease(u)); water.keyframe_insert('location', frame=f)
        ph = water.data.materials[0].node_tree.nodes['phase']; ph.outputs[0].default_value = f * 0.06; ph.outputs[0].keyframe_insert('default_value', frame=f)
    sun = WD['sun']
    for f in (0, NF[SHOT] - 1):
        u = f / (NF[SHOT] - 1); sun.rotation_euler = (math.radians(50 - 8 * u), 0, math.radians(-35 + 40 * u)); sun.keyframe_insert('rotation_euler', frame=f)
        mp = [n for n in sc.world.node_tree.nodes if n.type == 'MAPPING'][0]; mp.inputs['Rotation'].default_value = (0, 0, math.radians(200 + 12 * u))
        mp.inputs['Rotation'].keyframe_insert('default_value', frame=f)
    tip = mouth_world(0); print('MOUTH', tip)
    c, tg = camera(28)
    cam_keys(c, tg, [(0, Vector((3.3, -2.5, 1.45)), Vector((0.9, 0, 0.6)), 28), (NF[SHOT] - 1, Vector((2.9, -2.2, 1.35)), Vector((0.9, 0, 0.6)), 30)])


def xray_setup(f_on=6):
    """turn the hump region into an x-ray window (keyed value 'xray' in the fur + hair materials)"""
    for m in (body.data.materials[0], body.data.materials[1]):
        nt = m.node_tree; N = nt.nodes; L = nt.links; out = N['Material Output']
        surf = out.inputs['Surface'].links[0].from_socket
        if m is body.data.materials[0]:
            at = N.new('ShaderNodeAttribute'); at.attribute_name = 'rest'; vec = at.outputs['Vector']
        else:
            tc = N.new('ShaderNodeTexCoord'); vec = tc.outputs['Object']
        mp = N.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (0.5 / 0.62, 0, -1.92 / 0.36); mp.inputs['Scale'].default_value = (1 / 0.62, 1 / 0.45, 1 / 0.36)
        L.new(vec, mp.inputs['Vector'])
        ln = N.new('ShaderNodeVectorMath'); ln.operation = 'LENGTH'; L.new(mp.outputs['Vector'], ln.inputs[0])
        mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.85; mr.inputs['From Max'].default_value = 1.05
        mr.inputs['To Min'].default_value = 1.0; mr.inputs['To Max'].default_value = 0.0; L.new(ln.outputs['Value'], mr.inputs['Value'])
        v = N.new('ShaderNodeValue'); v.name = 'xray'; v.outputs[0].default_value = 0.0
        mul = N.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; L.new(mr.outputs['Result'], mul.inputs[0]); L.new(v.outputs[0], mul.inputs[1])
        tr = N.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (0.8, 0.92, 1.0, 1); em = N.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (0.45, 0.8, 1.0, 1)
        fr = N.new('ShaderNodeLayerWeight'); fr.inputs['Blend'].default_value = 0.35
        es = N.new('ShaderNodeMath'); es.operation = 'MULTIPLY'; es.inputs[1].default_value = 1.6; L.new(fr.outputs['Facing'], es.inputs[0]); L.new(es.outputs[0], em.inputs['Strength'])
        ad = N.new('ShaderNodeAddShader'); L.new(tr.outputs[0], ad.inputs[0]); L.new(em.outputs[0], ad.inputs[1])
        if m is body.data.materials[1]: ad = tr                     # hair: just vanish in the window
        mx = N.new('ShaderNodeMixShader'); L.new(mul.outputs[0], mx.inputs['Fac']); L.new(surf, mx.inputs[1]); L.new(ad.outputs[0], mx.inputs[2])
        L.new(mx.outputs[0], out.inputs['Surface'])
        for f, val in ((f_on - 1, 0.0), (f_on + 5, 1.0)): v.outputs[0].default_value = val; v.outputs[0].keyframe_insert('default_value', frame=f)
    return None


def shot_xray():
    """x-ray hump: a water drop appears and pops (no water!), then yellow fat fills the hump; camel turns to camera"""
    for f in (0, 92): K.neck(rig, f, dip=0.05, head_pitch=0.05)
    for f, t in ((106, 0.75), (127, 0.8)): K.neck(rig, f, dip=0.08, turn=-t, head_turn=-t * 0.7, head_pitch=0.0)
    idle(0, NF[SHOT], seed=11, blinks=(30, 118))
    xray_setup(6)
    # water drop: appears 12, wobbles, pops at 34 into droplets
    dropm = mat('drop', (0.6, 0.85, 1.0), 0.0, trans=1.0, ior=1.33)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.13, location=(-0.5, -0.02, 1.95), segments=48, ring_count=24); d = bpy.context.object; d.data.materials.append(dropm)
    for p in d.data.polygons: p.use_smooth = True
    for f, s in ((11, 0.001), (16, 1.1), (19, 0.95), (22, 1.0), (32, 1.0), (34, 1.25), (35, 0.001)): d.scale = (s, s, s * 1.15); d.keyframe_insert('scale', frame=f)
    r = random.Random(4)
    for i in range(18):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=r.uniform(0.008, 0.02), location=(-0.5, -0.02, 1.95), segments=12, ring_count=8); s_ = bpy.context.object; s_.data.materials.append(dropm)
        dv = Vector((r.uniform(-1, 1), r.uniform(-0.6, 0.6), r.uniform(-0.3, 1))).normalized() * r.uniform(0.15, 0.3)
        s_.scale = (0.001,) * 3; s_.keyframe_insert('scale', frame=34)
        for k in range(0, 9):
            s_.location = Vector((-0.5, -0.02, 1.95)) + dv * (k / 8) + Vector((0, 0, -0.08 * (k / 8) ** 2)); s_.keyframe_insert('location', frame=35 + k)
            sv = 1.0 if k < 6 else max(0.001, (8 - k) / 2); s_.scale = (sv,) * 3; s_.keyframe_insert('scale', frame=35 + k)
    # fat: waxy yellow metaballs growing and merging from the bottom up (40..86)
    mb = bpy.data.metaballs.new('fat'); mb.resolution = 0.025; mb.render_resolution = 0.018; fo = bpy.data.objects.new('fat', mb); sc.collection.objects.link(fo)
    fatm = bpy.data.materials.new('fat'); fatm.use_nodes = True; bs = fatm.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (0.98, 0.72, 0.18, 1); bs.inputs['Roughness'].default_value = 0.3
    bs.inputs['Subsurface Weight'].default_value = 0.6; bs.inputs['Subsurface Radius'].default_value = (0.3, 0.2, 0.08); bs.inputs['Coat Weight'].default_value = 0.3
    mb.materials.append(fatm); r = random.Random(9); els = []
    for i in range(40):
        z = r.uniform(1.66, 2.04); u = (z - 1.66) / 0.38
        x = -0.5 + r.uniform(-0.4, 0.4) * (1 - 0.65 * u); y = r.uniform(-0.18, 0.18) * (1 - 0.5 * u)
        e = mb.elements.new(); e.co = (x, y, z); e.radius = 0.0001; e.stiffness = 1.6; els.append((e, 40 + int(u * 36) + r.randint(0, 6), r.uniform(0.17, 0.25)))
    for f in range(38, NF[SHOT] + 1, 2):
        for e, t0, rad in els:
            e.radius = rad * ease((f - t0) / 12.0) if f > t0 else 0.0001
        mb.keyframe_insert(data_path='elements', frame=f) if False else None
    # metaball element radius can't be keyframed directly via the collection: use drivers through custom props
    for i, (e, t0, rad) in enumerate(els):
        fo[f'r{i}'] = 0.0001
        for f in (t0, t0 + 6, t0 + 12):
            fo[f'r{i}'] = 0.0001 if f == t0 else (rad * (1.12 if f == t0 + 6 else 1.0)); fo.keyframe_insert(f'["r{i}"]', frame=f)
        dr = mb.driver_add(f'elements[{i}].radius').driver; dr.type = 'SCRIPTED'; v = dr.variables.new(); v.name = 'r'
        v.targets[0].id_type = 'OBJECT'; v.targets[0].id = fo; v.targets[0].data_path = f'["r{i}"]'; dr.expression = 'r'
    c, tg = camera(32)
    cam_keys(c, tg, [(0, Vector((-0.4, -5.2, 1.9)), Vector((-0.25, 0, 1.55)), 32), (90, Vector((-0.45, -4.4, 2.0)), Vector((-0.3, 0, 1.7)), 34),
                     (NF[SHOT] - 1, Vector((0.2, -4.2, 2.0)), Vector((0.1, 0, 1.75)), 32)])


def door_split():
    """cut a rectangular panel out of the hump's -Y side -> separate object 'door' (hinged at its front edge)"""
    me = body.data; bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    rest = me.attributes['rest']
    sel = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.y < -0.12 and -0.86 < c.x < -0.18 and 1.66 < c.z < 2.06: sel.append(f.index)
    bm.free()
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = body; body.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_mode(type='FACE'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    for i in sel: me.polygons[i].select = True
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.separate(type='SELECTED'); bpy.ops.object.mode_set(mode='OBJECT')
    door = [o for o in bpy.context.selected_objects if o is not body][0]; door.name = 'hump_door'
    for md in list(door.modifiers):
        if md.type in ('ARMATURE', 'PARTICLE_SYSTEM'): door.modifiers.remove(md)
    door.parent = None; door.matrix_world = Matrix.Identity(4)
    door.vertex_groups.clear()
    vs = [v.co for v in door.data.vertices]
    xmax = max(v.x for v in vs); hinge = Vector((xmax, sum(v.y for v in vs) / len(vs), sum(v.z for v in vs) / len(vs)))
    sol = door.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.03; sol.material_offset = 2
    panel = img_mat('vend_panel', f'{R}/assets/vend_panel.png', 0.35, 0.3, 0.6)
    while len(door.data.materials) < 2: door.data.materials.append(door.data.materials[0])
    door.data.materials.append(panel)
    # panel UVs: project inner side from x,z
    uvl = door.data.uv_layers.new(name='vend'); door.data.uv_layers.active = uvl
    xs = [v.x for v in vs]; zs = [v.z for v in vs]
    for p in door.data.polygons:
        for li in p.loop_indices:
            v = door.data.vertices[door.data.loops[li].vertex_index].co
            uvl.data[li].uv = ((xmax - v.x) / (xmax - min(xs)), (v.z - min(zs)) / (max(zs) - min(zs)))
    piv = bpy.data.objects.new('hinge', None); sc.collection.objects.link(piv); piv.location = hinge
    door.parent = piv; door.matrix_parent_inverse = Matrix.Translation(hinge).inverted()
    return door, piv, (min(xs), xmax, min(zs), max(zs))


def vending_inside(box):
    x0, x1, z0, z1 = box; cx, cz = (x0 + x1) / 2, (z0 + z1) / 2; w, h = (x1 - x0) * 0.92, (z1 - z0) * 0.9
    root = bpy.data.objects.new('vend', None); sc.collection.objects.link(root)
    cab = mat('cabinet', (0.06, 0.06, 0.07), 0.4, 0.6)
    def bx(name, loc, size, m):
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.name = name; o.scale = size
        o.data.materials.append(m); o.parent = root; return o
    bx('back', (cx, -0.02, cz), (w, 0.02, h), cab)
    for zz in (z0 + 0.03, cz, z1 - 0.03): pass
    bx('top', (cx, -0.12, z1 - 0.02), (w, 0.22, 0.02), cab); bx('bot', (cx, -0.12, z0 + 0.02), (w, 0.22, 0.02), cab)
    bx('sideA', (x0 + 0.02, -0.12, cz), (0.02, 0.22, h), cab); bx('sideB', (x1 - 0.1, -0.12, cz), (0.02, 0.22, h), cab)
    shelf = mat('shelf', (0.8, 0.8, 0.82), 0.25, 1.0)
    light = mat('light', (1, 1, 1), 0.5, emit=(1.0, 0.95, 0.85), es=6.0)
    rows = (z0 + 0.04, cz + 0.005)
    for zz in rows:
        bx('shelf', (cx - 0.04, -0.12, zz), (w - 0.12, 0.2, 0.008), shelf)
        bx('strip', (cx - 0.04, -0.2, zz + 0.16), (w - 0.14, 0.006, 0.006), light)
        n = 5
        for i in range(n):
            cn = coke_can(); cn.parent = root; cn.scale = (0.85,) * 3
            cn.location = (x0 + 0.07 + i * (w - 0.18) / (n - 1), -0.13, zz + 0.006); cn.rotation_euler = (0, 0, -0.3 + i * 0.4)
    # price LED + glowing buttons on the right column
    ledm = bpy.data.materials.new('led'); ledm.use_nodes = True; nt = ledm.node_tree; t = nt.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(f'{R}/assets/led.png'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 4
    nt.links.new(t.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs[0], nt.nodes['Material Output'].inputs['Surface'])
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x1 - 0.05, -0.235, z1 - 0.08), rotation=(math.pi / 2, 0, 0)); led = bpy.context.object
    led.scale = (0.075, 0.024, 1); led.data.materials.append(ledm); led.parent = root
    for k in range(4):
        bm_ = mat(f'btn{k}', (0.9, 0.9, 0.9), 0.3, emit=((1, 0.2, 0.1), (0.2, 0.9, 0.3), (0.2, 0.5, 1), (1, 0.8, 0.1))[k], es=3.0)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.012, depth=0.01, location=(x1 - 0.05, -0.235, z1 - 0.14 - k * 0.04), rotation=(math.pi / 2, 0, 0))
        b_ = bpy.context.object; b_.data.materials.append(bm_); b_.parent = root
    # soft interior light
    lt = bpy.data.objects.new('vlight', bpy.data.lights.new('vlight', 'AREA')); lt.data.energy = 25; lt.data.size = 0.3; lt.data.color = (1, 0.95, 0.85)
    sc.collection.objects.link(lt); lt.location = (cx, -0.15, z1 - 0.04); lt.rotation_euler = (0, 0, 0); lt.parent = root
    return root


def shot_vend():
    """the hump opens like a vending machine (shelves of Coke, $1.50); a coin flips into the ear; ear twitch; a can drops"""
    for f in (0, NF[SHOT] - 1): K.neck(rig, f, dip=0.05, turn=-0.15, head_turn=-0.2, head_pitch=0.05)
    idle(0, NF[SHOT], seed=13, ears=False, blinks=(64,))
    door, piv, bx_ = door_split(); vending_inside(bx_)
    piv.rotation_mode = 'XYZ'
    for f, a in ((6, 0.0), (10, 0.12), (26, -1.85), (30, -1.7), (33, -1.78)): piv.rotation_euler = (0, 0, a); piv.keyframe_insert('rotation_euler', frame=f)
    # coin: flips in from the upper right into the right ear (camera side)
    ear = bone_world('earR', (0.74, -0.12, 2.26), 50)
    coin = lathe('coin', [(0.0, -0.0009), (0.012, -0.0009), (0.012, 0.0009), (0.0, 0.0009)], 32); coin.data.materials.append(mat('silver', (0.85, 0.85, 0.86), 0.2, 1.0))
    coin.scale = (1.6,) * 3; p0 = ear + Vector((0.9, -0.9, 0.9))
    for f in range(30, 55):
        u = (f - 30) / 24; p = p0.lerp(ear, u) + Vector((0, 0, 0.5 * math.sin(math.pi * u)))
        coin.location = p; coin.rotation_euler = (f * 0.9, f * 0.35, 0); coin.keyframe_insert('location', frame=f); coin.keyframe_insert('rotation_euler', frame=f)
    coin.scale = (0.001,) * 3; coin.keyframe_insert('scale', frame=55); coin.scale = (1.6,) * 3; coin.keyframe_insert('scale', frame=54)
    for df, v in ((0, 0), (2, 0.5), (5, -0.25), (9, 0.15), (13, 0)): K.rot(rig, 'earR', 54 + df, pitch=-v * 0.4, yaw=-v)
    c, tg = camera(30)
    cam_keys(c, tg, [(0, Vector((0.5, -4.0, 2.1)), Vector((0.15, 0, 1.85)), 28), (NF[SHOT] - 1, Vector((0.6, -3.6, 2.15)), Vector((0.25, 0, 1.9)), 30)])


def shot_fire():
    """cans machine-gun out of the mouth at an old trash can (lid flies, can tips), then a deadpan burp"""
    trash, parts = trash_can((3.7, 1.7, 0))
    turn = 0.55
    shots = [8 + 4 * k for k in range(10)]
    for f in range(0, 72, 2):
        j = 0.0
        for s in shots:
            if s - 2 <= f <= s + 2: j = 0.16 * (1 - abs(f - s) / 3)
        K.neck(rig, f, dip=0.18, turn=turn, head_turn=0.15, head_pitch=-0.05 + j * 0.3, jaw=0.03 + j)
    for f, (hp, jw, ht) in ((72, (0.0, 0.02, 0.15)), (77, (-0.12, 0.05, 0.1)), (80, (-0.2, 0.34, 0.05)), (90, (-0.22, 0.36, 0.0)), (95, (-0.05, 0.03, 0.0)), (101, (0.0, 0.02, 0.0))):
        K.neck(rig, f, dip=0.18 - 0.1 * (f >= 77), turn=turn * (1 - 0.5 * (f >= 77)), head_turn=ht, head_pitch=hp, jaw=jw)
    for f, v in ((76, 0), (80, -0.5), (92, -0.5), (98, 0)):
        for s in 'LR': K.rot(rig, f'ear{s}', f, pitch=-v * 0.6)
    idle(0, NF[SHOT], seed=17, ears=False, blinks=(97,))
    r = random.Random(21); tgt = Vector((3.7, 1.7, 0.55))
    for k, f0 in enumerate(shots):
        mw = mouth_world(f0)
        cn = coke_can(f'can{k}'); cn.scale = (1.0,) * 3
        aim = tgt + Vector((r.uniform(-0.25, 0.25), r.uniform(-0.2, 0.2), r.uniform(-0.2, 0.25))) if k < 6 else Vector((r.uniform(3.0, 4.0), r.uniform(0.2, 1.5), 0.0))
        T = 9 + r.randint(0, 3); v0 = (aim - mw) / T; v0.z += 0.5 * 0.012 * T                # simple ballistic in frames
        cn.scale = (0.001,) * 3; cn.keyframe_insert('scale', frame=f0 - 1); cn.scale = (1,) * 3; cn.keyframe_insert('scale', frame=f0)
        spin = Vector((r.uniform(-0.6, 0.6), r.uniform(0.3, 0.8), r.uniform(-0.5, 0.5)))
        p = mw.copy(); v = v0.copy(); rot_ = Vector((math.pi / 2, 0, 0))
        for f in range(f0, NF[SHOT]):
            cn.location = p; cn.rotation_euler = rot_; cn.keyframe_insert('location', frame=f); cn.keyframe_insert('rotation_euler', frame=f)
            p = p + v; v.z -= 0.012; rot_ = rot_ + spin
            if p.z < 0.034:                                       # bounce & roll on the ground
                p.z = 0.034; v = Vector((v.x * 0.35, v.y * 0.35, -v.z * 0.25)); spin = spin * 0.5; rot_.x = math.pi / 2
            if k < 6 and (p - tgt).length < 0.45 and v.length > 0.05: v = Vector((-v.x * 0.3, -v.y * 0.3, 0.02)); spin = -spin
    # trash can reacts: lid flies at the first hit, body rocks then tips over at the 3rd
    hit = shots[0] + 10; lid = [o for o in parts if 'lid' in o.name.lower()]
    if lid:
        L_ = lid[0]; p0 = L_.location.copy(); r0 = L_.rotation_euler.copy()
        for f in range(hit, NF[SHOT]):
            t = (f - hit) / FPS; z = max(0.0, 2.6 * t - 4.9 * t * t)
            L_.location = p0 + Vector((0.6 * min(t, 0.5) / 0.5, 0.3 * min(t, 0.5) / 0.5, z)); L_.rotation_euler = (r0.x + 6 * min(t, 0.53), r0.y + 3 * min(t, 0.53), r0.z)
            L_.keyframe_insert('location', frame=f); L_.keyframe_insert('rotation_euler', frame=f)
    trash.rotation_mode = 'XYZ'
    for f, a in ((0, 0), (hit, 0), (hit + 3, 0.12), (hit + 6, -0.05), (hit + 8, 0.0), (shots[2] + 10, 0.0), (shots[2] + 16, 1.2), (shots[2] + 19, math.pi / 2), (shots[2] + 22, math.pi / 2 - 0.08), (shots[2] + 25, math.pi / 2)):
        trash.rotation_euler = (a, 0, 0); trash.keyframe_insert('rotation_euler', frame=f)
    c, tg = camera(26)
    head = mouth_world(0)
    cam_keys(c, tg, [(0, Vector((0.1, -2.0, 1.9)), Vector((2.0, 0.85, 1.3)), 22), (66, Vector((0.2, -1.85, 1.9)), Vector((2.1, 0.85, 1.3)), 23),
                     (78, Vector((2.3, -1.9, 1.85)), head + Vector((-0.15, 0, -0.05)), 38), (NF[SHOT] - 1, Vector((2.15, -1.65, 1.88)), head + Vector((-0.15, 0, -0.03)), 42)])


{'drink': shot_drink, 'hump': shot_hump, 'trough': shot_trough, 'xray': shot_xray, 'vend': shot_vend, 'fire': shot_fire}[SHOT]()

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 16; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = PCT
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.4
if os.environ.get('DBG'): exec(open(os.environ['DBG']).read())
os.makedirs(OUT, exist_ok=True)
if MODE == 'blend':
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/{SHOT}.blend', compress=True); print('SAVED', SHOT)
else:
    frames = TESTF if MODE == 'test' else range(NF[SHOT])
    for f in frames:
        p = f'{OUT}/{f:04d}.jpg'
        if MODE != 'test' and os.path.exists(p) and os.path.getsize(p) > 0: continue
        sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    print('DONE', SHOT, len(list(frames)))
