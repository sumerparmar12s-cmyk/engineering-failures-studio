"""Realistic US farmyard for the camel reel: Poly Haven CC0 HDRI + PBR textures + grass models (all CC0),
a classic red gambrel barn with a white 'FACTSPHERE FARM' sign (channel name inside the scene), a ranch fence,
a white farmhouse, scattered grass clumps.  build(hdri_rot) -> dict."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix
PH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '.toolchain', 'ph')
FONT = '/usr/share/fonts/opentype/inter/Inter-Black.otf'


def img(path, non_color=False):
    im = bpy.data.images.load(path, check_existing=True)
    if non_color: im.colorspace_settings.name = 'Non-Color'
    return im


def pbr(name, tex, scale=(1, 1, 1), tint=None, tint_k=1.0, disp=0.0, rough_mul=1.0, coords='UV'):
    """Poly Haven texture set -> material. coords 'UV' or 'OBJ' (box projected object coords)."""
    d = f'{PH}/tex/{tex}'; m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    bs = N['Principled BSDF']; tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = scale
    L.new(tc.outputs['UV' if coords == 'UV' else 'Object'], mp.inputs['Vector'])
    def tx(fn, nc):
        t = N.new('ShaderNodeTexImage'); t.image = img(f'{d}/{fn}', nc); L.new(mp.outputs['Vector'], t.inputs['Vector'])
        if coords != 'UV': t.projection = 'BOX'; t.projection_blend = 0.25
        return t
    col = tx('Diffuse.jpg', False).outputs['Color']
    if tint:
        mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = tint_k
        L.new(col, mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); col = mx.outputs[2]
    L.new(col, bs.inputs['Base Color'])
    r = tx('Rough.jpg', True)
    if rough_mul != 1.0:
        mm = N.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = rough_mul; L.new(r.outputs['Color'], mm.inputs[0]); L.new(mm.outputs[0], bs.inputs['Roughness'])
    else: L.new(r.outputs['Color'], bs.inputs['Roughness'])
    nm = N.new('ShaderNodeNormalMap'); L.new(tx('nor_gl.jpg', True).outputs['Color'], nm.inputs['Color']); L.new(nm.outputs['Normal'], bs.inputs['Normal'])
    if disp:
        dn = N.new('ShaderNodeDisplacement'); dn.inputs['Scale'].default_value = disp; L.new(tx('Displacement.png', True).outputs['Color'], dn.inputs['Height'])
        L.new(dn.outputs[0], N['Material Output'].inputs['Displacement']); m.displacement_method = 'BOTH'
    return m


def plain(name, col, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*col, 1); bs.inputs['Roughness'].default_value = rough; bs.inputs['Metallic'].default_value = metal
    return m


def box(name, loc, size, m, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.scale = size; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.cube_project(cube_size=1.0, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT'); o.data.materials.append(m); return o


def world_hdri(rot=0.0, strength=1.0):
    w = bpy.data.worlds.new('farm'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = img(f'{PH}/hdri/evening_meadow_4k.hdr')
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, rot)
    nt.links.new(tc.outputs['Generated'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], env.inputs['Vector'])
    nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs['Strength'].default_value = strength
    return w


def ground():
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0, 0)); g = bpy.context.object; g.name = 'ground'
    g.scale = (90, 90, 1); bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=60); bpy.ops.object.mode_set(mode='OBJECT')
    # gentle swells far away only (stays flat where the camel stands)
    r = random.Random(4)
    for v in g.data.vertices:
        d = math.hypot(v.co.x, v.co.y)
        if d > 12: v.co.z = (d - 12) * 0.004 * math.sin(v.co.x * 0.11 + 1.3) * math.cos(v.co.y * 0.09) * 6
    m = pbr('ground', 'sparse_grass', scale=(0.45, 0.45, 0.45), coords='OBJ', tint=(0.75, 0.95, 0.45), tint_k=0.6)
    g.data.materials.append(m); return g


def grass_scatter(n=9000, area=(-9, 14, -6, 12), keep_out=()):
    """instances of the CC0 grass clump models on the ground (avoid keep_out rects (x0,x1,y0,y1))"""
    srcs = []
    for nm in ('grass_medium_01', 'grass_medium_02', 'dandelion_01'):
        p = f'{PH}/models/{nm}/{nm}.gltf'
        if not os.path.exists(p): continue
        before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); new = [o for o in bpy.data.objects if o not in before]
        for o in new:
            if o.type == 'MESH':
                # foliage cards: hook the alpha map in
                a = f'{PH}/models/{nm}/textures/alpha_1k.png'
                for ms in o.data.materials:
                    if ms and os.path.exists(a):
                        nt = ms.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(a, True)
                        uv = nt.nodes.new('ShaderNodeUVMap'); nt.links.new(uv.outputs[0], t.inputs['Vector'])
                        nt.links.new(t.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Alpha'])
                o.location = (0, 0, -100); srcs.append(o)
    if not srcs: return
    coll = bpy.data.collections.new('grass_src'); bpy.context.scene.collection.children.link(coll)
    for o in srcs:
        for c in o.users_collection: c.objects.unlink(o)
        coll.objects.link(o); o.location = (0, 0, 0)
    coll.hide_render = False
    r = random.Random(7); x0, x1, y0, y1 = area
    # one linked duplicate per spot (Cycles instances them, memory is cheap)
    par = bpy.data.objects.new('grass', None); bpy.context.scene.collection.objects.link(par)
    k = 0
    while k < n:
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        if any(a <= x <= b and c <= y <= d for a, b, c, d in keep_out): continue
        s = r.choice(srcs); o = s.copy(); bpy.context.scene.collection.objects.link(o)
        o.location = (x, y, 0); o.rotation_euler = (0, 0, r.uniform(0, 6.28)); sc_ = r.uniform(0.6, 1.25) * (0.55 if 'dandelion' in s.name else 1.0); o.scale = (sc_,) * 3
        o.parent = par; k += 1
    bpy.context.view_layer.layer_collection.children['grass_src'].exclude = True
    return par


def sign_texture(text_lines):
    """made by comp/make_sign.py (system python with PIL) -> assets/factsphere_sign.png"""
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'factsphere_sign.png')
    if not os.path.exists(p):
        import subprocess; subprocess.run(['python3', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'make_sign.py')], check=True)
    return p


def barn(loc=(-4.0, 21.0, 0), yaw=0.0):
    """classic red gambrel barn, white trim, X doors, hay loft door, FACTSPHERE FARM sign; front faces -Y"""
    W, D, Hw = 12.0, 16.0, 5.2                   # width (x), depth (y), wall height
    red = pbr('barn_red', 'weathered_plank_siding', scale=(0.5, 0.5, 0.5), coords='OBJ', tint=(0.62, 0.06, 0.04), tint_k=1.0)
    white = pbr('trim', 'distressed_painted_planks', scale=(0.6, 0.6, 0.6), coords='OBJ', tint=(1.0, 0.98, 0.94), tint_k=0.15)
    roofm = pbr('roof', 'corrugated_iron_02', scale=(0.5, 0.5, 0.5), coords='OBJ', tint=(0.55, 0.55, 0.58), tint_k=0.6)
    parts = []
    # body: walls + gambrel gable as one extruded profile along y
    prof = [(-W / 2, 0), (W / 2, 0), (W / 2, Hw), (W * 0.33, Hw + 2.6), (0, Hw + 3.6), (-W * 0.33, Hw + 2.6), (-W / 2, Hw)]
    me = bpy.data.meshes.new('barn'); bm = bmesh.new()
    f0 = [bm.verts.new((x, -D / 2, z)) for x, z in prof]; f1 = [bm.verts.new((x, D / 2, z)) for x, z in prof]
    bm.faces.new(f0[::-1]); bm.faces.new(f1)
    for i in range(len(prof)): j = (i + 1) % len(prof); bm.faces.new([f0[i], f0[j], f1[j], f1[i]])
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('barn_body', me); bpy.context.scene.collection.objects.link(o); o.data.materials.append(red); parts.append(o)
    # roof panels (slightly bigger than the profile, with overhang)
    ov = 0.45
    for (xa, za), (xb, zb) in (((W / 2, Hw), (W * 0.33, Hw + 2.6)), ((W * 0.33, Hw + 2.6), (0, Hw + 3.6))):
        for s in (1, -1):
            a = Vector((s * xa, 0, za)); b = Vector((s * xb, 0, zb)); n = Vector((s * (zb - za), 0, -(xb - xa) * 1)).normalized() * -1
            if s < 0: n.x = -n.x
            me = bpy.data.meshes.new('roof'); bm = bmesh.new(); e = (b - a).normalized() * ov
            q = [a - e * (1 if (xa, za) == (W / 2, Hw) else 0) + Vector((0, y, 0)) for y in (-D / 2 - ov, D / 2 + ov)]
            r_ = [b + Vector((0, y, 0)) for y in (D / 2 + ov, -D / 2 - ov)]
            vs = [bm.verts.new(v + Vector((0, 0, 0.06))) for v in q + r_]
            bm.faces.new(vs); bm.to_mesh(me); bm.free()
            ro = bpy.data.objects.new('roof', me); bpy.context.scene.collection.objects.link(ro)
            sol = ro.modifiers.new('s', 'SOLIDIFY'); sol.thickness = 0.06; ro.data.materials.append(roofm); parts.append(ro)
    # white corner boards + eave trim
    for x in (-W / 2, W / 2):
        for y in (-D / 2, D / 2): parts.append(box('trim', (x, y, Hw / 2), (0.25, 0.25, Hw), white))
    # big sliding doors with white X frame
    y0 = -D / 2 - 0.08; dw, dh = 4.4, 4.0
    parts.append(box('door', (0, y0, dh / 2), (dw, 0.12, dh), red))
    for (cx, cz, sx, sz) in ((0, dh, dw + 0.3, 0.22), (0, 0.11, dw + 0.3, 0.22), (-dw / 2, dh / 2, 0.22, dh), (dw / 2, dh / 2, 0.22, dh), (0, dh / 2, 0.18, dh)):
        parts.append(box('dtrim', (cx, y0 - 0.08, cz), (sx, 0.08, sz), white))
    for sx_ in (-1, 1):
        L = math.hypot(dw / 2, dh); ang = math.atan2(dh, dw / 2)
        for k in (1, -1):
            parts.append(box('dx', (sx_ * dw / 4, y0 - 0.1, dh / 2), (L, 0.07, 0.18), white, rot=(0, k * ang, 0)))
    # hay loft door
    parts.append(box('loft', (0, y0, Hw + 1.15), (1.8, 0.1, 1.9), red))
    for (cx, cz, sx, sz) in ((0, Hw + 2.1, 2.1, 0.18), (0, Hw + 0.2, 2.1, 0.18), (-0.95, Hw + 1.15, 0.18, 1.9), (0.95, Hw + 1.15, 0.18, 1.9)):
        parts.append(box('ltrim', (cx, y0 - 0.06, cz), (sx, 0.08, sz), white))
    # sign: FACTSPHERE FARM between door top and loft door
    p = sign_texture(['FACTSPHERE', 'FARM  ·  EST. 2024'])
    sm = bpy.data.materials.new('sign'); sm.use_nodes = True; nt = sm.node_tree; t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(p)
    nt.links.new(t.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Base Color']); nt.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.7
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, y0 - 0.16, Hw - 0.55), rotation=(math.pi / 2, 0, 0)); sg = bpy.context.object
    sg.scale = (4.6, 1.44, 1); bpy.ops.object.transform_apply(scale=True); sg.data.materials.append(sm); parts.append(sg)
    parts.append(box('signback', (0, y0 - 0.12, Hw - 0.55), (4.75, 0.06, 1.55), white))
    root = bpy.data.objects.new('barn', None); bpy.context.scene.collection.objects.link(root)
    for o in parts: o.parent = root
    root.location = loc; root.rotation_euler = (0, 0, yaw)
    return root


def fence(y=7.0, x0=-16, x1=20, gap=2.4, posts_only_near=False):
    wood = pbr('fence', 'weathered_planks', scale=(1.2, 1.2, 1.2), coords='OBJ', tint=(0.85, 0.8, 0.72), tint_k=0.5)
    root = bpy.data.objects.new('fence', None); bpy.context.scene.collection.objects.link(root)
    r = random.Random(11); x = x0
    while x <= x1:
        p = box('post', (x, y, 0.7), (0.14, 0.14, 1.45), wood, rot=(r.uniform(-0.02, 0.02), r.uniform(-0.02, 0.02), r.uniform(0, 0.2))); p.parent = root; x += gap
    for z in (0.45, 0.95, 1.32):
        rl = box('rail', ((x0 + x1) / 2, y - 0.09, z), (x1 - x0 + 0.3, 0.04, 0.15), wood); rl.parent = root
    return root


def farmhouse(loc=(16, 26, 0), yaw=-0.3):
    white = pbr('siding', 'distressed_painted_planks', scale=(0.6, 0.6, 0.6), coords='OBJ', tint=(0.97, 0.96, 0.93), tint_k=0.25)
    roofm = plain('shingle', (0.16, 0.16, 0.17), 0.85)
    win = plain('window', (0.05, 0.07, 0.09), 0.05)
    root = bpy.data.objects.new('house', None); bpy.context.scene.collection.objects.link(root)
    W, D, H = 9.0, 7.0, 5.6
    parts = [box('hbody', (0, 0, H / 2), (W, D, H), white)]
    me = bpy.data.meshes.new('hroof'); bm = bmesh.new(); o_ = 0.4
    v = [bm.verts.new(p) for p in ((-W / 2 - o_, -D / 2 - o_, H), (W / 2 + o_, -D / 2 - o_, H), (W / 2 + o_, 0, H + 2.6), (-W / 2 - o_, 0, H + 2.6),
                                    (-W / 2 - o_, D / 2 + o_, H), (W / 2 + o_, D / 2 + o_, H))]
    bm.faces.new([v[0], v[1], v[2], v[3]]); bm.faces.new([v[3], v[2], v[5], v[4]]); bm.to_mesh(me); bm.free()
    ro = bpy.data.objects.new('hroof', me); bpy.context.scene.collection.objects.link(ro); ro.modifiers.new('s', 'SOLIDIFY').thickness = 0.12; ro.data.materials.append(roofm); parts.append(ro)
    for gx in (-1, 1):                            # gable triangles
        me = bpy.data.meshes.new('gable'); bm = bmesh.new(); vv = [bm.verts.new((gx * W / 2, y_, z_)) for y_, z_ in ((-D / 2, H), (D / 2, H), (0, H + 2.6))]
        bm.faces.new(vv); bm.to_mesh(me); bm.free(); g_ = bpy.data.objects.new('gable', me); bpy.context.scene.collection.objects.link(g_); g_.data.materials.append(white); parts.append(g_)
    for wx in (-3, -1, 1.6, 3.2):
        for wz in (1.5, 4.0):
            if wx == -1 and wz == 1.5: continue
            parts.append(box('win', (wx, -D / 2 - 0.03, wz), (1.0, 0.05, 1.4), win))
    parts.append(box('door', (-1, -D / 2 - 0.03, 1.1), (1.0, 0.06, 2.2), plain('hdoor', (0.08, 0.12, 0.22), 0.4)))
    # porch
    parts.append(box('porch', (0, -D / 2 - 1.2, 0.25), (W, 2.4, 0.5), white))
    parts.append(box('proof', (0, -D / 2 - 1.3, 2.9), (W + 0.3, 2.7, 0.12), roofm))
    for px in (-4.2, -1.4, 1.4, 4.2): parts.append(box('col', (px, -D / 2 - 2.3, 1.6), (0.16, 0.16, 2.6), white))
    for o in parts: o.parent = root
    root.location = loc; root.rotation_euler = (0, 0, yaw); return root


def build(hdri_rot=0.0, grass=True, house=True, grass_n=9000, keep_out=(), barn_loc=(-4.0, 21.0, 0), barn_yaw=0.0, fence_y=7.0, area=(-9, 14, -6, 12)):
    world_hdri(hdri_rot)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); bpy.context.scene.collection.objects.link(sun)
    sun.data.energy = 2.6; sun.data.angle = math.radians(2.5); sun.data.color = (1.0, 0.95, 0.88); sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
    g = ground(); b = barn(barn_loc, barn_yaw); f = fence(fence_y) if fence_y is not None else None
    h = farmhouse() if house else None
    gr = grass_scatter(grass_n, area=area, keep_out=keep_out) if grass else None
    return dict(ground=g, barn=b, fence=f, house=h, grass=gr, sun=sun)
