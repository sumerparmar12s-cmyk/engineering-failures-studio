"""Christmas-ban reel: the modern living room (bright, colourful).
usage: blender -b --python comp/room.py -- SHOT FRAMES OUTDIR [pct] [spp]      SHOT = hook | notice | end
  hook   (30 fps, f0-95): family toasts "Merry Christmas!", the door bursts open (f27), a 1659 constable strides in and shoves
         the decorated tree over (f50-56); it crashes toward the camera (f~74) and the ornaments bounce across the floor.
  notice (30 fps, f0-40): close-up on the table, the constable's hand slams down a "FINE - 5 SHILLINGS" notice (f8), mugs jump.
  end    (15 fps, f0-60): tree standing again, lights on, the family cheers. No constable.
QAONLY=1 prints the measured hand contacts (mug grips, palms on the tree / paper) instead of rendering."""
import bpy, bmesh, math, os, sys, random, subprocess
from mathutils import Vector, Matrix, noise
sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, grip, people
from mocap import Poser

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lib.args(); SHOT = A[0] if A else 'hook'
FR = A[1] if len(A) > 1 else '0'; OUT = A[2] if len(A) > 2 else '/tmp/room'
PCT = int(A[3]) if len(A) > 3 else 40; SPP = int(A[4]) if len(A) > 4 else 16
FPS = 15 if SHOT == 'end' else 30
sc = lib.setup(pct=PCT, spp=SPP); sc.render.fps = FPS
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
sm = lambda x: 0.0 if x <= 0 else 1.0 if x >= 1 else x * x * (3 - 2 * x)
lerp = lambda a, b, u: a + (b - a) * u
subprocess.run(['/usr/bin/python3', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'art.py')], check=True)

# ---------------- light: bright winter daylight outside + warm, generous interior light (no dark corners) ----------------
lib.world('snowy_park_01_2k.hdr', 1.3, rot=40)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.0; sun.data.angle = math.radians(3); sun.data.color = (1.0, 0.96, 0.9)
sun.rotation_euler = (math.radians(62), 0, math.radians(160))                  # low winter sun through the back window/door
def area(name, loc, rot, e, size, col):
    l = bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA')); sc.collection.objects.link(l)
    l.data.energy = e; l.data.size = size; l.data.color = col; l.location = loc; l.rotation_euler = rot; return l
area('ceiling', (0.0, 2.2, 2.62), (0, 0, 0), 300, 2.6, (1.0, 0.86, 0.68))
area('fill', (-0.3, -1.4, 2.0), (math.radians(65), 0, 0), 220, 3.2, (1.0, 0.94, 0.86))
area('treeglow', (1.0, 2.0, 1.2), (math.radians(80), 0, math.radians(20)), 60, 1.0, (1.0, 0.75, 0.5))

# ---------------- room ----------------
WALL = lib.pbr('wall', 'painted_plaster_wall', 1.2, paint=(0.93, 0.83, 0.66), bump=0.4)
WAIN = lib.pbr('wain', 'wood_planks', 1.5, paint=(0.62, 0.12, 0.1), bump=0.5)            # red wainscot
FLOOR = lib.pbr('floor', 'herringbone_parquet', 0.9, tint=(1.0, 0.85, 0.7), rough=0.6)
TRIM = lib.flat('trim', (0.92, 0.9, 0.85), 0.5)
DOORM = lib.pbr('doorm', 'wood_planks', 2.0, paint=(0.05, 0.3, 0.16), bump=0.6)          # green front door
BRASS = lib.flat('brass', (0.85, 0.62, 0.25), 0.3, 1.0)
GLASS = bpy.data.materials.new('glass'); GLASS.use_nodes = True; gb = GLASS.node_tree.nodes['Principled BSDF']
gb.inputs['Transmission Weight'].default_value = 1.0; gb.inputs['Roughness'].default_value = 0.02; gb.inputs['IOR'].default_value = 1.45
RUG = lib.flat('rug', (0.55, 0.06, 0.07), 0.95)
WY = 4.5                                                                      # back wall face
lib.box('floor', -2.8, 2.8, -2.0, WY + 0.15, -0.05, 0.0, FLOOR)
lib.box('ceiling', -2.8, 2.8, -2.0, WY + 0.15, 2.7, 2.8, TRIM)
for nm, x0, x1 in (('wl', -2.95, -2.8), ('wr', 2.8, 2.95)):
    lib.box(nm, x0, x1, -2.0, WY + 0.15, 0, 2.8, WALL)
DX0, DX1, DZ = 0.0, 0.95, 2.1                                               # door opening in the back wall
WX0, WX1, WZ0, WZ1 = -2.2, -0.75, 0.95, 2.15                                # window
back = lib.box('back', -2.8, 2.8, WY, WY + 0.15, 0, 2.7, WALL)
c1 = lib.box('cutd', DX0, DX1, WY - 0.1, WY + 0.3, -0.01, DZ, None); lib.cut(back, c1)
c2 = lib.box('cutw', WX0, WX1, WY - 0.1, WY + 0.3, WZ0, WZ1, None); lib.cut(back, c2)
for (x0, x1) in ((-2.8, DX0), (DX1, 2.8)):                                   # wainscot below the chair rail on the back wall
    lib.box('wain', x0, x1, WY - 0.02, WY, 0, 0.9, WAIN)
