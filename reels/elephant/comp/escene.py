"""Elephant 'coffee -> gasoline' reel - realistic 3D shots (Blender 4.2, Cycles).
usage: blender -b --python comp/escene.py -- SHOT OUTDIR [frames|test|blend] [pct] [spp] [f,f,...]
shots: coffee suck bath out gas boom
Elephant: comp/ele.py (CC-BY rigged Asian elephant). Farm: comp/world.py. Gas station: station() below."""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(HERE); sys.path.insert(0, HERE)
import ele, world as Wd
A = sys.argv[sys.argv.index('--') + 1:]
SHOT, OUT = A[0], A[1]; MODE = A[2] if len(A) > 2 else 'frames'
PCT = int(A[3]) if len(A) > 3 else 50; SPP = int(A[4]) if len(A) > 4 else 24
TESTF = [int(x) for x in A[5].split(',')] if len(A) > 5 else [0]
FPS = 30
NF = {'coffee': 113, 'suck': 98, 'bath': 72, 'out': 87, 'gas': 69, 'boom': 102}
N = NF[SHOT]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = N - 1
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def lerp(a, b, u): return a + (b - a) * u
def ramp(f, f0, f1): return ease((f - f0) / max(1e-6, f1 - f0))
PH = Wd.PH
DOM = [None]
PRE = [0]                                   # earliest particle frame (simulation pre-roll)


# ------------------------------------------------------------------ generic helpers
def camera(lens=32, fstop=5.6):
    cd = bpy.data.cameras.new('cam'); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = 0.05; cd.clip_end = 500
    c = bpy.data.objects.new('cam', cd); sc.collection.objects.link(c); sc.camera = c
    tg = bpy.data.objects.new('tgt', None); sc.collection.objects.link(tg)
    k = c.constraints.new('TRACK_TO'); k.target = tg; k.track_axis = 'TRACK_NEGATIVE_Z'; k.up_axis = 'UP_Y'
    cd.dof.use_dof = True; cd.dof.focus_object = tg; cd.dof.aperture_fstop = fstop
    return c, tg


def cam_keys(c, tg, keys, shake=0.004, seed=3, kicks=()):
    """keys: (frame, cam pos, target pos, lens). kicks: (frame, amplitude) impact shakes."""
    for f in range(N):
        for i in range(len(keys) - 1):
            if keys[i][0] <= f <= keys[i + 1][0]: a, b = keys[i], keys[i + 1]; break
        else: a = b = keys[0] if f < keys[0][0] else keys[-1]
        u = ease((f - a[0]) / max(1, b[0] - a[0]))
        n = Vector((math.sin(f * 0.21 + seed), math.sin(f * 0.17 + 2 * seed), math.sin(f * 0.13 + 3 * seed))) * shake
        for kf, amp in kicks:
            if f >= kf:
                d = (f - kf) / FPS; n += Vector((math.sin(f * 2.1), math.sin(f * 2.9 + 1), math.sin(f * 2.5 + 2))) * amp * math.exp(-d * 5)
        c.location = Vector(a[1]).lerp(Vector(b[1]), u) + n; tg.location = Vector(a[2]).lerp(Vector(b[2]), u)
        c.data.lens = lerp(a[3], b[3], u)
        c.keyframe_insert('location', frame=f); tg.keyframe_insert('location', frame=f); c.data.keyframe_insert('lens', frame=f)


def mat(name, col, rough=0.5, metal=0.0, trans=0.0, ior=1.45, coat=0.0, emit=None, es=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*col, 1); bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal
    bs.inputs['Transmission Weight'].default_value = trans; bs.inputs['IOR'].default_value = ior; bs.inputs['Coat Weight'].default_value = coat
    bs.inputs['Alpha'].default_value = alpha
    if emit: bs.inputs['Emission Color'].default_value = (*emit, 1); bs.inputs['Emission Strength'].default_value = es
    return m


