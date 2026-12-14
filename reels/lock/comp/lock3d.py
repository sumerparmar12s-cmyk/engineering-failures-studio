"""Pin-tumbler lock, X-ray "how it works" reel. Self-made Blender scene, EEVEE (raytraced), AgX.
usage:  blender -b --python lock3d.py -- still OUT.png FRAME [RES%]
        blender -b --python lock3d.py -- anim OUTDIR START END [RES%]     (writes OUTDIR/f_####.png)
Units ~cm. Plug axis = X, front face (keyway) at x = -1.7. Timeline (seconds) follows vo/ (work/segments.json)."""
import bpy, bmesh, math, sys, os
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODE = argv[0] if argv else 'still'
FPS = 30; DUR = 30.0; NF = int(DUR * FPS)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT'
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
sc.render.fps = FPS; sc.frame_start, sc.frame_end = 0, NF - 1
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
ee = sc.eevee
ee.taa_render_samples = 64
ee.use_raytracing = True; ee.ray_tracing_method = 'SCREEN'
ee.ray_tracing_options.resolution_scale = '1'; ee.ray_tracing_options.trace_max_roughness = 0.6
ee.ray_tracing_options.use_denoise = True
ee.use_gtao = True; ee.gtao_distance = 0.4; ee.gtao_quality = 0.5
ee.fast_gi_method = 'GLOBAL_ILLUMINATION'; ee.fast_gi_distance = 0.6
ee.use_shadows = True; ee.shadow_ray_count = 3; ee.shadow_step_count = 12; ee.shadow_resolution_scale = 1.0
ee.use_bloom = False if hasattr(ee, 'use_bloom') else None
sc.render.film_transparent = False
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '8'

# ---------------- world: studio HDRI lights the metal, camera sees a clean sky-blue gradient ----------------
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
HDR = f'{R}/hdri/studio.hdr'
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(HDR)
bgl = nt.nodes.new('ShaderNodeBackground'); bgl.inputs[1].default_value = 1.4; nt.links.new(env.outputs[0], bgl.inputs[0])
tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Window'], sep.inputs[0])
ramp = nt.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color = (0.20, 0.47, 0.86, 1); ramp.color_ramp.elements[1].color = (0.60, 0.80, 0.98, 1)
nt.links.new(sep.outputs[1], ramp.inputs[0])
bgc = nt.nodes.new('ShaderNodeBackground'); bgc.inputs[1].default_value = 1.0; nt.links.new(ramp.outputs[0], bgc.inputs[0])
lp = nt.nodes.new('ShaderNodeLightPath'); mix = nt.nodes.new('ShaderNodeMixShader'); wo = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(lp.outputs['Is Camera Ray'], mix.inputs[0]); nt.links.new(bgl.outputs[0], mix.inputs[1]); nt.links.new(bgc.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], wo.inputs[0])
def light(loc, energy, size, col=(1, 1, 1), tgt=(0, 0, 0.6)):
    d = bpy.data.lights.new('L', 'AREA'); d.energy = energy; d.size = size; d.color = col
    o = bpy.data.objects.new('L', d); sc.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
light((-5, -7, 8), 1400, 5)                          # soft key
light((7, 3, 4), 700, 4, (0.75, 0.88, 1.0))          # cool rim from behind
light((0, -6, -4), 250, 6, (1.0, 0.95, 0.9))         # fill from below

# ---------------- materials ----------------
def nodes_of(m): m.use_nodes = True; return m.node_tree.nodes, m.node_tree.links
def brushed(t, l, axis_scale=(1.5, 60, 60), rough=(0.12, 0.28), bump=0.04, scale=1.0):
    """procedural brushed/worn metal: long noise streaks -> roughness + micro bump"""
    n = t.nodes; tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = [s * scale for s in axis_scale]
    l.new(tc.outputs['Object'], mp.inputs[0]); nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6; nz.inputs['Detail'].default_value = 12
    l.new(mp.outputs[0], nz.inputs[0]); cr = n.new('ShaderNodeMapRange'); cr.inputs[3].default_value, cr.inputs[4].default_value = rough
    l.new(nz.outputs['Fac'], cr.inputs[0])
    fine = n.new('ShaderNodeTexNoise'); fine.inputs['Scale'].default_value = 900 * scale; fine.inputs['Detail'].default_value = 4; l.new(tc.outputs['Object'], fine.inputs[0])
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.002
    mx = n.new('ShaderNodeMath'); mx.operation = 'ADD'; l.new(nz.outputs['Fac'], mx.inputs[0]); l.new(fine.outputs['Fac'], mx.inputs[1]); l.new(mx.outputs[0], bp.inputs['Height'])
    return cr.outputs[0], bp.outputs[0]
