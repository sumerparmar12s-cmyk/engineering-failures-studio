"""Crash at Crush (1896) props, all procedural and original: 4-4-0 steam locomotive with tender (parts kept as separate
objects so they can fly off when the boiler bursts), wooden boxcars, track, iron debris, circus tent, lemonade stand,
wooden jail, well, depot sign, grandstand, photographer's tripod camera, telegraph poles."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise
import lib

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def mat(name, col, rough=0.4, metal=0.0, coat=0.0, emit=0.0):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if coat: b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.1
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    m.use_fake_user = True
    return m


def link(o, parent=None):
    if o.name not in bpy.context.scene.collection.objects: bpy.context.scene.collection.objects.link(o)
    if parent is not None: o.parent = parent
    return o


def empty(name, loc=(0, 0, 0), rot=0.0):
    e = bpy.data.objects.new(name, None); link(e); e.location = loc; e.rotation_euler = (0, 0, rot); return e


def smooth(o):
    for p in o.data.polygons: p.use_smooth = True
    return o


def cyl(name, r, depth, loc, axis='X', m=None, verts=32, parent=None, sm=True, r2=None):
    if r2 is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth)
    else:
        bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r, radius2=r2, depth=depth)
    o = bpy.context.object; o.name = name
    if axis == 'X': o.rotation_euler = (0, math.pi / 2, 0)
    elif axis == 'Y': o.rotation_euler = (math.pi / 2, 0, 0)
    bpy.ops.object.transform_apply(rotation=True)
    o.location = loc
    if m: o.data.materials.append(m)
    if sm:
        for p in o.data.polygons: p.use_smooth = abs(p.normal.dot({'X': X, 'Y': Y, 'Z': Z}[axis])) < 0.5
    if parent is not None: o.parent = parent
    return o


def bx(name, x0, x1, y0, y1, z0, z1, m=None, parent=None, bevel=0.0):
    o = lib.box(name, x0, x1, y0, y1, z0, z1, m, bevel)
    if parent is not None: o.parent = parent
    return o


def lathe(name, prof, loc, m=None, parent=None, segs=36):
    """revolve (r, z) profile around local Z"""
    me = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, me); link(o, parent); o.location = loc
    bm = bmesh.new(); rings = []
    for r, z in prof:
        rings.append([bm.verts.new((r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), z)) for k in range(segs)])
    for a, b in zip(rings, rings[1:]):
        for k in range(segs): bm.faces.new([a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]])
    bm.to_mesh(me); bm.free(); smooth(o)
    if m: o.data.materials.append(m)
    return o


def bar(name, p0, p1, t, m, parent=None):
    d = p1 - p0; o = bx(name, -t / 2, t / 2, -t / 2, t / 2, 0, d.length, m, parent)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Z.rotation_difference(d.normalized()); o.location = p0; return o


def text(name, s, size, loc, rot, m, parent=None, extrude=0.004, align='CENTER'):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = s; cu.size = size; cu.extrude = extrude; cu.align_x = align; cu.align_y = 'CENTER'
    f = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
    try: cu.font = bpy.data.fonts.load(f, check_existing=True)
    except Exception: pass
    o = bpy.data.objects.new(name, cu); link(o, parent); o.location = loc; o.rotation_euler = rot; o.data.materials.append(m); return o


# ---------------------------------------------------------------- shared materials
M = {}


def mats():
    if M: return M
    M['black'] = mat('ironblack', (0.035, 0.035, 0.038), 0.45, 0.6)
    M['brass'] = mat('brass', (0.85, 0.6, 0.22), 0.22, 1.0)
    M['steel'] = mat('steel', (0.55, 0.56, 0.58), 0.3, 1.0)
    M['rust'] = mat('rustiron', (0.22, 0.14, 0.09), 0.8, 0.3)
    M['wood'] = lib.pbr('boxwood', 'wood_planks', 1.2, tint=(1.05, 0.78, 0.5))
    M['tie'] = lib.pbr('tie', 'wood_planks_dirt', 1.5, tint=(0.75, 0.62, 0.5))
    M['glass'] = mat('lampglass', (1.0, 0.95, 0.75), 0.05, emit=0.6)
    M['white'] = mat('whitepaint', (0.92, 0.9, 0.85), 0.5)
    M['cream'] = mat('cream', (0.93, 0.85, 0.62), 0.55)
    return M


# ---------------------------------------------------------------- wheels
def ring(name, r_out, r_in, w, m, parent, verts=48):
    """open ring (tyre / rim) around local Y"""
    me = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, me); link(o, parent)
    bm = bmesh.new(); L = []
    for r, y in ((r_out, -w / 2), (r_out, w / 2), (r_in, w / 2), (r_in, -w / 2)):
        L.append([bm.verts.new((r * math.cos(2 * math.pi * k / verts), y, r * math.sin(2 * math.pi * k / verts))) for k in range(verts)])
    for i in range(4):
        a_, b_ = L[i], L[(i + 1) % 4]
        for k in range(verts): bm.faces.new([a_[k], a_[(k + 1) % verts], b_[(k + 1) % verts], b_[k]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free(); smooth(o)
    o.data.materials.append(m); return o


def spoked_wheel(name, r, loc, parent, m, w=0.13, spokes=14, counter=True):
    """locomotive driving wheel: steel tyre + painted rim, hub, spokes, crescent counterweight; axis = local Y"""
    o = empty(name, loc); o.parent = parent
    mm = mats()
    ring(name + '_tyre', r, r * 0.9, w, mm['steel'], o)
    ring(name + '_rim', r * 0.9, r * 0.82, w * 0.8, m, o)
    cyl(name + '_hub', r * 0.17, w * 1.3, (0, 0, 0), 'Y', m, 24, o)
    cyl(name + '_cap', r * 0.08, w * 1.5, (0, 0, 0), 'Y', mm['steel'], 16, o)
    for k in range(spokes):
        a = 2 * math.pi * k / spokes
        sp = bx(name + f'_sp{k}', -0.028, 0.028, -w * 0.22, w * 0.22, r * 0.15, r * 0.86, m, o)
        sp.rotation_euler = (0, a, 0)
    if counter:
        me = bpy.data.meshes.new(name + '_cw'); c = bpy.data.objects.new(name + '_cw', me); link(c, o)
        bm = bmesh.new(); n = 16; pts = []
        for k in range(n + 1):
            a = math.radians(-55 + 110 * k / n); pts.append((r * 0.84 * math.sin(a), r * 0.84 * math.cos(a)))
        for k in range(n, -1, -1):
            a = math.radians(-40 + 80 * k / n); pts.append((r * 0.5 * math.sin(a), r * 0.5 * math.cos(a) + r * 0.05))
        vs = [bm.verts.new((x, -w * 0.18, z)) for x, z in pts]; bm.faces.new(vs)
        bm.to_mesh(me); bm.free(); c.modifiers.new('s', 'SOLIDIFY').thickness = w * 0.36; c.data.materials.append(m)
    return o


def plain_wheel(name, r, loc, parent, w=0.12):
    mm = mats(); o = empty(name, loc); o.parent = parent
    cyl(name + '_t', r, w, (0, 0, 0), 'Y', mm['black'], 32, o)
    cyl(name + '_h', r * 0.25, w * 1.4, (0, 0, 0), 'Y', mm['steel'], 16, o)
    for k in range(6):
        sp = bx(name + f'_s{k}', -0.02, 0.02, -w * 0.6, -w * 0.5, r * 0.25, r * 0.85, mm['steel'], o); sp.rotation_euler = (0, math.pi * k / 3, 0)
    return o


# ---------------------------------------------------------------- locomotive
def loco(name, paint, trim, number, loc=(0, 0, 0), yaw=0.0):
    """4-4-0 American-type, front toward local +X. Returns dict with root, wheels, rods, loose (parts that fly off on the
    boiler burst), front (smokebox group that crumples), cab, tender."""
    mm = mats()
    P = mat(name + '_paint', paint, 0.32, 0.0, coat=0.6)
    T = mat(name + '_trim', trim, 0.35, 0.0, coat=0.4)
    root = empty(name, loc, yaw)
    body = empty(name + '_body', (0, 0, 0)); body.parent = root          # pitches up on impact
    D = {'root': root, 'body': body, 'wheels': [], 'loose': [], 'paint': P, 'trim': T}
    BZ = 2.3; BR = 0.72
    # frame + running boards
    bx(name + '_frame', -3.6, 4.3, -0.42, 0.42, 0.75, 1.15, mm['black'], body)
    bx(name + '_runL', -1.9, 3.3, 0.85, 1.32, 1.42, 1.48, mm['black'], body); bx(name + '_runR', -1.9, 3.3, -1.32, -0.85, 1.42, 1.48, mm['black'], body)
    bx(name + '_beam', 4.25, 4.45, -1.35, 1.35, 0.85, 1.3, T, body)                                 # buffer beam
    # boiler (painted) with brass bands, firebox, smokebox (black)
    b = cyl(name + '_boiler', BR, 5.2, (0.65, 0, BZ), 'X', P, 48, body); D['boiler'] = b
    for xb in (-1.6, -0.3, 1.0, 2.2):
        cyl(name + f'_band{xb}', BR + 0.012, 0.06, (xb, 0, BZ), 'X', mm['brass'], 48, body)
    bx(name + '_firebox', -2.2, -1.75, -0.8, 0.8, 1.2, 2.75, P, body)
    sbx = empty(name + '_front', (3.25, 0, BZ)); sbx.parent = body; D['front'] = sbx
    cyl(name + '_smokebox', BR + 0.04, 1.2, (0.55, 0, 0), 'X', mm['black'], 48, sbx)
    door = cyl(name + '_door', BR - 0.05, 0.08, (1.18, 0, 0), 'X', mm['black'], 48, sbx)
    cyl(name + '_ring', BR + 0.02, 0.04, (1.16, 0, 0), 'X', mm['brass'], 48, sbx)
    text(name + '_nplate', number, 0.26, (1.235, 0, 0.0), (math.pi / 2, 0, math.pi / 2), T, sbx, 0.01)
    # cylinders + saddle
    for sg in (-1, 1):
        cyl(name + f'_cyl{sg}', 0.32, 1.0, (0.35, sg * 1.02, -1.08), 'X', P, 32, sbx)
        cyl(name + f'_cylc{sg}', 0.34, 0.08, (0.85, sg * 1.02, -1.08), 'X', mm['brass'], 32, sbx)
    bx(name + '_saddle', -0.15, 0.95, -0.7, 0.7, -1.4, -0.55, mm['black'], sbx)
    # pilot (cowcatcher): slats in a wedge, trim colour
    pil = empty(name + '_pilot', (1.2, 0, -1.25)); pil.parent = sbx
    for k in range(11):
        y = -1.15 + k * 2.3 / 10
        p0 = Vector((0.0, y, 0.0)); p1 = Vector((0.15 + 1.05 * (1 - abs(y) / 1.2), y * 0.96, -0.85))
        bar(name + f'_pl{k}', p0, p1, 0.045, T, pil)
    for sg in (-1, 1): bar(name + f'_ple{sg}', Vector((0.15, sg * 1.15, -0.85)), Vector((1.2, 0, -0.85)), 0.05, T, pil)
    bx(name + '_pltop', -0.1, 0.25, -1.2, 1.2, 0.0, 0.12, T, pil)
    # stack (balloon / funnel), headlamp, domes, bell, whistle: these fly off on the burst
    stk = lathe(name + '_stack', [(0.24, 0.0), (0.24, 0.6), (0.3, 0.85), (0.55, 1.25), (0.6, 1.45), (0.62, 1.55), (0.5, 1.6), (0.0, 1.62)],
                (3.85, 0, BZ + BR - 0.1), mm['black'], body)
    lathe(name + '_stkb', [(0.27, 0.0), (0.27, 0.12)], (0, 0, 0.55), mm['brass'], stk)
    D['loose'].append(stk)
    lamp = bx(name + '_lamp', -0.32, 0.32, -0.27, 0.27, 0.0, 0.62, T, body, bevel=0.02); lamp.location = (4.05, 0, BZ + BR + 0.08)
    bx(name + '_lampg', 0.31, 0.34, -0.2, 0.2, 0.12, 0.5, mm['glass'], lamp)
    bx(name + '_lamproof', -0.36, 0.36, -0.31, 0.31, 0.62, 0.7, mm['black'], lamp)
    text(name + '_lampn', number, 0.17, (0, 0.275, 0.32), (math.pi / 2, 0, math.pi), mm['white'], lamp, 0.003)
    text(name + '_lampn2', number, 0.17, (0, -0.275, 0.32), (math.pi / 2, 0, 0), mm['white'], lamp, 0.003)
    D['loose'].append(lamp)
    for xd, h in ((1.0, 0.62), (2.35, 0.5)):
        d = lathe(name + f'_dome{xd}', [(0.4, -0.1), (0.38, 0.2), (0.36, h - 0.1), (0.28, h + 0.02), (0.12, h + 0.08), (0.0, h + 0.1)],
                  (xd, 0, BZ + BR - 0.12), mm['brass'], body)
        D['loose'].append(d)
    bell = lathe(name + '_bell', [(0.2, 0), (0.17, 0.05), (0.13, 0.2), (0.07, 0.3), (0.0, 0.32)], (1.7, 0, BZ + BR + 0.2), mm['brass'], body)
    bx(name + '_bellyoke', -0.03, 0.03, -0.22, 0.22, -0.22, 0.25, mm['black'], bell); D['loose'].append(bell)
    wh = lathe(name + '_whistle', [(0.05, 0), (0.06, 0.3), (0.0, 0.34)], (-1.5, 0, BZ + BR + 0.05), mm['brass'], body); D['loose'].append(wh)
    # handrails
    for sg in (-1, 1):
        cyl(name + f'_hr{sg}', 0.018, 5.0, (1.0, sg * (BR + 0.12), BZ + 0.25), 'X', mm['brass'], 8, body)
    # cab: wooden, painted, windows, arched roof overhang
    cab = empty(name + '_cab', (-2.9, 0, 0)); cab.parent = body; D['cab'] = cab
    CW = lib.pbr(name + '_cabw', 'wood_planks', 1.6, paint=paint)
    for sg in (-1, 1):
        w = bx(name + f'_cabs{sg}', -0.95, 0.95, sg * 1.38 - 0.04, sg * 1.38 + 0.04, 1.45, 3.55, CW, cab)
        win = bx(name + f'_cwin{sg}', -0.6, 0.45, sg * 1.38 - 0.2, sg * 1.38 + 0.2, 2.45, 3.2, None, None); lib.cut(w, win)
        text(name + f'_cabn{sg}', number, 0.36, (-0.05, sg * 1.43, 1.95), (math.pi / 2, 0, 0 if sg < 0 else math.pi), T, cab, 0.012)
        bx(name + f'_cabtr{sg}', -0.97, 0.97, sg * 1.39 - 0.05, sg * 1.39 + 0.05, 1.42, 1.52, T, cab)
        D['loose'].append(cab.children[-1]) if False else None
    fw = bx(name + '_cabf', 0.9, 0.98, -1.38, 1.38, 1.45, 3.55, CW, cab)
    for sg in (-1, 1):
        wf = bx(name + f'_cfwin{sg}', 0.8, 1.1, sg * 0.95 - 0.25, sg * 0.95 + 0.25, 2.6, 3.2, None, None); lib.cut(fw, wf)
    roof = bpy.data.meshes.new(name + '_roof'); ro = bpy.data.objects.new(name + '_roof', roof); link(ro, cab)
    bm = bmesh.new(); prof = [(y, 3.55 + 0.32 * (1 - (y / 1.65) ** 2)) for y in [i * 3.3 / 16 - 1.65 for i in range(17)]]
    vs = [[bm.verts.new((x, y, z)) for (y, z) in prof] for x in (-1.25, 1.2)]
    for k in range(len(prof) - 1): bm.faces.new([vs[0][k], vs[1][k], vs[1][k + 1], vs[0][k + 1]])
    bm.to_mesh(roof); bm.free(); ro.modifiers.new('s', 'SOLIDIFY').thickness = 0.05; ro.data.materials.append(mm['black']); smooth(ro)
    D['loose'].append(ro); D['roof'] = ro
    # wheels: 4 drivers (spoked, painted centres), 4 pony-truck wheels, rods
    DR = 0.8
    for xw in (-1.15, 1.05):
        for sg in (-1, 1):
            w = spoked_wheel(name + f'_dw{xw}{sg}', DR, (xw, sg * 0.79, DR), root, T, counter=True); D['wheels'].append((w, DR))
    for xw in (3.25, 4.35):
        for sg in (-1, 1):
            w = plain_wheel(name + f'_pw{xw}{sg}', 0.42, (xw, sg * 0.79, 0.42), root); D['wheels'].append((w, 0.42))
    D['rods'] = []
    for sg in (-1, 1):
        rod = bx(name + f'_rod{sg}', -1.15, 1.05, -0.03, 0.03, -0.05, 0.05, mm['steel'], root); rod.location = (0, sg * 0.92, 0)
        D['rods'].append((rod, sg))
    # tender
    ten = empty(name + '_tender', (-7.2, 0, 0)); ten.parent = root; D['tender'] = ten
    bx(name + '_tframe', -3.0, 3.0, -1.3, 1.3, 0.85, 1.15, mm['black'], ten)
    tb = bx(name + '_tbody', -2.9, 2.6, -1.35, 1.35, 1.15, 2.6, P, ten, bevel=0.03)
    bx(name + '_ttrim', -2.92, 2.62, -1.37, 1.37, 2.55, 2.68, T, ten)
    bx(name + '_ttrimb', -2.92, 2.62, -1.37, 1.37, 1.13, 1.22, T, ten)
    text(name + '_tn1', number, 0.6, (-0.2, -1.36, 1.85), (math.pi / 2, 0, 0), T, ten, 0.012)
    text(name + '_tn2', number, 0.6, (-0.2, 1.36, 1.85), (math.pi / 2, 0, math.pi), T, ten, 0.012)
    WOOD = lib.pbr(name + '_logs', 'bark_brown_02', 2.0)
    for k in range(10):
        lg = cyl(name + f'_log{k}', random.uniform(0.09, 0.14), 1.6, (random.uniform(0.6, 2.3), random.uniform(-1.0, 1.0), 2.7 + random.uniform(0, 0.15)),
                 'Y', WOOD, 12, ten); lg.rotation_euler.z = random.uniform(-0.4, 0.4)
    for xw in (-2.2, -1.2, 1.2, 2.2):
        for sg in (-1, 1):
            w = plain_wheel(name + f'_tw{xw}{sg}', 0.45, (xw - 7.2, sg * 0.79, 0.45), root); D['wheels'].append((w, 0.45))
    for xt in (-1.7, 1.7):
        bx(name + f'_tbol{xt}', xt - 0.75, xt + 0.75, -1.0, 1.0, 0.5, 0.75, mm['black'], ten)
    return D


def boxcar(name, col, loc, yaw=0.0, label='KATY'):
    mm = mats(); root = empty(name, loc, yaw)
    W = lib.pbr(name + '_w', 'weathered_plank_siding', 1.4, paint=col)
    body = bx(name + '_b', -4.6, 4.6, -1.35, 1.35, 1.2, 3.6, W, root)
    bx(name + '_roof', -4.75, 4.75, -1.5, 1.5, 3.6, 3.72, mm['black'], root)
    bx(name + '_walk', -4.8, 4.8, -0.22, 0.22, 3.72, 3.78, M['wood'], root)
    bx(name + '_frm', -4.7, 4.7, -1.38, 1.38, 1.05, 1.22, mm['black'], root)
    for sg in (-1, 1):
        bx(name + f'_door{sg}', -0.8, 0.8, sg * 1.36 - 0.03, sg * 1.36 + 0.03, 1.3, 3.3, W, root)
        for xr in (-4.5, -0.85, 0.85, 4.5):
            bx(name + f'_rib{sg}{xr}', xr - 0.05, xr + 0.05, sg * 1.37 - 0.03, sg * 1.37 + 0.03, 1.2, 3.6, mm['black'], root)
        text(name + f'_lb{sg}', label, 0.45, (-2.6, sg * 1.39, 2.6), (math.pi / 2, 0, 0 if sg < 0 else math.pi), M['white'], root, 0.005)
    for xt in (-3.3, 3.3):
        bx(name + f'_bol{xt}', xt - 0.8, xt + 0.8, -1.0, 1.0, 0.55, 1.05, mm['black'], root)
        for dx in (-0.6, 0.6):
            for sg in (-1, 1): plain_wheel(name + f'_w{xt}{dx}{sg}', 0.42, (xt + dx, sg * 0.79, 0.42), root)
    for xe in (-4.85, 4.85):
        bx(name + f'_cpl{xe}', xe - 0.15, xe + 0.15, -0.12, 0.12, 0.85, 1.05, mm['black'], root)
    return root


def track(name, x0, x1, y=0.0, z=0.0):
    mm = mats(); o = empty(name, (0, y, z))
    BAL = lib.pbr(name + '_bal', 'gravel', 0.9, tint=(1.05, 0.95, 0.85))
    me = bpy.data.meshes.new(name + '_ballast'); bo = bpy.data.objects.new(name + '_ballast', me); link(bo, o)
    bm = bmesh.new(); prof = [(-2.6, -0.02), (-1.6, 0.28), (1.6, 0.28), (2.6, -0.02)]
    vs = [[bm.verts.new((x, yy, zz)) for (yy, zz) in prof] for x in (x0, x1)]
    for k in range(3): bm.faces.new([vs[0][k], vs[1][k], vs[1][k + 1], vs[0][k + 1]])
    bm.to_mesh(me); bm.free(); bo.data.materials.append(BAL)
    # ties: one mesh
    me = bpy.data.meshes.new(name + '_ties'); to = bpy.data.objects.new(name + '_ties', me); link(to, o)
    bm = bmesh.new(); x = x0
    while x < x1:
        r = bmesh.ops.create_cube(bm, size=1)['verts']
        for v in r: v.co = Vector((x + v.co.x * 0.22, v.co.y * 2.5, 0.31 + v.co.z * 0.14))
        x += 0.6
    bm.to_mesh(me); bm.free(); to.data.materials.append(M['tie'])
    for sg in (-1, 1):
        r = bx(name + f'_rail{sg}', x0, x1, sg * 0.7175 - 0.035, sg * 0.7175 + 0.035, 0.38, 0.5, mm['steel'], o)
    return o


# ---------------------------------------------------------------- debris
def iron_piece(name, size, seed, m):
    """bent torn iron plate"""
    random.seed(seed)
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=6, y_subdivisions=6, size=1); o = bpy.context.object; o.name = name
    for v in o.data.vertices:
        v.co.x *= size * random.uniform(0.7, 1.3); v.co.y *= size * random.uniform(0.5, 1.0)
        v.co.z = size * 0.35 * (v.co.x * v.co.x * 3) + size * 0.06 * noise.noise(v.co * 7 + Vector((seed, 0, 0)))
    o.modifiers.new('s', 'SOLIDIFY').thickness = 0.02 + size * 0.03
    o.data.materials.append(m); smooth(o); return o


def half_wheel(name, r, m, steel):
    o = empty(name)
    spoked = spoked_wheel(name + '_w', r, (0, 0, 0), o, m, counter=False)
    # cut away the lower half with a box cutter on each mesh
    for ch in list(spoked.children):
        if ch.type != 'MESH': continue
        cu = bx(name + '_cut' + ch.name, -2, 2, -1, 1, -2, 0.0); cu.parent = spoked
        md = ch.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = cu; md.solver = 'FAST'; cu.hide_render = True; cu.hide_viewport = True
    return o


def plank(name, size, seed, m):
    random.seed(seed)
    o = bx(name, -size, size, -0.09, 0.09, -0.02, 0.02, m)
    o.data.vertices[0].co.x -= random.uniform(0, size * 0.4); o.data.vertices[5].co.x += random.uniform(0, size * 0.4)
    return o


def bolt(name, m):
    o = cyl(name, 0.025, 0.12, (0, 0, 0), 'X', m, 8)
    cyl(name + 'h', 0.045, 0.03, (-0.06, 0, 0), 'X', m, 6, o); return o


# ---------------------------------------------------------------- fairground
def tent(name, loc, r=7.0, h=7.5, stripes=16, c1=(0.85, 0.08, 0.06), c2=(0.95, 0.92, 0.85)):
    """striped circus big top: cylinder wall + conical roof, alternating colour panels, pole + flag"""
    root = empty(name, loc)
    m1 = mat(name + '_c1', c1, 0.75); m2 = mat(name + '_c2', c2, 0.75)
    me = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, me); link(o, root)
    bm = bmesh.new(); seg = stripes * 4
    wall = 2.6
    ring = lambda rr, z: [bm.verts.new((rr * math.cos(2 * math.pi * k / seg), rr * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)]
    R0 = ring(r, 0.0); R1 = ring(r, wall); R2 = []
    for j in range(1, 9):
        u = j / 8; zz = wall + 0.35 + (h - wall - 0.35) * (1 - (1 - u) ** 1.6); rr = r * 1.04 * (1 - u) + 0.15 * u
        R2.append(ring(rr, zz))
    rings = [R0, R1] + R2
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            f = bm.faces.new([a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]]); f.material_index = (k // 4) % 2
    # scalloped valance
    bm.to_mesh(me); bm.free(); o.data.materials.append(m1); o.data.materials.append(m2); smooth(o)
    o.modifiers.new('s', 'SOLIDIFY').thickness = 0.03
    cyl(name + '_pole', 0.08, 2.2, (0, 0, h + 1.0), 'Z', mats()['black'], 12, root)
    fl = bx(name + '_flag', 0.0, 0.9, -0.01, 0.01, h + 1.5, h + 2.0, m1, root)
    # door opening (dark)
    bx(name + '_door', r - 0.05, r + 0.02, -1.0, 1.0, 0.0, 2.2, mat('tentdark', (0.12, 0.05, 0.04), 0.9), root)
    return root


def stand_booth(name, loc, yaw, col, sign, signcol=(0.1, 0.1, 0.1)):
    """lemonade stand: counter + posts + striped awning + painted sign"""
    root = empty(name, loc, yaw); W = lib.pbr(name + '_w', 'weathered_plank_siding', 1.6, paint=(0.92, 0.88, 0.78))
    bx(name + '_ctr', -1.3, 1.3, -0.45, 0.45, 0.0, 1.05, W, root)
    bx(name + '_top', -1.38, 1.38, -0.52, 0.52, 1.05, 1.1, M['wood'], root)
    for xx in (-1.25, 1.25):
        for yy in (-0.4, 0.4): bx(name + f'_p{xx}{yy}', xx - 0.04, xx + 0.04, yy - 0.04, yy + 0.04, 1.1, 2.35, M['wood'], root)
    a1 = mat(name + '_a1', col, 0.7); a2 = M['white']
    for k in range(8):
        aw = bx(name + f'_aw{k}', -1.45 + k * 0.3625, -1.45 + (k + 1) * 0.3625, -0.75, 0.6, 2.35, 2.39, a1 if k % 2 == 0 else a2, root)
        aw.rotation_euler.x = math.radians(-12)
    sb = bx(name + '_sign', -1.2, 1.2, -0.48, -0.46, 0.35, 0.85, M['cream'], root)
    text(name + '_st', sign, 0.26, (0, -0.475, 0.6), (math.pi / 2, 0, 0), mat(name + '_sc', signcol, 0.5), root, 0.004)
    # pitcher + glasses
    cyl(name + '_jug', 0.09, 0.24, (-0.4, 0, 1.22), 'Z', mat('lemon', (0.98, 0.88, 0.3), 0.1, coat=1.0), 24, root)
    for k in range(4): cyl(name + f'_gl{k}', 0.035, 0.1, (0.1 + k * 0.15, -0.15, 1.15), 'Z', mat('lemon', (0.98, 0.88, 0.3), 0.1), 12, root)
    return root


def jail(name, loc, yaw=0.0):
    root = empty(name, loc, yaw); W = lib.pbr(name + '_w', 'wood_planks', 1.3, tint=(0.95, 0.75, 0.55))
    b = bx(name + '_b', -1.8, 1.8, -1.5, 1.5, 0.0, 2.6, W, root)
    win = bx(name + '_win', -0.5, 0.5, -1.7, -1.3, 1.3, 2.0, None, None); lib.cut(b, win)
    for k in range(5): cyl(name + f'_bar{k}', 0.02, 0.7, (-0.4 + k * 0.2, -1.5, 1.65), 'Z', mats()['black'], 8, root)
    bx(name + '_roof', -2.0, 2.0, -1.7, 1.7, 2.6, 2.72, mats()['black'], root)
    bx(name + '_door', 0.8, 1.5, -1.53, -1.5, 0.0, 2.0, mat('jaildoor', (0.35, 0.22, 0.12), 0.7), root)
    sb = bx(name + '_sign', -1.0, 0.6, -1.56, -1.52, 2.1, 2.5, M['cream'], root)
    text(name + '_st', 'JAIL', 0.3, (-0.2, -1.565, 2.3), (math.pi / 2, 0, 0), mat('signred', (0.6, 0.05, 0.04), 0.5), root, 0.004)
    return root


def well(name, loc):
    root = empty(name, loc); S = lib.pbr(name + '_s', 'brick_wall_02', 1.0)
    o = cyl(name + '_ring', 0.75, 0.8, (0, 0, 0.4), 'Z', S, 32, root); o.modifiers.new('s', 'SOLIDIFY').thickness = 0.18
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.normal.z > 0.9], context='FACES'); bm.to_mesh(me); bm.free()
    for sg in (-1, 1): bx(name + f'_post{sg}', -0.06, 0.06, sg * 0.8 - 0.06, sg * 0.8 + 0.06, 0.0, 2.0, M['wood'], root)
    r = bx(name + '_roof1', -0.9, 0.9, -1.1, 0.0, 1.95, 2.0, M['wood'], root); r.rotation_euler.x = math.radians(25); r.location = (0, 0, 0.2)
    r = bx(name + '_roof2', -0.9, 0.9, 0.0, 1.1, 1.95, 2.0, M['wood'], root); r.rotation_euler.x = math.radians(-25); r.location = (0, 0, 0.2)
    cyl(name + '_axle', 0.07, 1.6, (0, 0, 1.4), 'Y', M['wood'], 12, root)
    cyl(name + '_bucket', 0.14, 0.22, (0, 0, 0.95), 'Z', mat('bucket', (0.45, 0.3, 0.15), 0.6), 16, root)
    return root


def depot_sign(name, loc, yaw, txt='CRUSH'):
    root = empty(name, loc, yaw)
    for sg in (-1, 1): bx(name + f'_p{sg}', sg * 2.2 - 0.08, sg * 2.2 + 0.08, -0.08, 0.08, 0.0, 3.6, M['wood'], root)
    bx(name + '_b', -2.6, 2.6, -0.06, 0.06, 2.6, 3.5, M['white'], root)
    bx(name + '_f', -2.7, 2.7, -0.08, 0.08, 2.52, 3.58, mats()['black'], root).scale = (1, 1, 1)
    bx(name + '_b2', -2.6, 2.6, -0.1, 0.1, 2.6, 3.5, M['white'], root)
    text(name + '_t', txt, 0.66, (0, -0.105, 3.05), (math.pi / 2, 0, 0), mats()['black'], root, 0.01)
    text(name + '_t2', txt, 0.66, (0, 0.105, 3.05), (math.pi / 2, 0, math.pi), mats()['black'], root, 0.01)
    return root


def grandstand(name, loc, yaw, w=14.0, rows=6, bunting=True):
    root = empty(name, loc, yaw); W = lib.pbr(name + '_w', 'wood_planks', 1.4, tint=(1.0, 0.85, 0.65))
    for r in range(rows):
        bx(name + f'_s{r}', -w / 2, w / 2, r * 0.7, r * 0.7 + 0.7, 0.0, 0.45 + r * 0.45, W, root)
    for xx in [-w / 2 + k * w / 6 for k in range(7)]:
        bx(name + f'_pole{xx}', xx - 0.06, xx + 0.06, rows * 0.7 - 0.1, rows * 0.7, 0.0, 4.6, W, root)
    bx(name + '_roof', -w / 2 - 0.3, w / 2 + 0.3, -0.6, rows * 0.7 + 0.2, 4.6, 4.7, mat('standroof', (0.85, 0.15, 0.1), 0.7), root)
    if bunting:
        cols = [(0.8, 0.06, 0.05), (0.95, 0.95, 0.92), (0.08, 0.2, 0.6)]
        for k in range(int(w / 0.5)):
            x = -w / 2 + k * 0.5 + 0.25
            b = bx(name + f'_bn{k}', x - 0.25, x + 0.25, -0.62, -0.6, 4.1, 4.6, mat(f'bunt{k % 3}', cols[k % 3], 0.7), root)
    return root


def tripod_camera(name, loc, yaw):
    """1890s view camera: wooden box, brass lens, black bellows, on a wooden tripod. Returns (root, head) so the head can fall."""
    root = empty(name, loc, yaw); mm = mats()
    head = empty(name + '_head', (0, 0, 1.35)); head.parent = root
    bx(name + '_box', -0.15, 0.15, -0.14, 0.14, 0.0, 0.3, M['wood'], head)
    bx(name + '_bel', -0.12, 0.12, -0.38, -0.14, 0.03, 0.27, mat('bellows', (0.05, 0.04, 0.035), 0.6), head)
    bx(name + '_std', -0.13, 0.13, -0.42, -0.38, 0.0, 0.3, M['wood'], head)
    cyl(name + '_lens', 0.06, 0.12, (0, -0.48, 0.15), 'Y', mm['brass'], 24, head)
    cyl(name + '_cap', 0.045, 0.02, (0, -0.545, 0.15), 'Y', mm['black'], 24, head)
    legs = []
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        l = cyl(name + f'_leg{k}', 0.02, 1.45, (0, 0, 0), 'Z', M['wood'], 8, root)
        l.location = (0.28 * math.cos(a), 0.28 * math.sin(a), 0.68); l.rotation_euler = (-0.2 * math.sin(a), 0.2 * math.cos(a), 0)
        legs.append(l)
    return root, head, legs


def pole(name, loc, h=7.0):
    root = empty(name, loc); mm = mats()
    cyl(name + '_p', 0.12, h, (0, 0, h / 2), 'Z', lib.pbr(name + '_pw', 'bark_brown_02', 2.0, tint=(0.8, 0.7, 0.6)), 12, root)
    bx(name + '_x', -0.06, 0.06, -0.9, 0.9, h - 0.6, h - 0.48, M['wood'], root)
    for sg in (-0.7, -0.25, 0.25, 0.7): cyl(name + f'_i{sg}', 0.04, 0.12, (0, sg, h - 0.42), 'Z', mat('insul', (0.3, 0.6, 0.5), 0.1, coat=1.0), 10, root)
    return root