def img_mat(name, path, rough=0.35, metal=0.0, coat=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True)
    nt.links.new(t.outputs['Color'], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal; bs.inputs['Coat Weight'].default_value = coat
    if emit:
        nt.links.new(t.outputs['Color'], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = emit
    return m


def box(name, loc, size, m, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel: b = o.modifiers.new('bv', 'BEVEL'); b.width = bevel; b.segments = 2
    o.data.materials.append(m); return o


def lathe(name, prof, segs=64, cap_top=True, cap_bot=True):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); rings = []
    for r_, z in prof: rings.append([bm.verts.new((r_ * math.cos(2 * math.pi * k / segs), r_ * math.sin(2 * math.pi * k / segs), z)) for k in range(segs)])
    for i in range(len(prof) - 1):
        for k in range(segs): bm.faces.new([rings[i][k], rings[i][(k + 1) % segs], rings[i + 1][(k + 1) % segs], rings[i + 1][k]])
    if cap_bot and prof[0][0] > 0: bm.faces.new(rings[0][::-1])
    if cap_top and prof[-1][0] > 0: bm.faces.new(rings[-1])
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    for p in me.polygons: p.use_smooth = True
    return o


def append_asset(name, loc=(0, 0, 0), yaw=0.0):
    with bpy.data.libraries.load(f'{R}/assets/{name}.blend', link=False) as (src, dst): dst.objects = src.objects
    for o in dst.objects: sc.collection.objects.link(o)
    top = next(o for o in dst.objects if o.parent is None)
    piv = bpy.data.objects.new(name.upper() + '_PIV', None); sc.collection.objects.link(piv)
    piv.location = loc; piv.rotation_euler = (0, 0, yaw); top.parent = piv
    return piv


def key_obj(o, f, loc=None, rot=None, scale=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
    if scale is not None: o.scale = scale; o.keyframe_insert('scale', frame=f)


# ------------------------------------------------------------------ liquids
def liquid_mat(kind):
    if kind == 'coffee': return mat('coffee', (0.2, 0.085, 0.025), rough=0.03, trans=0.25, ior=1.34, coat=0.8)
    if kind == 'water': return mat('waterdrop', (0.85, 0.93, 0.95), rough=0.0, trans=1.0, ior=1.33)
    if kind == 'gas': return mat('gasoline', (0.95, 0.75, 0.35), rough=0.0, trans=0.9, ior=1.4)


def drop_obj(name, m, r=0.02):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=12, ring_count=8, location=(0, -200, -50)); o = bpy.context.object; o.name = name
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); o.hide_render = False; return o


def spray(E, name, kind, f0, f1, speed=7.0, per_frame=140, life=28, size=0.022, spread=0.06, kill_with=(), aim=None):
    """liquid jet from the trunk tip (emitter bone-parented to the last trunk bone). Returns the emitter."""
    arm = E['arm']
    me = bpy.data.meshes.new(name + '_em'); bm = bmesh.new()
    vs = [bm.verts.new((0.05 * math.cos(a), 0.0, 0.05 * math.sin(a))) for a in [2 * math.pi * k / 10 for k in range(10)]]
    fc = bm.faces.new(vs); bm.normal_update()
    if fc.normal.y < 0: fc.normal_flip()
    bm.to_mesh(me); bm.free()
    em = bpy.data.objects.new(name + '_em', me); sc.collection.objects.link(em)
    cl = em.constraints.new('COPY_LOCATION'); cl.target = arm; cl.subtarget = 'Hobot5_Armature'; cl.head_tail = 0.85
    if aim is not None:                                           # aim the jet (gravity-compensated) at a world point
        tip, _ = tip_world(E, max(f0, 0) + 4); L = (Vector(aim) - tip).length; drop = 9.81 * (L / speed) ** 2 / 2
        at = bpy.data.objects.new(name + '_aim', None); sc.collection.objects.link(at); at.location = Vector(aim) + Vector((0, 0, drop))
        tt = em.constraints.new('TRACK_TO'); tt.target = at; tt.track_axis = 'TRACK_Y'; tt.up_axis = 'UP_Z'
    else:
        cr = em.constraints.new('COPY_ROTATION'); cr.target = arm; cr.subtarget = 'Hobot5_Armature'
    ps = em.modifiers.new(name, 'PARTICLE_SYSTEM').particle_system; s = ps.settings
    em.show_instancer_for_render = False
    s.count = int(per_frame * (f1 - f0)); s.frame_start = f0; s.frame_end = f1; s.lifetime = life; s.lifetime_random = 0.3
    s.emit_from = 'FACE'; s.use_emit_random = True; s.normal_factor = speed; s.factor_random = spread * speed
    s.object_align_factor = (0, 0, 0); s.render_type = 'OBJECT'; s.instance_object = drop_obj(name + '_drop', liquid_mat(kind), size)
    s.particle_size = 1.0; s.size_random = 0.6; s.use_rotations = False; s.effector_weights.gravity = 1.0
    s.use_die_on_collision = True if kill_with else False
    s.timestep = 0.04; s.subframes = 2
    ps.point_cache.frame_start = min(f0, 0) if f0 < 0 else f0; ps.point_cache.frame_end = f1 + life + 5
    PRE[0] = min(PRE[0], f0)
    for o in kill_with:
        if not any(m.type == 'COLLISION' for m in o.modifiers): o.modifiers.new('col', 'COLLISION')
        o.collision.use_particle_kill = True
    return em


def splash(name, kind, loc, f0, f1, per_frame=40, speed=2.2, normal=(0, 0, 1), size=0.016):
    """spray-back droplets at an impact point"""
    bpy.ops.mesh.primitive_circle_add(radius=0.15, vertices=12, fill_type='NGON', location=loc); em = bpy.context.object; em.name = name
    em.rotation_euler = Vector(normal).to_track_quat('Z', 'Y').to_euler()
    ps = em.modifiers.new(name, 'PARTICLE_SYSTEM').particle_system; s = ps.settings
    em.show_instancer_for_render = False
    s.count = int(per_frame * (f1 - f0)); s.frame_start = f0; s.frame_end = f1; s.lifetime = 16; s.lifetime_random = 0.5
    s.normal_factor = speed; s.factor_random = speed * 0.8; s.render_type = 'OBJECT'
    s.instance_object = drop_obj(name + '_d', liquid_mat(kind), size); s.size_random = 0.7
    ps.point_cache.frame_start = f0; ps.point_cache.frame_end = f1 + 20; PRE[0] = min(PRE[0], f0)
    return em


def tip_world(E, f):
    sc.frame_set(f); bpy.context.view_layer.update()
    arm = E['arm']; pb = arm.pose.bones['Hobot5_Armature']
    return arm.matrix_world @ pb.tail, (arm.matrix_world.to_3x3() @ (pb.tail - pb.head)).normalized()


# ------------------------------------------------------------------ elephant performance
def perform(E, f0, f1, trunk_keys, head_keys=(), seed=1, ear_amp=0.35):
    """trunk_keys: (frame, curl(x on segs), side, lift); interpolated with ease and given a living wobble"""
    ele.idle(E, f0, f1, seed=seed, ear_amp=ear_amp, trunk_sway=False, head_bob=False)
    for f in range(f0, f1 + 1, 2):
        for i in range(len(trunk_keys) - 1):
            if trunk_keys[i][0] <= f <= trunk_keys[i + 1][0]: a, b = trunk_keys[i], trunk_keys[i + 1]; break
        else: a = b = trunk_keys[0] if f < trunk_keys[0][0] else trunk_keys[-1]
        u = ease((f - a[0]) / max(1, b[0] - a[0])); t = f / FPS
        x = [lerp(a[1][k], b[1][k], u) + 0.025 * math.sin(t * 3.1 + k) for k in range(5)]
        z = lerp(a[2], b[2], u) + 0.04 * math.sin(t * 1.7 + seed)
        for k, n in enumerate(ele.TR): ele.rot(E, n, f, x=x[k], z=z * ele.W[k] * 2)
        hp = 0.0; hy = 0.0
        if head_keys:
            for i in range(len(head_keys) - 1):
                if head_keys[i][0] <= f <= head_keys[i + 1][0]: c0, c1 = head_keys[i], head_keys[i + 1]; break
            else: c0 = c1 = head_keys[0] if f < head_keys[0][0] else head_keys[-1]
            v = ease((f - c0[0]) / max(1, c1[0] - c0[0])); hp = lerp(c0[1], c1[1], v); hy = lerp(c0[2], c1[2], v)
        ele.head(E, f, pitch=hp + 0.02 * math.sin(t * 1.4), yaw=hy + 0.03 * math.sin(t * 0.8 + seed))


REST = (0, 0, 0, 0, 0)
AIM = (0.95, 0.45, 0.3, 0.12, -0.02)            # trunk raised and pointing forward (spray)
DIP = (0.18, 0.12, 0.1, 0.05, -0.05)            # trunk reaching forward-down (drink)
OVER = (1.9, 0.9, 0.8, 0.7, 0.6)                # trunk up and curled back over the head (bath)
MOUTH = (-0.1, -0.35, -0.45, -0.45, -0.4)       # trunk curled back to the mouth


# ------------------------------------------------------------------ props
def carafe(loc, H=0.55):
    """oversized diner coffee pot: glass body, black band + lid, coffee inside (level object returned)"""
    root = bpy.data.objects.new('carafe', None); sc.collection.objects.link(root); root.location = loc
    s = H / 0.55
    prof = [(0.0, 0.0), (0.16, 0.0), (0.2, 0.02), (0.215, 0.08), (0.205, 0.18), (0.16, 0.28), (0.12, 0.36), (0.115, 0.44), (0.125, 0.47)]
    g = lathe('carafe_glass', [(r * s, z * s) for r, z in prof], cap_top=False)
    sol = g.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.006
    g.data.materials.append(mat('glass', (0.95, 0.97, 0.98), rough=0.02, trans=1.0, ior=1.5)); g.parent = root
    band = lathe('carafe_band', [(0.128 * s, 0.40 * s), (0.135 * s, 0.40 * s), (0.135 * s, 0.50 * s), (0.128 * s, 0.50 * s)])
    blk = mat('blackplastic', (0.02, 0.02, 0.02), rough=0.35); band.data.materials.append(blk); band.parent = root
    lid = lathe('carafe_lid', [(0.13 * s, 0.5 * s), (0.12 * s, 0.53 * s), (0.06 * s, 0.56 * s), (0.0, 0.565 * s)]); lid.data.materials.append(blk); lid.parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=0.09 * s, minor_radius=0.018 * s, location=(0.19 * s, 0, 0.36 * s), rotation=(math.pi / 2, 0, 0))
    h = bpy.context.object; h.data.materials.append(blk); h.parent = root; h.scale = (0.9, 1.3, 1)
    cof = lathe('coffee_in', [(0.0, 0.004 * s), (0.155 * s, 0.004 * s), (0.196 * s, 0.025 * s), (0.209 * s, 0.08 * s), (0.2, 0.18 * s), (0.158 * s, 0.28 * s), (0.0, 0.28 * s)])
    cm = bpy.data.materials.new('coffee_vol'); cm.use_nodes = True; nt = cm.node_tree; bs = nt.nodes['Principled BSDF']
    bs.inputs['Transmission Weight'].default_value = 1.0; bs.inputs['Roughness'].default_value = 0.03; bs.inputs['IOR'].default_value = 1.34
    va = nt.nodes.new('ShaderNodeVolumeAbsorption'); va.inputs['Color'].default_value = (0.35, 0.12, 0.03, 1); va.inputs['Density'].default_value = 60
    nt.links.new(va.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
    cof.data.materials.append(cm); cof.parent = root
    return root, cof


def hay_bale(loc, yaw=0.0):
    m = bpy.data.materials.new('hay'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
    wv = nt.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.inputs['Scale'].default_value = 40; wv.inputs['Distortion'].default_value = 18
    wv.inputs['Detail'].default_value = 10
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.45, 0.32, 0.12, 1); cr.color_ramp.elements[1].color = (0.92, 0.78, 0.42, 1)
    nt.links.new(wv.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.85
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; nt.links.new(wv.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], bs.inputs['Normal'])
    o = box('hay', loc, (1.1, 0.5, 0.42), m, rot=(0, 0, yaw), bevel=0.06); o.location.z = 0.21
    d = o.modifiers.new('d', 'DISPLACE'); t = bpy.data.textures.new('hayn', 'STUCCI'); t.noise_scale = 0.05; d.texture = t; d.strength = 0.015
    o.modifiers.new('s', 'SUBSURF').levels = 2
    o.modifiers.move(o.modifiers.find('s'), 0)
    return o


def coffee_stain(truck_top, center, f0, f1, r1=1.1):
    """grow a wet coffee splash on the truck's white paint around world point center"""
    for m in [m for m in bpy.data.materials if m.name.startswith('Car_Paint') and 'Ruined' not in m.name and 'Burnt' not in m.name]: _stain(m, center, f0, f1, r1)


def _stain(m, center, f0, f1, r1):
    nt = m.node_tree; bs = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED')
    base = bs.inputs['Base Color'].default_value[:]
    geo = nt.nodes.new('ShaderNodeNewGeometry'); dist = nt.nodes.new('ShaderNodeVectorMath'); dist.operation = 'DISTANCE'
    dist.inputs[1].default_value = center; nt.links.new(geo.outputs['Position'], dist.inputs[0])
    rad = nt.nodes.new('ShaderNodeValue'); rad.name = 'stain_r'
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 6
    nt.links.new(geo.outputs['Position'], nz.inputs['Vector'])
    m1 = nt.nodes.new('ShaderNodeMath'); m1.operation = 'MULTIPLY_ADD'; m1.inputs[1].default_value = 0.6
    nt.links.new(nz.outputs['Fac'], m1.inputs[0]); nt.links.new(rad.outputs[0], m1.inputs[2])           # r + noise*0.6
    m2 = nt.nodes.new('ShaderNodeMath'); m2.operation = 'SUBTRACT'; nt.links.new(m1.outputs[0], m2.inputs[0]); nt.links.new(dist.outputs['Value'], m2.inputs[1])
    m3 = nt.nodes.new('ShaderNodeMath'); m3.operation = 'MULTIPLY'; m3.use_clamp = True; m3.inputs[1].default_value = 6.0
    nt.links.new(m2.outputs[0], m3.inputs[0])
    # drips: stretch noise vertically
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[6].default_value = base; mx.inputs[7].default_value = (0.16, 0.07, 0.025, 1)
    nt.links.new(m3.outputs[0], mx.inputs['Factor']); nt.links.new(mx.outputs[2], bs.inputs['Base Color'])
    rr = nt.nodes.new('ShaderNodeMath'); rr.operation = 'MULTIPLY_ADD'; rr.inputs[1].default_value = -0.25; rr.inputs[2].default_value = 0.32
    nt.links.new(m3.outputs[0], rr.inputs[0]); nt.links.new(rr.outputs[0], bs.inputs['Roughness'])
    for f, v in ((min(0, f0) - 1, -0.8), (f0, -0.6), (f0 + 8, r1 * 0.45), (f1, r1)):
        rad.outputs[0].default_value = v; rad.outputs[0].keyframe_insert('default_value', frame=f)


def door_logo(piv, x=0.35, side=1):
    """FactSphere farm lettering on the truck door (local +Y side by default)"""
    t = text_tex('door_logo', [['FactSphere', 0.42, '#7a1010'], ['FARM  ·  EST. 2024', 0.2, '#7a1010']], 1200, 420, '#dcd9cf', '#7a1010')
    m = img_mat('doorlogo', t, rough=0.3, coat=1.0)
    bpy.ops.mesh.primitive_plane_add(size=1); p = bpy.context.object; p.name = 'doorlogo'; p.data.materials.append(m)
    p.parent = piv; p.location = (x, side * 1.065, 0.93); p.rotation_euler = (math.pi / 2, 0, math.pi if side > 0 else 0); p.scale = (0.78, 0.27, 1)
    return p


def gas_can(loc, yaw=0.0):
    return append_asset('gas_can', loc, yaw)


# ------------------------------------------------------------------ gas station set
def text_tex(name, lines, w, h, bg, fg, font='Inter-Black.ttf'):
    p = f'{R}/assets/{name}.png'
    if not os.path.exists(p):
        import subprocess, json
        subprocess.run(['python3', f'{HERE}/make_textures.py', name, json.dumps(dict(lines=lines, w=w, h=h, bg=bg, fg=fg))], check=True)
    return p


def station():
    """US gas station: concrete apron, white canopy with red FactSphere fascia + LED panels, steel columns,
    two pump islands with real pump models, price sign, convenience store behind."""
    Wd.world_hdri(0.0)
    w = sc.world; env = next(n for n in w.node_tree.nodes if n.type == 'TEX_ENVIRONMENT')
    env.image = bpy.data.images.load(f'{PH}/hdri/lonely_road_afternoon_puresky_4k.hdr', check_existing=True)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy = 3.2; sun.data.angle = math.radians(1.5); sun.data.color = (1.0, 0.96, 0.9); sun.rotation_euler = (math.radians(42), 0, math.radians(-30))
    asph = Wd.pbr('asphalt', 'asphalt_02', scale=(0.25, 0.25, 0.25), coords='OBJ', tint=(0.9, 0.9, 0.9), tint_k=0.5)
    conc = Wd.pbr('concrete', 'concrete_floor_02', scale=(0.3, 0.3, 0.3), coords='OBJ')
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -0.005)); g = bpy.context.object; g.name = 'ground'; g.data.materials.append(asph)
    ap = box('apron', (4, 4, 0.0), (30, 26, 0.02), conc)
    paint = mat('canopy_white', (0.88, 0.89, 0.9), rough=0.4)
    steel = mat('steel', (0.75, 0.76, 0.78), rough=0.3, metal=1.0)
    CX, CY, CZ = 4.0, 3.0, 5.4; CW, CD = 18.0, 10.0
    box('canopy', (CX, CY, CZ + 0.45), (CW, CD, 0.9), paint)
    fas = text_tex('canopy_fascia', [['FactSphere', 0.62, '#ffffff'], ['GAS  ·  DIESEL  ·  FOOD MART', 0.2, '#ffffff']], 3600, 180, '#c8102e', '#ffffff')
    fm = img_mat('fascia', fas, rough=0.35, emit=0.0)
    for y_, rz in ((CY - CD / 2 - 0.01, 0), (CY + CD / 2 + 0.01, math.pi)):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(CX, y_, CZ + 0.45), rotation=(math.pi / 2, 0, rz)); p = bpy.context.object
        p.scale = (CW, 0.9, 1); p.data.materials.append(fm)
    led = mat('led', (1, 1, 1), emit=(1.0, 0.98, 0.94), es=6.0)
    for ix in range(4):
        for iy in range(2):
            box(f'ledp{ix}{iy}', (CX - 6.0 + ix * 4.0, CY - 2.2 + iy * 4.4, CZ - 0.02), (1.2, 0.6, 0.03), led)
    for ix in (-6.5, 6.5):
        for iy in (-2.2, 2.2): box('col', (CX + ix, CY + iy, CZ / 2), (0.45, 0.45, CZ), steel)
    curb = mat('curb', (0.75, 0.74, 0.7), rough=0.7)
    yel = mat('bollard', (0.95, 0.72, 0.05), rough=0.4, coat=0.5)
    pumps = []
    for ix in (-3.0, 4.0):
        box('island', (CX + ix, CY + 2.2, 0.09), (5.0, 1.3, 0.18), curb, bevel=0.03)
        for sx in (-2.0, 2.0):
            bpy.ops.mesh.primitive_cylinder_add(radius=0.1, depth=1.0, location=(CX + ix + sx * 1.15, CY + 2.2, 0.68)); b = bpy.context.object; b.data.materials.append(yel)
        pumps.append(append_asset('gas_pump', (CX + ix, CY + 2.2, 0.18), 0.0))
    # store
    brick = Wd.pbr('brick', 'brick_wall_02', scale=(0.5, 0.5, 0.5), coords='OBJ')
    box('store', (CX, 21.0, 2.8), (24, 9, 5.6), brick)
    glassf = mat('storefront', (0.04, 0.05, 0.06), rough=0.05, coat=1.0)
    box('storeglass', (CX, 16.48, 1.6), (16, 0.04, 2.8), glassf)
    inside = mat('storeinside', (1, 1, 1), emit=(1.0, 0.95, 0.85), es=1.6)
    box('storelight', (CX, 16.6, 1.6), (15.6, 0.02, 2.6), inside)
    st = text_tex('store_sign', [['FactSphere MART', 0.7, '#ffffff']], 2400, 300, '#c8102e', '#ffffff')
    bpy.ops.mesh.primitive_plane_add(size=1, location=(CX, 16.44, 4.3), rotation=(math.pi / 2, 0, 0)); p = bpy.context.object; p.scale = (9, 1.1, 1)
    p.data.materials.append(img_mat('storesign', st, emit=0.6))
    # price sign
    box('pole', (CX - 11, -3.5, 3.5), (0.35, 0.35, 7.0), steel)
    ps = text_tex('price_sign', [['FactSphere', 0.22, '#ffffff'], ['REGULAR  3.49', 0.17, '#ffd400'], ['PLUS  3.89', 0.17, '#ffd400'], ['DIESEL  4.19', 0.17, '#ffd400']], 900, 1100, '#14161a', '#ffffff')
    for y_, rz in ((-3.5 - 0.16, 0), (-3.5 + 0.16, math.pi)):
        bpy.ops.mesh.primitive_plane_add(size=1, location=(CX - 11, y_, 7.4), rotation=(math.pi / 2, 0, rz)); p = bpy.context.object; p.scale = (2.4, 2.9, 1)
        p.data.materials.append(img_mat('pricesign', ps, emit=0.5))
    box('signbox', (CX - 11, -3.5, 7.4), (2.5, 0.3, 3.0), mat('signframe', (0.1, 0.1, 0.11), rough=0.5))
    # far roadside: a few trees/shrubs from the farm kit for depth
    return dict(ground=g, pumps=pumps)