lib.box('wainl', -2.8, -2.78, -2.0, WY, 0, 0.9, WAIN); lib.box('wainr', 2.78, 2.8, -2.0, WY, 0, 0.9, WAIN)
lib.box('rail', -2.8, 2.8, WY - 0.04, WY, 0.88, 0.94, TRIM)
for (x0, x1) in ((DX0 - 0.08, DX0), (DX1, DX1 + 0.08)): lib.box('dframe', x0, x1, WY - 0.05, WY + 0.02, 0, DZ + 0.08, TRIM)
lib.box('dhead', DX0 - 0.08, DX1 + 0.08, WY - 0.05, WY + 0.02, DZ, DZ + 0.1, TRIM)
for (x0, x1) in ((WX0 - 0.07, WX0), (WX1, WX1 + 0.07)): lib.box('wframe', x0, x1, WY - 0.05, WY + 0.02, WZ0 - 0.07, WZ1 + 0.07, TRIM)
lib.box('wsill', WX0 - 0.1, WX1 + 0.1, WY - 0.12, WY + 0.02, WZ0 - 0.07, WZ0, TRIM)
lib.box('wmull', (WX0 + WX1) / 2 - 0.02, (WX0 + WX1) / 2 + 0.02, WY + 0.04, WY + 0.07, WZ0, WZ1, TRIM)
lib.box('wpane', WX0, WX1, WY + 0.05, WY + 0.06, WZ0, WZ1, GLASS)
rug = lib.box('rug', -1.9, 0.3, 0.6, 3.4, 0.0, 0.008, RUG)
# door: hinged at x = DX0 on the room side, opens into the room
bpy.ops.object.empty_add(location=(DX0 + 0.02, WY - 0.03, 0)); hinge = bpy.context.object
door = lib.box('door', DX0 + 0.02, DX1 - 0.02, WY - 0.07, WY - 0.02, 0.005, DZ - 0.01, DOORM, bevel=0.01)
for zz in (0.35, 1.2):                                                       # raised panels
    lib.box('panel', DX0 + 0.14, DX1 - 0.14, WY - 0.085, WY - 0.07, zz, zz + 0.7, DOORM, bevel=0.01).parent = door
kn = lib.box('knob', DX1 - 0.14, DX1 - 0.1, WY - 0.12, WY - 0.07, 1.0, 1.04, BRASS); kn.parent = door
door.parent = hinge; door.matrix_parent_inverse = hinge.matrix_world.inverted()
# outside: snow, firs and a bright neighbour house seen through the door/window
SNOW = lib.pbr('snow', 'snow_02', 0.6, rough=0.6)
lib.box('snowground', -30, 30, WY + 0.15, 60, -0.05, 0.02, SNOW)
random.seed(4)
FIRM = lib.flat('firout', (0.05, 0.28, 0.1), 0.8); SNOWC = lib.flat('snowcap', (0.95, 0.96, 1.0), 0.5)
for k in range(10):                                                              # simple snowy firs outside (no heavy models)
    x, y, h = random.uniform(-12, 12), random.uniform(8, 26), random.uniform(3, 6)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=h * 0.3, depth=h, location=(x, y, h / 2 + 0.4)); bpy.context.object.data.materials.append(FIRM)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=h * 0.17, depth=h * 0.45, location=(x, y, h * 0.8 + 0.4)); bpy.context.object.data.materials.append(SNOWC)
NB = lib.flat('nbhouse', (0.75, 0.2, 0.14), 0.7); lib.box('nb', -6.5, 1.5, 15, 22, 0, 6, NB); lib.box('nbroof', -6.8, 1.8, 14.7, 22.3, 6, 6.4, lib.flat('nbroofm', (0.92, 0.92, 0.95), 0.6))

# ---------------- decorations ----------------
def mat(name, col, rough=0.35, metal=0.0, emit=0.0):
    m = lib.flat(name, col, rough, metal)
    if emit:
        b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m
GREEN = mat('pine', (0.03, 0.2, 0.06), 0.8)
BOWM = mat('bow', (0.75, 0.04, 0.05), 0.5)
def wreath(loc, r=0.2, parent=None, rot=(math.pi / 2, 0, 0)):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=r * 0.3, major_segments=36, minor_segments=10, location=loc, rotation=rot)
    w = bpy.context.object; w.data.materials.append(GREEN)
    d = w.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('wtex', 'CLOUDS'); tx.noise_scale = 0.03; d.texture = tx; d.strength = 0.03
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r * 0.18, location=Vector(loc) + Vector((0, -0.03, -r))); b = bpy.context.object; b.data.materials.append(BOWM); b.scale = (1.6, 0.6, 1)
    if parent:
        for o in (w, b): mw = o.matrix_world.copy(); o.parent = parent; o.matrix_world = mw
    return w, b
wreath(((DX0 + DX1) / 2, WY - 0.12, 1.55), 0.2, parent=door)
for i in range(9):                                                              # garland swags along the top of the back wall
    x = -2.6 + i * 0.62
    bpy.ops.mesh.primitive_torus_add(major_radius=0.31, minor_radius=0.05, major_segments=24, minor_segments=8, location=(x + 0.31, WY - 0.05, 2.45), rotation=(math.pi / 2, 0, 0))
    g = bpy.context.object; g.data.materials.append(GREEN)
    bm_ = bmesh.new(); bm_.from_mesh(g.data); bmesh.ops.delete(bm_, geom=[v for v in bm_.verts if v.co.y > -0.05], context='VERTS'); bm_.to_mesh(g.data); bm_.free()
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.05, location=(x, WY - 0.08, 2.45)); bpy.context.object.data.materials.append(BOWM)
lib.gltf('potted_plant_02', (-2.45, 4.1, 0), 20, 1.0)

