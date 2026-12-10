"""Shared Blender helpers for the Centralia reel (Cycles, PBR, procedural fire + smoke)."""
import bpy, math, os, sys
from mathutils import Vector
PH = '/home/user/engineering-failures-studio/.toolchain/ph'
FPS = 30


def args():
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    return a


def setup(pct=50, spp=16, w=1080, h=1920):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = spp; sc.cycles.use_denoising = True; sc.cycles.adaptive_threshold = 0.03
    sc.cycles.max_bounces = 6; sc.cycles.volume_bounces = 1; sc.cycles.transparent_max_bounces = 8
    sc.cycles.volume_step_rate = 4.0; sc.cycles.volume_preview_step_rate = 4.0
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.resolution_percentage = pct
    sc.render.fps = FPS; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93
    sc.render.use_overwrite = False; sc.render.use_placeholder = True; sc.cycles.use_persistent_data = True
    return sc


def world(hdr, strength=1.0, rot=0.0, cam_col=None):
    """HDRI light; if cam_col is given the camera sees that flat colour instead of the sky."""
    sc = bpy.context.scene; w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = math.radians(rot)
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(f'{PH}/hdri/{hdr}')
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = strength; o = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], bg.inputs[0])
    if cam_col is None: nt.links.new(bg.outputs[0], o.inputs[0]); return w
    lp = nt.nodes.new('ShaderNodeLightPath'); bg2 = nt.nodes.new('ShaderNodeBackground'); bg2.inputs[0].default_value = (*cam_col, 1)
    mx = nt.nodes.new('ShaderNodeMixShader'); nt.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0])
    nt.links.new(bg.outputs[0], mx.inputs[1]); nt.links.new(bg2.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0]); return w