# ------------------------------------------------------------------ shots
def farm(keep=(), barn_loc=(9.0, 24.0, 0), grass_n=6000, sun_z=-25):
    W = Wd.build(hdri_rot=math.radians(200), house=False, grass_n=grass_n if MODE != 'test' else 3000, keep_out=keep,
                    barn_loc=barn_loc, fence_y=13.0, area=(-10, 16, -8, 12))
    W['sun'].rotation_euler = (math.radians(48), 0, math.radians(sun_z)); W['sun'].data.energy = 3.0
    fl = bpy.data.lights.new('fill', 'AREA'); fl.size = 8; fl.energy = 2500; fl.color = (0.85, 0.9, 1.0)
    fo = bpy.data.objects.new('fill', fl); sc.collection.objects.link(fo); fo.location = (1.0, -9.0, 4.0)
    fo.rotation_euler = (Vector((1.0, 0, 1.5)) - fo.location).to_track_quat('-Z', 'Y').to_euler()
    return W


def shot_coffee():
    """HOOK: elephant blasts coffee all over a white pickup, then dips back into the giant coffee pot."""
    yaw = math.radians(40); d = Vector((math.cos(yaw), math.sin(yaw), 0)); side = Vector((-d.y, d.x, 0))
    tpos = d * 7.4                                                              # truck centre, broadside to the jet
    W = farm(keep=((-2.6, 2.8, -1.6, 2.4), (tpos.x - 3, tpos.x + 3, tpos.y - 3, tpos.y + 3), (0.5, 3.5, -0.5, 3.5)), barn_loc=(13.0, 22.0, 0))
    E = ele.load((0, 0, 0), yaw=yaw); arm = E['arm']
    truck = append_asset('chevy_new', tuple(tpos), yaw + math.pi / 2)
    proxy = box('truckproxy', (tpos.x, tpos.y, 1.0), (2.3, 5.0, 2.0), mat('inv', (1, 1, 1)), rot=(0, 0, yaw)); proxy.hide_render = True
    hit = tpos - d * 1.1 - side * 1.25 + Vector((0, 0, 1.1))
    door_logo(truck, 0.35)
    perform(E, 0, N, [(0, AIM, 0.0), (52, AIM, 0.05), (66, DIP, -0.1), (78, DIP, -0.12), (112, DIP, -0.12)],
            head_keys=[(0, 0.05, 0.0), (56, 0.05, 0.0), (75, -0.12, -0.04), (112, -0.12, -0.04)], seed=2)
    tip, _ = tip_world(E, 95)
    H = max(0.6, tip.z / 0.92)                                                # giant pot standing on the grass
    pot, cof = carafe((tip.x + 0.05, tip.y, 0.0), H)
    sc.frame_set(0)
    spray(E, 'cof', 'coffee', -24, 54, speed=9.0, per_frame=300, size=0.036, spread=0.05, kill_with=(proxy, W['ground']), aim=hit)
    splash('cofsplash', 'coffee', tuple(hit), -12, 56, per_frame=50, normal=tuple(-d + Vector((0, 0, 0.4))))
    coffee_stain(truck, tuple(hit), -12, 56, r1=0.75)
    for f, z in ((0, 1.0), (72, 1.0), (112, 0.35)):                        # coffee level drops while sucking
        cof.scale = (1, 1, z); cof.keyframe_insert('scale', frame=f)
    c, tg = camera(22, 8)
    cam_keys(c, tg, [(0, (3.7, -5.0, 1.35), (2.8, 1.7, 1.75), 18), (60, (3.6, -4.75, 1.35), (2.8, 1.6, 1.7), 18.5),
                     (112, (2.4, -4.2, 1.5), (tip.x, tip.y, 1.2), 26)], shake=0.006)