# table + mugs + cookies
TABLE_C, TOP = Vector((-0.75, 2.35, 0)), 0.76
WOODT = lib.pbr('tablewood', 'wood_table_001', 1.0)
lib.box('ttop', TABLE_C.x - 0.55, TABLE_C.x + 0.55, TABLE_C.y - 0.4, TABLE_C.y + 0.4, TOP - 0.04, TOP, WOODT, bevel=0.01)
for sx in (-1, 1):
    for sy in (-1, 1): lib.box('tleg', TABLE_C.x + sx * 0.48 - 0.03, TABLE_C.x + sx * 0.48 + 0.03, TABLE_C.y + sy * 0.33 - 0.03, TABLE_C.y + sy * 0.33 + 0.03, 0, TOP - 0.04, WOODT)
CLOTH = mat('runner', (0.85, 0.08, 0.08), 0.9); lib.box('runner', TABLE_C.x - 0.15, TABLE_C.x + 0.15, TABLE_C.y - 0.42, TABLE_C.y + 0.42, TOP, TOP + 0.003, CLOTH)
PLATE = mat('plate', (0.95, 0.95, 0.93), 0.25)
bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.14, depth=0.012, location=(TABLE_C.x + 0.02, TABLE_C.y - 0.05, TOP + 0.01)); bpy.context.object.data.materials.append(PLATE)
COOK = mat('cookie', (0.6, 0.36, 0.14), 0.8); random.seed(2)
COOKIES = []
for k in range(7):
    a = k * 0.9; bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.032, depth=0.008, location=(TABLE_C.x + 0.02 + 0.07 * math.cos(a), TABLE_C.y - 0.05 + 0.07 * math.sin(a), TOP + 0.02))
    c = bpy.context.object; c.data.materials.append(COOK); COOKIES.append((c, c.location.copy()))
CANDLE = mat('candle', (0.95, 0.92, 0.85), 0.5); FLAME = mat('flame', (1.0, 0.6, 0.2), 0.5, emit=25)
CANDLES = []
for k, dx in enumerate((-0.32, 0.36)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.022, depth=0.2, location=(TABLE_C.x + dx, TABLE_C.y + 0.18, TOP + 0.1)); bpy.context.object.data.materials.append(CANDLE)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.012, location=(TABLE_C.x + dx, TABLE_C.y + 0.18, TOP + 0.22)); fl = bpy.context.object; fl.scale = (1, 1, 2.2); fl.data.materials.append(FLAME)
    CANDLES.append(fl)
    l = bpy.data.objects.new('cl', bpy.data.lights.new('cl', 'POINT')); sc.collection.objects.link(l); l.data.energy = 6; l.data.color = (1.0, 0.65, 0.3); l.data.shadow_soft_size = 0.05
    l.location = fl.location + Vector((0, 0, 0.03)); CANDLES.append(l)

MUGR, MUGH = 0.042, 0.1
def mug(col, name):
    m = mat(name, col, 0.25)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=MUGR, depth=MUGH); o = bpy.context.object; o.data.materials.append(m)
    bm_ = bmesh.new(); bm_.from_mesh(o.data); bmesh.ops.delete(bm_, geom=[f for f in bm_.faces if f.normal.z > 0.9], context='FACES'); bm_.to_mesh(o.data); bm_.free()
    for pp in o.data.polygons: pp.use_smooth = abs(pp.normal.z) < 0.5
    s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.004
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=MUGR - 0.005, depth=0.004, location=(0, 0, MUGH / 2 - 0.02)); cocoa = bpy.context.object
    cocoa.data.materials.append(mat(name + 'c', (0.25, 0.12, 0.05), 0.3)); cocoa.parent = o
    bpy.ops.mesh.primitive_torus_add(major_radius=0.028, minor_radius=0.007, location=(MUGR + 0.012, 0, 0), rotation=(math.pi / 2, 0, 0)); h = bpy.context.object
    h.data.materials.append(m); h.parent = o
    return o

# ---------------- the tree: stacked noisy cones, ornaments, string lights, star, skirt + presents ----------------
TREE_C = Vector((1.2, 3.0, 0)); PIV = Vector((1.2, 2.85, 0.0)); TH = 2.15
bpy.ops.object.empty_add(location=PIV); tpiv = bpy.context.object
TREE_PARTS = []
NEEDLE = bpy.data.materials.new('needles'); NEEDLE.use_nodes = True; nt = NEEDLE.node_tree; nb = nt.nodes['Principled BSDF']
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60; nz.inputs['Detail'].default_value = 6
cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.01, 0.09, 0.025, 1); cr.color_ramp.elements[1].color = (0.06, 0.3, 0.09, 1)
nt.links.new(nz.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], nb.inputs['Base Color']); nb.inputs['Roughness'].default_value = 0.75
bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.8; nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs[0], nb.inputs['Normal'])
TRUNK = mat('trunk', (0.25, 0.14, 0.07), 0.9)
bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.05, depth=0.35, location=TREE_C + Vector((0, 0, 0.175))); TREE_PARTS.append(bpy.context.object); bpy.context.object.data.materials.append(TRUNK)
def rad_at(z):                                                                   # foliage radius at height z (for ornaments / contact)
    return max(0.0, 0.78 * (1 - (z - 0.25) / (TH - 0.25))) if z >= 0.25 else 0.0