def metal(name, col, rough=(0.12, 0.28), axis=(1.5, 60, 60), emit_val=False):
    m = bpy.data.materials.new(name); n, l = nodes_of(m); b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = 1.0
    r, bp = brushed(m.node_tree, l, axis, rough); l.new(r, b.inputs['Roughness']); l.new(bp, b.inputs['Normal'])
    if emit_val:   # animated glow (red alert on driver pins)
        b.inputs['Emission Color'].default_value = (1.0, 0.08, 0.04, 1); b.inputs['Emission Strength'].default_value = 0.0
    return m
def glow(name, col, strength):
    m = bpy.data.materials.new(name); n, l = nodes_of(m); b = n['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.35
    b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = strength; return m
def xray_metal(name, col, rim_col, base_alpha):
    """real brass that turns see-through: XRAY value 0 = solid metal, 1 = glass-like shell with a glowing rim"""
    m = bpy.data.materials.new(name); n, l = nodes_of(m); t = m.node_tree; b = n['Principled BSDF']; out = n['Material Output']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Metallic'].default_value = 1.0
    r, bp = brushed(t, l, (1.5, 60, 60), (0.16, 0.32)); l.new(r, b.inputs['Roughness']); l.new(bp, b.inputs['Normal'])
    xv = n.new('ShaderNodeValue'); xv.name = 'XRAY'; xv.outputs[0].default_value = 0.0
    lw = n.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.25
    pw = n.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.0; l.new(lw.outputs['Facing'], pw.inputs[0])
    ax = n.new('ShaderNodeMath'); ax.operation = 'MULTIPLY_ADD'; ax.inputs[1].default_value = 0.55; ax.inputs[2].default_value = base_alpha; l.new(pw.outputs[0], ax.inputs[0])
    am = n.new('ShaderNodeMix'); am.data_type = 'FLOAT'; am.inputs['A'].default_value = 1.0; l.new(xv.outputs[0], am.inputs['Factor']); l.new(ax.outputs[0], am.inputs['B'])
    l.new(am.outputs['Result'], b.inputs['Alpha'])
    em = n.new('ShaderNodeMath'); em.operation = 'MULTIPLY'; l.new(pw.outputs[0], em.inputs[0]); l.new(xv.outputs[0], em.inputs[1])
    em2 = n.new('ShaderNodeMath'); em2.operation = 'MULTIPLY'; em2.inputs[1].default_value = 2.2; l.new(em.outputs[0], em2.inputs[0])
    b.inputs['Emission Color'].default_value = (*rim_col, 1); l.new(em2.outputs[0], b.inputs['Emission Strength'])
    m.surface_render_method = 'BLENDED'; m.use_transparency_overlap = True; m.use_backface_culling = False
    return m
BRASS_X = xray_metal('housing', (0.80, 0.56, 0.26), (0.25, 0.75, 1.0), 0.09)
PLUG_X = xray_metal('plug', (0.86, 0.64, 0.32), (1.0, 0.55, 0.15), 0.10)
KEYPIN = metal('keypin', (0.93, 0.66, 0.30), (0.10, 0.20), (1, 1, 40))
DRIVER = metal('driver', (0.78, 0.80, 0.83), (0.10, 0.22), (1, 1, 40), emit_val=True)
SPRING = metal('spring', (0.82, 0.84, 0.87), (0.15, 0.25), (1, 1, 1))
KEYM = metal('key', (0.90, 0.89, 0.86), (0.30, 0.45), (60, 1.5, 1.5))
YEL = glow('arrow', (1.0, 0.78, 0.05), 4.0)
LINE = glow('line', (1.0, 0.78, 0.05), 0.0)

# ---------------- geometry helpers ----------------
def link(name, me, mat, parent=None):
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); o.data.materials.append(mat)
    if parent: o.parent = parent
    return o
