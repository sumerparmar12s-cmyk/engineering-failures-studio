"""Generic old utility tractor, modelled from primitives (no brand). Faces +Y, rear axle at origin.
build(PH) -> dict(root=, rear=[wheel roots L,R], front=[...], body=root)"""
import bpy, bmesh, math
from mathutils import Vector, Matrix

RR, RW = 0.72, 0.40      # rear tyre radius / width
FR, FW = 0.37, 0.18      # front tyre
WB = 2.05                # wheelbase
TRACK = 1.45             # rear track (centre to centre)


def pbr_box(name, folder, scale=1.0, tint=None, disp=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; out = t.nodes['Material Output']
    tc = t.nodes.new('ShaderNodeTexCoord'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale,) * 3
    t.links.new(tc.outputs['Object'], mp.inputs[0])
    def img(fn, cs):
        n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(f'{folder}/{fn}', check_existing=True); n.image.colorspace_settings.name = cs
        n.projection = 'BOX'; n.projection_blend = 0.3; t.links.new(mp.outputs[0], n.inputs[0]); return n
    col = img('Diffuse.jpg', 'sRGB').outputs[0]
    if tint:
        mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
        t.links.new(col, mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); col = mx.outputs[2]
    t.links.new(col, b.inputs['Base Color'])
    t.links.new(img('Rough.jpg', 'Non-Color').outputs[0], b.inputs['Roughness'])
    nm = t.nodes.new('ShaderNodeNormalMap'); t.links.new(img('nor_gl.jpg', 'Non-Color').outputs[0], nm.inputs[1]); t.links.new(nm.outputs[0], b.inputs['Normal'])
    b.inputs['Metallic'].default_value = 0.35
    return m


def dirty_paint(name, col):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    tc = t.nodes.new('ShaderNodeTexCoord'); nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 14; nz.inputs['Detail'].default_value = 10
    t.links.new(tc.outputs['Object'], nz.inputs[0])
    ramp = t.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.5; ramp.color_ramp.elements[1].position = 0.62; t.links.new(nz.outputs[0], ramp.inputs[0])
    mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; t.links.new(ramp.outputs[0], mx.inputs['Factor'])
    mx.inputs[6].default_value = (*col, 1); mx.inputs[7].default_value = (0.13, 0.085, 0.05, 1); t.links.new(mx.outputs[2], b.inputs['Base Color'])
    rm = t.nodes.new('ShaderNodeMapRange'); rm.inputs[3].default_value = 0.4; rm.inputs[4].default_value = 0.9; t.links.new(ramp.outputs[0], rm.inputs[0]); t.links.new(rm.outputs[0], b.inputs['Roughness'])
    return m


def flat(name, col, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m


def muddy_rubber():
    """dark rubber with caked mud, more mud towards the tread"""
    m = bpy.data.materials.new('rubber'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    tc = t.nodes.new('ShaderNodeTexCoord'); nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 7; nz.inputs['Detail'].default_value = 8
    t.links.new(tc.outputs['Object'], nz.inputs[0])
    ramp = t.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.48; ramp.color_ramp.elements[1].position = 0.56
    t.links.new(nz.outputs[0], ramp.inputs[0])
    mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; t.links.new(ramp.outputs[0], mx.inputs['Factor'])
    mx.inputs[6].default_value = (0.022, 0.021, 0.02, 1); mx.inputs[7].default_value = (0.16, 0.105, 0.065, 1)
    t.links.new(mx.outputs[2], b.inputs['Base Color'])
    rm = t.nodes.new('ShaderNodeMapRange'); rm.inputs[3].default_value = 0.62; rm.inputs[4].default_value = 0.95
    t.links.new(ramp.outputs[0], rm.inputs[0]); t.links.new(rm.outputs[0], b.inputs['Roughness'])
    bump = t.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.6; t.links.new(nz.outputs[0], bump.inputs['Height'])
    t.links.new(bump.outputs[0], b.inputs['Normal'])
    return m


def obj_from_bm(name, bm, mat=None, smooth=True):
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    if smooth:
        for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    if mat: me.materials.append(mat)
    return ob


def tyre(name, R, W, lugs, mat, lug_h=0.06, chevron=True):
    """tyre with axis along X, centred at origin"""
    bm = bmesh.new()
    # carcass: torus-ish ring = revolve a rounded profile around X
    prof = []
    n = 14
    for i in range(n + 1):
        a = math.pi * i / n                      # half-round shoulders
        y = -W / 2 + (W / 2) * (1 - math.cos(a)) if False else -W / 2 * math.cos(a)
        r = (R - lug_h) - 0.07 + 0.07 * min(1.0, 2.2 * math.sin(a)) ** 0.5
        prof.append((y, r))
    prof = [(-W / 2 * 0.80, R * 0.56), (-W / 2 * 0.98, R * 0.70)] + prof + [(W / 2 * 0.98, R * 0.70), (W / 2 * 0.80, R * 0.56)]
    seg = 64; rings = []
    for k in range(seg):
        th = 2 * math.pi * k / seg; rings.append([bm.verts.new((y, r * math.cos(th), r * math.sin(th))) for y, r in prof])
    for k in range(seg):
        a, b2 = rings[k], rings[(k + 1) % seg]
        for i in range(len(prof) - 1): bm.faces.new((a[i], a[i + 1], b2[i + 1], b2[i]))
    # lugs
    rb = R - lug_h - 0.005
    for side in (-1, 1) if chevron else (0,):
        for k in range(lugs):
            th = 2 * math.pi * (k + (0.5 if side > 0 else 0)) / lugs
            ln = W * (0.5 if chevron else 0.85); wd = 0.055 if chevron else 0.035
            ang = math.radians(35) * side if chevron else 0
            res = bmesh.ops.create_cube(bm, size=1.0)
            vs = res['verts']
            S = Matrix.Diagonal((ln, wd, lug_h + 0.01, 1))
            Rl = Matrix.Rotation(ang, 4, 'Z')
            T = Matrix.Translation((side * W * 0.22 if chevron else 0, 0, rb + lug_h / 2))
            Rx = Matrix.Rotation(th, 4, 'X')
            bmesh.ops.transform(bm, matrix=Rx @ T @ Rl @ S, verts=vs)
    ob = obj_from_bm(name, bm, mat)
    bev = ob.modifiers.new('bev', 'BEVEL'); bev.width = 0.008; bev.segments = 2; bev.limit_method = 'ANGLE'
    return ob


def disc_rim(name, R, W, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=R, depth=W * 0.22, rotation=(0, math.pi / 2, 0))
    rim = bpy.context.object; rim.name = name; rim.data.materials.append(mat)
    for sd in (-1, 1):
        bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=0.025, location=(sd * W * 0.38, 0, 0), rotation=(0, math.pi / 2, 0))
        lip = bpy.context.object; lip.data.materials.append(mat); lip.parent = rim; lip.matrix_parent_inverse = rim.matrix_world.inverted()
        for p in lip.data.polygons: p.use_smooth = True
    bev = rim.modifiers.new('bev', 'BEVEL'); bev.width = 0.015; bev.segments = 3
    # hub + bolts
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=R * 0.32, depth=W * 0.9, rotation=(0, math.pi / 2, 0)); hub = bpy.context.object; hub.data.materials.append(mat)
    hub.parent = rim; hub.matrix_parent_inverse = rim.matrix_world.inverted()
    for k in range(8):
        a = 2 * math.pi * k / 8
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.018, depth=W * 0.95, location=(0, R * 0.22 * math.cos(a), R * 0.22 * math.sin(a)), rotation=(0, math.pi / 2, 0))
        bpy.context.object.data.materials.append(mat); bpy.context.object.parent = rim; bpy.context.object.matrix_parent_inverse = rim.matrix_world.inverted()
    return rim