tiers = [(0.25, 0.95, 0.78, 0.4), (0.7, 1.35, 0.6, 0.28), (1.1, 1.7, 0.44, 0.18), (1.45, 1.98, 0.3, 0.08), (1.75, TH, 0.16, 0.0)]
for z0, z1, r0, r1 in tiers:
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=r0, radius2=r1 + 0.01, depth=z1 - z0, location=TREE_C + Vector((0, 0, (z0 + z1) / 2)))
    o = bpy.context.object; o.data.materials.append(NEEDLE)
    ss = o.modifiers.new('ss', 'SUBSURF'); ss.levels = 2; ss.render_levels = 2
    d = o.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('tt', 'CLOUDS'); tx.noise_scale = 0.07; tx.noise_depth = 3; d.texture = tx; d.strength = 0.09; d.mid_level = 0.4
    for pp in o.data.polygons: pp.use_smooth = True
    TREE_PARTS.append(o)
random.seed(7)
ORN_COLS = [(0.8, 0.03, 0.04), (0.95, 0.65, 0.12), (0.05, 0.2, 0.75), (0.85, 0.85, 0.88), (0.6, 0.05, 0.5)]
ORN_M = [mat(f'orn{i}', c, 0.15, 0.85) for i, c in enumerate(ORN_COLS)]
ORNS = []                                                                        # (obj, local offset from pivot, radius)
for k in range(46):
    z = random.uniform(0.45, 1.85); a = random.uniform(0, 2 * math.pi); r = rad_at(z) * 0.97 + 0.03
    p = TREE_C + Vector((r * math.cos(a), r * math.sin(a), z)); rr = random.uniform(0.032, 0.048)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=rr, location=p); o = bpy.context.object
    o.data.materials.append(ORN_M[k % len(ORN_M)]); [setattr(pp, 'use_smooth', True) for pp in o.data.polygons]
    ORNS.append(dict(o=o, p=p.copy(), r=rr)); TREE_PARTS.append(o)
LIGHT_COLS = [(1.0, 0.15, 0.1), (1.0, 0.75, 0.2), (0.2, 0.5, 1.0), (0.2, 1.0, 0.35), (1.0, 0.4, 0.8)]
LM = [mat(f'bulb{i}', c, 0.3, emit=18) for i, c in enumerate(LIGHT_COLS)]
for k in range(110):                                                              # spiral string of lights
    u = k / 110; z = 0.32 + u * (TH - 0.5); a = u * 7 * 2 * math.pi; r = rad_at(z) + 0.012
    bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=6, radius=0.011, location=TREE_C + Vector((r * math.cos(a), r * math.sin(a), z)))
    o = bpy.context.object; o.data.materials.append(LM[k % len(LM)]); TREE_PARTS.append(o)
STARM = mat('star', (1.0, 0.78, 0.25), 0.25, 1.0, emit=6)
bm_ = bmesh.new(); top = TREE_C + Vector((0, 0, TH + 0.1)); ring = []
for i in range(10):
    a = math.pi / 2 + i * math.pi / 5; r = 0.12 if i % 2 == 0 else 0.05
    ring.append(bm_.verts.new(top + Vector((r * math.cos(a), 0, r * math.sin(a)))))
f_ = bm_.faces.new(ring); me = bpy.data.meshes.new('star'); bm_.to_mesh(me); bm_.free()
star = bpy.data.objects.new('star', me); sc.collection.objects.link(star); star.data.materials.append(STARM)
sd = star.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.03; sd.offset = 0; TREE_PARTS.append(star)
for o in TREE_PARTS:
    mw = o.matrix_world.copy(); o.parent = tpiv; o.matrix_world = mw
SKIRT = mat('skirt', (0.7, 0.05, 0.06), 0.9)
bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.62, depth=0.01, location=TREE_C + Vector((0, 0, 0.006))); bpy.context.object.data.materials.append(SKIRT)
WRAPS = [((0.1, 0.35, 0.75), (0.95, 0.8, 0.2)), ((0.85, 0.75, 0.1), (0.75, 0.05, 0.05)), ((0.75, 0.05, 0.08), (0.95, 0.95, 0.95)), ((0.08, 0.45, 0.15), (0.95, 0.75, 0.2))]
for k, (dx, dy, s_) in enumerate(((-0.62, -0.25, 0.28), (0.62, -0.35, 0.22), (-0.35, -0.7, 0.2), (0.3, -0.75, 0.25))):
    c = TREE_C + Vector((dx, dy, s_ / 2)); wm, rm = mat(f'wrap{k}', WRAPS[k][0], 0.5), mat(f'rib{k}', WRAPS[k][1], 0.3, 0.3)
    lib.box('gift', c.x - s_ / 2, c.x + s_ / 2, c.y - s_ / 2, c.y + s_ / 2, 0, s_, wm, bevel=0.005)
    lib.box('ribx', c.x - s_ / 2 - 0.003, c.x + s_ / 2 + 0.003, c.y - 0.015, c.y + 0.015, -0.003, s_ + 0.004, rm)
    lib.box('riby', c.x - 0.015, c.x + 0.015, c.y - s_ / 2 - 0.003, c.y + s_ / 2 + 0.003, -0.003, s_ + 0.004, rm)

