"""Christmas-ban reel: Boston schoolroom, Christmas Day ~1870 (bright: cream walls, warm wood, snow window, red stove).
usage: blender -b --python comp/school.py -- school FRAMES OUTDIR [pct] [spp]      (15 fps, f0-68)
Four pupils sit at desks (seated IK, palms measured on the desk tops); the teacher writes on the chalkboard
(chalk tip measured on the board). QAONLY=1 prints the measured contacts."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix
sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, grip, people
from mocap import Poser
from kit import *

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lib.args(); FR = A[1] if len(A) > 1 else '0'; OUT = A[2] if len(A) > 2 else '/tmp/sch'
PCT = int(A[3]) if len(A) > 3 else 40; SPP = int(A[4]) if len(A) > 4 else 16
FPS = 15
sc = lib.setup(pct=PCT, spp=SPP); sc.render.fps = FPS

lib.world('snowy_field_2k.hdr', 1.2, rot=200)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3.5; sun.data.angle = math.radians(2); sun.data.color = (1.0, 0.95, 0.88)
sun.rotation_euler = (math.radians(58), 0, math.radians(-75))                     # through the left windows
def area(name, loc, rot, e, size, col):
    l = bpy.data.objects.new(name, bpy.data.lights.new(name, 'AREA')); sc.collection.objects.link(l)
    l.data.energy = e; l.data.size = size; l.data.color = col; l.location = loc; l.rotation_euler = rot; return l
area('ceil', (0, 3.5, 3.1), (0, 0, 0), 420, 3.5, (1.0, 0.9, 0.75))
area('fill', (0.5, -0.8, 2.0), (math.radians(70), 0, 0), 220, 3.0, (1.0, 0.95, 0.88))

WALL = lib.pbr('wall', 'painted_plaster_wall', 1.2, paint=(0.94, 0.86, 0.68), bump=0.4)
WAIN = lib.pbr('wain', 'wood_planks', 1.5, tint=(1.0, 0.8, 0.6))
FLOOR = lib.pbr('floor', 'wood_planks', 1.0, tint=(1.0, 0.85, 0.65), rough=0.6)
TRIM = mat('trim', (0.92, 0.9, 0.84), 0.5)
DESKW = lib.pbr('desk', 'wood_table_001', 1.0, tint=(1.0, 0.85, 0.7))
GLASS = bpy.data.materials.new('glass'); GLASS.use_nodes = True; gb = GLASS.node_tree.nodes['Principled BSDF']
gb.inputs['Transmission Weight'].default_value = 1.0; gb.inputs['Roughness'].default_value = 0.02
WX = -3.0; FY = 7.0
lib.box('floor', -3.2, 3.2, -1.5, 7.2, -0.05, 0, FLOOR)
lib.box('ceil', -3.2, 3.2, -1.5, 7.2, 3.2, 3.3, TRIM)
left = lib.box('wl', WX - 0.15, WX, -1.5, 7.2, 0, 3.2, WALL)
for k, yc in enumerate((1.6, 4.6)):
    ct = lib.box('wc', WX - 0.4, WX + 0.1, yc - 0.6, yc + 0.6, 1.0, 2.6, None); lib.cut(left, ct)
    lib.box('wpane', WX - 0.1, WX - 0.09, yc - 0.6, yc + 0.6, 1.0, 2.6, GLASS)
    for dy in (-0.62, 0.0, 0.58): lib.box('mull', WX - 0.12, WX - 0.06, yc + dy, yc + dy + 0.04, 1.0, 2.6, TRIM)
    for dz in (1.0, 1.52, 2.06, 2.58): lib.box('mullh', WX - 0.12, WX - 0.06, yc - 0.6, yc + 0.6, dz - 0.02, dz + 0.02, TRIM)
    lib.box('sill', WX, WX + 0.12, yc - 0.7, yc + 0.7, 0.94, 1.0, TRIM)
lib.box('wr', 3.0, 3.15, -1.5, 7.2, 0, 3.2, WALL)
lib.box('wf', -3.2, 3.2, FY, FY + 0.15, 0, 3.2, WALL)
lib.box('wb', -3.2, 3.2, -1.65, -1.5, 0, 3.2, WALL)
for x0, x1, y0, y1 in ((WX, WX + 0.02, -1.5, FY), (2.98, 3.0, -1.5, FY), (-3.0, 3.0, FY - 0.02, FY)): lib.box('wain', x0, x1, y0, y1, 0, 0.95, WAIN)
SNOW = lib.pbr('snow', 'snow_02', 0.5, rough=0.55); lib.box('snowout', -40, WX - 0.2, -20, 30, -0.05, 0.5, SNOW)
FIRM = mat('fir', (0.05, 0.3, 0.12), 0.8); random.seed(1)
for k in range(10):
    x, y, h = random.uniform(-25, -6), random.uniform(-10, 20), random.uniform(4, 7)
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=h * 0.3, depth=h, location=(x, y, h / 2 + 0.5)); bpy.context.object.data.materials.append(FIRM)
# chalkboard + flag-free front wall decoration: clock, map frame
BM = bpy.data.materials.new('board'); BM.use_nodes = True; bt = BM.node_tree
tx = bt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(f'{R}/work/chalkboard.png')
bt.links.new(tx.outputs['Color'], bt.nodes['Principled BSDF'].inputs['Base Color']); bt.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.9
BX0, BX1, BZ0, BZ1 = -1.6, 1.6, 0.95, 2.55
bpy.ops.mesh.primitive_plane_add(size=1, location=((BX0 + BX1) / 2, FY - 0.03, (BZ0 + BZ1) / 2), rotation=(math.pi / 2, 0, 0))
board = bpy.context.object; board.scale = (BX1 - BX0, BZ1 - BZ0, 1); board.data.materials.append(BM)
for (x0, x1, z0, z1) in ((BX0 - 0.06, BX1 + 0.06, BZ0 - 0.06, BZ0), (BX0 - 0.06, BX1 + 0.06, BZ1, BZ1 + 0.06), (BX0 - 0.06, BX0, BZ0, BZ1), (BX1, BX1 + 0.06, BZ0, BZ1)):
    lib.box('bframe', x0, x1, FY - 0.06, FY - 0.01, z0, z1, DESKW)
lib.box('tray', BX0, BX1, FY - 0.1, FY - 0.02, BZ0 - 0.04, BZ0 - 0.02, DESKW)
bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.2, depth=0.05, location=(2.2, FY - 0.03, 2.5), rotation=(math.pi / 2, 0, 0)); bpy.context.object.data.materials.append(mat('clock', (0.95, 0.93, 0.85), 0.4))
# red cast-iron stove + pipe (front right)
STOVE = mat('stove', (0.55, 0.1, 0.06), 0.45, 0.6); PIPE = mat('pipe', (0.35, 0.33, 0.32), 0.5, 0.8)
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.32, depth=0.8, location=(2.3, 5.6, 0.55)); bpy.context.object.data.materials.append(STOVE)
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.08, depth=2.4, location=(2.3, 5.6, 2.0)); bpy.context.object.data.materials.append(PIPE)
lib.box('stovebase', 2.0, 2.6, 5.3, 5.9, 0, 0.15, mat('brick', (0.6, 0.25, 0.15), 0.8))
fl = bpy.data.objects.new('stl', bpy.data.lights.new('stl', 'POINT')); sc.collection.objects.link(fl); fl.data.energy = 40; fl.data.color = (1.0, 0.6, 0.3); fl.location = (2.3, 5.3, 0.6)
# teacher's desk
lib.box('tdesk', 1.0, 2.0, 5.3, 5.9, 0.72, 0.77, DESKW)
for x in (1.05, 1.95):
    for y in (5.35, 5.85): lib.box('tleg', x - 0.03, x + 0.03, y - 0.03, y + 0.03, 0, 0.72, DESKW)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(1.3, 5.6, 0.84)); bpy.context.object.data.materials.append(mat('apple', (0.75, 0.05, 0.05), 0.3))

# pupils' desks (2 x 2) with benches
DESK_H, SEAT_H = 0.62, 0.38
SEATS = [(-1.1, 2.6), (0.6, 2.6), (-1.1, 1.2), (0.6, 1.2)]
for (x, y) in SEATS:
    lib.box('dtop', x - 0.45, x + 0.45, y + 0.25, y + 0.62, DESK_H - 0.035, DESK_H, DESKW, bevel=0.005)
    lib.box('dfront', x - 0.45, x + 0.45, y + 0.6, y + 0.62, 0.25, DESK_H - 0.035, DESKW)
    for sx in (-1, 1): lib.box('dside', x + sx * 0.43 - 0.02, x + sx * 0.43 + 0.02, y + 0.25, y + 0.62, 0, DESK_H - 0.035, DESKW)
    lib.box('bench', x - 0.42, x + 0.42, y - 0.18, y + 0.12, SEAT_H - 0.04, SEAT_H, DESKW)
    for sx in (-1, 1): lib.box('bleg', x + sx * 0.38 - 0.02, x + sx * 0.38 + 0.02, y - 0.15, y + 0.09, 0, SEAT_H - 0.04, DESKW)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x + 0.12, y + 0.45, DESK_H + 0.012)); s_ = bpy.context.object; s_.scale = (0.22, 0.16, 0.02)
    s_.data.materials.append(mat('slate', (0.25, 0.3, 0.3), 0.7))

QA = {}
pupils = []
for kind, (x, y) in zip(('pupil1', 'pupil2', 'pupil3', 'pupil4'), SEATS):
    rig, ms = people.make(kind, name=kind, subdiv=1); body = next(o for o in ms if 'body' in o.name.lower())
    pupils.append(dict(rig=rig, P=Poser(rig), body=body, pos=Vector((x - 0.1, y - 0.02, 0)), k=len(pupils)))
trig, tms = people.make('teacher', name='teacher', subdiv=1); tbody = next(o for o in tms if 'body' in o.name.lower()); TP = Poser(trig)
CHALK = mat('chalk', (0.95, 0.95, 0.92), 0.8)
bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.006, depth=0.07); chalk = bpy.context.object; chalk.data.materials.append(CHALK)


def seated(C, t):
    P = C['P']; P.reset(); k = C['k']; fwd = Vector((0, 1, 0)); right = fwd.cross(Z)
    R3 = Matrix.Rotation(math.radians(180), 3, 'Z')
    rb = C['rig'].data.bones
    thigh = (rb['upperleg01.L'].head_local - rb['lowerleg01.L'].head_local).length
    pelvis = C['pos'] + Vector((0, 0, SEAT_H + 0.07))
    P.root(R3, pelvis)
    lean(P, fwd, 8 + 3 * math.sin(t * 1.3 + k), neck=14 + 4 * math.sin(t * 0.9 + k * 2))
    if k == 1: head_yaw(P, 25 * sm((t - 1.6) / 0.6) - 25 * sm((t - 3.4) / 0.5))       # glances out of the snowy window
    for s, sg in (('L', -1), ('R', 1)):
        hip = P.head(f'upperleg01.{s}')
        knee = hip + fwd * thigh * 0.97 + right * sg * 0.03 + Vector((0, 0, 0.02))
        ank = Vector((knee.x, knee.y + 0.04, 0.075))
        P.ik_leg(s, ank, knee + fwd * 0.5 + Vector((0, 0, 0.3))); P.aim(f'foot.{s}', fwd - Z * 0.3)
    # hands flat on the desk top (measured)
    for s, sg in (('L', -1), ('R', 1)):
        tgt = C['pos'] + fwd * 0.43 + right * sg * 0.15 + Vector((0, 0, DESK_H + 0.025))
        for _ in range(5):
            grip.place_hand(P, s, tgt, fwd + right * (-sg) * 0.4, -Z, C['pos'] + right * sg * 0.6 + Vector((0, 0, 0.6)), grip=0.15)
            hv, _ = grip._hand_verts(C['rig'], C['body'], s); dz = DESK_H - min(v.z for v in hv)
            if abs(dz) < 0.0015: break
            tgt = tgt + Vector((0, 0, dz))
        QA[f'p{k}{s}'] = round(-dz * 1000, 1)


def teacher(t):
    P = TP; P.reset(); fwd = Vector((0, 1, 0))
    R3 = Matrix.Rotation(math.radians(180 + 20), 3, 'Z'); fw = yawvec(180 + 20)
    pos = Vector((0.12, FY - 0.6, 0)); P.root(R3, Vector((pos.x, pos.y, P.root_z)))
    lean(P, fw, 4, neck=8)
    # writes a line on the board: the chalk tip traces small loops moving right
    u = sm(t / 4.4); zz = 1.62 + 0.02 * math.sin(t * 9); xx = 0.05 + 0.5 * u + 0.015 * math.cos(t * 9)
    tip = Vector((xx, FY - 0.03, zz))
    off = [0.0]
    for _ in range(6):
        palm_t = tip + Vector((0.03, -0.075 - off[0], -0.03))
        grip.place_hand(P, 'R', palm_t, Vector((0.0, 1.0, 0.25)), Vector((-0.5, 0.0, -0.85)), pos + Vector((0.6, -0.1, 0.9)), grip=0.5)
        c, fd, n = grip.palm(P, 'R')
        chalk.location = c + fd * 0.075 + n * 0.022; chalk.rotation_euler = Z.rotation_difference(Vector((0, 1, 0.15)).normalized()).to_euler()
        bpy.context.view_layer.update()
        tipw = chalk.matrix_world @ Vector((0, 0, 0.035)); gap = (FY - 0.03) - tipw.y
        if abs(gap) < 0.0015: break
        off[0] -= gap
    QA['chalk_board'] = round(gap * 1000, 1)
    P.ik_arm('L', pos + Vector((-0.2, 0.05, 0.85)), pos + Vector((-0.6, -0.3, 1.0)))
    P.grip('L', 0.3)


def update(f):
    t = f / FPS
    for C in pupils: seated(C, t)
    teacher(t)


bpy.app.handlers.frame_change_pre.append(lambda s, d=None: update(s.frame_current))
cam, tgt = lib.camera(26)
lib.key(cam, 'location', [(0, (1.9, -1.1, 1.5)), (68, (1.6, -0.3, 1.42))])
lib.key(tgt, 'location', [(0, (-0.9, 5.8, 1.3)), (68, (-0.7, 6.0, 1.35))])
lib.shake(cam, 0.001, 16, 3)

if os.environ.get('QAONLY'):
    for f in range(0, int(os.environ.get('QAN', 68)), 4):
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