def shot_suck():
    """trunk in the trough, water level drops fast (two gallons at a time)."""
    W = farm(keep=((-2.6, 2.8, -1.2, 1.2), (1.2, 4.2, -1.2, 1.2)))
    E = ele.load((0, 0, 0))
    IN = (0.1, 0.1, 0.06, 0.0, -0.05)
    perform(E, 0, N, [(0, IN, 0.0), (40, IN, 0.0), (56, MOUTH, 0.0), (70, MOUTH, 0.0), (84, IN, 0.0), (97, IN, 0.0)],
            head_keys=[(0, -0.12, 0.0), (40, -0.12, 0.0), (56, 0.08, 0.0), (70, 0.08, 0.0), (84, -0.12, 0.0)], seed=3)
    tip, _ = tip_world(E, 20)
    tank, water = stock_tank((tip.x + 0.25, tip.y, 0), L=1.2, Wd_=0.85, h=0.62)
    for f, z in ((0, 0.56), (8, 0.56), (40, 0.4), (84, 0.4), (97, 0.33)):
        water.location.z = z; water.keyframe_insert('location', frame=f)
    ph = water.active_material.node_tree.nodes['phase']
    for f in (0, N): ph.outputs[0].default_value = f * 0.25; ph.outputs[0].keyframe_insert('default_value', frame=f)
    spray(E, 'drip', 'water', 42, 62, speed=0.4, per_frame=10, life=30, size=0.016, spread=0.6)
    T = Vector((tip.x + 0.25, tip.y, 0))
    c, tg = camera(26, 5.6)
    cam_keys(c, tg, [(0, T + Vector((2.6, -3.4, 1.15)), T + Vector((-0.9, 0.0, 1.2)), 24), (97, T + Vector((2.3, -3.0, 1.2)), T + Vector((-0.9, 0.0, 1.35)), 26)], shake=0.004)