# ---------------- people ----------------
FAM = {}
for kind, pos, yaw in (('dad', (-1.28, 2.98), 22), ('mom', (-0.24, 2.98), -22), ('kid', (-0.76, 2.9), 0)):
    rig, ms = people.make(kind, name=kind, subdiv=1)
    FAM[kind] = dict(rig=rig, P=Poser(rig), body=next(o for o in ms if 'body' in o.name.lower()), pos=Vector((*pos, 0)), yaw=yaw,
                     mug=mug({'dad': (0.85, 0.08, 0.08), 'mom': (0.95, 0.95, 0.92), 'kid': (0.1, 0.45, 0.2)}[kind], kind + 'mug'))
CON = None
if SHOT in ('hook', 'notice'):
    rig, ms = people.make('constable', name='constable', subdiv=1)
    CON = dict(rig=rig, P=Poser(rig), body=next(o for o in ms if 'body' in o.name.lower()))
    PAPERM = bpy.data.materials.new('notice'); PAPERM.use_nodes = True; pt_ = PAPERM.node_tree
    tx = pt_.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(f'{R}/work/notice.png')
    pt_.links.new(tx.outputs['Color'], pt_.nodes['Principled BSDF'].inputs['Base Color']); pt_.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.85
    bpy.ops.mesh.primitive_plane_add(size=1); notice = bpy.context.object; notice.data.materials.append(PAPERM)
    notice.scale = (0.21, 0.28, 1)
    if SHOT == 'hook': notice.hide_render = True                                  # rolled in his hand: a small scroll instead
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.018, depth=0.24); scroll = bpy.context.object
    scroll.data.materials.append(mat('scrollp', (0.9, 0.85, 0.72), 0.85)); scroll.hide_render = SHOT != 'hook'


def lean(P, fwd, deg, neck=0.0, twist=None):
    a = math.radians(deg); d = Z * math.cos(a) + fwd * math.sin(a)
    for b in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01'): P.aim(b, d)
    look = twist if twist is not None else fwd
    an = math.radians(neck); dn = (Z * math.cos(an) + look * math.sin(an))
    for b in ('neck01', 'neck02', 'neck03', 'head'): P.aim(b, dn)


def yawvec(deg): a = math.radians(deg); return Vector((math.sin(a), -math.cos(a), 0))     # rest faces -Y (deg 0)
def vecyaw(v): return math.degrees(math.atan2(v.x, -v.y))


def twist(P, bone, deg):
    pb = P.rig.pose.bones.get(bone)
    if pb is None or abs(deg) < 1e-3: return
    h = pb.head.copy(); P.rig.pose.bones[bone].matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, 'Z') @ Matrix.Translation(-h) @ pb.matrix; P.upd()


def head_yaw(P, deg):
    deg = max(-80.0, min(80.0, deg))
    for bn, sh in (('spine02', 0.1), ('spine01', 0.1), ('neck01', 0.25), ('neck02', 0.2), ('head', 0.35)): twist(P, bn, deg * sh)


def hand_on_mug(F, c, fwd, off=0.012, g=0.55):
    """RIGHT hand wraps the mug from its right side: palm faces the mug axis, fingers round the front.
    Measured fit: no hand skin inside the mug wall (< -3 mm), nearest skin within +4 mm."""
    P, rig, body = F['P'], F['rig'], F['body']
    right = fwd.cross(Z)
    mn = 1.0
    for _ in range(12):
        grip.place_hand(P, 'R', c + right * (MUGR + off), fwd - Z * 0.15, -right, F['pos'] + right * 0.6 - fwd * 0.2 + Vector((0, 0, 0.9)), grip=g)
        hv, _ = grip._hand_verts(rig, body, 'R')
        d = [((v - c) * Vector((1, 1, 0))).length - MUGR for v in hv if abs(v.z - c.z) < MUGH / 2 + 0.005]
        if not d: break
        mn = min(d); nin = sum(1 for x in d if x < -0.004)
        if nin > 3 and g > 0.2: g -= 0.06; continue
        if mn < -0.003: off += -mn; continue
        if mn > 0.004: off -= min(0.01, mn - 0.001); continue
        break
    return mn


QA = {}


