"""School-bed reel: kid's bedroom + front yard / bus stop on one 30 fps timeline (frame = edit time * 30).
usage: blender -b --python comp/scene.py -- SHOT OUTDIR [pct] [spp] [frames...]
SHOT = a camera from CAMS (see 'list'); frames on the command line override the shot's own frame list."""
import bpy, sys, os, math, random
from mathutils import Vector, Euler, Matrix
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(D)
sys.path.insert(0, D); sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
import lib, people, humanfx as hx
A = lib.args(); SHOT = A[0]; OUT = A[1]; PCT = int(A[2]) if len(A) > 2 else 40; SPP = int(A[3]) if len(A) > 3 else 24
FR_ARG = [int(x) for x in A[4:] if x.isdigit()]
FPS = 30
def F(t): return int(round(t * FPS))
def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def lerp(a, b, u): return a + (b - a) * u

# --- beats (s), from the VO word timings ---
T_TM_IN = 2.9; T_TM_UNDER = 4.1; T_BP_UP = 5.75; T_BP_TIED = 6.35
T_TOASTER = 7.85; T_MAX = 8.4; T_AIM = 8.9; T_DOOR = 10.6; T_START = 12.2
T_FAN = 12.9; T_DROP = 13.55; T_LAND = 13.9; T_POP = 14.3; T_BITE = 14.55
T_GO = 15.05; T_OUT = 16.3                        # mattress leaves the bedroom
T_EXT = 16.4; T_STEPS = 16.75; T_STOP = 17.9      # outside: door -> steps -> bus stop
DUR = 22.0

sc = lib.setup(pct=PCT, spp=SPP, w=1080, h=1920)
sc.render.fps = FPS; sc.frame_start = 0; sc.frame_end = F(DUR)
sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 2
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.4
lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 1.0, rot=140)


# ================= helpers =================
def glb(path, name):
    for o in bpy.context.selected_objects: o.select_set(False)
    bpy.ops.import_scene.gltf(filepath=path); objs = list(bpy.context.selected_objects)
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    for o in objs:
        if o.parent is None: o.parent = root
    return root, [o for o in objs if o.type == 'MESH']


def bbox(objs):
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])


def fit(root, ms, size, axis=2, loc=(0, 0, 0), yaw=0.0):
    root.rotation_euler.z = math.radians(yaw); bpy.context.view_layer.update()
    mn, mx = bbox(ms); s = size / (mx[axis] - mn[axis]); root.scale = (s, s, s); bpy.context.view_layer.update()
    mn, mx = bbox(ms); root.location += Vector((loc[0] - (mn.x + mx.x) / 2, loc[1] - (mn.y + mx.y) / 2, loc[2] - mn.z)); bpy.context.view_layer.update()
    return s


def keyp(o, path, pairs, interp='BEZIER'):
    for t, v in pairs:
        setattr(o, path, v); o.keyframe_insert(path, frame=F(t) if isinstance(t, float) else t)
    if getattr(o, 'animation_data', None) and o.animation_data.action:
        for fc in o.animation_data.action.fcurves:
            if fc.data_path == path:
                for k in fc.keyframe_points: k.interpolation = interp


def hide_between(objs, t0, t1=None):
    """visible only from t0 (to t1)"""
    for o in objs:
        o.hide_render = True; o.keyframe_insert('hide_render', frame=0)
        o.hide_render = False; o.keyframe_insert('hide_render', frame=F(t0))
        if t1 is not None: o.hide_render = True; o.keyframe_insert('hide_render', frame=F(t1))