def stock_tank(loc, L=1.0, Wd_=0.8, h=0.62):
    gm = Wd.pbr('galv', 'corrugated_iron_02', scale=(1.5, 1.5, 1.5), coords='OBJ', tint=(0.8, 0.82, 0.85), tint_k=0.8)
    _p = gm.node_tree.nodes['Principled BSDF']; _p.inputs['Metallic'].default_value = 0.85
    root = bpy.data.objects.new('tank', None); sc.collection.objects.link(root); root.location = loc
    t_ = 0.02
    for nm, lo, sz in (('floor', (0, 0, 0.03), (L, Wd_, 0.04)), ('wA', (-L / 2, 0, h / 2), (t_, Wd_, h)), ('wB', (L / 2, 0, h / 2), (t_, Wd_, h)),
                       ('wC', (0, -Wd_ / 2, h / 2), (L, t_, h)), ('wD', (0, Wd_ / 2, h / 2), (L, t_, h))):
        o = box('tank_' + nm, lo, sz, gm, bevel=0.008); o.parent = root
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); w = bpy.context.object; w.name = 'water'; w.scale = (L - 0.03, Wd_ - 0.03, 1)
    wm = bpy.data.materials.new('water'); wm.use_nodes = True; nt = wm.node_tree; bs = nt.nodes['Principled BSDF']
    bs.inputs['Transmission Weight'].default_value = 1.0; bs.inputs['Roughness'].default_value = 0.02; bs.inputs['IOR'].default_value = 1.333
    bs.inputs['Base Color'].default_value = (0.75, 0.88, 0.85, 1)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 9
    tc = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    vl = nt.nodes.new('ShaderNodeValue'); vl.name = 'phase'; nt.links.new(vl.outputs[0], nz.inputs['W'])
    bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.15; nt.links.new(nz.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], bs.inputs['Normal'])
    w.data.materials.append(wm); w.parent = root; w.location = (0, 0, h - 0.06)
    fl = box('tankfloor', (0, 0, 0.052), (L - 0.03, Wd_ - 0.03, 0.002), mat('tankfloor', (0.22, 0.21, 0.17), 0.8)); fl.parent = root
    return root, w