def pose_family(f):
    t = f / FPS
    for kind, F in FAM.items():
        P = F['P']; P.reset()
        startle = sm((t - 0.95) / 0.25) if SHOT == 'hook' else 0.0                   # door bangs at f27
        to_door = Vector(((DX0 + DX1) / 2, WY, 0)) - F['pos']; to_door.z = 0
        to_tree = TREE_C + Vector((0, 0.3, 0)) - F['pos']; to_tree.z = 0
        look = to_door if t < 1.55 else to_door.lerp(to_tree, sm((t - 1.55) / 0.4))
        ly = vecyaw(look)
        if ly < 0 and kind != 'mom': ly += 360                                            # turn the short way (over the shoulder nearer the door)
        body_yaw = lerp(F['yaw'], F['yaw'] + (ly - F['yaw']) * 0.55, startle)
        R3 = Matrix.Rotation(math.radians(body_yaw), 3, 'Z'); fwd = yawvec(body_yaw)
        cheer = 0.5 + 0.5 * math.sin(t * 6 + len(kind)) if SHOT == 'end' else 0.0
        P.root(R3, Vector((F['pos'].x, F['pos'].y, P.root_z + 0.015 * cheer)))
        lean(P, fwd, 3 - 7 * startle, neck=5)
        head_yaw(P, (ly - body_yaw) * startle)
        raise_ = 1.0 if SHOT == 'end' else sm((t - 0.12) / 0.4)
        hz = {'dad': 1.32, 'mom': 1.27, 'kid': 1.0}[kind]
        home = F['pos'] + fwd * 0.33 + Vector((0, 0, 1.0 if kind != 'kid' else 0.8))
        toast = Vector((-0.76, 2.62, hz)) + (F['pos'] - Vector((-0.76, 2.98, 0))) * Vector((0.28, 0, 0))
        c = home.lerp(toast, raise_ * (1 - 0.85 * startle)) + Vector((0, 0, 0.04 * cheer + 0.12 * startle))   # startled: mug pulled in to the chest
        F['mug'].location = c; F['mug'].rotation_euler = (0, 0, math.atan2(-fwd.cross(Z).y, -fwd.cross(Z).x))   # handle away from the hand
        QA[kind] = round(hand_on_mug(F, c, fwd) * 1000, 1)
        side = fwd.cross(Z)                                                               # person's right
        P.ik_arm('L', F['pos'] - side * 0.24 + fwd * 0.06 + Vector((0, 0, 0.84 if kind != 'kid' else 0.6)), F['pos'] - side * 0.7 - fwd * 0.3 + Vector((0, 0, 1.0)))
        P.grip('L', 0.3)
        if SHOT == 'end':                                                                # cheer: free hand up
            P.ik_arm('L', F['pos'] - side * 0.3 + fwd * 0.15 + Vector((0, 0, (1.75 if kind != 'kid' else 1.35) + 0.05 * cheer)), F['pos'] - side * 0.9 + Vector((0, 0, 1.2)))
            P.grip('L', 0.05)


# ---------------- tree fall + ornaments + door + snow ----------------
T_PUSH, T_HIT = 52, 74
def tree_angle(f):
    if SHOT != 'hook' or f < T_PUSH: return 0.0
    u = (f - T_PUSH) / (T_HIT - T_PUSH)
    if u <= 1: return math.radians(74) * u ** 2.2                                  # accelerating fall
    k = f - T_HIT; return math.radians(74) - math.radians(5) * math.exp(-k / 4) * abs(math.sin(k * 0.9))   # crash + small bounce
def pivot_mat(a): return Matrix.Translation(PIV) @ Matrix.Rotation(a, 4, 'X') @ Matrix.Translation(-PIV)
random.seed(11)
for o in ORNS:
    o['v_extra'] = Vector((random.uniform(-0.9, 0.9), random.uniform(-1.6, -0.3), random.uniform(0.5, 2.2)))
    o['det'] = T_HIT - random.randint(0, 3) if random.random() < 0.75 else 10 ** 6
SNOWF = []
SNOWM = mat('flake', (0.95, 0.97, 1.0), 0.4, emit=0.6)
if SHOT == 'hook':
    for k in range(140):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=random.uniform(0.006, 0.012)); o = bpy.context.object; o.data.materials.append(SNOWM)
        SNOWF.append(dict(o=o, p0=Vector((random.uniform(DX0 + 0.05, DX1 - 0.05), WY + random.uniform(0.0, 0.4), random.uniform(0.2, 2.0))),
                          v=Vector((random.uniform(-0.6, 0.8), random.uniform(-3.2, -1.2), random.uniform(-0.3, 0.6))), t0=27 + random.uniform(0, 8)))


def world_tree(f):
    a = tree_angle(f); tpiv.rotation_euler = (a, 0, 0)
    M = pivot_mat(a)
    for o in ORNS:
        if f < o['det']:
            o['o'].matrix_world = M @ Matrix.Translation(o['p']); continue
        # ballistic from the detach point with the tree's tip velocity + scatter; bounces on the floor
        Md = pivot_mat(tree_angle(o['det'])); p0 = Md @ o['p']
        p1 = pivot_mat(tree_angle(o['det'] - 1)) @ o['p']; v = (p0 - p1) * FPS * 0.35 + o['v_extra']
        p, vv, dt = p0.copy(), v.copy(), 1.0 / FPS
        for _ in range(int(f - o['det'])):
            vv.z -= 9.8 * dt; p += vv * dt
            if p.z < o['r']: p.z = o['r']; vv.z = -vv.z * 0.45; vv.x *= 0.8; vv.y *= 0.8
        o['o'].matrix_world = Matrix.Translation(p)
    return a


def door_ang(f):
    if SHOT != 'hook' or f < 27: return 0.0
    k = f - 27; return -math.radians(104) * min(1.0, k / 3.0) + math.radians(8) * math.exp(-k / 5) * math.sin(k * 1.3) * (k > 3)


def upd_props(f):
    hinge.rotation_euler = (0, 0, door_ang(f))
    world_tree(f)
    for s in SNOWF:
        tt = (f - s['t0']) / FPS
        if tt < 0: s['o'].location = (0, 100, -10); continue
        p = s['p0'] + s['v'] * tt + Vector((0, 0, -0.6 * tt * tt))
        if p.z < 0.01: p.z = 0.01
        s['o'].location = p
    for c in CANDLES:
        if c.type == 'LIGHT': c.data.energy = 6 * (0.85 + 0.15 * math.sin(f * 1.7) * (1 + 0.6 * (27 <= f < 40)))


