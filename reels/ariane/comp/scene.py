"""Ariane 5 short reel - every 3D shot in one Blender script.
$B -b --python comp/scene.py -- <shot> <out_dir> [frames|test] [pct] [spp]
shots: boom (hook, 30 fps), launch, climb (15 fps), swerve (30 fps). Original procedural rocket (no logos)."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix, Quaternion, Euler
sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
import lib, anim

A = lib.args(); SHOT = A[0]; OUT = A[1]; MODE = A[2] if len(A) > 2 else 'frames'
PCT = int(A[3]) if len(A) > 3 else 40; SPP = int(A[4]) if len(A) > 4 else 10
FPS = 15 if SHOT == 'climb' else 30
NF = {'boom': 146, 'launch': 34, 'climb': 58, 'swerve': 80}[SHOT]
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
rnd = random.Random(7)

sc = lib.setup(pct=PCT, spp=SPP); sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = NF - 1
sc.cycles.volume_step_rate = 5.0
sc.view_settings.look = 'AgX - Medium High Contrast'
lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 1.1, rot={'boom': 200, 'launch': 140, 'climb': 230, 'swerve': 150}[SHOT])
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.6; sun.data.angle = math.radians(1.5); sun.data.color = (1.0, 0.96, 0.9)
sun.rotation_euler = Euler((math.radians(40), 0, math.radians({'boom': 210, 'launch': 200, 'climb': 230, 'swerve': 160}[SHOT])))


# ---------------------------------------------------------------- materials
def m_paint(name, col, rough=0.32):
    m = lib.flat(name, col, rough); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Coat Weight'].default_value = 0.25; return m
WHITE = m_paint('white', (0.86, 0.87, 0.88))
BAND = m_paint('band', (0.08, 0.09, 0.1), 0.45)
GREY = m_paint('grey', (0.42, 0.44, 0.47), 0.4)
NOZ = lib.flat('nozzle', (0.18, 0.16, 0.15), 0.35, 0.9)
INNER = lib.flat('inner', (0.55, 0.5, 0.45), 0.6, 0.6)          # inside of torn panels (bare metal / insulation)
CHAR = lib.flat('char', (0.12, 0.1, 0.09), 0.8)


def m_flame(name, col=(1.0, 0.55, 0.2), strength=6.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    o = t.nodes.new('ShaderNodeOutputMaterial'); e = t.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*col, 1)
    tc = t.nodes.new('ShaderNodeTexCoord'); nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.noise_dimensions = '4D'
    lib._frame_driver(nz.inputs['W'], 'frame*0.7'); t.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    # fade along the cone (generated z: 0 at the tip end, 1 at the nozzle) + flicker
    sep = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['Generated'], sep.inputs[0])
    mr = t.nodes.new('ShaderNodeMapRange'); t.links.new(sep.outputs[2], mr.inputs[0]); mr.inputs[1].default_value = 0.0; mr.inputs[2].default_value = 1.0
    mr.inputs[3].default_value = 0.0; mr.inputs[4].default_value = 1.0
    mu = t.nodes.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; t.links.new(mr.outputs[0], mu.inputs[0]); t.links.new(nz.outputs[0], mu.inputs[1])
    mu2 = t.nodes.new('ShaderNodeMath'); mu2.operation = 'MULTIPLY'; mu2.inputs[1].default_value = strength; t.links.new(mu.outputs[0], mu2.inputs[0])
    t.links.new(mu2.outputs[0], e.inputs['Strength'])
    tr = t.nodes.new('ShaderNodeBsdfTransparent'); mx = t.nodes.new('ShaderNodeMixShader')
    fa = t.nodes.new('ShaderNodeMath'); fa.operation = 'MULTIPLY'; fa.use_clamp = True; fa.inputs[1].default_value = 1.6
    t.links.new(mu.outputs[0], fa.inputs[0]); t.links.new(fa.outputs[0], mx.inputs[0]); t.links.new(tr.outputs[0], mx.inputs[1]); t.links.new(e.outputs[0], mx.inputs[2])
    t.links.new(mx.outputs[0], o.inputs['Surface'])
    m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    return m
FLAME = m_flame('flame')


# ---------------------------------------------------------------- geometry helpers
def lathe(name, prof, mat, seg=48, smooth=True):
    """profile [(r, z), ...] revolved around Z"""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg; ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
        rings.append(ring)
    for k in range(len(rings) - 1):
        for i in range(seg):
            j = (i + 1) % seg; a, b, c, d = rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]
            if prof[k][0] < 1e-4: bm.faces.new((a, c, d)) if i == 0 or True else None; continue
            if prof[k + 1][0] < 1e-4: bm.faces.new((a, b, c)); continue
            bm.faces.new((a, b, c, d))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.data.materials.append(mat)
    for p in me.polygons: p.use_smooth = smooth
    return o


def cyl(name, r, z0, z1, mat, seg=48):
    return lathe(name, [(0, z0), (r, z0), (r, z1), (0, z1)], mat, seg)


def ogive(r, z0, h, n=10, tip=0.0):
    pr = [(0, z0)]
    for i in range(n + 1):
        u = i / n; pr.append((max(tip, r * math.sqrt(max(0, 1 - u * u)) * (1 - 0.15 * u)), z0 + h * u))
    pr.append((0, z0 + h)); return pr


def join(name, objs):
    for o in bpy.context.selected_objects: o.select_set(False)
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]; bpy.ops.object.join(); o = bpy.context.object; o.name = name; return o


def set_origin(o, p):
    me = o.data; me.transform(Matrix.Translation(-p)); o.location = o.location + p


def flame_cone(name, r, length, z_noz, parent, col=(1.0, 0.8, 0.45), strength=22):
    # cone pointing -Z from the nozzle exit (Generated z = 1 at the nozzle -> bright)
    o = lathe(name, [(0, z_noz - length), (r * 0.55, z_noz - length * 0.6), (r * 0.95, z_noz - length * 0.2), (r, z_noz)], m_flame(name + 'm', col, strength), 32)
    o.visible_shadow = False; o.parent = parent; return o


# ---------------------------------------------------------------- the rocket (original, Ariane-5-like proportions)
CORE_R, BOOST_R, BX = 2.7, 1.5, 4.35


def make_rocket(prefix=''):
    """returns dict of part objects (each origin at its own centre); all parts in 'rocket space' (base at z=0)"""
    P = {}
    lc = [cyl(prefix + 'core_lo', CORE_R, 3.0, 19.0, WHITE)]
    lc.append(cyl(prefix + 'band1', CORE_R + 0.03, 3.0, 4.2, BAND))
    noz = lathe(prefix + 'vulcain', [(0.9, 3.0), (1.0, 2.2), (1.3, 1.0), (1.6, -0.6), (1.5, -0.6), (0.8, 2.4), (0.7, 3.0)], NOZ, 32)
    lc.append(noz)
    P['core_lo'] = join(prefix + 'core_lo', lc)
    up = [cyl(prefix + 'core_hi', CORE_R, 19.0, 33.0, WHITE), cyl(prefix + 'band2', CORE_R + 0.03, 32.6, 34.0, BAND),
          cyl(prefix + 'stage2', CORE_R, 34.0, 40.0, WHITE), cyl(prefix + 'band3', CORE_R + 0.04, 39.6, 40.2, GREY),
          lathe(prefix + 'fair', ogive(CORE_R, 40.2, 12.0, 12, 0.25), WHITE)]
    P['core_hi'] = join(prefix + 'core_hi', up)
    for s, sg in (('L', -1), ('R', 1)):
        parts = [cyl(f'{prefix}b{s}', BOOST_R, 1.2, 28.0, WHITE, 40),
                 lathe(f'{prefix}bn{s}', ogive(BOOST_R, 28.0, 4.0, 8, 0.1), WHITE, 40),
                 cyl(f'{prefix}bb{s}', BOOST_R + 0.03, 1.2, 2.4, GREY, 40), cyl(f'{prefix}bb2{s}', BOOST_R + 0.03, 14.0, 14.6, BAND, 40),
                 lathe(f'{prefix}bz{s}', [(1.0, 1.2), (1.05, 0.4), (1.35, -1.0), (1.25, -1.0), (0.85, 1.2)], NOZ, 32)]
        for st in (6.0, 25.0):       # attach struts
            bpy.ops.mesh.primitive_cube_add(size=1, location=(-sg * 1.1, 0, st)); q = bpy.context.object; q.scale = (1.4, 0.5, 0.6)
            bpy.ops.object.transform_apply(scale=True); q.data.materials.append(GREY); parts.append(q)
        b = join(f'{prefix}boost{s}', parts)
        b.data.transform(Matrix.Translation((sg * BX, 0, 0)))
        P['boost' + s] = b
    centres = {'core_lo': Vector((0, 0, 11)), 'core_hi': Vector((0, 0, 30)), 'boostL': Vector((-BX, 0, 15)), 'boostR': Vector((BX, 0, 15))}
    for k, o in P.items(): set_origin(o, centres[k])
    P['_c'] = centres
    return P


def torn_edge(o, z_cut, keep_above, amp=1.1, seed=1):
    """jagged tear: drop verts across the cut with a noisy boundary (boolean-free)"""
    r = random.Random(seed); me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    loc = o.matrix_world.inverted()
    kill = []
    for v in bm.verts:
        wv = o.matrix_world @ v.co; a = math.atan2(wv.y, wv.x)
        zc = z_cut + amp * (math.sin(a * 5 + seed) * 0.6 + math.sin(a * 11 + seed * 2) * 0.4)
        if (wv.z < zc) if keep_above else (wv.z > zc): kill.append(v)
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(me); bm.free()
    s = o.modifiers.new('solid', 'SOLIDIFY'); s.thickness = 0.08; s.material_offset = 1; o.data.materials.append(INNER)


def panel(name, w, h, curv=0.3, mat=WHITE):
    """a torn curved skin panel"""
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=6, y_subdivisions=6, size=1); o = bpy.context.object; o.name = name
    for v in o.data.vertices:
        v.co.x *= w * (0.75 + 0.5 * rnd.random()) if abs(v.co.x) > 0.45 else w; v.co.y *= h
        v.co.z = -curv * (v.co.x / max(w, 0.1)) ** 2 * w + 0.06 * (rnd.random() - 0.5) * w
    o.data.materials.append(mat); o.data.materials.append(INNER)
    s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.05; s.material_offset = 1
    return o


def chunk(name, size, mat):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=size); o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co *= 0.6 + 0.8 * rnd.random()
    o.data.materials.append(mat); return o


def qcont(q, prev):
    return q if prev is None or prev.dot(q) >= 0 else -q


def key_pose(o, f, loc, q, store):
    o.rotation_mode = 'QUATERNION'; q = qcont(q, store.get(o.name)); store[o.name] = q
    o.location = loc; o.rotation_quaternion = q
    o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)


def linear_keys(o):
    if o.animation_data and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'


def smoke_box(name, loc, size, col=(0.92, 0.92, 0.92), dens=0.9, speed=0.6, scale=0.12, edge=0.4, top_fade=False):
    return lib.volume(name, loc, size, kind='smoke', dens=dens, speed=speed, scale=scale, smoke_col=col, top_fade=top_fade, edge=edge)


def drag_path(p0, v0, t, k=1.2, wind=Vector((0, 0, 0)), g=Vector((0, 0, -9.8))):
    """position with linear air drag (relative air = wind)"""
    e = math.exp(-k * t); vt = wind + g / k
    return p0 + vt * t + (v0 - vt) * (1 - e) / k


def burst(C, n_panel, n_chunk, t0, axis, toward=None, n_toward=0, scale=1.0, k=1.4, wind=Vector((0, 0, 0)), seed=3, frames=NF):
    r = random.Random(seed); objs = []
    for i in range(n_panel + n_chunk + n_toward):
        if i < n_panel: o = panel(f'pan{seed}_{i}', r.uniform(0.6, 2.2) * scale, r.uniform(0.5, 1.8) * scale, mat=WHITE if r.random() < 0.8 else BAND)
        elif i < n_panel + n_chunk: o = chunk(f'chk{seed}_{i}', r.uniform(0.12, 0.45) * scale, r.choice([CHAR, GREY, INNER]))
        else: o = panel(f'tow{seed}_{i}', r.uniform(0.5, 1.2), r.uniform(0.4, 0.9), mat=WHITE)
        d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized()
        sp = r.uniform(25, 70) * scale
        p0 = C + axis * r.uniform(-4, 4) + d * r.uniform(0.5, 2.5)
        if i >= n_panel + n_chunk and toward is not None:
            tv = (toward + Vector((r.uniform(-3, 3), r.uniform(-1, 1), r.uniform(-3, 3))) - p0); sp = r.uniform(34, 48)
            d = tv.normalized(); kk = 0.25
        else: kk = k
        v0 = d * sp; spin = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(); w = r.uniform(6, 18)
        q0 = Quaternion(Vector((r.random(), r.random(), r.random())).normalized(), r.uniform(0, 6))
        st = {}
        for f in range(frames):
            t = f / FPS + t0
            if t < 0: key_pose(o, f, C + Vector((0, 0, -9999)), q0, st); continue
            key_pose(o, f, drag_path(p0, v0, t, kk, wind), Quaternion(spin, w * t) @ q0, st)
        linear_keys(o); objs.append(o)
    return objs


def ball(name, C, R, grow, heat_keys, smoke_col=(0.2, 0.17, 0.15), dens=0.5, glow=10.0, nscale=3.2, seed=0.0, temp=1400):
    """billowing fireball / smoke ball. Object coords are warped by a noise field (lumpy cauliflower silhouette);
    'heat' (keyed 0..1) blends the glowing orange core -> plain grey-brown smoke. dens is per metre (scale it with R)."""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=C); o = bpy.context.object; o.name = name
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    out = t.nodes.new('ShaderNodeOutputMaterial'); pv = t.nodes.new('ShaderNodeVolumePrincipled'); tc = t.nodes.new('ShaderNodeTexCoord')
    def NZ(sc_, det, w_mul, vec):
        n = t.nodes.new('ShaderNodeTexNoise'); n.noise_dimensions = '4D'; n.inputs['Scale'].default_value = sc_; n.inputs['Detail'].default_value = det
        n.inputs['Roughness'].default_value = 0.6; lib._frame_driver(n.inputs['W'], f'frame*{w_mul}+{seed}'); t.links.new(vec, n.inputs['Vector']); return n
    def V(op, a, b):
        n = t.nodes.new('ShaderNodeVectorMath'); n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, tuple): n.inputs[i].default_value = v
            else: t.links.new(v, n.inputs[i])
        return n.outputs[0] if op != 'LENGTH' else n.outputs['Value']
    def M(op, a, b, clamp=False):
        n = t.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: t.links.new(v, n.inputs[i])
        return n.outputs[0]
    warp = NZ(1.6, 3, 0.02, tc.outputs['Object'])
    p = V('ADD', tc.outputs['Object'], V('MULTIPLY', V('SUBTRACT', warp.outputs['Color'], (0.5, 0.5, 0.5)), (0.9, 0.9, 0.9)))
    r = V('LENGTH', p, (0, 0, 0))
    n2 = NZ(nscale, 8, 0.03, p).outputs[0]
    hv = t.nodes.new('ShaderNodeValue'); hv.name = 'heat'
    d = M('ADD', M('MULTIPLY', M('SUBTRACT', 0.82, r), 3.2), M('MULTIPLY', M('SUBTRACT', n2, 0.5), 3.0))
    d = M('MULTIPLY', M('MINIMUM', M('MAXIMUM', d, 0.0), 1.0), dens)
    t.links.new(d, pv.inputs['Density']); pv.inputs['Color'].default_value = (*smoke_col, 1); pv.inputs['Anisotropy'].default_value = 0.25
    heat = M('ADD', M('MULTIPLY', M('SUBTRACT', 0.62, r), 2.6), M('MULTIPLY', M('SUBTRACT', n2, 0.48), 3.5))
    heat = M('MULTIPLY', M('POWER', M('MINIMUM', M('MAXIMUM', heat, 0.0), 1.0), 1.6), hv.outputs[0])
    t.links.new(M('MULTIPLY', heat, glow), pv.inputs['Blackbody Intensity']); pv.inputs['Temperature'].default_value = temp
    t.links.new(pv.outputs[0], out.inputs['Volume']); o.data.materials.append(m)
    for f, sv in grow: o.scale = (R * sv,) * 3; o.keyframe_insert('scale', frame=f)
    for f, h in heat_keys: hv.outputs[0].default_value = h; hv.outputs[0].keyframe_insert('default_value', frame=f)
    return o


def flash(C, f0, peak=6e6, dur=8):
    L = bpy.data.objects.new('flash', bpy.data.lights.new('flash', 'POINT')); sc.collection.objects.link(L); L.location = C
    L.data.color = (1, 0.7, 0.4); L.data.shadow_soft_size = 6; L.visible_camera = False
    for f, e in ((0, peak * 0.6 if f0 <= 0 else 0), (max(0, f0), peak), (f0 + dur, peak * 0.15), (f0 + dur * 4, 0)):
        L.data.energy = e; L.data.keyframe_insert('energy', frame=max(0, f))
    return L


def rocket_frame(R):
    """parent every part to an empty at the rocket centre so the whole stack moves as one before the breakup"""
    root = bpy.data.objects.new('R', None); sc.collection.objects.link(root)
    for k, o in R.items():
        if k.startswith('_'): continue
        o.parent = root
    return root


def plumes(R, scale=1.0, core=True):
    for s in ('L', 'R'):
        flame_cone('fl' + s, 1.3, 14 * scale, -1.0 - 15.0, R['boost' + s], strength=7)
    if core: flame_cone('flC', 1.4, 7 * scale, -0.6 - 11.0, R['core_lo'], col=(1.0, 0.7, 0.45), strength=5)


def trail_curve(name, pts, width, f_keys, col=(0.95, 0.95, 0.95), dens=0.7, scale=0.08):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (*p, 1)
    cu.bevel_depth = width; cu.bevel_resolution = 4; cu.use_fill_caps = True
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o)
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; t.nodes.clear()
    out = t.nodes.new('ShaderNodeOutputMaterial'); pv = t.nodes.new('ShaderNodeVolumePrincipled'); pv.inputs['Color'].default_value = (*col, 1)
    tc = t.nodes.new('ShaderNodeTexCoord'); nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 5
    nz.noise_dimensions = '4D'; lib._frame_driver(nz.inputs['W'], 'frame*0.01'); t.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mr = t.nodes.new('ShaderNodeMapRange'); t.links.new(nz.outputs[0], mr.inputs[0]); mr.inputs[1].default_value = 0.42; mr.inputs[2].default_value = 0.72
    mr.inputs[4].default_value = dens; t.links.new(mr.outputs[0], pv.inputs['Density']); pv.inputs['Anisotropy'].default_value = 0.4
    t.links.new(pv.outputs[0], out.inputs['Volume']); cu.materials.append(m)
    for f, v in f_keys: cu.bevel_factor_end = v; cu.keyframe_insert('bevel_factor_end', frame=f)
    return o


def ground_jungle(cx, cy, r0, r1, n, z=0.0, seed=5, size=(4, 9), ymin=-1e9):
    """ring of rounded tree crowns (rainforest edge) + green ground"""
    r = random.Random(seed)
    greens = [lib.flat(f'g{i}', c, 0.8) for i, c in enumerate([(0.05, 0.2, 0.04), (0.08, 0.28, 0.05), (0.12, 0.33, 0.07), (0.06, 0.24, 0.08)])]
    trunk = lib.flat('trunk', (0.2, 0.14, 0.09), 0.9)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=1); base = bpy.context.object; base.name = 'crown'
    d = base.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('ct', 'CLOUDS'); tx.noise_scale = 0.3; tx.noise_depth = 4; d.texture = tx; d.strength = 0.45
    bpy.ops.object.modifier_apply(modifier='d')
    for p in base.data.polygons: p.use_smooth = True
    for g in greens: base.data.materials.append(g)
    base.hide_render = True; base.hide_viewport = True
    for i in range(n):
        a = r.uniform(0, 2 * math.pi); rr = r.uniform(r0, r1); s = r.uniform(*size)
        x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
        if y < ymin: continue
        o = bpy.data.objects.new('tree', base.data.copy() if i < 4 else base.data); sc.collection.objects.link(o)
        o.location = (x, y, z + s * 0.9 + r.uniform(0, 4)); o.scale = (s, s, s * r.uniform(0.6, 0.9))
        o.data.materials[0] = greens[i % 4] if i < 4 else o.data.materials[0]
        o.active_material_index = 0
        mi = r.randrange(4); o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = greens[mi]
    gm = lib.flat('ground', (0.06, 0.2, 0.04), 0.9)
    bpy.ops.mesh.primitive_plane_add(size=6000, location=(cx, cy, z)); g = bpy.context.object; g.data.materials.append(gm)
    return g


def cam_path(cam, tgt, keys, lens_keys=None):
    for f, p, l in keys:
        cam.location = p; cam.keyframe_insert('location', frame=f); tgt.location = l; tgt.keyframe_insert('location', frame=f)
    if lens_keys:
        for f, v in lens_keys: cam.data.lens = v; cam.data.keyframe_insert('lens', frame=f)


# ================================================================ SHOTS
def shot_boom():
    """HOOK: frame 0 = the stack already tearing apart high in a blue sky; boosters peel off still firing, fireball,
    torn skin flies at the lens. Camera rides along with the rocket (air streams past = 'wind')."""
    R = make_rocket(); C0 = R['_c']
    tilt = Matrix.Rotation(math.radians(58), 4, 'Y')          # pitched over (the swerve)
    axis = (tilt @ Vector((0, 0, 1, 0))).to_3d().normalized()
    centre = Vector((0, 0, 20.0))                              # tear point in rocket space
    wind = -axis * 30 + Vector((0, 0, -12))                    # relative air: debris falls behind / below
    torn_edge(R['core_lo'], 19.0 - 0.0, keep_above=False, seed=2); torn_edge(R['core_hi'], 19.6, keep_above=True, seed=4)
    plumes(R, 0.9)
    st = {}
    t0 = 0.22                                                    # breakup began just before frame 0
    sp = {'core_lo': (Vector((0.4, 0.2, -1)), Vector((0.2, 1, 0.1)), 1.2, -4.0),
          'core_hi': (Vector((0.6, -0.1, 1)), Vector((0.3, -1, 0.2)), 1.7, 5.0),
          'boostL': (Vector((-1, 0.35, 0.2)), Vector((0.2, 0.9, 0.3)), 2.4, 9.0),
          'boostR': (Vector((1, -0.4, 0.1)), Vector((-0.3, 1, -0.2)), -2.0, 11.0)}
    for k, (dv, wa, w, spd) in sp.items():
        o = R[k]; c_rs = C0[k]
        for f in range(NF):
            t = f / FPS + t0
            off = (tilt @ (c_rs - centre).to_4d()).to_3d()
            dvw = (tilt @ dv.normalized().to_4d()).to_3d() if dv.length else dv
            pos = off + dvw * spd * (1 - math.exp(-1.3 * t)) / 1.3 + wind * 0.35 * t * t * 0.5
            q = Quaternion(wa.normalized(), w * t * 0.45) @ tilt.to_quaternion()
            key_pose(o, f, pos, q, st)
        linear_keys(o)
    cam_p = Vector((-10, -96, -30)); cam_t = Vector((0, 0, 0))
    # debris: many skin panels + chunks, some straight past the lens
    burst(Vector((0, 0, 0)), 70, 50, t0, axis, toward=cam_p + Vector((0, 4, 0)), n_toward=8, wind=wind, seed=3)
    burst(Vector((0, 0, 0)), 30, 30, t0 - 0.1, axis, wind=wind, seed=8, scale=0.6)
    ball('fireball', Vector((0, 0, 0)), 13, [(0, 1.05), (10, 1.4), (40, 1.75), (NF - 1, 2.0)], [(0, 1.2), (20, 0.95), (50, 0.4), (NF - 1, 0.15)])
    ball('fb2', Vector((-5, 2, -9)), 7, [(0, 0.9), (20, 1.4), (NF - 1, 1.9)], [(0, 1.0), (30, 0.5), (NF - 1, 0.1)], seed=3.3)
    # the white exhaust trail the rocket came up along (from below, bending into the tear)
    pts = [(-axis * 0 + Vector((0, 0, 0)) - axis * 30 * i + Vector((0.0, 0, -i * i * 0.9))) for i in range(0, 12)]
    trail_curve('trail', [tuple(p) for p in pts[::-1]], 6.0, [(0, 1.0)], dens=0.12, scale=0.05)
    flash(Vector((0, -10, 0)), -3, 4e5, 6)
    cam, tgt = lib.camera(34); cam_path(cam, tgt, [(0, cam_p, cam_t), (NF - 1, cam_p + Vector((3, 6, 2)), cam_t + Vector((0, 0, -3)))])
    anim.impact(cam, 0, dur=26, amp=0.06); lib.shake(cam, 0.006, 6, 2)
    return cam


def shot_launch():
    """'Its very first flight': lift-off from the pad, white ground cloud boiling out, rainforest + lightning masts, blue sky."""
    R = make_rocket(); root = rocket_frame(R); plumes(R, 1.3)
    pad = lib.box('pad', -14, 14, -10, 10, -6, 0.0, lib.flat('concrete', (0.45, 0.44, 0.42), 0.85))
    lib.box('table', -9, 9, -6, 6, 0.0, 0.0 + 0.0001 + 0.0, None)
    mast_m = lib.flat('mast', (0.75, 0.76, 0.78), 0.5, 0.6); red = lib.flat('red', (0.75, 0.08, 0.05), 0.5)
    for i, (mx, my) in enumerate(((-70, 60), (70, 60), (-70, -60), (70, -60))):
        cyl(f'mast{i}', 0.9, 0, 90, mast_m, 12).location = (mx, my, 0)
        cyl(f'mtop{i}', 0.95, 82, 90, red, 12).location = (mx, my, 0)
    ground_jungle(0, 0, 90, 450, 900, z=-6, seed=5, size=(6, 12), ymin=-20)
    def z_of(t): return 1.0 + 0.5 * 5.0 * t * t
    for f in range(NF):
        t = f / FPS + 0.3
        root.location = (0, 0, z_of(t)); root.keyframe_insert('location', frame=f)
    linear_keys(root)
    for i, (x, y, s) in enumerate(((0, 0, 30), (-26, 8, 24), (26, 6, 24), (-48, 20, 20), (48, 14, 20))):
        c = smoke_box(f'gcloud{i}', (x, y, 6), (s * 1.6, s * 1.4, s * 0.9), col=(0.96, 0.95, 0.93), dens=1.3, speed=0.9, scale=0.11, edge=0.45, top_fade=True)
        for f, k in ((0, 0.75), (NF - 1, 1.12)): c.scale = (k, k, k); c.keyframe_insert('scale', frame=f)
    fl = bpy.data.objects.new('padglow', bpy.data.lights.new('padglow', 'POINT')); sc.collection.objects.link(fl); fl.location = (0, -8, 4)
    fl.data.energy = 4e5; fl.data.color = (1, 0.75, 0.45); fl.data.shadow_soft_size = 5
    cam, tgt = lib.camera(30)
    cam_path(cam, tgt, [(0, Vector((30, -105, 3)), Vector((0, 0, 26))), (NF - 1, Vector((27, -101, 4)), Vector((0, 0, 30)))])
    lib.shake(cam, 0.003, 5, 4)
    return cam


def shot_climb():
    """'stored a speed in a box too small': tracking shot beside the climbing rocket, clouds streaming past below."""
    R = make_rocket(); root = rocket_frame(R); plumes(R, 1.6)
    root.rotation_euler = (0, math.radians(8), 0)
    tr = smoke_box('climbtrail', (0, 0, -70), (12, 12, 110), col=(0.96, 0.96, 0.96), dens=1.0, speed=-1.5, scale=0.06, edge=0.42)
    tr.rotation_euler = (0, math.radians(8), 0)
    r = random.Random(11)
    for i in range(7):        # cloud puffs rushing past (relative speed ~ 120 m/s)
        x, y = r.uniform(-120, 120), r.uniform(-20, 220); s = r.uniform(30, 60)
        c = smoke_box(f'cl{i}', (x, y, 0), (s, s, s * 0.6), col=(1.0, 1.0, 1.0), dens=0.35, speed=0.2, scale=0.04, edge=0.45, top_fade=True)
        z0 = r.uniform(0, 500)
        for f in (0, NF - 1): c.location.z = 260 - z0 - 120 * f / FPS; c.keyframe_insert('location', frame=f)
        linear_keys(c)
    cam, tgt = lib.camera(28)
    cam_path(cam, tgt, [(0, Vector((-38, -66, 34)), Vector((13, -8, 34))), (NF - 1, Vector((-50, -56, 30)), Vector((11, -12, 36)))])
    lib.shake(cam, 0.003, 8, 6)
    return cam


def shot_swerve():
    """climax, new angle: from the rainforest edge looking up. The rocket (with its long trail) suddenly pitches over,
    tears apart into a fireball; boosters spin away still burning; debris rains with smoke trails."""
    R = make_rocket()
    for k in ('core_lo', 'core_hi'): pass
    torn_edge(R['core_lo'], 19.0, keep_above=False, seed=2); torn_edge(R['core_hi'], 19.6, keep_above=True, seed=4)
    plumes(R, 1.4)
    S = 4.0                                         # scale up the rocket so it reads at this distance
    TB = 0.62                                       # breakup time (s)
    P0 = Vector((-120, 1250, 440)); V = 160.0
    def pitch(t): return math.radians(12 + (70 if t > 0.25 else 0) * min(1, max(0, (t - 0.25) / 0.45)) ** 1.5)
    def heading(t): return Vector((math.sin(pitch(t)), 0, math.cos(pitch(t))))
    def pos(t):
        p = P0.copy(); n = 40
        for i in range(n): tt = t * i / n; p += heading(tt) * V * (t / n)
        return p
    st = {}; C0 = R['_c']; centre = Vector((0, 0, 20.0))
    sp = {'core_lo': (Vector((0.3, 0.3, -1)), Vector((0.2, 1, 0.1)), 1.0, -18.0),
          'core_hi': (Vector((0.6, -0.2, 1)), Vector((0.3, -1, 0.2)), 1.4, 22.0),
          'boostL': (Vector((-1, 0.4, 0.4)), Vector((0.2, 0.9, 0.3)), 2.6, 45.0),
          'boostR': (Vector((1, -0.3, 0.5)), Vector((-0.3, 1, -0.2)), -2.2, 52.0)}
    Cb = pos(TB); Mb = Matrix.Rotation(pitch(TB), 4, 'Y')
    for k, (dv, wa, w, spd) in sp.items():
        o = R[k]; o.scale = (S,) * 3
        for f in range(NF):
            t = f / FPS
            if t < TB:
                M = Matrix.Rotation(pitch(t), 4, 'Y'); p = pos(t) + (M @ ((C0[k] - centre) * S).to_4d()).to_3d()
                q = M.to_quaternion()
            else:
                tt = t - TB; off = (Mb @ ((C0[k] - centre) * S).to_4d()).to_3d()
                dvw = (Mb @ dv.normalized().to_4d()).to_3d()
                p = Cb + off + heading(TB) * V * 0.5 * (1 - math.exp(-1.5 * tt)) / 1.5 + dvw * spd * (1 - math.exp(-0.8 * tt)) / 0.8 + Vector((0, 0, -4.9 * tt * tt))
                q = Quaternion(wa.normalized(), w * tt * 0.5) @ Mb.to_quaternion()
            key_pose(o, f, p, q, st)
        linear_keys(o)
    # trail: path below the start + flown path, revealed with the flight
    pts = [P0 + Vector((0, 0, -60 * i)) + Vector((math.sin(i * 0.3) * 3, 0, 0)) for i in range(14, 0, -1)]
    n = 30; fl = [pos(TB * i / n) for i in range(n + 1)]; allp = pts + fl
    frac0 = len(pts) / len(allp)
    keys = [(0, frac0)] + [(round(TB * FPS), 1.0)]
    trail_curve('trail', [tuple(p) for p in allp], 22.0, keys, dens=0.12, scale=0.012)
    burst(Cb, 50, 40, -TB, heading(TB), scale=3.5, k=0.9, wind=Vector((0, 0, -6)), seed=21)
    fi = round(TB * FPS)
    ball('fireball', Cb, 95, [(0, 0.001), (fi - 1, 0.001), (fi, 0.35), (fi + 8, 1.0), (NF - 1, 1.7)], [(0, 1.0), (fi + 10, 0.9), (fi + 40, 0.3), (NF - 1, 0.12)], dens=0.12)
    flash(Cb, round(TB * FPS), 6e8, 6)
    ground_jungle(0, 0, 260, 1100, 1400, z=0, seed=9, size=(7, 12), ymin=200)
    cam, tgt = lib.camera(45)
    cam_path(cam, tgt, [(0, Vector((0, 0, 3)), Vector((-40, 1250, 500))), (NF - 1, Vector((-4, 2, 3.2)), Vector((-10, 1250, 540)))])
    cam.data.clip_end = 5000
    lib.shake(cam, 0.003, 8, 3); anim.impact(cam, round(TB * FPS) + 8, dur=14, amp=0.02)
    return cam


cam = {'boom': shot_boom, 'launch': shot_launch, 'climb': shot_climb, 'swerve': shot_swerve}[SHOT]()
cam.data.clip_end = max(cam.data.clip_end, 5000)
sc.render.use_motion_blur = SHOT in ('boom', 'swerve'); sc.render.motion_blur_shutter = 0.35
os.makedirs(OUT, exist_ok=True)
if MODE == 'test':
    fr = [int(x) for x in (A[5].split(',') if len(A) > 5 else ['0'])]
else:
    fr = list(range(NF))
for f in fr:
    p = f'{OUT}/{f:04d}.jpg'
    if os.path.exists(p) and os.path.getsize(p) > 0 and MODE != 'test': continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
print('DONE', SHOT, len(fr))