def lathe(name, prof, mat, segs=48, parent=None):
    """revolve (r, z) profile around local Z"""
    bm = bmesh.new(); rings = []
    for r, z in prof:
        ring = [bm.verts.new((r * math.cos(2 * math.pi * i / segs), r * math.sin(2 * math.pi * i / segs), z)) if r > 1e-6 else None for i in range(segs)]
        if r <= 1e-6: c = bm.verts.new((0, 0, z)); ring = [c] * segs
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % segs; vs = [a[i], a[j], b[j], b[i]]; uniq = list(dict.fromkeys(vs))
            if len(uniq) >= 3: bm.faces.new(uniq)
    for ring in (rings[0], rings[-1]):
        if len(set(ring)) > 1: bm.faces.new(ring)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(40)); return link(name, me, mat, parent)
def prim_cyl(name, r, d, mat, loc=(0, 0, 0), rot=(0, 0, 0), v=96):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=d, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.data.materials.append(mat); bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    for p in o.data.polygons: p.use_smooth = True
    o.data.set_sharp_from_angle(angle=math.radians(40)); return o
def prim_box(name, loc, size, mat=None):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.name = name; o.scale = [s / 2 for s in size]
    bpy.ops.object.transform_apply(scale=True)
    if mat: o.data.materials.append(mat)
    return o
def cutter(o):
    o.hide_render = True; o.hide_viewport = True; o.display_type = 'WIRE'; return o
def boolean(o, cut, op='DIFFERENCE'):
    md = o.modifiers.new(cut.name, 'BOOLEAN'); md.operation = op; md.object = cut; md.solver = 'EXACT'; return md
def bevel(o, w, segs=3):
    md = o.modifiers.new('bev', 'BEVEL'); md.width = w; md.segments = segs; md.limit_method = 'ANGLE'; md.harden_normals = False; return md

# ---------------- lock layout ----------------
PX = [-1.0, -0.5, 0.0, 0.5, 1.0]            # pin positions along the plug
CUT = [0.20, -0.06, 0.28, 0.04, -0.12]      # key-pin tip height when the right key is in (= cut depth)
RP, SHEAR, TOP = 0.62, 0.62, 2.15           # plug radius, shear line, chamber top
REST = -0.26                                # key-pin tip with no key (springs push the stacks down)
PEAK = 0.38                                 # top of the key blade between cuts
XT = 1.55                                   # key tip (plug-local x when fully in)
XS = -1.78                                  # key shoulder (stops at the plug face)
DRV = 0.50                                  # driver pin length
INSERT = 3.6                                # travel of the key from "outside" to "in"
# housing: round body + tower, bore for the plug, five pin chambers
hous = prim_cyl('housing', 0.98, 3.3, BRASS_X, loc=(0.05, 0, 0), rot=(0, math.pi / 2, 0))
tower = cutter(prim_box('tower', (0.05, 0, 1.25), (3.3, 1.1, 2.5))); boolean(hous, tower, 'UNION')
bore = cutter(prim_cyl('bore', RP + 0.006, 3.6, BRASS_X, loc=(0, 0, 0), rot=(0, math.pi / 2, 0)))
boolean(hous, bore)
chm = [prim_cyl(f'ch{i}', 0.122, TOP - 0.2, BRASS_X, loc=(px, 0, 0.2 + (TOP - 0.2) / 2), v=48) for i, px in enumerate(PX)]
bpy.ops.object.select_all(action='DESELECT')
for c in chm: c.select_set(True)
bpy.context.view_layer.objects.active = chm[0]; bpy.ops.object.join(); chambers = cutter(chm[0]); boolean(hous, chambers)
bevel(hous, 0.035)
# plug (rotates on a pivot) with keyway and pin holes; key, key pins and cam ride on it
plug_piv = bpy.data.objects.new('plugpiv', None); sc.collection.objects.link(plug_piv)
plug = prim_cyl('plug', RP, 3.45, PLUG_X, loc=(0.0, 0, 0), rot=(0, math.pi / 2, 0)); plug.parent = plug_piv
lip = prim_cyl('lip', RP + 0.09, 0.08, PLUG_X, loc=(-1.76, 0, 0), rot=(0, math.pi / 2, 0)); boolean(plug, lip, 'UNION'); lip.hide_render = True; lip.hide_viewport = True
kw = cutter(prim_box('keyway', (0.0, 0, -0.02), (4.0, 0.17, 0.92))); boolean(plug, kw)
ph = [prim_cyl(f'ph{i}', 0.122, 1.0, PLUG_X, loc=(px, 0, 0.5), v=48) for i, px in enumerate(PX)]
bpy.ops.object.select_all(action='DESELECT')
for c in ph: c.select_set(True)
bpy.context.view_layer.objects.active = ph[0]; bpy.ops.object.join(); cutter(ph[0]); boolean(plug, ph[0])
bevel(plug, 0.02)
cam_lobe = prim_box('cam', (1.86, 0, -0.55), (0.14, 0.5, 0.9), PLUG_X); bevel(cam_lobe, 0.06); cam_lobe.parent = plug_piv
hub = prim_cyl('hub', 0.42, 0.14, PLUG_X, loc=(1.86, 0, 0), rot=(0, math.pi / 2, 0)); hub.parent = plug_piv