# ---------------- the constable (hook): walks in through the door, shoves the tree ----------------
def tree_bvh():
    """evaluated (displaced) foliage of the upright tree, world space, as one BVH; used for the hand-contact fit + QA"""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); V, Fc = [], []
    for o in TREE_PARTS:
        if o.data.materials and o.data.materials[0] == NEEDLE:
            me = o.evaluated_get(dg).to_mesh(); M = o.matrix_world.copy(); n0 = len(V)
            V += [M @ v.co for v in me.vertices]; Fc += [[n0 + i for i in p.vertices] for p in me.polygons]; o.evaluated_get(dg).to_mesh_clear()
    return BVHTree.FromPolygons(V, Fc)


CQA = {}


def build_constable():
    import locomotion
    tpiv.rotation_euler = (0, 0, 0); bpy.context.view_layer.update(); BV = tree_bvh()
    HIT = {}
    for s_, dx, zc in (('L', -0.16, 1.3), ('R', 0.16, 1.2)):                # first foliage hit seen from behind
        o_ = TREE_C + Vector((dx, 1.5, zc)); loc, nrm, _, _ = BV.ray_cast(o_, Vector((0, -1, 0)))
        HIT[s_] = (loc, nrm)
    G = locomotion.load_gaits(); M = locomotion.Mover(CON['rig'], G)
    path = [(0.47, 5.5), (0.55, 4.6), (1.2, 4.15), (1.2, 3.0)]                  # stops at s ~ 1.87 (1.2, 3.97) facing the tree
    spd = lambda f: 0.0 if f < 14 else (1.75 if f < 44 else max(0.0, 1.75 * (1 - (f - 44) / 4)))
    OFF = {'L': 0.03, 'R': 0.03}; AP = {'L': 0.0, 'R': 0.0}
    def extra(mv, f):
        P = mv.P; b = CON['rig'].pose.bones; Mw = CON['rig'].matrix_world
        tf = tree_angle(f); world_tree(f)
        if f < 43:                                                   # walking: scroll held in the left hand at the hip
            P.grip('L', 0.62); bpy.context.view_layer.update()
            c, fd, n = grip.palm(P, 'L'); scroll.location = c + n * 0.03; scroll.rotation_euler = Vector((0, 0, 1)).rotation_difference(n.cross(fd)).to_euler()
            scroll.keyframe_insert('location', frame=f); scroll.keyframe_insert('rotation_euler', frame=f)
            return
        # shove: lean in, both palms on the foliage, follow the tree until out of reach, then the arms drop
        fwd = Vector((0, -1, 0)); push = sm((f - 43) / 8.0); out = sm((f - 56) / 7.0)
        lean(P, fwd, 6 + 26 * push - 14 * out, neck=10)
        Mp = pivot_mat(tf)
        measure = push > 0.2 and out < 0.1
        for it in range(4 if measure else 1):
            for s, dx in (('L', -0.16), ('R', 0.16)):
                loc, _n = HIT[s]
                tgt = Mp @ (loc + Vector((0, 0.016 + OFF[s] + AP[s] * (1 - push), 0)))   # palm centre ~16 mm above its skin
                if out > 0:
                    sh = Mw @ b[f'upperarm01.{s}'].head; rest = sh + Vector((0.08 if s == 'L' else -0.08, -0.06, -0.58))
                    tgt = tgt.lerp(rest, out)
                if push < 1: tgt = tgt + Vector((0, 0.2, -0.25)) * (1 - push)    # hands come up from behind/below
                nrm = (Mp.to_3x3() @ Vector((0, -1, 0)))
                grip.place_hand(P, s, tgt, (Z * 0.9 + Vector((dx, 0, 0))).lerp(-Z + Vector((0, -0.15, 0)), out), nrm.lerp(Vector((-1 if s == 'L' else 1, 0.3, 0)), out), Mw @ b['root'].head + Vector((dx * 4, 0.5, 0.2)), grip=0.25 + 0.15 * out)
            if not measure: break
            Mi = Mp.inverted(); g = []; CON['body'].hide_viewport = False; bpy.context.view_layer.update(); ok = True
            for s_ in ('L', 'R'):                                        # measured: nearest palm skin to the needles (tree frame)
                hv, _ = grip._hand_verts(CON['rig'], CON['body'], s_)
                dmin = 1.0
                for v in hv:
                    q = Mi @ v; loc, nrm, _, d = BV.find_nearest(q)
                    sd = d if (q - loc).dot(nrm) > 0 else -d; dmin = min(dmin, sd)
                g.append(dmin)
                if push < 0.95:                                          # approaching: only push the hand back out
                    if dmin < 0.0: AP[s_] += (-dmin + 0.004) / max(0.05, 1 - push); ok = False
                elif dmin > 0.004: OFF[s_] -= dmin - 0.002; ok = False
                elif dmin < -0.008: OFF[s_] += -dmin - 0.004; ok = False
            CON['body'].hide_viewport = True
            CQA[f] = [round(x * 1000, 1) for x in g]
            if ok: break
        scroll.location = (0, 100, -10); scroll.keyframe_insert('location', frame=f)
    M.plan(path, spd, look=lambda f: 0.0, extra=extra)
    M.bake(10, 95)
    rep = locomotion.foot_drift(CON['rig'], 15, 46)
    print('CON_FOOT_DRIFT', rep, flush=True); print('CON_PALM_NEEDLES_mm', CQA, flush=True)