def cyl(name, r, h, loc, rot=(0, 0, 0), mat=None, v=24, bevel=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=v, radius=r, depth=h, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    if mat: o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
    if bevel: bv = o.modifiers.new('bv', 'BEVEL'); bv.width = min(r, h) * 0.15; bv.segments = 2; bv.limit_method = 'ANGLE'
    return o


def rbox(name, size, loc, mat=None, bevel=0.01, parent=None):
    o = lib.box(name, -size[0] / 2, size[0] / 2, -size[1] / 2, size[1] / 2, -size[2] / 2, size[2] / 2, mat)
    o.location = loc
    if bevel: bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 3
    if parent: o.parent = parent
    return o


def imgmat(name, path, rough=0.5, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    tx = t.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(path); tx.extension = 'CLIP'
    t.links.new(tx.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    if emit: t.links.new(tx.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emit
    if tx.image.filepath.endswith('.png'): t.links.new(tx.outputs['Alpha'], b.inputs['Alpha'])
    return m


def card(name, path, w, h, loc, rot, rough=0.5, parent=None):
    bpy.ops.mesh.primitive_plane_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.scale = (w, h, 1); bpy.ops.object.transform_apply(scale=True); o.data.materials.append(imgmat(name, path, rough))
    if parent: o.parent = parent
    return o


def emis(name, col, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = strength; return m


def fake(*ms):
    for m in ms: m.use_fake_user = True          # MPFB purges orphan materials when it builds a human
    return ms[0] if len(ms) == 1 else ms


WOODB = fake(lib.pbr('woodbed', 'wood_table_001', 5.0, tint=(1.0, 0.86, 0.66), rough=0.5))
WHITE = fake(lib.flat('whitepaint', (0.9, 0.9, 0.88), 0.4))
RUBBER = fake(lib.flat('rubber', (0.03, 0.03, 0.035), 0.75))
GREYPL = fake(lib.flat('greyplastic', (0.18, 0.19, 0.2), 0.45))
ALU = fake(lib.flat('alu', (0.75, 0.76, 0.78), 0.3, 1.0))
LINEN = fake(lib.pbr('linen', 'rough_linen', 3.0, tint=(1.0, 1.0, 1.0), bump=0.5))
DUVM = fake(lib.pbr('kidduvet', 'cotton_jersey', 2.0, tint=(0.98, 0.55, 0.12), bump=0.6))
PILM = fake(lib.pbr('pillow', 'rough_linen', 3.0, tint=(0.55, 0.78, 0.95), bump=0.4))

# =====================================================================
# KID'S BEDROOM  (bed foot points -Y at the door in the front wall)
# =====================================================================
X0, X1, Y0, Y1, HZ = -2.0, 2.0, -2.2, 2.2, 2.6
lib.box('floor', X0, X1, Y0, Y1, -0.05, 0.0, lib.pbr('parquet', 'herringbone_parquet', 0.7, tint=(1.0, 0.93, 0.84)))
wallm = lib.pbr('wall', 'painted_plaster_wall', 0.5, paint=(0.55, 0.72, 0.86), bump=0.3)       # sky-blue kid's room
wall2 = lib.pbr('wall2', 'painted_plaster_wall', 0.5, paint=(0.93, 0.9, 0.84), bump=0.3)
trim = lib.flat('trim', (0.94, 0.93, 0.9), 0.35)
lib.box('wall_back', X0, X1, Y1, Y1 + 0.1, 0, HZ, wallm)
lib.box('wall_right', X1, X1 + 0.1, Y0, Y1, 0, HZ, wall2)
lib.box('ceiling', X0 - 0.1, X1 + 0.1, Y0 - 0.1, Y1 + 0.1, HZ, HZ + 0.1, lib.flat('ceil', (0.93, 0.93, 0.91), 0.8))
BX, BW, BY0, BY1 = -0.3, 1.0, 0.1, 2.15                     # bed centre x, width, foot y, head y
DX0, DX1, DZ1 = BX - 0.62, BX + 0.62, 2.25                     # wide door straight ahead of the bed
for nm, x0, x1, z0, z1 in (('wf_a', X0, DX0, 0, HZ), ('wf_b', DX1, X1, 0, HZ), ('wf_c', DX0, DX1, DZ1, HZ)):
    lib.box(nm, x0, x1, Y0 - 0.1, Y0, z0, z1, wall2)
for nm, a in (('dt1', (DX0 - 0.07, DX0, 0, DZ1 + 0.07)), ('dt2', (DX1, DX1 + 0.07, 0, DZ1 + 0.07)), ('dt3', (DX0, DX1, DZ1, DZ1 + 0.07))):
    lib.box(nm, a[0], a[1], Y0 - 0.12, Y0 + 0.02, a[2], a[3], trim)
door = lib.box('door', 0, 1.2, -0.02, 0.02, 0, DZ1 - 0.01, lib.flat('doorp', (0.95, 0.95, 0.93), 0.35))
door.location = (DX0, Y0 - 0.04, 0)
keyp(door, 'rotation_euler', [(0, Euler((0, 0, 0))), (F(T_DOOR), Euler((0, 0, 0))), (F(T_DOOR + 0.55), Euler((0, 0, math.radians(-100)))), (F(T_DOOR + 0.75), Euler((0, 0, math.radians(-94))))])
knob = cyl('knob', 0.03, 0.06, (1.08, 0.05, 1.0), rot=(math.radians(90), 0, 0), mat=ALU); knob.parent = door
# hallway beyond the door, bright front door at its end
lib.box('hall_floor', DX0 - 0.6, DX1 + 0.6, -6.0, Y0, -0.05, 0, lib.pbr('parquet2', 'herringbone_parquet', 0.7, tint=(1.0, 0.93, 0.84)))
lib.box('hall_l', DX0 - 0.7, DX0 - 0.6, -6.0, Y0, 0, HZ, wall2); lib.box('hall_r', DX1 + 0.6, DX1 + 0.7, -6.0, Y0, 0, HZ, wall2)
lib.box('hall_c', DX0 - 0.7, DX1 + 0.7, -6.0, Y0, HZ, HZ + 0.1, lib.flat('ceil2', (0.93, 0.93, 0.91), 0.8))
lib.box('outside_glow', DX0 - 0.6, DX1 + 0.6, -6.1, -6.0, 0, HZ, emis('daylight', (1.0, 0.97, 0.9), 6.0))
# window (left wall) with blinds
WY0, WY1, WZ0, WZ1 = -0.2, 1.2, 0.9, 2.2
for nm, y0, y1, z0, z1 in (('wl_a', Y0, WY0, 0, HZ), ('wl_b', WY1, Y1, 0, HZ), ('wl_c', WY0, WY1, 0, WZ0), ('wl_d', WY0, WY1, WZ1, HZ)):
    lib.box(nm, X0 - 0.1, X0, y0, y1, z0, z1, wallm)
for nm, a in (('wf1', (WY0 - 0.06, WY0, WZ0 - 0.06, WZ1 + 0.06)), ('wf2', (WY1, WY1 + 0.06, WZ0 - 0.06, WZ1 + 0.06)), ('wf3', (WY0, WY1, WZ0 - 0.06, WZ0)), ('wf4', (WY0, WY1, WZ1, WZ1 + 0.06))):
    lib.box(nm, X0 - 0.06, X0 + 0.03, a[0], a[1], a[2], a[3], trim)
lib.box('sill', X0 - 0.02, X0 + 0.1, WY0 - 0.08, WY1 + 0.08, WZ0 - 0.09, WZ0 - 0.05, trim)
slat = lib.flat('slat', (0.96, 0.95, 0.92), 0.5)
for i in range(24):
    z = WZ0 + 0.03 + i * (WZ1 - WZ0 - 0.06) / 23
    s = lib.box(f'slat{i}', X0 + 0.04, X0 + 0.09, WY0 + 0.02, WY1 - 0.02, z - 0.0008, z + 0.0008, slat); s.rotation_euler.y = math.radians(-30)
for nm, x0, x1, y0, y1 in (('base_b', X0, X1, Y1 - 0.015, Y1), ('base_r', X1 - 0.015, X1, Y0, Y1), ('base_l', X0, X0 + 0.015, Y0, Y1)):
    lib.box(nm, x0, x1, y0, y1, 0, 0.11, trim)

sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 6.0; sun.data.angle = math.radians(1.0); sun.data.color = (1.0, 0.88, 0.72)
sun.rotation_euler = Euler((math.radians(55), 0, math.radians(-75)), 'XYZ')
portal = bpy.data.objects.new('portal', bpy.data.lights.new('portal', 'AREA')); sc.collection.objects.link(portal)
portal.data.size = 1.4; portal.data.size_y = 1.3; portal.data.shape = 'RECTANGLE'; portal.data.cycles.is_portal = True
portal.location = (X0 + 0.02, (WY0 + WY1) / 2, (WZ0 + WZ1) / 2); portal.rotation_euler = (0, math.radians(90), 0)
fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'AREA')); sc.collection.objects.link(fill)
fill.data.energy = 90; fill.data.size = 2.0; fill.data.color = (1.0, 0.95, 0.9); fill.location = (1.2, -1.6, 2.4); fill.rotation_euler = (math.radians(50), 0, math.radians(30))
ceil_l = bpy.data.objects.new('ceil_l', bpy.data.lights.new('ceil_l', 'AREA')); sc.collection.objects.link(ceil_l)
ceil_l.data.energy = 70; ceil_l.data.size = 1.2; ceil_l.location = (0.6, 0.0, HZ - 0.05)
hall_l = bpy.data.objects.new('hall_l', bpy.data.lights.new('hall_l', 'AREA')); sc.collection.objects.link(hall_l)
hall_l.data.energy = 120; hall_l.data.size = 1.5; hall_l.location = (BX, -4.2, HZ - 0.1)
for _l in (fill, ceil_l, hall_l): _l.visible_glossy = False

# ---- bed frame ----
FR_Z = 0.32
lib.box('bed_rail_l', BX - BW / 2 - 0.05, BX - BW / 2, BY0, BY1, 0.12, FR_Z, WOODB, bevel=0.008)
lib.box('bed_rail_r', BX + BW / 2, BX + BW / 2 + 0.05, BY0, BY1, 0.12, FR_Z, WOODB, bevel=0.008)
lib.box('bed_foot', BX - BW / 2 - 0.05, BX + BW / 2 + 0.05, BY0 - 0.05, BY0, 0.12, FR_Z + 0.06, WOODB, bevel=0.008)
lib.box('bed_head', BX - BW / 2 - 0.05, BX + BW / 2 + 0.05, BY1, BY1 + 0.06, 0.0, 1.05, WOODB, bevel=0.012)
lib.box('bed_slats', BX - BW / 2, BX + BW / 2, BY0, BY1, FR_Z - 0.04, FR_Z - 0.02, WOODB)
for x in (BX - BW / 2 - 0.05, BX + BW / 2):
    for y in (BY0 - 0.05, BY1 - 0.05):
        lib.box('leg', x, x + 0.05, y, y + 0.05, 0, 0.14, WOODB)

# ---- the mattress group (mattress + kid + duvet + pillow ride together) ----
MAT = bpy.data.objects.new('MATGRP', None); sc.collection.objects.link(MAT)
MLEN, MTH = 1.95, 0.2
MAT.location = (BX, (BY0 + BY1) / 2, FR_Z)                    # bottom centre of the mattress
mattress = rbox('mattress', (BW - 0.04, MLEN, MTH), (0, 0, MTH / 2), LINEN, bevel=0.04, parent=MAT)
pillow = rbox('pillow', (0.62, 0.38, 0.12), (0.0, MLEN / 2 - 0.25, MTH + 0.05), PILM, bevel=0.05, parent=MAT)
ps_ = pillow.modifiers.new('s', 'SUBSURF'); ps_.levels = 2; ps_.render_levels = 2
bpy.context.view_layer.update()

# ---- kid (asleep on his right side, facing +X / the nightstand), mouth open ----
kid, kms = people.make('skid', subdiv=1)
kbody = next(o for o in kms if o.name.endswith('.body')); hx.skin_detail(kbody, flush=0.15)
for o in kms:
    n = o.name.lower()
    if 't-shirt' in n: hx.fabric(o, (0.08, 0.38, 0.72)); kshirt = o           # blue PJ tee
    if 'jeans' in n: hx.fabric(o, (0.14, 0.16, 0.22), scale=1500)
    if n.endswith('.short04'):
        o.hide_render = True; o.hide_viewport = True                         # opaque hair cards looked like flaps; strands only
hx.strand_hair(kbody, length=0.055, melanin=0.5, redness=0.45, comb=(0.1, 0.55, 0.05), count=16000, children=18, hairline=0.075, back_drop=0.15)
hx.scalp_tint(kbody, 'hair_scalp', (0.07, 0.04, 0.02))
kid.rotation_mode = 'XYZ'; kid.parent = MAT
KLOC = Vector((-0.05, MLEN / 2 - 1.2, MTH + 0.17)); KROT = Euler((math.radians(-90), math.radians(90), 0), 'XYZ')
kid.location = KLOC; kid.rotation_euler = KROT


def KR(n, x=0, y=0, z=0, f=None): hx.rot(kid, n, x, y, z, f)


def kid_pose(f, jaw=0.32):
    KR('neck01', x=math.radians(10), f=f); KR('head', x=math.radians(4), z=math.radians(-8), f=f)
    for sp in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01'): KR(sp, x=math.radians(5), f=f)
    for s, m in (('L', 1), ('R', -1)):                             # knees drawn up, sleeping curl
        hx.aim(kid, f'upperleg01.{s}', (m * 0.05, -0.75, -0.66), f)
        hx.aim(kid, f'lowerleg01.{s}', (m * 0.04, 0.55, -0.83), f)
        KR(f'foot.{s}', x=-0.4, f=f)
        hx.aim(kid, f'upperarm01.{s}', (m * 0.25, -0.75, -0.55), f)
        hx.aim(kid, f'lowerarm01.{s}', (m * 0.1, -0.85, 0.45), f)
    hx.face(kid, f=f, jaw=jaw, squint=0.25)


kid_pose(0)
# snoring: jaw breathes open/closed; after the toast lands he bites down on it and chews
t = 0.0
while t < T_BITE:
    kid_pose(F(t), jaw=0.3); kid_pose(F(t + 0.9), jaw=0.22); t += 1.8
for i, t in enumerate([T_BITE + 0.05 + 0.28 * k for k in range(40)]):
    if t > DUR: break
    hx.face(kid, f=F(t), jaw=0.12 if i % 2 else 0.05, squint=0.3)
bpy.context.view_layer.update()


def kid_head_world():
    bpy.context.view_layer.update(); hb = kid.pose.bones['head']
    h = kid.matrix_world @ hb.head; tl = kid.matrix_world @ hb.tail
    return h, tl


sc.frame_set(0)
_h, _t = kid_head_world(); UPH = (_t - _h).normalized()
FWD = (kid.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
HEAD_LOCAL = _h - MAT.matrix_world.translation           # MPFB front = -Y
MOUTH = _h + UPH * 0.06 + FWD * 0.085
print('KID head', _h, 'mouth', MOUTH, 'fwd', FWD)

# ---- duvet draped once over the curled kid (static), then rides with the mattress ----
import numpy as np
from mathutils.bvhtree import BVHTree
DUV_W = BW + 0.3; DY0 = -MLEN / 2 - 0.06; DY1 = (_h.y - MAT.matrix_world.translation.y) - 0.2
bpy.ops.mesh.primitive_grid_add(x_subdivisions=80, y_subdivisions=90, size=1); duv = bpy.context.object; duv.name = 'duvet'
duv.scale = (DUV_W, DY1 - DY0, 1); duv.location = (0, 0, 0); bpy.ops.object.transform_apply(scale=True)
duv.location = Vector((0, (DY0 + DY1) / 2, 0)); duv.parent = MAT
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get(); evk = kbody.evaluated_get(dg); tree = BVHTree.FromObject(evk, dg)
kmw = kbody.matrix_world; kmi = kmw.inverted()
pts = [Vector(v.co) for v in duv.data.vertices]
xs = sorted(set(round(p.x, 5) for p in pts)); ys = sorted(set(round(p.y, 5) for p in pts)); NX, NY = len(xs), len(ys)
H = np.full((NY, NX), MTH + 0.03); idx = {}
for i, v in enumerate(duv.data.vertices):
    ix = xs.index(round(v.co.x, 5)); iy = ys.index(round(v.co.y, 5)); idx[i] = (iy, ix)
    w = duv.matrix_world @ v.co; o = kmi @ Vector((w.x, w.y, 3.0)); d = (kmi.to_3x3() @ Vector((0, 0, -1))).normalized()
    hit = tree.ray_cast(o, d)
    if hit[0] is not None:
        z = (kmw @ hit[0]).z - MAT.matrix_world.translation.z + 0.05
        H[iy, ix] = max(H[iy, ix], z)
CELL = DUV_W / (NX - 1)
for _ in range(16):
    Hp = np.pad(H, 1, mode='edge'); nb = np.maximum.reduce([Hp[:-2, 1:-1], Hp[2:, 1:-1], Hp[1:-1, :-2], Hp[1:-1, 2:]]) - 0.7 * CELL; H = np.maximum(H, nb)
for _ in range(3):
    Hp = np.pad(H, 1, mode='edge'); H = (H * 4 + Hp[:-2, 1:-1] + Hp[2:, 1:-1] + Hp[1:-1, :-2] + Hp[1:-1, 2:]) / 8
for i, v in enumerate(duv.data.vertices):
    iy, ix = idx[i]; z = H[iy, ix]
    over = max(0.0, abs(v.co.x) - (BW - 0.04) / 2 + 0.02); ofoot = max(0.0, -MLEN / 2 + 0.02 - (v.co.y + duv.location.y))
    dd = max(over, ofoot); z -= min(dd * 2.4, 0.24)
    v.co.z = max(z, MTH + 0.03 - min(dd * 2.4, 0.24))
dp = duv.modifiers.new('wr', 'DISPLACE'); wt = bpy.data.textures.new('wr', 'CLOUDS'); wt.noise_scale = 0.16; dp.texture = wt; dp.strength = 0.02; dp.texture_coords = 'GLOBAL'
sd = duv.modifiers.new('th', 'SOLIDIFY'); sd.thickness = 0.03; sd.offset = -1
ss = duv.modifiers.new('sub', 'SUBSURF'); ss.levels = 0; ss.render_levels = 1
duv.data.materials.append(DUVM)
for p in duv.data.polygons: p.use_smooth = True
print('DUVET z', H.min(), H.max())

# ---- treadmill: slides in, hops onto the frame under the mattress ----
TM = bpy.data.objects.new('TREADMILL', None); sc.collection.objects.link(TM)
TDH = 0.14                                                    # deck height (mattress lifts by this)
rbox('tm_deck', (0.86, 1.9, 0.1), (0, 0, 0.05), GREYPL, 0.015, TM)
rbox('tm_rail_l', (0.06, 1.9, 0.12), (-0.46, 0, 0.06), ALU, 0.01, TM); rbox('tm_rail_r', (0.06, 1.9, 0.12), (0.46, 0, 0.06), ALU, 0.01, TM)
BELT = bpy.data.materials.new('belt'); BELT.use_nodes = True; bt = BELT.node_tree; bb = bt.nodes['Principled BSDF']
btc = bt.nodes.new('ShaderNodeTexCoord'); bmp = bt.nodes.new('ShaderNodeMapping'); bmp.name = 'BeltMap'; bwv = bt.nodes.new('ShaderNodeTexWave')
bwv.inputs['Scale'].default_value = 40; bwv.bands_direction = 'Y'
bt.links.new(btc.outputs['Object'], bmp.inputs[0]); bt.links.new(bmp.outputs[0], bwv.inputs[0])
bcr = bt.nodes.new('ShaderNodeValToRGB'); bcr.color_ramp.elements[0].color = (0.015, 0.015, 0.017, 1); bcr.color_ramp.elements[1].color = (0.06, 0.06, 0.065, 1)
bt.links.new(bwv.outputs['Fac'], bcr.inputs[0]); bt.links.new(bcr.outputs[0], bb.inputs['Base Color']); bb.inputs['Roughness'].default_value = 0.7
bbp = bt.nodes.new('ShaderNodeBump'); bbp.inputs['Strength'].default_value = 0.3; bt.links.new(bwv.outputs['Fac'], bbp.inputs['Height']); bt.links.new(bbp.outputs[0], bb.inputs['Normal'])
fake(BELT)
rbox('tm_belt', (0.8, 1.96, 0.035), (0, 0, TDH - 0.018), BELT, 0.015, TM)
# console post at the foot-right corner + green START button facing +X (mom)
rbox('tm_post', (0.06, 0.06, 0.95), (0.5, -0.82, 0.55), ALU, 0.01, TM)
rbox('tm_panel', (0.1, 0.42, 0.26), (0.5, -0.82, 1.08), GREYPL, 0.02, TM)
disp = rbox('tm_display', (0.012, 0.24, 0.08), (0.556, -0.82, 1.13), emis('lcd', (0.25, 1.0, 0.45), 0.0), 0.0, TM)
BTN_M = emis('btn', (0.1, 0.9, 0.2), 0.3); fake(BTN_M)
btn = cyl('tm_start', 0.035, 0.03, (0.56, -0.9, 1.03), rot=(0, math.radians(90), 0), mat=BTN_M); btn.parent = TM
TM_FLOOR = Vector((BX + 1.05, 1.1, 0.0)); TM_UNDER = Vector((BX, (BY0 + BY1) / 2, FR_Z - 0.02))
keyp(TM, 'location', [(0, Vector((3.5, 1.1, 0.0))), (F(T_TM_IN), Vector((3.5, 1.1, 0.0))), (F(T_TM_IN + 0.32), TM_FLOOR - Vector((0.04, 0, 0))), (F(T_TM_IN + 0.45), TM_FLOOR),
                      (F(T_TM_UNDER), TM_FLOOR), (F(T_TM_UNDER + 0.22), TM_FLOOR + Vector((-0.6, 0, 0.55))), (F(T_TM_UNDER + 0.45), TM_UNDER)])
keyp(MAT, 'location', [(0, MAT.location.copy()), (F(T_TM_UNDER + 0.3), MAT.location.copy()), (F(T_TM_UNDER + 0.42), MAT.location + Vector((0, 0, TDH + 0.06))),
                       (F(T_TM_UNDER + 0.55), MAT.location + Vector((0, 0, TDH - 0.02)))])
MAT_LIFT = MAT.location.copy() if False else Vector((BX, (BY0 + BY1) / 2, FR_Z + TDH - 0.02))
MOUTH = MOUTH + Vector((0, 0, TDH - 0.02))                     # mouth after the mattress is lifted
keyp(disp.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'], 'default_value', [(0, 0.0), (F(T_START), 0.0), (F(T_START + 0.05), 4.0)], 'CONSTANT')
keyp(BTN_M.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'], 'default_value', [(0, 0.3), (F(T_START), 0.3), (F(T_START + 0.05), 8.0)], 'CONSTANT')
keyp(btn, 'location', [(F(T_START - 0.1), btn.location.copy()), (F(T_START), btn.location - Vector((0.012, 0, 0))), (F(T_START + 0.2), btn.location.copy())])
# belt runs from T_GO (texture slides toward the door)
for f, v in ((0, 0.0), (F(T_GO - 0.1), 0.0), (F(T_GO + 0.4), -0.6), (F(DUR), -0.6 - 3.0 * (DUR - T_GO - 0.4))):
    bmp.inputs['Location'].default_value[1] = v; bmp.inputs['Location'].keyframe_insert('default_value', index=1, frame=f)

# ---- mattress ride: belt throws it off the foot end, down to the floor, through the door ----
def mat_ride(t):
    """world position of the mattress group bottom-centre (bedroom part)"""
    y0 = MAT_LIFT.y; u = max(0.0, t - T_GO)
    y = y0 - (0.9 * u * u + 0.6 * u)                          # accelerating
    z = MAT_LIFT.z
    yfoot = y - MLEN / 2
    if yfoot < BY0 - 0.1:                                       # foot end is off the frame: drop / tip to the floor
        k = min(1.0, (BY0 - 0.1 - yfoot) / 0.9); z = lerp(MAT_LIFT.z, 0.02, sm(k))
    return Vector((BX, y, z)), (0.0 if yfoot >= BY0 - 0.1 else -0.12 * math.sin(math.pi * min(1.0, (BY0 - 0.1 - yfoot) / 0.9)))


# ================= props in the room =================
NS_X, NS_Y = BX + BW / 2 + 0.33, BY1 - 0.33
ns = lib.gltf('ClassicNightstand_01', (NS_X, NS_Y, 0), rot=-90, s=1.0); bpy.context.view_layer.update()
nsm = [o for o in ns.children_recursive if o.type == 'MESH']; nmn, nmx = bbox(nsm); NS_TOP = nmx.z
print('NIGHTSTAND top', NS_TOP, nmn, nmx)
clock = lib.gltf('alarm_clock_01', (NS_X + 0.12, NS_Y - 0.16, NS_TOP), rot=-120, s=1.0)
ring_times = [(0.0, 2.6)]
for f in range(0, F(3.0)):
    t = f / FPS; on = any(a <= t < b for a, b in ring_times)
    clock.rotation_euler = (0, 0, math.radians(-120 + (5 * math.sin(f * 2.7) if on else 0)))
    clock.location = (NS_X + 0.12 + (0.004 * math.sin(f * 3.3) if on else 0), NS_Y - 0.16, NS_TOP + (0.004 * abs(math.sin(f * 4.1)) if on else 0))
    clock.keyframe_insert('rotation_euler', frame=f); clock.keyframe_insert('location', frame=f)
# toaster: pops onto the nightstand, dial to MAX, tilts to aim at the open mouth
tr, tms = glb(f'{R}/dl/68a31a8eb07d.glb', 'TOASTER')
fit(tr, tms, 0.19, axis=2, loc=(0, 0, 0), yaw=90)
TRED = fake(lib.flat('toasterred', (0.72, 0.05, 0.04), 0.22, 0.2))
for o in tms:
    for sl in o.material_slots:
        if sl.material:
            b_ = sl.material.node_tree.nodes.get('Principled BSDF')
            if b_ and sum(b_.inputs['Base Color'].default_value[:3]) > 1.5: sl.material = TRED
TOASTER = bpy.data.objects.new('TOASTER_PIVOT', None); sc.collection.objects.link(TOASTER)
TOAST_HOME = Vector((NS_X - 0.06, NS_Y - 0.05, NS_TOP))
tr.parent = TOASTER; TOASTER.location = TOAST_HOME
aimv = (MOUTH - (TOAST_HOME + Vector((0, 0, 0.25)))); tilt = math.atan2(-aimv.x, max(0.1, aimv.z)) * 0.0 + math.radians(28)
yaw_a = math.atan2(aimv.y, aimv.x) - math.pi                    # tilt the slots toward the mouth (-X side)
keyp(TOASTER, 'scale', [(0, Vector((0.01, 0.01, 0.01))), (F(T_TOASTER), Vector((0.01, 0.01, 0.01))), (F(T_TOASTER + 0.15), Vector((1.15, 1.15, 1.15))), (F(T_TOASTER + 0.25), Vector((1, 1, 1)))])
keyp(TOASTER, 'rotation_euler', [(F(T_AIM), Euler((0, 0, 0))), (F(T_AIM + 0.35), Euler((0, -math.radians(16), 0))), (F(T_AIM + 0.45), Euler((0, -math.radians(14), 0)))])
dial = cyl('toaster_dial', 0.016, 0.012, (0, 0, 0), rot=(math.radians(90), 0, 0), mat=lib.flat('dialr', (0.85, 0.08, 0.06), 0.4), bevel=False)
tmn, tmx = bbox(tms); dial.location = (TOAST_HOME.x, tmn.y - 0.006 - TOASTER.location.y + TOAST_HOME.y, 0.08); dial.parent = TOASTER
dial.location = Vector((0.0, (tmn.y - TOAST_HOME.y) - 0.006, 0.07))
keyp(dial, 'rotation_euler', [(F(T_MAX - 0.05), Euler((math.radians(90), 0, 0))), (F(T_MAX + 0.25), Euler((math.radians(90), math.radians(170), 0)))])
glow = bpy.data.objects.new('toaster_glow', bpy.data.lights.new('toaster_glow', 'POINT')); sc.collection.objects.link(glow)
glow.data.color = (1.0, 0.35, 0.08); glow.data.shadow_soft_size = 0.03; glow.parent = TOASTER; glow.location = (0, 0, 0.17)
keyp(glow.data, 'energy', [(0, 0.0), (F(T_MAX + 0.1), 0.0), (F(T_MAX + 0.5), 6.0)])
# toast (two slices): one flies into the mouth
TOASTM = bpy.data.materials.new('toast'); TOASTM.use_nodes = True; tt_ = TOASTM.node_tree; tb = tt_.nodes['Principled BSDF']
tg_ = tt_.nodes.new('ShaderNodeTexGradient'); tg_.gradient_type = 'SPHERICAL'; ttc = tt_.nodes.new('ShaderNodeTexCoord'); tt_.links.new(ttc.outputs['Object'], tg_.inputs[0])
tmr = tt_.nodes.new('ShaderNodeMapping'); tmr.inputs['Scale'].default_value = (9, 9, 30); tt_.links.new(ttc.outputs['Object'], tmr.inputs[0]); tt_.links.new(tmr.outputs[0], tg_.inputs[0])
tcr = tt_.nodes.new('ShaderNodeValToRGB'); tcr.color_ramp.elements[0].color = (0.32, 0.13, 0.03, 1); tcr.color_ramp.elements[1].color = (0.85, 0.6, 0.3, 1); tcr.color_ramp.elements[1].position = 0.35
tt_.links.new(tg_.outputs['Fac'], tcr.inputs[0]); tt_.links.new(tcr.outputs[0], tb.inputs['Base Color']); tb.inputs['Roughness'].default_value = 0.85
tnz = tt_.nodes.new('ShaderNodeTexNoise'); tnz.inputs['Scale'].default_value = 400; tbp = tt_.nodes.new('ShaderNodeBump'); tbp.inputs['Strength'].default_value = 0.5
tt_.links.new(tnz.outputs['Fac'], tbp.inputs['Height']); tt_.links.new(tbp.outputs[0], tb.inputs['Normal']); fake(TOASTM)
toasts = []
for k, dx in enumerate((-0.022, 0.022)):
    o = rbox(f'toast{k}', (0.012, 0.105, 0.1), (dx, 0, 0.11), TOASTM, 0.006, TOASTER); toasts.append(o)
    sb = o.modifiers.new('s', 'SUBSURF'); sb.levels = 1; sb.render_levels = 2
hide_between(toasts, T_POP - 0.05)
keyp(toasts[1], 'location', [(F(T_POP), Vector((0.022, 0, 0.11))), (F(T_POP + 0.08), Vector((0.022, 0, 0.2))), (F(T_POP + 0.2), Vector((0.022, 0, 0.17)))])
# the flying slice: world-space arc into the mouth, then it rides with the kid (parent to the head bone afterwards)
fly = toasts[0]; fly.parent = None
sc.frame_set(F(T_POP)); bpy.context.view_layer.update()
start = TOASTER.matrix_world @ Vector((-0.022, 0, 0.12))
END = MOUTH + FWD * 0.045
for f in range(F(T_POP), F(T_BITE) + 1):
    u = (f - F(T_POP)) / max(1, F(T_BITE) - F(T_POP)); p = start.lerp(END, u) + Vector((0, 0, 0.16 * math.sin(math.pi * u)))
    fly.location = p; fly.rotation_euler = (math.radians(360 * u), math.radians(-10 * u), math.radians(35 * u)); fly.keyframe_insert('location', frame=f); fly.keyframe_insert('rotation_euler', frame=f)
fly.location = start; fly.keyframe_insert('location', frame=F(T_POP) - 1)
hide_between([fly], T_POP - 0.05, T_BITE + 0.02)
# slice stuck in the mouth (child of the head bone) from T_BITE
bite = rbox('toast_bite', (0.012, 0.105, 0.1), (0, 0, 0), TOASTM, 0.006)
sb = bite.modifiers.new('s', 'SUBSURF'); sb.levels = 1; sb.render_levels = 2
sc.frame_set(F(T_BITE)); bpy.context.view_layer.update()
mw = Matrix.Translation(END) @ Euler((0, math.radians(-10), math.radians(35))).to_matrix().to_4x4()
bite.parent = kid; bite.parent_type = 'BONE'; bite.parent_bone = 'head'; bpy.context.view_layer.update(); bite.matrix_world = mw
hide_between([bite], T_BITE + 0.02)
sc.frame_set(0)

# ceiling fan over the bed; the backpack is tied to one blade
fr_, fms_ = glb(f'{R}/dl/226e34b1a7b3.glb', 'CFAN')
for o in list(fms_):
    if o.name.startswith('Icosphere'): bpy.data.objects.remove(o); fms_.remove(o)
FAN_C = Vector((BX + 0.15, 1.0, HZ))
fit(fr_, fms_, 1.15, axis=0, loc=(0, 0, 0))
fmn, fmx = bbox(fms_); FAN = bpy.data.objects.new('FAN_PIVOT', None); sc.collection.objects.link(FAN)
fr_.parent = FAN; fr_.location -= Vector(((fmn.x + fmx.x) / 2, (fmn.y + fmx.y) / 2, fmx.z)); FAN.location = FAN_C
for o in fms_: o.data.materials.clear(); o.data.materials.append(lib.flat('fanwhite', (0.92, 0.92, 0.9), 0.35))
FAN_R = (fmx.x - fmn.x) / 2 * 0.92; BLADE_Z = FAN_C.z - (fmx.z - fmn.z) * 0.62
print('FAN r', FAN_R, 'blade z', BLADE_Z)
W_FAN = 2 * math.pi * 1.6


def fan_ang(t):
    if t < T_FAN: return 0.0
    u = t - T_FAN; ramp = 0.5
    return W_FAN * ((u * u / (2 * ramp)) if u < ramp else (ramp / 2 + u - ramp))


for f in range(F(T_FAN) - 1, F(DUR) + 1):
    FAN.rotation_euler = (0, 0, fan_ang(f / FPS)); FAN.keyframe_insert('rotation_euler', frame=f)
FAN.rotation_euler = (0, 0, 0); FAN.keyframe_insert('rotation_euler', frame=0)
# backpack (bright red, black straps)
bp_r, bp_ms = glb(f'{R}/dl/82c13f3487f8.glb', 'BACKPACK')
fit(bp_r, bp_ms, 0.42, axis=2, loc=(0, 0, 0))
mats = sorted({m.name for o in bp_ms for m in o.data.materials})
for o in bp_ms:
    for i, slot in enumerate(o.material_slots):
        nm = slot.material.name if slot.material else ''
        hx.fabric(o, (0.75, 0.06, 0.05) if (len(o.data.polygons) > 30000 or 'material' == nm) else (0.04, 0.04, 0.05), scale=1400)
bmn_, bmx_ = bbox(bp_ms); BP = bpy.data.objects.new('BACKPACK_PIVOT', None); sc.collection.objects.link(BP)
bp_r.parent = BP; bp_r.location -= Vector(((bmn_.x + bmx_.x) / 2, (bmn_.y + bmx_.y) / 2, bmx_.z)); bpy.context.view_layer.update()
BP_FLOOR = Vector((BX + 0.85, -0.6, 0.42))                     # leaning by the door at the start
BP_LAND = Vector((BX - 0.26, (BY0 + BY1) / 2 + 0.1, 0.0))      # on the duvet behind the kid (set z after the lift)
STRING_L = 0.55
string = cyl('string', 0.0035, 1.0, (0, 0, 0), mat=lib.flat('twine', (0.85, 0.8, 0.65), 0.8), v=8, bevel=False)
string.data.transform(Matrix.Translation((0, 0, -0.5)))       # origin at its top, hangs along -Z


def blade_tip(t, ang=0.0):
    a = fan_ang(t) + ang; return Vector((FAN_C.x + FAN_R * math.cos(a), FAN_C.y + FAN_R * math.sin(a), BLADE_Z))


TIE_ANG = math.radians(-35)
# fly up from the floor and hang under the blade tip
up0, up1 = T_BP_UP, T_BP_TIED
for f in range(0, F(DUR) + 1):
    t = f / FPS
    if t < up0: p = BP_FLOOR.copy(); r = Euler((0, 0, math.radians(-20)))
    elif t < up1:
        u = sm((t - up0) / (up1 - up0)); tip = blade_tip(t, TIE_ANG); hang = tip - Vector((0, 0, STRING_L))
        p = BP_FLOOR.lerp(hang, u) + Vector((0, 0, 0.35 * math.sin(math.pi * u))); r = Euler((0, 0, math.radians(-20 + 380 * u)))
    elif t < T_DROP:
        tip = blade_tip(t, TIE_ANG); sw = 0.0
        if t > T_FAN: sw = math.radians(min(60.0, 60.0 * (t - T_FAN) / 0.5))           # swings out as the fan speeds up
        a = fan_ang(t) + TIE_ANG; out = Vector((math.cos(a), math.sin(a), 0))
        p = tip + out * STRING_L * math.sin(sw) - Vector((0, 0, STRING_L * math.cos(sw)))
        p += Vector((0, 0, 0.01 * math.sin(t * 3.0))) if t < T_FAN else Vector()
        r = Euler((0, 0, a + math.pi / 2))
    else:
        break
    BP.location = p; BP.rotation_euler = r; BP.keyframe_insert('location', frame=f); BP.keyframe_insert('rotation_euler', frame=f)
    if up0 <= t < T_DROP:
        tip = blade_tip(t, TIE_ANG); d_ = (p + Vector((0, 0, 0.0))) - tip; L = max(0.05, d_.length)
        string.location = tip; string.rotation_euler = Vector((0, 0, -1)).rotation_difference(d_.normalized()).to_euler(); string.scale = (1, 1, L)
        for pth in ('location', 'rotation_euler', 'scale'): string.keyframe_insert(pth, frame=f)
hide_between([string], up0 + 0.15, T_DROP)
# released: arcs down onto the kid's back (lands T_LAND); afterwards it rides with the mattress
sc.frame_set(F(T_DROP) - 1); rel = BP.location.copy(); rel_r = BP.rotation_euler.copy()
LAND_W = Vector((BP_LAND.x, BP_LAND.y, MAT_LIFT.z + MTH + 0.38))
for f in range(F(T_DROP), F(T_LAND) + 1):
    u = (f - F(T_DROP)) / max(1, F(T_LAND) - F(T_DROP)); p = rel.lerp(LAND_W, u) + Vector((0, 0, 0.25 * math.sin(math.pi * u)))
    BP.location = p; BP.rotation_euler = Euler((math.radians(70 * u), 0, rel_r.z + math.radians(200) * u)); BP.keyframe_insert('location', frame=f); BP.keyframe_insert('rotation_euler', frame=f)
BP.location = LAND_W - Vector((0, 0, 0.05)); BP.keyframe_insert('location', frame=F(T_LAND) + 2)
BP.location = LAND_W; BP.keyframe_insert('location', frame=F(T_LAND) + 5)
BP_REST_ROT = BP.rotation_euler.copy()

# ================= mom (FactSphere tee, coffee mug) =================
mom, mms = people.make('smom', subdiv=1)
mbody = next(o for o in mms if o.name.endswith('.body')); hx.skin_detail(mbody)
for o in mms:
    n = o.name.lower()
    if 't-shirt' in n: hx.fabric(o, (0.035, 0.07, 0.2)); mshirt = o
    if 'pants' in n: hx.fabric(o, (0.55, 0.5, 0.42), scale=1200)
hx.chest_print(mshirt, mom, f'{R}/assets/factsphere_tee.png', width=0.17)
MOM_IN = Vector((BX + 1.08, -0.3, 0.0)); MOM_RZ = math.radians(-133)
mom.rotation_mode = 'XYZ'; mom.location = MOM_IN; mom.rotation_euler = (0, 0, MOM_RZ)    # faces -X (the bed)


def mom_arms(f, reach=0.0, wave=0.0):
    for s, m in (('L', 1), ('R', -1)):
        hx.aim(mom, f'upperleg01.{s}', (m * 0.05, 0, -1), f); hx.aim(mom, f'lowerleg01.{s}', (m * 0.05, 0.02, -1), f)
    # right hand holds the mug at the chest
    hx.aim(mom, 'upperarm01.R', (-0.25, -0.3, -0.92), f); hx.aim(mom, 'lowerarm01.R', (0.15, -0.95, 0.3), f)
    # left arm: down, or reaching for the START button, or waving
    if wave:
        hx.aim(mom, 'upperarm01.L', (0.75, -0.1, 0.65), f); hx.aim(mom, 'lowerarm01.L', (0.25 + 0.35 * wave, -0.1, 1.0), f)
    else:
        hx.aim(mom, 'upperarm01.L', (0.18 + 0.1 * reach, -0.1 - 0.85 * reach, -1.0 + 0.85 * reach), f)
        hx.aim(mom, 'lowerarm01.L', (0.12, -0.15 - 0.9 * reach, -1.0 + 0.95 * reach), f)


mom_arms(0)
for f in range(0, F(DUR) + 1, 15):                             # breathing / head idle
    t = f / FPS
    hx.rot(mom, 'spine03', x=0.012 * math.sin(t * 2 * math.pi / 3.4), f=f)
    hx.rot(mom, 'head', z=math.radians(5) * math.sin(t * 0.6), x=math.radians(6) + math.radians(2) * math.sin(t * 0.8), f=f)
for t, r in ((T_START - 0.45, 0.0), (T_START - 0.08, 1.0), (T_START + 0.2, 1.0), (T_START + 0.6, 0.0)):
    mom_arms(F(t), reach=r)
hx.face(mom, f=0, smile=0.12)
# mug in her right hand (FactSphere logo)
mug = cyl('mug', 0.042, 0.1, (0, 0, 0), mat=lib.flat('mugw', (0.95, 0.95, 0.93), 0.25))
mh = bpy.data.objects.new('mug_handle', None)
bpy.ops.mesh.primitive_torus_add(major_radius=0.028, minor_radius=0.007, location=(0.048, 0, 0), rotation=(math.radians(90), 0, 0)); hdl = bpy.context.object; hdl.name = 'mug_h'
hdl.data.materials.append(mug.data.materials[0]); hdl.parent = mug
cof = cyl('coffee', 0.038, 0.004, (0, 0, 0.042), mat=lib.flat('coffee', (0.12, 0.05, 0.02), 0.15), bevel=False); cof.parent = mug
logo = card('mug_logo', f'{R}/assets/factsphere_tee.png', 0.055, 0.03, (0, -0.0432, 0.0), (math.radians(90), 0, 0)); logo.parent = mug
logo.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.05, 0.12, 0.35, 1)
lm = logo.data.materials[0]; lt = lm.node_tree; ltx = next(n for n in lt.nodes if n.type == 'TEX_IMAGE')
for lk in list(lt.links):
    if lk.from_node == ltx and lk.to_socket.name == 'Base Color': lt.links.remove(lk)
bpy.context.view_layer.update()
hb = mom.pose.bones['hand.R'] if 'hand.R' in mom.pose.bones else mom.pose.bones['wrist.R']
mug.parent = mom; mug.parent_type = 'BONE'; mug.parent_bone = hb.name
mug.location = (0.0, 0.05, -0.04); mug.rotation_euler = (math.radians(-90), 0, 0)

# ================= decor =================
POS = card('poster', f'{R}/assets/poster.jpg', 0.6, 0.85, (BX, Y1 - 0.03, 1.7), (math.radians(90), 0, 0), rough=0.4)
lib.box('poster_fr', BX - 0.32, BX + 0.32, Y1 - 0.02, Y1 - 0.003, 1.7 - 0.445, 1.7 + 0.445, lib.flat('pfr', (0.06, 0.06, 0.06), 0.4))
print('POSTER', POS.location, [n.type for n in POS.data.materials[0].node_tree.nodes], POS.data.materials[0].node_tree.nodes['Image Texture'].image.size[:])
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.85, depth=0.012, location=(BX + 0.9, -0.6, 0.006)); rug = bpy.context.object; rug.name = 'rug'
rug.data.materials.append(lib.pbr('rug', 'wool_boucle', 2.0, tint=(0.95, 0.75, 0.25), bump=0.8))
desk = lib.gltf('WoodenTable_01', (X0 + 0.55, -1.2, 0), rot=90, s=0.8)
lamp = lib.gltf('desk_lamp_arm_01', (X0 + 0.45, -1.4, 0.6), rot=40, s=1.0)
plant = lib.gltf('potted_plant_01', (X1 - 0.35, Y1 - 0.35, 0), rot=0, s=1.0)
for i, c in enumerate(((0.85, 0.2, 0.15), (0.2, 0.5, 0.85), (0.95, 0.75, 0.1), (0.2, 0.7, 0.35))):    # books on the desk
    lib.box(f'book{i}', X0 + 0.35 + i * 0.045, X0 + 0.39 + i * 0.045, -0.95, -0.75, 0.62, 0.62 + 0.2 - 0.02 * i, lib.flat(f'bk{i}', c, 0.6))

# =====================================================================
# EXTERIOR: house front, porch, walk, sidewalk, bus stop (offset +60 m in X)
# =====================================================================
EX = 60.0
grass = lib.pbr('lawn', 'leafy_grass', 0.35, tint=(0.75, 0.95, 0.6), bump=0.8)
conc = lib.pbr('concrete', 'concrete_floor_02', 0.5, tint=(1.0, 1.0, 0.98), bump=0.5)
asph = lib.pbr('asphalt', 'asphalt_02', 0.3, bump=0.6)
lib.box('lawn', EX - 30, EX + 30, -7.2, 30, -0.06, 0.0, grass)
lib.box('walk', EX - 0.7, EX + 0.7, -7.2, -2.2, -0.05, 0.015, conc)
lib.box('sidewalk', EX - 30, EX + 30, -8.7, -7.2, -0.05, 0.03, conc)
lib.box('curb', EX - 30, EX + 30, -8.85, -8.7, -0.12, 0.05, conc)
lib.box('street', EX - 30, EX + 30, -22, -8.85, -0.2, -0.08, asph)
lib.box('lawn2', EX - 30, EX + 30, -40, -22, -0.06, 0.0, grass)
lib.box('walk2', EX - 30, EX + 30, -23.6, -22, -0.05, 0.03, conc)
SIDING = lib.pbr('siding', 'weathered_plank_siding', 0.6, paint=(0.86, 0.9, 0.92), bump=0.6)
ROOF = lib.pbr('roof', 'roof_tiles_14', 0.5, tint=(0.45, 0.45, 0.48))
TRIMX = lib.flat('trimx', (0.95, 0.95, 0.93), 0.35)
WIN = lib.flat('glass', (0.05, 0.07, 0.09), 0.05, 0.0)
hs = lib.house('HOME', EX + 2.5, 4.0, 10.0, 8.0, 5.6, SIDING, ROOF, TRIMX, WIN)
bpy.context.view_layer.update()
for o in list(hs.children):
    if o.name.startswith('HOMEd'): bpy.data.objects.remove(o)                      # its closed door -> our open doorway
homeb = next(o for o in hs.children if o.name == 'HOMEb')
cutter = lib.box('door_cut', EX - 0.6, EX + 0.6, -0.5, 0.5, 0.35, 2.6)
cm = homeb.modifiers.new('cut', 'BOOLEAN'); cm.operation = 'DIFFERENCE'; cm.object = cutter; cm.solver = 'EXACT'; cutter.hide_render = True; cutter.hide_viewport = True
lib.box('ext_hall_floor', EX - 0.6, EX + 0.6, 0.0, 3.0, 0.3, 0.35, lib.pbr('parquet3', 'herringbone_parquet', 0.7, tint=(1.0, 0.93, 0.84)))
lib.box('ext_hall_back', EX - 1.5, EX + 1.5, 3.0, 3.1, 0.35, 3.0, wall2)
lib.box('ext_hall_l', EX - 0.7, EX - 0.6, 0.0, 3.0, 0.35, 3.0, wall2); lib.box('ext_hall_r', EX + 0.6, EX + 0.7, 0.0, 3.0, 0.35, 3.0, wall2)
for nm, a in (('edt1', (EX - 0.68, EX - 0.6)), ('edt2', (EX + 0.6, EX + 0.68))):
    lib.box(nm, a[0], a[1], -0.06, 0.02, 0.35, 2.68, TRIMX)
lib.box('edt3', EX - 0.68, EX + 0.68, -0.06, 0.02, 2.6, 2.68, TRIMX)
odoor = lib.box('ext_door', 0, 0.02, 0, 1.18, 0.35, 2.58, lib.flat('frontdoor', (0.55, 0.06, 0.06), 0.35)); odoor.location = (EX - 0.6, 0.0, 0); odoor.rotation_euler.z = math.radians(-10)
odoor.location = (EX - 0.62, 0.02, 0)
ehl = bpy.data.objects.new('ext_hall_light', bpy.data.lights.new('ext_hall_light', 'AREA')); sc.collection.objects.link(ehl)
ehl.data.energy = 150; ehl.data.size = 1.0; ehl.location = (EX, 1.0, 2.9); ehl.visible_glossy = False
for k in range(3):                                            # porch steps
    lib.box(f'step{k}', EX - 1.0, EX + 1.0, -1.6 - 0.3 * (k + 1), -1.6 - 0.3 * k, -0.02, 0.35 - 0.117 * (k + 1), conc)
for x in (EX - 4.6, EX + 3.4, EX + 5.6):
    lib.gltf_inst('shrub_01', (x, -2.0, 0), rot=random.uniform(0, 360), s=1.0) if False else lib.gltf('shrub_01', (x, -2.0, 0), rot=x * 37 % 360, s=0.9)
lib.gltf('shrub_02', (EX - 2.2, -2.1, 0), rot=30, s=1.0)
for x, y, s in ((EX - 9.5, -4.5, 1.0), (EX + 9.0, -5.0, 0.9), (EX - 3.0, -26.0, 1.0), (EX + 6.0, -27.0, 1.1)):
    lib.gltf('island_tree_01', (x, y, 0), rot=x * 13 % 360, s=s)
# neighbor houses (CC-BY "American style house") + simple ones
nh_r, nh_ms = glb(f'{R}/dl/fb722ab0446d.glb', 'NHOUSE1'); fit(nh_r, nh_ms, 8.5, axis=2, loc=(EX - 15, 3.5, 0.0), yaw=180)
nh2_r, nh2_ms = glb(f'{R}/dl/fb722ab0446d.glb', 'NHOUSE2'); fit(nh2_r, nh2_ms, 8.5, axis=2, loc=(EX + 15.5, 3.5, 0.0), yaw=180)
lib.house('NH3', EX - 4.0, -30.0, 9.0, 7.0, 5.4, lib.pbr('sid2', 'weathered_plank_siding', 0.6, paint=(0.95, 0.88, 0.7), bump=0.6), ROOF, TRIMX, WIN, rot=180)
lib.house('NH4', EX + 9.0, -30.5, 9.0, 7.0, 5.4, lib.pbr('sid3', 'weathered_plank_siding', 0.6, paint=(0.7, 0.8, 0.72), bump=0.6), ROOF, TRIMX, WIN, rot=180)
# school bus stop sign + taped note, hydrant, curbside mailbox
STOP = Vector((EX - 1.0, -7.45, 0.0))
cyl('sign_post', 0.025, 2.4, STOP + Vector((0, 0, 1.2)), mat=ALU, v=12)
card('bus_sign', f'{R}/assets/bus_sign.jpg', 0.45, 0.6, STOP + Vector((0.03, 0, 2.05)), (math.radians(90), 0, math.radians(90)), rough=0.35)   # faces along the sidewalk, like a real stop sign
lib.box('bus_sign_back', STOP.x + 0.02, STOP.x + 0.028, STOP.y - 0.225, STOP.y + 0.225, 1.75, 2.35, ALU)
note = card('note', f'{R}/assets/note.jpg', 0.28, 0.21, STOP + Vector((0, -0.04, 1.32)), (math.radians(88), math.radians(4), 0), rough=0.7)
for dx in (-0.12, 0.12):
    card('tape', f'{R}/assets/note.jpg', 0.07, 0.025, STOP + Vector((dx, -0.045, 1.42)), (math.radians(88), 0, math.radians(20 * dx / 0.12)), rough=0.3).data.materials[0] = lib.flat('tapem', (0.9, 0.88, 0.8), 0.3)
hy_r, hy_ms = glb(f'{R}/dl/d012d05e8bca.glb', 'HYDRANT'); fit(hy_r, hy_ms, 0.75, axis=2, loc=(EX + 3.2, -8.3, 0.03))
MB_P = Vector((EX - 3.4, -7.0, 0))
lib.box('mb_post', MB_P.x - 0.05, MB_P.x + 0.05, MB_P.y - 0.05, MB_P.y + 0.05, 0, 1.0, WOODB)
mbx = cyl('mailbox', 0.13, 0.5, MB_P + Vector((0, 0, 1.1)), rot=(math.radians(90), 0, 0), mat=lib.flat('mbblack', (0.06, 0.06, 0.07), 0.35, 0.6))
flag = lib.box('mb_flag', MB_P.x + 0.13, MB_P.x + 0.14, MB_P.y + 0.1, MB_P.y + 0.14, 1.1, 1.32, lib.flat('mbflag', (0.85, 0.06, 0.05), 0.4))
# exterior lights: the same sun + a soft sky fill
# ---- neighbor (old man) staring from his lawn, coffee? no: holding a rolled newspaper ----
nb, nbms = people.make('sneigh', subdiv=1)
nbbody = next(o for o in nbms if o.name.endswith('.body')); hx.skin_detail(nbbody)
for o in nbms:
    n = o.name.lower()
    if 'polo' in n: hx.fabric(o, (0.15, 0.45, 0.32))
    if 'cargo' in n: hx.fabric(o, (0.45, 0.4, 0.3), scale=1200)
nb.rotation_mode = 'XYZ'; nb.location = (EX - 3.0, -5.6, 0); nb.rotation_euler = (0, 0, math.radians(-110))
for s, m in (('L', 1), ('R', -1)):
    hx.aim(nb, f'upperleg01.{s}', (m * 0.05, 0, -1), 0); hx.aim(nb, f'lowerleg01.{s}', (m * 0.05, 0.02, -1), 0)
    hx.aim(nb, f'upperarm01.{s}', (m * 0.15, -0.05, -1), 0); hx.aim(nb, f'lowerarm01.{s}', (m * 0.1, -0.2, -1), 0)
hx.aim(nb, 'upperarm01.R', (-0.2, -0.35, -0.92), 0); hx.aim(nb, 'lowerarm01.R', (-0.1, -0.95, -0.2), 0)
paper = cyl('newspaper', 0.025, 0.3, (0, 0, 0), mat=lib.flat('paper', (0.85, 0.84, 0.8), 0.7)); bpy.context.view_layer.update()
paper.parent = nb; paper.parent_type = 'BONE'; paper.parent_bone = 'hand.R' if 'hand.R' in nb.pose.bones else 'wrist.R'; paper.location = (0, 0.06, -0.02)
# his head follows the mattress, jaw drops
for t, yaw, jaw in ((0.0, 0.0, 0.0), (T_EXT + 0.2, math.radians(20), 0.0), (T_STEPS + 0.3, math.radians(-5), 0.15), (T_STOP, math.radians(-30), 0.25), (DUR, math.radians(-32), 0.25)):
    hx.rot(nb, 'head', z=yaw, x=math.radians(5), f=F(t)); hx.face(nb, f=F(t), jaw=jaw, brow=1.0 if jaw else 0.0)

# ---- mattress outside: bedroom ride until T_OUT, then teleport to the front door and ride to the bus stop ----
DOOR_EXT = Vector((EX, 1.2, 0.36)); STOP_POS = Vector((EX, -8.35, 0.035))
def ext_ride(t):
    u = (t - T_EXT); y0 = DOOR_EXT.y
    if t < T_STEPS:                                           # across the porch, fast
        y = y0 - 4.2 * u; z = DOOR_EXT.z; tilt = 0.0
    else:
        yst = y0 - 4.2 * (T_STEPS - T_EXT)
        uu = (t - T_STEPS) / (T_STOP - T_STEPS); e = 1 - (1 - min(1.0, uu)) ** 2.2     # decelerates to the stop
        y = lerp(yst, STOP_POS.y, e)
        yfoot = y - MLEN / 2; yhead = y + MLEN / 2
        zf = 0.36 if yfoot > -1.6 else (0.035 if yfoot < -2.5 else lerp(0.36, 0.035, (-1.6 - yfoot) / 0.9))
        zh = 0.36 if yhead > -1.6 else (0.035 if yhead < -2.5 else lerp(0.36, 0.035, (-1.6 - yhead) / 0.9))
        z = (zf + zh) / 2; tilt = math.atan2(zh - zf, MLEN)
        z += 0.025 * abs(math.sin(40 * (t - T_STEPS))) if -3.0 < yfoot < -1.4 or -3.0 < yhead < -1.4 else 0.0   # bumps on the steps
    return Vector((EX, y, z)), tilt


for f in range(F(T_GO) - 1, F(DUR) + 1):
    t = f / FPS
    if t < T_EXT: p, tilt = mat_ride(t)
    else: p, tilt = ext_ride(t)
    MAT.location = p; MAT.rotation_euler = (tilt, 0, 0)
    MAT.keyframe_insert('location', frame=f); MAT.keyframe_insert('rotation_euler', frame=f)
MAT.rotation_euler = (0, 0, 0); MAT.keyframe_insert('rotation_euler', frame=0)
if MAT.animation_data:
    for fc in MAT.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            if kp.co[0] >= F(T_GO) - 1: kp.interpolation = 'LINEAR'
# backpack rides on the duvet once it has landed: parent with the inverse at landing time
sc.frame_set(F(T_LAND) + 6); bpy.context.view_layer.update()
bp_world = BP.matrix_world.copy(); mat_inv = MAT.matrix_world.inverted()
BP2 = bpy.data.objects.new('BACKPACK_RIDE', None); sc.collection.objects.link(BP2); BP2.parent = MAT; BP2.matrix_parent_inverse = Matrix.Identity(4)
BP2.matrix_basis = mat_inv @ bp_world
bp_copy = bp_r.copy(); sc.collection.objects.link(bp_copy)
for ch in bp_r.children:
    c2 = ch.copy(); sc.collection.objects.link(c2); c2.parent = bp_copy
bp_copy.parent = BP2; bp_copy.matrix_parent_inverse = bp_r.matrix_parent_inverse.copy(); bp_copy.location = bp_r.location.copy()
hide_between([bp_copy] + list(bp_copy.children), T_LAND + 0.2)
for o in [bp_r] + list(bp_r.children):
    o.hide_render = False; o.keyframe_insert('hide_render', frame=0); o.hide_render = True; o.keyframe_insert('hide_render', frame=F(T_LAND + 0.2))
# mom outside: in the doorway, waving, from T_EXT
for f, loc, rz in ((0, MOM_IN, MOM_RZ), (F(T_EXT) - 1, MOM_IN, MOM_RZ), (F(T_EXT), Vector((EX + 0.1, 0.55, 0.35)), math.radians(5))):
    mom.location = loc; mom.rotation_euler = (0, 0, rz); mom.keyframe_insert('location', frame=f); mom.keyframe_insert('rotation_euler', frame=f)
for fc in mom.animation_data.action.fcurves:
    if fc.data_path in ('location', 'rotation_euler'):
        for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
t = T_STOP - 0.3; k = 0
while t < DUR:
    mom_arms(F(t), wave=(1.0 if k % 2 else 0.0) + 0.001); t += 0.28; k += 1

# ================= cameras =================
cam, tgt = lib.camera(20)
cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 4.0; cam.data.dof.focus_object = tgt
CAMS = {}


def shot(name, t0, t1, keys, lens, fstop=4.0):
    CAMS[name] = (t0, t1, keys, lens, fstop)


M0 = Vector((BX, (BY0 + BY1) / 2, FR_Z))
sc.frame_set(0)
shot('s1', 0.0, 2.7, [(0.0, (-1.2, -1.95, 1.6), (BX + 0.3, 1.4, 0.6)), (2.7, (-1.1, -1.75, 1.55), (BX + 0.3, 1.4, 0.62))], 18)
shot('s2', 2.7, 5.6, [(2.7, (-1.25, -0.95, 0.6), (BX + 0.75, 1.1, 0.35)), (5.6, (-1.15, -0.8, 0.66), (BX + 0.55, 1.1, 0.42))], 20, 5.6)
shot('s3', 5.6, 7.75, [(5.6, (-1.55, -0.7, 0.8), (FAN_C.x, FAN_C.y, 1.85)), (7.75, (-1.45, -0.55, 0.9), (FAN_C.x, FAN_C.y, 1.95))], 18, 5.6)
shot('s4', 7.75, 10.5, [(7.75, (0.95, 2.02, 1.2), MOUTH + Vector((0.2, 0, 0.04))), (10.5, (0.88, 2.0, 1.16), MOUTH + Vector((0.18, 0, 0.03)))], 28, 4.0)
shot('s5', 10.5, 11.9, [(10.5, (BX + 0.2, 1.6, 1.45), (BX, Y0, 1.1)), (11.9, (BX + 0.2, 1.4, 1.4), (BX, Y0, 1.1))], 20, 5.6)
BTN_W = Vector((TM_UNDER.x + 0.56, TM_UNDER.y - 0.9, TM_UNDER.z + 1.03))
shot('s5b', 11.9, 12.9, [(11.9, BTN_W + Vector((0.55, -0.35, 0.12)), BTN_W), (12.9, BTN_W + Vector((0.45, -0.28, 0.1)), BTN_W)], 32, 2.8)
shot('s6', 12.9, 14.1, [(12.9, (1.85, -0.35, 1.7), (BX + 0.1, 1.15, 1.25)), (14.1, (1.8, -0.2, 1.6), (BX + 0.1, 1.2, 0.95))], 18, 5.6)
shot('s7', 14.1, 15.0, [(14.1, (0.7, 1.98, 1.05), MOUTH + Vector((0.12, 0, 0.04))), (15.0, (0.62, 1.96, 1.0), MOUTH + Vector((0.05, 0, 0.02)))], 34, 2.8)
shot('s8', 15.0, 16.4, [(15.0, (BX + 0.9, 2.0, 1.7), (BX, -1.0, 0.45)), (16.4, (BX + 0.7, 1.6, 1.55), (BX, -3.5, 0.6))], 18, 5.6)
shot('s9', 16.4, 18.1, [(16.4, (EX + 6.5, -13.5, 2.6), (EX - 0.2, -3.0, 0.9)), (18.1, (EX + 6.2, -13.2, 2.4), (EX, -4.5, 0.6))], 20, 8.0)
HEAD_EXT = STOP_POS + HEAD_LOCAL + Vector((0, 0, 0.02))
shot('s10', 18.1, 20.4, [(18.1, HEAD_EXT + Vector((1.6, 0.4, 0.68)), HEAD_EXT + Vector((-0.6, -0.05, 0.42))), (20.4, HEAD_EXT + Vector((1.35, 0.35, 0.62)), HEAD_EXT + Vector((-0.6, -0.05, 0.42)))], 26, 4.0)
NOTE_W = STOP + Vector((0, -0.05, 1.32))
shot('s11', 20.4, 22.0, [(20.4, HEAD_EXT + Vector((1.35, 0.35, 0.62)), HEAD_EXT + Vector((-0.6, -0.05, 0.42))), (21.1, NOTE_W + Vector((0.6, -1.45, -0.1)), NOTE_W + Vector((0, 0, 0.18))), (22.0, NOTE_W + Vector((0.5, -1.3, -0.08)), NOTE_W + Vector((0, 0, 0.2)))], 28, 4.0)
shot('side', 0.0, DUR, [(0.0, (2.6, -2.0, 2.4), (BX, 0.8, 0.5))], 16)
shot('ext', 0.0, DUR, [(0.0, (EX + 9, -16, 4.0), (EX, -3.5, 1.0))], 18)

if SHOT == 'list':
    for k, v in CAMS.items(): print('SHOT', k, F(v[0]), F(v[1]) - 1, v[3])
    sys.exit(0)
def setcam(name):
    t0, t1, keys, lens, fstop = CAMS[name]
    for o in (cam, tgt):
        if o.animation_data: o.animation_data_clear()
    cam.data.lens = lens; cam.data.dof.aperture_fstop = fstop
    for t, p, q in keys:
        cam.location = Vector(p); tgt.location = Vector(q); cam.keyframe_insert('location', frame=F(t)); tgt.keyframe_insert('location', frame=F(t))
    lib.shake(cam, amp=0.0022, scale=18)
    out = name in ('s9', 's10', 's11', 'ext')
    sun.data.energy = 4.5 if out else 6.0
    sun.rotation_euler = Euler((math.radians(50), 0, math.radians(-35)), 'XYZ') if out else Euler((math.radians(55), 0, math.radians(-75)), 'XYZ')
    return t0, t1


os.makedirs(OUT, exist_ok=True)
if SHOT == 'multi':                                           # test stills: name:frame ...
    for a_ in A[4:]:
        nm, f = a_.split(':'); f = int(f); setcam(nm)
        sc.frame_set(f); sc.render.filepath = f'{OUT}/{nm}_{f:04d}.jpg'; bpy.ops.render.render(write_still=True); print('FRAME', nm, f, flush=True)
    sys.exit(0)
t0, t1 = setcam(SHOT)
step = int(os.environ.get('STEP', 1))
frames = FR_ARG or list(range(F(t0), F(t1), step))
for f in frames:
    p = f'{OUT}/f_{f:04d}.jpg'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True); print('FRAME', f, flush=True)
print('SHOT_DONE', SHOT)