# ---------------- key ----------------
def blade_top(x):
    """plug-local key x -> blade top z (V cuts with a flat bottom, ramp at the tip). None = no blade there"""
    if x < XS - 0.02 or x > XT: return None
    z = PEAK
    for px, h in zip(PX, CUT): z = min(z, h + max(0.0, abs(x - px) - 0.035) * 1.15)
    z = min(z, -0.40 + (XT - x) * 1.05)
    return z
key = bpy.data.objects.new('key', None); sc.collection.objects.link(key); key.parent = plug_piv
xs = [XS + i * 0.01 for i in range(int((XT - XS) / 0.01) + 1)]
top = [(x, blade_top(x)) for x in xs]
prof = [(XS - 0.25, -0.40), (XS - 0.25, 0.42)] + top + [(XT, -0.40)]
prof = [p for i, p in enumerate(prof) if i == 0 or (abs(p[0] - prof[i - 1][0]) + abs(p[1] - prof[i - 1][1])) > 1e-5]
if abs(prof[-1][0] - prof[0][0]) + abs(prof[-1][1] - prof[0][1]) < 1e-5: prof.pop()
bm = bmesh.new(); TH = 0.075
fr = [bm.verts.new((x, -TH, z)) for x, z in prof]; bk = [bm.verts.new((x, TH, z)) for x, z in prof]
bm.faces.new(fr[::-1]); bm.faces.new(bk); n = len(prof)
for i in range(n): j = (i + 1) % n; bm.faces.new((fr[i], fr[j], bk[j], bk[i]))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('blade'); bm.to_mesh(me); bm.free(); blade = link('blade', me, KEYM, key)
bevel(blade, 0.012, 2); blade.modifiers.new('wn', 'WEIGHTED_NORMAL')
for i, (zc, depth) in enumerate([(0.05, 0.03), (-0.22, 0.03)]):      # milled grooves along both sides of the blade
    for side in (-1, 1):
        g = cutter(prim_box(f'g{i}{side}', ((XS + XT) / 2 - 0.1, side * TH, zc), (XT - XS + 0.3, depth * 2, 0.07))); g.parent = key; boolean(blade, g)
bow = prim_cyl('bow', 0.95, 0.17, KEYM, loc=(XS - 1.15, 0, 0.0), rot=(math.pi / 2, 0, 0)); bow.parent = key
hole = cutter(prim_cyl('hole', 0.24, 0.5, KEYM, loc=(XS - 1.65, 0, 0.0), rot=(math.pi / 2, 0, 0))); hole.parent = key; boolean(bow, hole)
neck = prim_box('neck', (XS - 0.3, 0, 0.0), (0.6, 0.17, 0.86), KEYM); neck.parent = key; boolean(bow, neck, 'UNION'); neck.hide_render = True; neck.hide_viewport = True
bevel(bow, 0.04)

# ---------------- pins + springs ----------------
def pin_prof(L, r=0.11, tipped=True):
    if tipped: return [(0.0, 0.0), (0.035, 0.0), (r * 0.8, 0.045), (r, 0.075), (r, L - 0.02), (r - 0.02, L), (0.0, L)]
    return [(0.0, 0.0), (r - 0.02, 0.0), (r, 0.02), (r, L - 0.02), (r - 0.02, L), (0.0, L)]
