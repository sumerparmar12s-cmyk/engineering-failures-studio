"""Exploding-whale reel props (all procedural, original): 1970 sedan with a crushable roof, sperm whale (with an optional
blast wound), blubber chunks, orange highway truck, dynamite crates, plunger detonator, seagulls."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise
import lib


def mat(name, col, rough=0.4, metal=0.0, coat=0.0, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.08
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m


def smooth(o, auto=None):
    for p in o.data.polygons: p.use_smooth = True
    if auto: o.modifiers.new('ws', 'WEIGHTED_NORMAL')
    return o


def link(o, parent=None):
    if o.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o


def empty(name, loc=(0, 0, 0), rot=0.0):
    e = bpy.data.objects.new(name, None); link(e); e.location = loc; e.rotation_euler = (0, 0, rot); return e


# ---------------------------------------------------------------- materials shared by props
CHROME = None; TYRE = None; WHITEWALL = None; GLASSD = None


def _shared():
    global CHROME, TYRE, WHITEWALL, GLASSD
    if CHROME: return
    CHROME = mat('chrome', (0.85, 0.86, 0.88), 0.12, 1.0)
    TYRE = mat('tyre', (0.03, 0.03, 0.03), 0.8)
    WHITEWALL = mat('whitewall', (0.9, 0.9, 0.88), 0.6)
    GLASSD = mat('glass_d', (0.07, 0.1, 0.12), 0.05, coat=1.0)          # window = dark glossy glass over a dark interior


def wheel(name, loc, r=0.36, w=0.22, parent=None, side=1):
    _shared()
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r, depth=w); t = bpy.context.object; t.name = name
    t.rotation_euler = (0, math.pi / 2, 0); bpy.ops.object.transform_apply(rotation=True)
    bv = t.modifiers.new('b', 'BEVEL'); bv.width = 0.07; bv.segments = 4; t.data.materials.append(TYRE); smooth(t)
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r * 0.72, depth=0.01); ww = bpy.context.object
    ww.rotation_euler = (0, math.pi / 2, 0); ww.location = (side * (w / 2 + 0.002), 0, 0); ww.data.materials.append(WHITEWALL); ww.parent = t
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r * 0.5, depth=0.012); hc = bpy.context.object
    hc.rotation_euler = (0, math.pi / 2, 0); hc.location = (side * (w / 2 + 0.006), 0, 0); hc.data.materials.append(CHROME); hc.parent = t
    t.location = loc; t.rotation_mode = 'XYZ'
    if parent: t.parent = parent
    return t


def sedan(name, paint, roof=(0.92, 0.92, 0.88), loc=(0, 0, 0), yaw=0.0, crush=False):
    """1970 full-size sedan, length 5.4 m along local +Y (front at +Y). Returns dict(root, body, cabin, glass, wheels).
    crush=True: the cabin is a dense grid with a 'crushed' shape key (dent centre on the roof, set later with dent())."""
    _shared()
    root = empty(name, loc, yaw)
    P = mat(name + '_paint', paint, 0.28, 0.0, coat=0.8); RF = mat(name + '_roof', roof, 0.35, coat=0.5)
    # lower body: beveled box with a slight wedge (long hood, long deck)
    L, W, z0, z1 = 5.4, 2.0, 0.32, 0.98
    bpy.ops.mesh.primitive_cube_add(size=1); b = bpy.context.object; b.name = name + '_body'
    b.scale = (W, L, z1 - z0); b.location = (0, 0, (z0 + z1) / 2); bpy.ops.object.transform_apply(scale=True, location=True)
    bv = b.modifiers.new('b', 'BEVEL'); bv.width = 0.09; bv.segments = 5; b.data.materials.append(P); smooth(b); b.parent = root
    # wheel arches look: dark strips + wheels
    ws = []
    for i, (x, y) in enumerate(((-0.86, 1.62), (0.86, 1.62), (-0.86, -1.55), (0.86, -1.55))):
        ws.append(wheel(f'{name}_w{i}', (x, y, 0.36), parent=root, side=1 if x > 0 else -1))
    # bumpers, grille, lights
    for yb, nm in ((L / 2 + 0.05, 'fb'), (-L / 2 - 0.05, 'rb')):
        o = lib.box(name + nm, -W / 2 - 0.03, W / 2 + 0.03, yb - 0.07, yb + 0.07, 0.34, 0.5, CHROME, 0.03); o.parent = root
    gr = lib.box(name + '_grille', -0.7, 0.7, L / 2 + 0.0, L / 2 + 0.03, 0.55, 0.85, mat(name + '_gm', (0.6, 0.62, 0.64), 0.25, 1.0), 0.01); gr.parent = root
    for x in (-0.82, 0.82):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.11, depth=0.04, location=(x, L / 2 + 0.02, 0.72), rotation=(math.pi / 2, 0, 0))
        hl = bpy.context.object; hl.data.materials.append(mat(name + 'hl', (1, 0.97, 0.88), 0.1, emit=0.3)); hl.parent = root
        tl = lib.box(name + 'tl', x - 0.16, x + 0.16, -L / 2 - 0.02, -L / 2 + 0.01, 0.62, 0.8, mat(name + 'tlm', (0.75, 0.05, 0.04), 0.2, emit=0.2)); tl.parent = root
    # side chrome strip
    for x in (-W / 2 - 0.005, W / 2 + 0.005):
        s = lib.box(name + 'strip', x - 0.006, x + 0.006, -L / 2 + 0.3, L / 2 - 0.3, 0.74, 0.77, CHROME); s.parent = root
    # cabin: lofted trapezoid (greenhouse); top verts dentable
    me = bpy.data.meshes.new(name + '_cab'); cab = bpy.data.objects.new(name + '_cabin', me); link(cab, root)
    bm = bmesh.new()
    nx, ny, nz = 10, 16, 5
    yb0, yb1, yt0, yt1 = -1.45, 0.95, -1.05, 0.45                      # bottom (on the body) and roof extents along Y
    xb, xt, zc0, zc1 = 0.94, 0.78, z1 - 0.01, 1.43
    def P3(u, v, w):                                                   # u: -1..1 across, v: 0..1 back->front, w: 0..1 up
        y = (yb0 + (yb1 - yb0) * v) * (1 - w) + (yt0 + (yt1 - yt0) * v) * w
        x = u * (xb * (1 - w) + xt * w); z = zc0 + (zc1 - zc0) * w
        return Vector((x, y, z))
    bmesh.ops.create_cube(bm, size=2.0)
    bm.free(); bm = bmesh.new()
    grid = {}
    # build a closed box surface sampled on a lattice (faces: top, 4 sides); bottom omitted (sits on the body)
    def vert(u, v, w):
        k = (round(u, 4), round(v, 4), round(w, 4))
        if k not in grid: grid[k] = bm.verts.new(P3(u, v, w))
        return grid[k]
    U = [-1 + 2 * i / nx for i in range(nx + 1)]; V = [j / ny for j in range(ny + 1)]; Wl = [k / nz for k in range(nz + 1)]
    for i in range(nx):                                                # roof
        for j in range(ny):
            bm.faces.new([vert(U[i], V[j], 1), vert(U[i + 1], V[j], 1), vert(U[i + 1], V[j + 1], 1), vert(U[i], V[j + 1], 1)])
    for j in range(ny):                                                # left/right sides
        for k in range(nz):
            bm.faces.new([vert(-1, V[j], Wl[k]), vert(-1, V[j], Wl[k + 1]), vert(-1, V[j + 1], Wl[k + 1]), vert(-1, V[j + 1], Wl[k])])
            bm.faces.new([vert(1, V[j], Wl[k]), vert(1, V[j + 1], Wl[k]), vert(1, V[j + 1], Wl[k + 1]), vert(1, V[j], Wl[k + 1])])
    for i in range(nx):                                                # front / back
        for k in range(nz):
            bm.faces.new([vert(U[i], 1, Wl[k]), vert(U[i + 1], 1, Wl[k]), vert(U[i + 1], 1, Wl[k + 1]), vert(U[i], 1, Wl[k + 1])])
            bm.faces.new([vert(U[i], 0, Wl[k]), vert(U[i], 0, Wl[k + 1]), vert(U[i + 1], 0, Wl[k + 1]), vert(U[i + 1], 0, Wl[k])])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    me.materials.append(RF); me.materials.append(GLASSD); me.materials.append(P)
    for p in me.polygons:                                              # window bands = glass, pillars + roof = paint/roof
        c = p.center; w = (c.z - zc0) / (zc1 - zc0)
        if p.normal.z > 0.7: p.material_index = 0
        elif 0.12 < w < 0.93:
            if abs(p.normal.x) > 0.6:                                  # side windows split by the B pillar
                v = (c.y - (yb0 * (1 - w) + yt0 * w)) / ((yb1 - yb0) * (1 - w) + (yt1 - yt0) * w)
                p.material_index = 2 if abs(v - 0.47) < 0.045 or v < 0.06 or v > 0.94 else 1
            else:
                u = c.x / (xb * (1 - w) + xt * w)
                p.material_index = 2 if abs(u) > 0.9 else 1
        else: p.material_index = 2
    smooth(cab); sd = cab.modifiers.new('s', 'SOLIDIFY'); sd.thickness = -0.03
    return dict(root=root, body=b, cabin=cab, wheels=ws, paint=P, zroof=zc1)


def dent(cab, centre_local, depth=0.42, rad=0.75):
    """shape key 'crushed': roof caved in around centre_local (x, y), pillars buckle, glass band sags"""
    if not cab.data.shape_keys: cab.shape_key_add(name='Basis')
    k = cab.shape_key_add(name='crushed'); zmax = max(v.co.z for v in cab.data.vertices); zmin = min(v.co.z for v in cab.data.vertices)
    for i, v in enumerate(cab.data.vertices):
        co = v.co; d = Vector((co.x - centre_local[0], co.y - centre_local[1])).length
        h = (co.z - zmin) / max(1e-6, zmax - zmin)
        fall = math.exp(-(d / rad) ** 2)
        n = noise.noise(co * 3.1) * 0.05
        dz = -(depth * fall * h ** 1.4) + n * fall * h
        dx = co.x * 0.10 * fall * math.sin(h * math.pi)                # sides bulge out as the roof caves
        k.data[i].co = co + Vector((dx, 0, dz))
    k.value = 0.0; return k


def chunk(name, size=0.6, seed=0, flesh=None, skin=None):
    """blubber chunk: lumpy blob, grey wrinkled skin on one side, cream-pink blubber elsewhere (no blood)"""
    random.seed(seed)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1); o = bpy.context.object; o.name = name
    sx, sy, sz = (random.uniform(0.75, 1.25) for _ in range(3))
    for v in o.data.vertices:
        c = v.co.copy(); d = 1 + 0.28 * noise.noise(c * 1.6 + Vector((seed, seed * 0.3, 0))) + 0.08 * noise.noise(c * 5 + Vector((0, seed, 0)))
        v.co = Vector((c.x * sx, c.y * sy, c.z * sz * 0.75)) * d * size / 2
    smooth(o)
    o.data.materials.append(skin); o.data.materials.append(flesh)
    cap = Vector((random.uniform(-0.4, 0.4), random.uniform(-0.4, 0.4), 1)).normalized()     # a grey skin cap, the rest is pink blubber
    for p in o.data.polygons: p.material_index = 0 if p.normal.dot(cap) > 0.45 else 1
    o.rotation_mode = 'XYZ'; return o


def whale_mats():
    """sperm whale skin (dark grey-brown, wrinkled, pale belly) + blubber flesh"""
    m = bpy.data.materials.new('whale_skin'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    tc = t.nodes.new('ShaderNodeTexCoord')
    wv = t.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 9; wv.inputs['Distortion'].default_value = 9; wv.inputs['Detail'].default_value = 3
    nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.2; nz.inputs['Detail'].default_value = 6
    t.links.new(tc.outputs['Object'], wv.inputs['Vector']); t.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    sep = t.nodes.new('ShaderNodeSeparateXYZ'); t.links.new(tc.outputs['Object'], sep.inputs[0])
    belly = t.nodes.new('ShaderNodeMapRange'); belly.inputs[1].default_value = -1.0; belly.inputs[2].default_value = -0.35; belly.inputs[3].default_value = 0.85; belly.inputs[4].default_value = 0.0; t.links.new(sep.outputs[2], belly.inputs[0])
    ramp = t.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0.085, 0.08, 0.08, 1); ramp.color_ramp.elements[1].color = (0.2, 0.18, 0.17, 1)
    t.links.new(nz.outputs['Fac'], ramp.inputs[0])
    mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs[7].default_value = (0.42, 0.4, 0.38, 1)
    t.links.new(ramp.outputs[0], b.inputs['Base Color'])   # (object-z belly mask rendered pale everywhere in 4.2 -> dropped)
    bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.2; bp.inputs['Distance'].default_value = 0.02
    t.links.new(wv.outputs['Fac'], bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = 0.42; b.inputs['Coat Weight'].default_value = 0.25; b.inputs['Coat Roughness'].default_value = 0.2
    fl = bpy.data.materials.new('blubber'); fl.use_nodes = True; ft = fl.node_tree; fb = ft.nodes['Principled BSDF']
    fn = ft.nodes.new('ShaderNodeTexNoise'); fn.inputs['Scale'].default_value = 6; fr = ft.nodes.new('ShaderNodeValToRGB')
    fr.color_ramp.elements[0].color = (0.72, 0.38, 0.33, 1); fr.color_ramp.elements[1].color = (0.88, 0.64, 0.54, 1)
    ft.links.new(fn.outputs['Fac'], fr.inputs[0]); ft.links.new(fr.outputs[0], fb.inputs['Base Color'])
    fb.inputs['Roughness'].default_value = 0.3; fb.inputs['Subsurface Weight'].default_value = 0.2; fb.inputs['Subsurface Radius'].default_value = (0.3, 0.15, 0.1)
    return m, fl


def whale(name, loc=(0, 0, 0), yaw=0.0, L=13.7, wound=False, skin=None, flesh=None):
    """sperm whale lying on its right side on the sand, head toward -X (local). Built from lofted rings.
    wound=True: a blast hole torn into the middle of the body (cream blubber faces)."""
    root = empty(name, loc, yaw)
    me = bpy.data.meshes.new(name); o = bpy.data.objects.new(name + '_body', me); link(o, root)
    bm = bmesh.new(); NR, NS = 64, 40
    def prof(u):                                                       # u 0 head -> 1 tail: (half-height, half-width, squareness)
        if u < 0.33: h, w, sq = 1.45, 1.15, 3.2 - 1.0 * (u / 0.33)          # box-like head
        elif u < 0.7: a = (u - 0.33) / 0.37; h, w, sq = 1.45 - 0.25 * a, 1.15 - 0.05 * a, 2.2 - 0.2 * a
        else: a = min(1.0, (u - 0.7) / 0.3); h, w, sq = 1.2 * (1 - a) ** 0.9 + 0.3, 1.1 * (1 - a) ** 1.6 + 0.14, 2.0
        if u < 0.02: s = math.sqrt(u / 0.02); h *= 0.6 + 0.4 * s; w *= 0.6 + 0.4 * s
        return h, w, sq
    rings = []
    for i in range(NR + 1):
        u = i / NR; x = -L / 2 + L * u; h, w, sq = prof(u); ring = []
        for j in range(NS):
            a = 2 * math.pi * j / NS; c, s = math.cos(a), math.sin(a)
            e = 2.0 / sq
            yy = w * math.copysign(abs(c) ** e, c); zz = h * math.copysign(abs(s) ** e, s)
            ring.append(bm.verts.new(Vector((x, yy, zz))))
        rings.append(ring)
    for i in range(NR):
        for j in range(NS):
            bm.faces.new([rings[i][j], rings[i][(j + 1) % NS], rings[i + 1][(j + 1) % NS], rings[i + 1][j]])
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    # lying on its side: dorsal (+z of the profile) turned toward -Y; sink 18 % into the sand
    o.rotation_euler = (math.radians(-90), 0, 0); o.location = (0, 0, 0.95)
    o.data.materials.append(skin); smooth(o)
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    disp_t = bpy.data.textures.new(name + 'dt', 'CLOUDS'); disp_t.noise_scale = 1.6
    dsp = o.modifiers.new('wr', 'DISPLACE'); dsp.texture = disp_t; dsp.strength = 0.08
    # flukes (vertical now, the whale is on its side), flipper, eye, mouth line
    fm = bpy.data.meshes.new(name + '_fluke'); fk = bpy.data.objects.new(name + '_fluke', fm); link(fk)
    outl = [(0.0, 0.10), (0.35, 0.5), (0.75, 1.1), (1.15, 1.75), (1.45, 1.95), (1.5, 1.6), (1.25, 0.9), (1.05, 0.25), (1.15, 0.0)]
    pts = outl + [(x, -y) for x, y in reversed(outl[:-1])]
    bmf = bmesh.new(); vs = [bmf.verts.new((x, y, 0)) for x, y in pts]; bmf.faces.new(vs); bmf.to_mesh(fm); bmf.free()
    fk.modifiers.new('so', 'SOLIDIFY').thickness = 0.16; fk.modifiers['so'].offset = 0
    sub2 = fk.modifiers.new('s', 'SUBSURF'); sub2.levels = 2; sub2.render_levels = 2
    fk.data.materials.append(skin); smooth(fk); fk.parent = o; fk.location = (L / 2 - 0.15, 0, 0); fk.rotation_euler = (0, 0.25, 0)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1); fp = bpy.context.object; fp.name = name + '_flip'
    fp.scale = (0.75, 0.12, 0.35); fp.location = (-L / 2 + 4.6, -0.35, 2.05); fp.rotation_euler = (0.5, 0.2, -0.3)
    fp.data.materials.append(skin); smooth(fp); fp.parent = root
    eye = mat(name + '_eye', (0.02, 0.02, 0.02), 0.1)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.07, location=(-L / 2 + 3.6, -0.55, 2.02)); e = bpy.context.object
    e.data.materials.append(eye); e.parent = root
    mouth = lib.box(name + '_mouth', -L / 2 + 0.5, -L / 2 + 3.6, -1.5, -1.38, 0.55, 0.6, mat(name + '_mo', (0.06, 0.05, 0.05), 0.6)); mouth.parent = root
    parts = [o, fk, fp]
    if wound:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1); cu = bpy.context.object; cu.name = name + '_cut'
        for v in cu.data.vertices: v.co *= 1 + 0.3 * noise.noise(v.co * 1.4) + 0.14 * noise.noise(v.co * 4.5) + 0.05 * noise.noise(v.co * 11)
        cu.parent = root; cu.scale = (2.4, 1.6, 1.7); cu.location = (0.6, -1.2, 1.3); cu.data.materials.append(flesh); cu.hide_render = True; cu.display_type = 'WIRE'
        bo = o.modifiers.new('wound', 'BOOLEAN'); bo.object = cu; bo.operation = 'DIFFERENCE'; bo.solver = 'EXACT'; bo.material_mode = 'TRANSFER'
        o.data.materials.append(flesh)
    return dict(root=root, body=o, parts=parts)


def crate(name, loc, rot=0.0, parent=None, M=None):
    """wooden dynamite crate 0.5 x 0.32 x 0.28 m with a red EXPLOSIVES label band"""
    o = lib.box(name, -0.25, 0.25, -0.16, 0.16, 0, 0.28, M['wood'], 0.008); o.location = loc; o.rotation_euler = (0, 0, rot)
    lb = lib.box(name + 'lb', -0.2, 0.2, -0.163, 0.163, 0.08, 0.2, M['label'], 0.0); lb.parent = o
    if parent: o.parent = parent
    return o


def crate_mats():
    import os
    wood = lib.pbr('cratewood', 'wood_planks', 3.0, paint=(0.42, 0.25, 0.11), bump=0.6)
    lab = bpy.data.materials.new('crate_label'); lab.use_nodes = True; t = lab.node_tree; b = t.nodes['Principled BSDF']
    p = '/home/user/engineering-failures-studio/reels/whale/work/explosives.png'
    if os.path.exists(p):
        im = t.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(p); im.projection = 'BOX'
        tc = t.nodes.new('ShaderNodeTexCoord'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2.5, 2.5, 8.3)
        mp.inputs['Location'].default_value = (0.5, 0.5, -0.66)
        t.links.new(tc.outputs['Object'], mp.inputs[0]); t.links.new(mp.outputs[0], im.inputs[0]); t.links.new(im.outputs[0], b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value = (0.75, 0.06, 0.04, 1)
    b.inputs['Roughness'].default_value = 0.7
    return dict(wood=wood, label=lab)


def plunger(name, loc, rot=0.0):
    """1970 plunger detonator: varnished box, brass collar, T-handle on a rod (rod keyed down for the push)"""
    root = empty(name, loc, rot)
    box = lib.box(name + '_box', -0.17, 0.17, -0.12, 0.12, 0.0, 0.3, lib.pbr(name + 'w', 'wood_table_001', 3.0, tint=(1.0, 0.7, 0.45)), 0.01); box.parent = root
    brass = mat(name + '_brass', (0.85, 0.62, 0.25), 0.3, 1.0); steel = mat(name + '_st', (0.6, 0.6, 0.62), 0.25, 1.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.035, depth=0.03, location=(0, 0, 0.315)); c = bpy.context.object; c.data.materials.append(brass); c.parent = root
    rod = empty(name + '_rod'); rod.parent = root; rod.location = (0, 0, 0.62)
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.012, depth=0.34, location=(0, 0, -0.17)); r = bpy.context.object; r.data.materials.append(steel); r.parent = rod
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.016, depth=0.36, location=(0, 0, 0), rotation=(0, math.pi / 2, 0)); h = bpy.context.object
    h.data.materials.append(mat(name + '_hdl', (0.12, 0.08, 0.05), 0.5)); h.parent = rod; smooth(h)
    for x in (-0.1, 0.1):                                              # terminals + wire
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.012, depth=0.04, location=(x, 0.13, 0.22), rotation=(math.pi / 2, 0, 0)); tm = bpy.context.object
        tm.data.materials.append(brass); tm.parent = root
    for o in (box,): smooth(o)
    return dict(root=root, rod=rod, handle=h)


def truck(name, loc=(0, 0, 0), yaw=0.0):
    """1970 highway-division dump truck (orange), front at local +Y. Returns dict(root, wheels)."""
    _shared()
    root = empty(name, loc, yaw)
    OR = mat(name + '_or', (0.92, 0.38, 0.04), 0.35, coat=0.4); DK = mat(name + '_dk', (0.08, 0.08, 0.08), 0.6)
    WH = mat(name + '_wh', (0.93, 0.93, 0.9), 0.4)
    def bx(n, x0, x1, y0, y1, z0, z1, m, bev=0.04):
        o = lib.box(name + n, x0, x1, y0, y1, z0, z1, m, bev); o.parent = root; return o
    bx('frame', -0.55, 0.55, -3.3, 2.9, 0.55, 0.8, DK, 0.01)
    bx('hood', -0.85, 0.85, 1.3, 2.95, 0.8, 1.75, OR, 0.08)
    bx('cab', -1.15, 1.15, -0.2, 1.3, 0.8, 2.6, OR, 0.07)
    bx('ws', -1.0, 1.0, 1.29, 1.33, 1.75, 2.45, GLASSD, 0.0)
    for x in (-1.17, 1.13): bx('sw' + str(x), x, x + 0.04, 0.05, 1.15, 1.75, 2.4, GLASSD, 0.0)
    for x in (-1.18, 1.14): bx('door' + str(x), x, x + 0.04, 0.15, 1.05, 1.0, 1.6, WH, 0.01)
    bx('grille', -0.7, 0.7, 2.95, 2.99, 0.9, 1.6, CHROME, 0.01)
    bx('bump', -1.2, 1.2, 2.95, 3.15, 0.5, 0.75, CHROME, 0.03)
    bed = bx('bed', -1.2, 1.2, -3.4, -0.35, 0.85, 2.1, OR, 0.05)
    bx('bedrim', -1.25, 1.25, -3.45, -0.3, 2.05, 2.15, DK, 0.01)
    ws = []
    for i, (x, y) in enumerate(((-1.0, 2.2), (1.0, 2.2), (-1.0, -1.6), (1.0, -1.6), (-1.0, -2.75), (1.0, -2.75))):
        w = wheel(f'{name}_w{i}', (x, y, 0.5), r=0.5, w=0.32, parent=root, side=1 if x > 0 else -1)
        for ch in w.children:
            if ch.data.materials and ch.data.materials[0] == WHITEWALL: ch.data.materials[0] = DK
        ws.append(w)
    for x in (-0.65, 0.65):
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.13, depth=0.05, location=(x, 2.98, 1.45), rotation=(math.pi / 2, 0, 0))
        hl = bpy.context.object; hl.data.materials.append(mat(name + 'hl', (1, 0.97, 0.88), 0.1, emit=0.3)); hl.parent = root
    # door text (invented generic marking)
    for x, rz in ((1.185, math.pi / 2), (-1.185, -math.pi / 2)):
        bpy.ops.object.text_add(location=(x, 0.6, 1.3), rotation=(math.pi / 2, 0, rz)); tx = bpy.context.object
        tx.data.body = 'HIGHWAY\nDIV.'; tx.data.size = 0.17; tx.data.align_x = 'CENTER'; tx.data.align_y = 'CENTER'; tx.data.extrude = 0.003
        tx.data.materials.append(mat(name + 'tx', (0.05, 0.2, 0.45), 0.5)); tx.parent = root
    return dict(root=root, wheels=ws)


def gull(name, M):
    """seagull: white body, grey wings with shape-keyed flap (wing objects rotate), yellow beak"""
    root = empty(name)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=1); b = bpy.context.object
    b.scale = (0.07, 0.2, 0.075); b.data.materials.append(M['white']); smooth(b); b.parent = root
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.055, location=(0, 0.2, 0.04)); h = bpy.context.object
    h.data.materials.append(M['white']); smooth(h); h.parent = root
    bpy.ops.mesh.primitive_cone_add(vertices=8, radius1=0.015, depth=0.06, location=(0, 0.27, 0.035), rotation=(-math.pi / 2, 0, 0)); bk = bpy.context.object
    bk.data.materials.append(M['beak']); bk.parent = root
    wings = []
    for s in (-1, 1):
        piv = empty(name + f'_wp{s}'); piv.parent = root; piv.location = (s * 0.05, 0.02, 0.03); piv.rotation_mode = 'XYZ'
        bpy.ops.mesh.primitive_cube_add(size=1); w = bpy.context.object
        w.scale = (0.42, 0.13, 0.01); w.location = (s * 0.21, 0, 0); bpy.ops.object.transform_apply(scale=True)
        for v in w.data.vertices:
            if abs(v.co.x) > 0.3: v.co.y -= 0.05
        w.data.materials.append(M['wing']); w.parent = piv; wings.append(piv)
    return root, wings