def shot_bath():
    """trunk swings up and back, water showers over the elephant's back in the sun."""
    W = farm(keep=((-2.6, 2.8, -1.2, 1.2),))
    E = ele.load((0, 0, 0))
    perform(E, 0, N, [(0, (0.9, 0.5, 0.4, 0.3, 0.2), 0.0), (14, OVER, 0.0), (71, OVER, 0.05)],
            head_keys=[(0, 0.0, 0.0), (14, 0.12, 0.0), (71, 0.12, 0.0)], seed=4, ear_amp=0.5)
    spray(E, 'bath', 'water', 12, 66, speed=5.5, per_frame=170, life=26, size=0.02, spread=0.18, kill_with=(W['ground'],))
    c, tg = camera(32, 5.6)
    cam_keys(c, tg, [(0, (1.8, -7.0, 1.4), (0.2, 0.0, 2.2), 30), (71, (1.4, -6.4, 1.3), (0.0, 0.0, 2.3), 32)], shake=0.005)


def shot_out():
    """'whatever goes in comes right back out': trunk aims at the lens and fires a jet past the camera."""
    W = farm(keep=((-2.6, 2.8, -1.2, 1.2),))
    E = ele.load((0, 0, 0), yaw=math.radians(-28))
    perform(E, 0, N, [(0, DIP, 0.0), (20, DIP, 0.0), (34, AIM, 0.15), (86, AIM, 0.15)],
            head_keys=[(0, -0.08, 0.0), (20, -0.08, 0.0), (34, 0.06, 0.0), (86, 0.06, 0.0)], seed=5)
    c, tg = camera(28, 4.0)
    spray(E, 'jet', 'water', 38, 80, speed=9.0, per_frame=200, life=22, size=0.022, spread=0.09, aim=(6.2 - 0.5, -3.4 + 0.9, 1.6))
    cam_keys(c, tg, [(0, (6.2, -3.4, 1.7), (1.6, -0.6, 1.9), 28), (86, (5.8, -3.2, 1.75), (1.6, -0.6, 2.0), 30)], shake=0.004, kicks=((40, 0.02),))