kpins, drivers, springs = [], [], []
for i, (px, h) in enumerate(zip(PX, CUT)):
    lk = SHEAR - h
    kp = lathe(f'kp{i}', pin_prof(lk), KEYPIN, 48, plug_piv); kp.location = (px, 0, REST); kpins.append(kp)
    dp = lathe(f'dp{i}', pin_prof(DRV, tipped=False), DRIVER, 48); dp.location = (px, 0, REST + lk); drivers.append(dp)
    cu = bpy.data.curves.new(f'spr{i}', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.017; cu.bevel_resolution = 4
    sp = cu.splines.new('POLY'); sp.points.add(10 * 24 - 1)
    so = bpy.data.objects.new(f'spring{i}', cu); sc.collection.objects.link(so); so.data.materials.append(SPRING); springs.append(so)
def set_spring(so, x, z0, z1):
    pts = so.data.splines[0].points; N = len(pts); turns = N / 24
    for i in range(N):
        u = i / (N - 1); a = u * turns * 2 * math.pi
        # closed (dense) ends like a real compression spring
        e = 0.08; zz = (u / e) * 0.03 if u < e else (1 - (1 - u) / e * 0.03 if u > 1 - e else None)
        if zz is None: zz = 0.03 + (u - e) / (1 - 2 * e) * 0.94
        pts[i].co = (x + 0.093 * math.cos(a), 0.093 * math.sin(a), z0 + (z1 - z0) * zz, 1)
# shear line (front side of the plug, between plug and housing)
ln = prim_cyl('shear', 0.013, 3.0, LINE, loc=(0.0, -math.sqrt(RP ** 2 - 0.16 ** 2) * 0 - 0.16, math.sqrt(RP ** 2 - 0.16 ** 2) + 0.004), rot=(0, math.pi / 2, 0), v=16)
bpy.data.objects.remove(ln)
ln = prim_box('shear', (0.0, 0.0, SHEAR), (3.0, 0.24, 0.014), LINE)   # thin glowing strip through the pin splits
# arrows (yellow): one beside each pin, pointing up while the key lifts the stacks
arrows = []
for px in PX:
    a = lathe('arrow', [(0, -0.22), (0.028, -0.22), (0.028, 0.08), (0.075, 0.08), (0.0, 0.26)], YEL, 24); a.location = (px - 0.25, -0.45, 1.0); a.scale = (0, 0, 0); arrows.append(a)
# curved arrow around the front of the plug for the turn
cu = bpy.data.curves.new('turnarc', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.035; cu.bevel_resolution = 4
sp = cu.splines.new('POLY'); sp.points.add(39)
for i in range(40):
    a = math.radians(110 - i * 2.4); sp.points[i].co = (0, 1.25 * math.cos(a), 1.25 * math.sin(a), 1)
arc = bpy.data.objects.new('turnarc', cu); sc.collection.objects.link(arc); arc.data.materials.append(YEL); arc.location = (-2.0, 0, 0)
aend = math.radians(110 - 39 * 2.4)
head = lathe('archead', [(0, 0), (0.1, 0), (0.0, 0.26)], YEL, 24); head.parent = arc
head.location = (0, 1.25 * math.cos(aend), 1.25 * math.sin(aend))
head.rotation_euler = (aend - math.pi, 0, 0)   # tangent, clockwise seen from the front
arc.scale = (0, 0, 0)

# ---------------- timeline ----------------
def ss(a, b, t):
    if t <= a: return 0.0
    if t >= b: return 1.0
    u = (t - a) / (b - a); return u * u * (3 - 2 * u)
def ease_out(a, b, t):
    if t <= a: return 0.0
    if t >= b: return 1.0
    u = (t - a) / (b - a); return 1 - (1 - u) ** 3
T_XRAY = (6.2, 7.4)          # "Inside..."
T_SETTLE = 6.6               # springs push the stacks down (small bounce)
T_RED = (10.9, 14.0)         # "top pins reach down into the plug"
T_KEY = (14.35, 16.9)        # "As the key slides in"
T_GREEN = 23.95              # "...right on this line"
T_TURN = (26.3, 27.9)        # "The plug turns"
# camera shots: (start, loc0, loc1, target0, target1, lens)  -- a new angle every 2-3 s, always moving
SHOTS = [
    (0.0,  (-1.6, -2.3, 1.25), (-2.3, -2.2, 1.15), (-4.0, 0.0, 0.0), (-4.5, 0.0, 0.0), 38),   # along the key's cuts
    (2.7,  (-5.6, -11.5, 3.0), (-4.4, -11.6, 2.6), (-2.3, 0.0, 0.35), (-2.0, 0.0, 0.4), 34),            # key in front of the lock
    (4.6,  (-6.2, -2.6, 0.9), (-5.2, -2.1, 0.6), (-1.7, 0.0, 0.0), (-1.7, 0.0, 0.05), 50),             # the keyway
    (6.3,  (-1.2, -8.8, 1.6), (0.6, -8.4, 1.3), (0.0, 0.0, 0.75), (0.0, 0.0, 0.8), 44),                # X-ray reveal, side
    (8.5,  (1.8, -4.6, 3.6), (0.6, -4.9, 3.3), (0.2, 0.0, 1.2), (0.0, 0.0, 1.15), 44),                 # springs from above
    (10.6, (-1.3, -3.6, 0.9), (-0.7, -3.9, 0.8), (-0.3, 0.0, 0.62), (0.1, 0.0, 0.62), 50),             # driver pins across the line
    (12.5, (3.0, -2.6, 0.2), (2.4, -3.0, 0.35), (-0.2, 0.0, 0.55), (-0.2, 0.0, 0.55), 46),             # low along the shear line
    (14.1, (-3.4, -7.6, 1.2), (-1.0, -7.9, 1.1), (-1.6, 0.0, 0.35), (0.2, 0.0, 0.45), 40),             # key slides in, follow
    (17.0, (0.9, -3.4, 1.8), (-0.4, -3.5, 1.6), (0.0, 0.0, 0.55), (0.0, 0.0, 0.55), 46),               # pins settle
    (19.6, (-0.6, -6.4, 0.9), (0.5, -6.2, 0.8), (0.0, 0.0, 0.62), (0.0, 0.0, 0.62), 44),               # every pair on the line
    (22.2, (3.0, -2.4, 0.8), (2.5, -2.8, 0.75), (-0.4, 0.0, 0.62), (-0.6, 0.0, 0.62), 46),            # along the green line
    (24.8, (-6.0, -5.0, 2.2), (-5.4, -5.6, 2.0), (-0.6, 0.0, 0.3), (-0.6, 0.0, 0.35), 42),             # nothing crosses
    (26.2, (-7.4, -3.4, 1.4), (-7.0, -4.6, 2.4), (-1.0, 0.0, 0.2), (-0.8, 0.0, 0.3), 38),              # the turn
]
cd = bpy.data.cameras.new('cam'); cd.dof.use_dof = False; cd.clip_start = 0.05
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
def shot_at(t):
    for i, s in enumerate(SHOTS):
        end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else DUR
        if s[0] <= t < end or i == len(SHOTS) - 1: return s, end
def lerp(a, b, u): return Vector(a).lerp(Vector(b), u)
def key_in(t): return ease_out(T_KEY[0], T_KEY[1], t) * 0.985 + 0.015 * ss(T_KEY[1] - 0.2, T_KEY[1] + 0.25, t)
def update(frame):
    t = frame / FPS
    x = ss(*T_XRAY, t)
    for m in (BRASS_X, PLUG_X):
        m.node_tree.nodes['XRAY'].outputs[0].default_value = x
        want = 'BLENDED' if x > 0.0 else 'DITHERED'               # fully solid metal until the X-ray opens
        if m.surface_render_method != want: m.surface_render_method = want
    # key
    kin = key_in(t); d = (1 - kin) * INSERT; key.location = (-d, 0, 0)
    # plug turn (clockwise seen from the front)
    turn = ss(*T_TURN, t) * math.radians(90); plug_piv.rotation_euler = (-turn, 0, 0)
    # spring push: stacks start slightly up when the X-ray opens and settle with a damped bounce
    bounce = 0.0
    if t > T_SETTLE - 0.4: u = max(0.0, t - T_SETTLE); bounce = 0.12 * math.exp(-4.5 * u) * math.cos(14 * u) if t >= T_SETTLE else 0.12
    for i, (px, h) in enumerate(zip(PX, CUT)):
        lk = SHEAR - h
        tip = REST
        for dx in (-0.075, -0.04, 0.0, 0.04, 0.075):
            z = blade_top(px + dx + d)
            if z is not None: tip = max(tip, z + 0.003)
        if kin < 0.5: tip = max(tip, REST + bounce)
        kpins[i].location = (px, 0, tip)
        dz = tip + lk
        if turn > 0.001: dz = SHEAR                       # drivers stay in the housing as the plug turns
        drivers[i].location = (px, 0, dz)
        set_spring(springs[i], px, dz + DRV + 0.004, TOP)
        lift = (tip - REST) if (T_KEY[0] - 0.1 < t < T_KEY[1] + 0.6) else 0.0
        s = ss(T_KEY[0], T_KEY[0] + 0.3, t) * (1 - ss(T_KEY[1] + 0.2, T_KEY[1] + 0.6, t))
        arrows[i].scale = (s, s, s); arrows[i].location = (px - 0.25, -0.40, 1.05 + dz - 0.6 + 0.04 * math.sin(t * 9))
    # red alert on the drivers while they block the plug
    red = ss(T_RED[0], T_RED[0] + 0.4, t) * (1 - ss(T_RED[1] - 0.4, T_RED[1], t)) * (0.75 + 0.25 * math.sin(t * 7))
    DRIVER.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 2.2 * red
    # shear line: yellow while blocked, green once every pair splits on it
    lb = LINE.node_tree.nodes['Principled BSDF']
    on = ss(T_RED[0], T_RED[0] + 0.4, t) * (1 - ss(T_TURN[1] + 0.6, T_TURN[1] + 1.2, t))
    g = ss(T_GREEN, T_GREEN + 0.25, t)
    col = Vector((1.0, 0.78, 0.05)).lerp(Vector((0.15, 1.0, 0.35)), g)
    lb.inputs['Emission Color'].default_value = (*col, 1); lb.inputs['Base Color'].default_value = (*col, 1)
    lb.inputs['Emission Strength'].default_value = on * (4.0 + 6.0 * math.exp(-3 * max(0, t - T_GREEN)) * g)
    ln.scale = (1, 1, 1) if on > 0.01 else (0, 0, 0)
    # turn arrow
    s = ss(T_TURN[0] - 0.4, T_TURN[0], t) * (1 - ss(T_TURN[1] + 0.8, T_TURN[1] + 1.2, t)); arc.scale = (s, s, s)
    # camera
    (t0, l0, l1, g0, g1, lens), t1 = shot_at(t); u = (t - t0) / (t1 - t0)
    u = 0.5 * ss(0, 1, u) + 0.5 * u                       # gentle ease, never fully still
    loc = lerp(l0, l1, u); tg = lerp(g0, g1, u)
    cam.location = loc; cam.rotation_euler = (tg - loc).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens

def render_frame(f, path):
    sc.frame_set(f); update(f); bpy.context.view_layer.update(); sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
if MODE == 'still':
    out = argv[1] if len(argv) > 1 else f'{R}/stills/test.png'; f = int(argv[2]) if len(argv) > 2 else 600
    sc.render.resolution_percentage = int(argv[3]) if len(argv) > 3 else 100
    render_frame(f, out); print('STILL_DONE')
elif MODE == 'stills':          # stills OUTDIR f1,f2,... [RES%]
    sc.render.resolution_percentage = int(argv[3]) if len(argv) > 3 else 100
    for f in [int(x) for x in argv[2].split(',')]: render_frame(f, os.path.join(argv[1], f's_{f:04d}.png'))
    print('STILL_DONE')
elif MODE == 'anim':
    outdir, a, b = argv[1], int(argv[2]), int(argv[3]); os.makedirs(outdir, exist_ok=True)
    sc.render.resolution_percentage = int(argv[4]) if len(argv) > 4 else 100
    for f in range(a, b + 1): render_frame(f, os.path.join(outdir, f'f_{f:04d}.png'))
    print('ANIM_DONE')