def pbr(name, tex, scale=1.0, tint=None, rough=None, box=True, bump=1.0, res=None, paint=None):
    """Image PBR material with box projection on object coords (no UVs needed).
    paint=(r,g,b): painted surface - flat paint colour, the texture only adds 25 % light/dark variation (siding, trim)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    folder = f'{PH}/tex/{tex}'
    tc = t.nodes.new('ShaderNodeTexCoord'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale,) * 3
    t.links.new(tc.outputs['Object' if box else 'UV'], mp.inputs[0])

    def img(fn, cs):
        n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(f'{folder}/{fn}'); n.image.colorspace_settings.name = cs
        if box: n.projection = 'BOX'; n.projection_blend = 0.25
        t.links.new(mp.outputs[0], n.inputs[0]); return n
    dif = img('Diffuse.jpg', 'sRGB')
    col = dif.outputs[0]
    if paint is not None:
        bw = t.nodes.new('ShaderNodeRGBToBW'); t.links.new(col, bw.inputs[0])
        mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value = 0.72; mr.inputs[4].default_value = 1.0; t.links.new(bw.outputs[0], mr.inputs[0])
        pm = t.nodes.new('ShaderNodeMix'); pm.data_type = 'RGBA'; pm.blend_type = 'MULTIPLY'; pm.inputs['Factor'].default_value = 1
        pm.inputs[6].default_value = (*paint, 1); t.links.new(mr.outputs[0], pm.inputs[7]); col = pm.outputs[2]
    if tint is not None:
        mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
        t.links.new(col, mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); col = mx.outputs[2]
    t.links.new(col, b.inputs['Base Color'])
    if rough is None and os.path.exists(f'{folder}/Rough.jpg'): t.links.new(img('Rough.jpg', 'Non-Color').outputs[0], b.inputs['Roughness'])
    else: b.inputs['Roughness'].default_value = rough if rough is not None else 0.8
    if os.path.exists(f'{folder}/nor_gl.jpg'):
        nm = t.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = bump; t.links.new(img('nor_gl.jpg', 'Non-Color').outputs[0], nm.inputs[1]); t.links.new(nm.outputs[0], b.inputs['Normal'])
    m['base'] = col.node.name
    return m


def flat(name, col, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m


def box(name, x0, x1, y0, y1, z0, z1, mat=None, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)); o = bpy.context.object; o.name = name
    o.scale = (x1 - x0, y1 - y0, z1 - z0); bpy.ops.object.transform_apply(scale=True)
    if mat: o.data.materials.append(mat)
    if bevel: bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 2
    return o


def cut(o, cutter, solver='EXACT'):
    md = o.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cutter; md.solver = solver
    cutter.hide_render = True; cutter.display_type = 'WIRE'; return md


def gltf(name, loc, rot=0, s=1.0):
    sc = bpy.context.scene
    for o in bpy.context.selected_objects: o.select_set(False)      # only the imported objects get parented to the root
    bpy.ops.import_scene.gltf(filepath=f'{PH}/models/{name}/{name}.gltf'); objs = bpy.context.selected_objects
    root = bpy.data.objects.new(name + '_root', None); sc.collection.objects.link(root)
    for ob in objs:
        if ob.parent is None: ob.parent = root
    root.location = loc; root.rotation_euler[2] = math.radians(rot); root.scale = (s, s, s); return root


_INST = {}


def gltf_inst(name, loc, rot=0, s=1.0):
    """Like gltf(), but the model is loaded ONCE into a hidden collection and every call places an instance of it.
    Use for repeated heavy models (trees, rocks, props): memory stays flat however many copies you place."""
    sc = bpy.context.scene
    if name not in _INST:
        root = gltf(name, (0, 0, 0)); col = bpy.data.collections.new('inst_' + name); sc.collection.children.link(col)
        for ob in [root] + list(root.children_recursive):
            for c in list(ob.users_collection): c.objects.unlink(ob)
            col.objects.link(ob)
        bpy.context.view_layer.layer_collection.children[col.name].exclude = True; _INST[name] = col
    e = bpy.data.objects.new(name + '_i', None); e.instance_type = 'COLLECTION'; e.instance_collection = _INST[name]
    sc.collection.objects.link(e); e.location = loc; e.rotation_euler[2] = math.radians(rot); e.scale = (s, s, s); return e


def _frame_driver(sock, expr):
    fc = sock.driver_add('default_value'); fc.driver.type = 'SCRIPTED'; fc.driver.expression = expr
    return fc


def volume(name, loc, size, kind='fire', dens=1.0, speed=1.0, scale=1.6, temp=1450, glow=6.0, seed=0.0, top_fade=True, smoke_col=(0.18, 0.17, 0.16), smoke=1.0, stretch=1.0, flame_h=0.7, edge=None):
    """Procedural animated volume in a cube. kind: fire (flames + smoke on top) or smoke.
    The noise scrolls upward with the frame number (drivers), so no simulation bake is needed."""
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    out = t.nodes.new('ShaderNodeOutputMaterial'); pv = t.nodes.new('ShaderNodeVolumePrincipled')
    tc = t.nodes.new('ShaderNodeTexCoord')
    # generated coords 0..1 inside the cube
    sep = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['Generated'], sep.inputs[0])
    # scrolling coords (object space, metres) for the noise
    off = t.nodes.new('ShaderNodeCombineXYZ'); _frame_driver(off.inputs[2], f'-frame*{speed}/{FPS}'); off.inputs[0].default_value = seed
    add = t.nodes.new('ShaderNodeVectorMath'); add.operation = 'ADD'; t.links.new(tc.outputs['Object'], add.inputs[0]); t.links.new(off.outputs[0], add.inputs[1])
    nz = t.nodes.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 6
    nz.inputs['Roughness'].default_value = 0.6; nz.inputs['Distortion'].default_value = 0.6
    _frame_driver(nz.inputs['W'], f'frame*0.35*{speed}/{FPS}+{seed}')
    if stretch != 1.0:      # stretch the noise vertically -> tall flame tongues / wisps
        st = t.nodes.new('ShaderNodeVectorMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = (1.0, 1.0, 1.0 / stretch)
        t.links.new(add.outputs[0], st.inputs[0]); t.links.new(st.outputs[0], nz.inputs['Vector'])
    else:
        t.links.new(add.outputs[0], nz.inputs['Vector'])
    # height falloff: 1 at bottom -> 0 at top; edge falloff on x/y
    def mr(src, a, b, c, d, clamp=True):
        n = t.nodes.new('ShaderNodeMapRange'); n.clamp = clamp; t.links.new(src, n.inputs[0])
        n.inputs[1].default_value, n.inputs[2].default_value, n.inputs[3].default_value, n.inputs[4].default_value = a, b, c, d; return n.outputs[0]
    def mul(a, b):
        n = t.nodes.new('ShaderNodeMath'); n.operation = 'MULTIPLY'; n.use_clamp = False
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: t.links.new(v, n.inputs[i])
        return n.outputs[0]
    hz = sep.outputs[2]
    eb = edge if edge else (0.12 if flame_h == 0.7 else 0.32)      # soft-edge band (wider for open flames / wisps: no box sides)
    ex = mul(mr(sep.outputs[0], 0.0, eb, 0, 1), mr(sep.outputs[0], 1 - eb, 1.0, 1, 0))
    ey = mul(mr(sep.outputs[1], 0.0, eb, 0, 1), mr(sep.outputs[1], 1 - eb, 1.0, 1, 0))
    edge = mul(ex, ey)
    if kind == 'fire':
        # flames: noise above a threshold that rises with height
        thr = mr(hz, 0.0, flame_h, 0.5 if flame_h == 0.7 else 0.42, 0.8)      # flame_h: share of the box height the flames reach
        sb = t.nodes.new('ShaderNodeMath'); sb.operation = 'SUBTRACT'; t.links.new(nz.outputs[0], sb.inputs[0]); t.links.new(thr, sb.inputs[1])
        flame = mul(mr(sb.outputs[0], 0.0, 0.12, 0, 1), edge)
        heat = mul(flame, mr(hz, 0.0, 0.8, 1.0, 0.3))
        smk = mul(mul(mr(nz.outputs[0], 0.4, 0.75, 0, 1), mr(hz, 0.35, 0.8, 0, 1)), edge)
        if top_fade: smk = mul(smk, mr(hz, 0.85, 1.0, 1, 0))
        smk = mul(smk, smoke)      # smoke=0.1 for an open fire whose smoke is a separate column
        t.links.new(mul(add_(t, mul(flame, 0.6), smk), dens), pv.inputs['Density'])
        pv.inputs['Color'].default_value = (*smoke_col, 1)
        t.links.new(mul(heat, glow), pv.inputs['Blackbody Intensity'])
        pv.inputs['Temperature'].default_value = temp
    else:
        sm = mul(mr(nz.outputs[0], 0.38, 0.72, 0, 1), edge)
        sm = mul(sm, mr(hz, 0.0, 0.15, 0, 1))
        if top_fade: sm = mul(sm, mr(hz, 0.55, 1.0, 1, 0))
        t.links.new(mul(sm, dens), pv.inputs['Density']); pv.inputs['Color'].default_value = (*smoke_col, 1)
        pv.inputs['Anisotropy'].default_value = 0.3
    t.links.new(pv.outputs[0], out.inputs['Volume'])
    o.data.materials.append(m); return o


def add_(t, a, b):
    n = t.nodes.new('ShaderNodeMath'); n.operation = 'ADD'; t.links.new(a, n.inputs[0]); t.links.new(b, n.inputs[1]); return n.outputs[0]


def flicker_light(name, loc, energy, temp=1500, radius=0.3, seed=0, strength=0.35, scale=4.0):
    L = bpy.data.lights.new(name, 'POINT'); L.energy = energy; L.shadow_soft_size = radius
    L.use_nodes = False; L.color = blackbody(temp)
    o = bpy.data.objects.new(name, L); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.visible_camera = False; o.visible_glossy = False      # the light itself must never show as a glowing ball
    L.keyframe_insert('energy', frame=1); fc = L.animation_data.action.fcurves[0]
    nm = fc.modifiers.new('NOISE'); nm.scale = scale; nm.strength = energy * strength; nm.phase = seed * 13.7; nm.blend_in = 0
    return o


def blackbody(k):
    # small approximation (Tanner Helland) -> linear-ish rgb
    t = k / 100.0
    r = 1.0 if t <= 66 else min(1, max(0, 329.7 * (t - 60) ** -0.1332 / 255))
    g = (99.47 * math.log(t) - 161.12) / 255 if t <= 66 else 288.12 * (t - 60) ** -0.0755 / 255
    b = 1.0 if t >= 66 else (0 if t <= 19 else (138.52 * math.log(t - 10) - 305.04) / 255)
    return tuple(max(0, min(1, c)) ** 2.2 for c in (r, g, b))


def camera(lens=35, name='cam'):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_start = 0.02; cd.clip_end = 800
    c = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(c); bpy.context.scene.camera = c
    tg = bpy.data.objects.new(name + '_tgt', None); bpy.context.scene.collection.objects.link(tg)
    tr = c.constraints.new('TRACK_TO'); tr.target = tg; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'
    return c, tg


def key(o, path, frames_vals, interp='BEZIER'):
    for f, v in frames_vals:
        setattr(o, path, v) if not isinstance(v, tuple) else setattr(o, path, v)
        o.keyframe_insert(path, frame=f)
    ad = o.animation_data if hasattr(o, 'animation_data') else None
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path == path:
                for kp in fc.keyframe_points: kp.interpolation = interp


def shake(o, amp=0.004, scale=12, seed=0):
    """Hand-held camera noise on the rotation (requires the object to be keyed or not)."""
    o.rotation_mode = 'XYZ'
    for i in range(3):
        fc = o.driver_add('rotation_euler', i) if False else None
    if not o.animation_data: o.animation_data_create()
    if not o.animation_data.action: o.animation_data.action = bpy.data.actions.new(o.name + 'A')
    for i in range(3):
        fc = o.animation_data.action.fcurves.find('delta_rotation_euler', index=i) or o.animation_data.action.fcurves.new('delta_rotation_euler', index=i)
        fc.keyframe_points.insert(1, 0.0)
        nm = fc.modifiers.new('NOISE'); nm.scale = scale; nm.strength = amp; nm.phase = seed + i * 7.1


def house(name, x, y, w, d, h, mat, ROOF, TRIM, WIN, rot=0):
    sc = bpy.context.scene
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root); root.location = (x, y, 0); root.rotation_euler[2] = math.radians(rot)
    b = box(name + 'b', -w / 2, w / 2, -d / 2, d / 2, 0, h, mat); b.parent = root
    # gable roof
    import bmesh
    me = bpy.data.meshes.new(name + 'r'); bm = bmesh.new(); o = 0.35; rh = w * 0.42
    vs = [bm.verts.new(v) for v in ((-w / 2 - o, -d / 2 - o, h - 0.1), (w / 2 + o, -d / 2 - o, h - 0.1), (0, -d / 2 - o, h + rh), (-w / 2 - o, d / 2 + o, h - 0.1), (w / 2 + o, d / 2 + o, h - 0.1), (0, d / 2 + o, h + rh))]
    for f in ((0, 1, 2), (3, 5, 4), (0, 2, 5, 3), (1, 4, 5, 2), (0, 3, 4, 1)): bm.faces.new([vs[i] for i in f])
    bm.to_mesh(me); bm.free(); r = bpy.data.objects.new(name + 'r', me); sc.collection.objects.link(r); r.parent = root
    sl = r.modifiers.new('s', 'SOLIDIFY'); sl.thickness = 0.12; me.materials.append(ROOF)
    # gable fill
    me2 = bpy.data.meshes.new(name + 'g'); bm = bmesh.new()
    for s in (-1, 1):
        a = bm.verts.new((-w / 2, s * d / 2, h - 0.1)); bb = bm.verts.new((w / 2, s * d / 2, h - 0.1)); c = bm.verts.new((0, s * d / 2, h + rh - 0.25)); bm.faces.new((a, bb, c))
    bm.to_mesh(me2); bm.free(); g = bpy.data.objects.new(name + 'g', me2); sc.collection.objects.link(g); g.parent = root; me2.materials.append(mat)
    # windows + door on the street side (-y)
    for k in range(2):
        for fl in (0, 1):
            wx = -w / 4 + k * w / 2; wz = 1.1 + fl * (h / 2)
            if fl == 0 and k == 0: box(name + 'd', wx - 0.45, wx + 0.45, -d / 2 - 0.05, -d / 2 + 0.02, 0, 2.1, TRIM).parent = root; continue
            fr = box(name + 'wf', wx - 0.5, wx + 0.5, -d / 2 - 0.06, -d / 2 + 0.01, wz - 0.65, wz + 0.65, TRIM); fr.parent = root
            gl = box(name + 'w', wx - 0.42, wx + 0.42, -d / 2 - 0.09, -d / 2 - 0.04, wz - 0.57, wz + 0.57, WIN); gl.parent = root
    # porch
    box(name + 'p', -w / 2, w / 2, -d / 2 - 1.6, -d / 2, 0, 0.35, TRIM).parent = root
    for px in (-w / 2 + 0.1, w / 2 - 0.1):
        box(name + 'pp', px - 0.07, px + 0.07, -d / 2 - 1.5, -d / 2 - 1.36, 0.35, 2.6, TRIM).parent = root
    box(name + 'pr', -w / 2 - 0.1, w / 2 + 0.1, -d / 2 - 1.65, -d / 2, 2.6, 2.75, ROOF).parent = root
    return root