def shot_gas():
    """at the gas station: the elephant drains a red gas can through its trunk."""
    S = station()
    E = ele.load((1.0, -1.2, 0), yaw=0.0)
    can = gas_can((3.55, -1.25, 0.0), math.radians(90))
    perform(E, 0, N, [(0, (0.3, 0.2, 0.1, 0.0, -0.1), 0.0), (14, (0.16, 0.18, 0.2, 0.1, 0.0), 0.0), (68, (0.16, 0.18, 0.2, 0.1, 0.0), 0.0)],
            head_keys=[(0, 0.0, 0.0), (14, -0.12, 0.0), (68, -0.12, 0.0)], seed=6)
    for f, s in ((0, (1, 1, 1)), (24, (1, 1, 1)), (50, (1, 0.55, 0.92)), (68, (1, 0.45, 0.88))):   # can sucked flat
        can.scale = Vector(s) * can.scale.x if False else Vector((s[0] * 1.3685, s[1] * 1.3685, s[2] * 1.3685)); can.keyframe_insert('scale', frame=f)
    c, tg = camera(26, 5.6)
    cam_keys(c, tg, [(0, (6.4, -6.4, 1.3), (2.2, -0.6, 1.5), 22), (68, (6.0, -5.9, 1.2), (2.4, -0.7, 1.35), 24)], shake=0.004)