# ---------------- notice close-up: hand slams the paper onto the table ----------------
def pose_notice(f):
    t = f / FPS; P = CON['P']; P.reset()
    R3 = Matrix.Rotation(math.radians(-90), 3, 'Z'); fwd = R3 @ Vector((0, -1, 0)); rgt = fwd.cross(Z)   # faces -X
    pos = Vector((TABLE_C.x + 1.12, TABLE_C.y - 0.2, 0)); P.root(R3, Vector((pos.x, pos.y, P.root_z)))
    lean(P, fwd, 50, neck=35)
    slam = sm((t - 0.05) / 0.22); hold = t > 0.27
    paper_c = Vector((TABLE_C.x + 0.41, TABLE_C.y - 0.15, TOP + 0.004))
    notice.location = paper_c + Vector((0, 0, 0.18 * (1 - slam))); notice.rotation_euler = (0, 0, math.radians(-8))
    tgt = notice.location + Vector((0.11, 0.03, 0.026))                    # right edge of the sheet, header + fine stay visible
    grip.place_hand(P, 'R', tgt, -X * 0.9 + Y * 0.3, -Z, pos + rgt * 0.6 - fwd * 0.2 + Vector((0, 0, 0.6)), grip=0.0)
    lz_err = 0
    if hold:                                                          # measured: lowest palm skin exactly on the paper
        for _ in range(6):
            hv, _ = grip._hand_verts(CON['rig'], CON['body'], 'R'); dz = (TOP + 0.006) - min(v.z for v in hv)
            if abs(dz) < 0.0015: break
            tgt = tgt + Vector((0, 0, dz)); grip.place_hand(P, 'R', tgt, -X * 0.9 + Y * 0.3, -Z, pos + rgt * 0.6 - fwd * 0.2 + Vector((0, 0, 0.6)), grip=0.0)
        hv, _ = grip._hand_verts(CON['rig'], CON['body'], 'R'); QA['palm_paper'] = round(min(v.z for v in hv) - (TOP + 0.004), 4)
        if os.environ.get('NDBG'): print('NDBG', tgt, grip.palm(P, 'R')[0], P.head('upperarm01.R'), P.head('upperarm01.L'), P.head('spine01'), flush=True)
    P.ik_arm('L', pos - rgt * 0.22 + fwd * 0.1 + Vector((0, 0, 0.85)), pos - rgt * 0.6 + Vector((0, 0, 1.0)))
    k = max(0.0, t - 0.27)                                            # mugs + cookies jump on the impact
    jump = 0.035 * math.exp(-k * 9) * abs(math.sin(k * 26)) if t > 0.27 else 0.0
    for c, p0 in COOKIES: c.location = p0 + Vector((0, 0, jump * 0.6))
    return jump


# ---------------- camera ----------------
cam, tgt = lib.camera(22)
if SHOT == 'hook':
    cam.data.lens = 26
    lib.key(cam, 'location', [(0, (-0.8, 0.15, 1.42)), (24, (-0.72, 0.45, 1.4)), (36, (-0.45, 0.2, 1.5)), (52, (0.35, -0.2, 1.55)), (74, (0.95, -0.75, 1.62)), (95, (1.0, -0.9, 1.7))])
    lib.key(tgt, 'location', [(0, (-0.76, 2.9, 1.25)), (24, (-0.74, 2.9, 1.25)), (33, (0.45, 4.3, 1.4)), (46, (1.05, 3.6, 1.35)), (62, (1.15, 2.7, 0.95)), (78, (1.15, 1.7, 0.5)), (95, (1.15, 1.6, 0.45))])
    lib.shake(cam, 0.0025, 9, 3)
elif SHOT == 'notice':
    cam.data.lens = 40
    lib.key(cam, 'location', [(0, (TABLE_C.x + 0.05, TABLE_C.y - 0.95, TOP + 0.5)), (40, (TABLE_C.x + 0.12, TABLE_C.y - 0.82, TOP + 0.45))])
    lib.key(tgt, 'location', [(0, (TABLE_C.x + 0.33, TABLE_C.y - 0.1, TOP + 0.08)), (40, (TABLE_C.x + 0.33, TABLE_C.y - 0.12, TOP + 0.05))])
    cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 3.5
else:
    lib.key(cam, 'location', [(0, (-0.2, -0.9, 1.45)), (60, (-0.3, -1.6, 1.6))])
    lib.key(tgt, 'location', [(0, (-0.1, 2.4, 1.15)), (60, (0.0, 2.5, 1.2))])

if SHOT == 'hook': build_constable()


def update(f):
    upd_props(f)
    pose_family(f)
    if SHOT == 'notice': pose_notice(f)


bpy.app.handlers.frame_change_pre.append(lambda s, d=None: update(s.frame_current))
if os.environ.get('QAONLY'):
    for f in range(0, int(os.environ.get('QAN', 96)), 3):
        sc.frame_set(f); print('QA', f, dict(QA), flush=True)
    sys.exit(0)


def frames(s):
    if ',' in s: return [int(x) for x in s.split(',')]
    a, _, b = s.partition('-'); return list(range(int(a), int(b or a) + 1))


os.makedirs(OUT, exist_ok=True)
for f in frames(FR):
    p = f'{OUT}/f_{f:04d}.jpg'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    print('FRAME', f, dict(QA), flush=True)