def box(name, size, loc, mat, bevel=0.03, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 3
    for p in o.data.polygons: p.use_smooth = True
    o.data.materials.append(mat); return o


def cyl(name, r, d, loc, mat, rot=(0, 0, 0), v=32):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    for p in o.data.polygons: p.use_smooth = True
    o.modifiers.new('ws', 'WEIGHTED_NORMAL') if False else None
    o.data.materials.append(mat); return o


def fender(name, R, W, x, mat):
    """quarter-to-half arch over a rear wheel"""
    bm = bmesh.new(); seg = 24; r0 = R + 0.06; t = 0.02
    vs = []
    for i in range(seg + 1):
        a = math.radians(-15 + 150 * i / seg)            # from slightly behind to front
        c, s = math.cos(a), math.sin(a)
        vs.append([bm.verts.new((x + dx, -r0 * c, RR + r0 * s)) for dx in (-W / 2 - 0.04, W / 2 + 0.04)])
    for i in range(seg): bm.faces.new((vs[i][0], vs[i][1], vs[i + 1][1], vs[i + 1][0]))
    ob = obj_from_bm(name, bm, mat)
    so = ob.modifiers.new('sol', 'SOLIDIFY'); so.thickness = t
    b = ob.modifiers.new('bev', 'BEVEL'); b.width = 0.006; b.segments = 2
    return ob


def build(PH):
    paint = pbr_box('paint', f'{PH}/tex/green_metal_rust', 1.2)
    dark = pbr_box('dark', f'{PH}/tex/metal_plate', 1.5, tint=(0.12, 0.12, 0.11))
    rimm = dirty_paint('rimpaint', (0.42, 0.05, 0.03))
    steel = flat('steel', (0.35, 0.34, 0.33), 0.35, 1.0)
    black = flat('black', (0.02, 0.02, 0.02), 0.6)
    seatm = flat('seat', (0.03, 0.03, 0.03), 0.45)
    glass = flat('glass', (0.9, 0.85, 0.7), 0.05)
    glass.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.0
    rub = muddy_rubber()

    root = bpy.data.objects.new('tractor', None); bpy.context.scene.collection.objects.link(root)
    parts = []
    rear, front = [], []
    for sd in (-1, 1):
        w = bpy.data.objects.new(f'rearwheel{sd}', None); bpy.context.scene.collection.objects.link(w)
        w.location = (sd * TRACK / 2, 0, RR); w.parent = root
        t = tyre(f'reartyre{sd}', RR, RW, 22, rub); t.parent = w
        r = disc_rim(f'rearrim{sd}', RR * 0.54, RW * 0.8, rimm); r.parent = w
        rear.append(w)
        f = bpy.data.objects.new(f'frontwheel{sd}', None); bpy.context.scene.collection.objects.link(f)
        f.location = (sd * 0.62, WB, FR); f.parent = root
        t = tyre(f'fronttyre{sd}', FR, FW, 40, rub, lug_h=0.02, chevron=False); t.parent = f
        r = disc_rim(f'frontrim{sd}', FR * 0.5, FW * 0.8, rimm); r.parent = f
        front.append(f)
        parts.append(fender(f'fender{sd}', RR, RW, sd * TRACK / 2, paint))
        # rear axle trumpet
        parts.append(cyl(f'axle{sd}', 0.07, TRACK / 2 - 0.15, (sd * (TRACK / 4 + 0.05), 0, RR), dark, rot=(0, math.pi / 2, 0)))
        # footplate
        parts.append(box(f'step{sd}', (0.26, 0.55, 0.03), (sd * 0.42, 0.55, 0.52), dark, 0.01))
        # headlight
        parts.append(cyl(f'lamp{sd}', 0.07, 0.08, (sd * 0.33, WB + 0.43, 1.05), steel, rot=(math.pi / 2, 0, 0)))
        parts.append(cyl(f'lens{sd}', 0.058, 0.01, (sd * 0.33, WB + 0.475, 1.05), glass, rot=(math.pi / 2, 0, 0)))
    # transmission / rear housing
    parts.append(box('diff', (0.62, 0.7, 0.6), (0, 0.05, RR + 0.02), dark, 0.06))
    # engine + hood
    parts.append(box('engine', (0.5, 1.5, 0.45), (0, 1.25, 0.75), dark, 0.04))
    parts.append(box('hood', (0.62, 1.75, 0.42), (0, 1.38, 1.13), paint, 0.07))
    parts.append(box('grille', (0.6, 0.08, 0.62), (0, 2.27, 0.98), paint, 0.05))
    for k in range(9):
        parts.append(box(f'slat{k}', (0.5, 0.02, 0.022), (0, 2.315, 0.74 + 0.055 * k), black, 0.004))
    parts.append(box('dash', (0.6, 0.12, 0.52), (0, 0.48, 1.12), paint, 0.04))
    # front axle beam
    parts.append(box('faxle', (1.24, 0.14, 0.12), (0, WB, FR + 0.05), dark, 0.02))
    # seat
    parts.append(cyl('seatpost', 0.04, 0.4, (0, -0.25, 1.15), steel))
    parts.append(box('seat', (0.46, 0.42, 0.08), (0, -0.28, 1.38), seatm, 0.04))
    parts.append(box('seatback', (0.46, 0.06, 0.32), (0, -0.5, 1.55), seatm, 0.03, rot=(math.radians(-12), 0, 0)))
    # steering
    parts.append(cyl('column', 0.025, 0.75, (0, 0.28, 1.42), steel, rot=(math.radians(-40), 0, 0)))
    bpy.ops.mesh.primitive_torus_add(major_radius=0.2, minor_radius=0.017, location=(0, 0.05, 1.7), rotation=(math.radians(-40), 0, 0))
    sw = bpy.context.object; sw.data.materials.append(black); parts.append(sw)
    # exhaust
    parts.append(cyl('exhaust', 0.04, 0.9, (0.22, 1.9, 1.62), black))
    parts.append(cyl('exhaust_cap', 0.05, 0.05, (0.22, 1.9, 2.07), black))
    # tow hitch at the front (rope point) and rear drawbar
    bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.015, location=(0, WB + 0.12, FR + 0.05), rotation=(0, math.pi / 2, 0))
    hk = bpy.context.object; hk.name = 'hook'; hk.data.materials.append(steel); parts.append(hk)
    parts.append(box('drawbar', (0.12, 0.5, 0.05), (0, -0.55, 0.45), dark, 0.01))
    for p in parts:
        p.parent = root
    return dict(root=root, rear=rear, front=front, hook=hk)