def shot_boom():
    """PUNCH (no voice): gasoline jet hits the lit grill -> flamethrower -> truck explodes; elephant blinks."""
    S = station()
    E = ele.load((-1.0, -1.0, 0), yaw=0.0)
    grill = append_asset('grill', (3.6, -0.55, 0), math.radians(90))
    truck = append_asset('chevy_new', (8.6, -0.6, 0), math.radians(90))
    perform(E, 0, N, [(0, DIP, 0.0), (10, AIM, 0.0), (44, AIM, 0.0), (62, (0.3, 0.2, 0.1, 0.0, -0.1), 0.0), (101, REST, 0.0)],
            head_keys=[(0, 0.0, 0.0), (40, 0.05, 0.0), (44, -0.06, 0.0), (101, 0.0, 0.0)], seed=7, ear_amp=0.25)
    for f in range(40, 96, 4):                                    # ears flare out in the blast (overrides idle keys)
        v = 0.95 if f < 72 else lerp(0.95, 0.35, (f - 72) / 24); ele.ears(E, f, v, v)
    spray(E, 'gasjet', 'gas', 12, 40, speed=8.0, per_frame=180, life=20, size=0.022, spread=0.06, aim=(grill.location.x, grill.location.y, 1.05))
    import fx
    DOM[0] = fx.boom(sc, E, grill, truck, N, FPS, res=int(os.environ.get('FIRE_RES', 110)), append=append_asset)
    c, tg = camera(24, 8)
    cam_keys(c, tg, [(0, (-2.5, -8.0, 1.6), (3.4, -1.2, 1.7), 20), (60, (-2.7, -8.4, 1.7), (3.6, -1.0, 1.9), 19.5), (78, (-1.5, -4.0, 2.5), (1.8, -1.7, 2.2), 24), (101, (-1.2, -3.6, 2.5), (1.9, -1.6, 2.25), 25)], shake=0.004,
             kicks=((40, 0.12), (44, 0.06)))


{'coffee': shot_coffee, 'suck': shot_suck, 'bath': shot_bath, 'out': shot_out, 'gas': shot_gas, 'boom': shot_boom}[SHOT]()

# ------------------------------------------------------------------ render
sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.use_denoising = True
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 16; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = PCT
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
if os.environ.get('DBG'): exec(open(os.environ['DBG']).read())
os.makedirs(OUT, exist_ok=True)
if MODE == 'blend':
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/{SHOT}.blend', compress=True); print('SAVED', SHOT)
else:
    frames = TESTF if MODE == 'test' else range(N)
    OFF = 1 - PRE[0] if PRE[0] < 1 else 0          # point caches cannot start before frame 1: shift the whole shot
    if OFF:
        for a in bpy.data.actions:
            for fc in a.fcurves:
                for k in fc.keyframe_points: k.co.x += OFF; k.handle_left.x += OFF; k.handle_right.x += OFF
        for st in bpy.data.particles: st.frame_end += OFF; st.frame_start += OFF
    if any(o.particle_systems for o in bpy.data.objects if o.type == 'MESH'):   # bake every particle cache (with pre-roll)
        sc.frame_start = 1; sc.frame_end = N + OFF + 30
        for o in bpy.data.objects:
            for p_ in getattr(o, 'particle_systems', []): p_.point_cache.frame_start = 1; p_.point_cache.frame_end = N + OFF + 30
        with bpy.context.temp_override(scene=sc): bpy.ops.ptcache.bake_all(bake=True)
        print('BAKED particles, offset', OFF)
    sc.frame_start = OFF; sc.frame_end = OFF + N - 1
    if DOM[0] is not None:
        import fx; sc.frame_start = 1; fx.bake(sc, DOM[0]); sc.frame_start = OFF
    for f in frames:
        p = f'{OUT}/{f:04d}.jpg'
        if MODE != 'test' and os.path.exists(p) and os.path.getsize(p) > 0: continue
        sc.frame_set(f + OFF); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    print('DONE', SHOT, len(list(frames)))
