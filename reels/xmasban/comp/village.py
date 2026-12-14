"""Christmas-ban reel: snowy 1659 Massachusetts Bay village, bright and colourful (painted clapboard, snow, blue sky).
usage: blender -b --python comp/village.py -- SHOT FRAMES OUTDIR [pct] [spp]       (all shots 15 fps)
  wreath   (f0-70): the constable walks up to a red door, grips the Christmas wreath with both hands and pulls it off.
  puritans (f0-92): four Puritans in russet / green / blue / mustard walk up the lane to the meeting house.
  wassail  (f0-96): three rowdy wassailers with tankards cheer and bang on a green door; it opens, a woman looks out.
QAONLY=1 prints the measured hand contacts instead of rendering."""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix
sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, grip, people, locomotion
from mocap import Poser
from kit import *

A = lib.args(); SHOT = A[0] if A else 'wreath'
FR = A[1] if len(A) > 1 else '0'; OUT = A[2] if len(A) > 2 else '/tmp/vil'
PCT = int(A[3]) if len(A) > 3 else 40; SPP = int(A[4]) if len(A) > 4 else 16
FPS = 15
sc = lib.setup(pct=PCT, spp=SPP); sc.render.fps = FPS

# ---------------- light: crisp sunny winter day ----------------
lib.world('snowy_field_2k.hdr', 1.1, rot=120)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 4.2; sun.data.angle = math.radians(2); sun.data.color = (1.0, 0.95, 0.86)
sun.rotation_euler = (math.radians(50), 0, math.radians(-35))

SNOW = lib.pbr('snow', 'snow_02', 0.5, rough=0.55)
PATH = lib.pbr('path', 'snow_02', 0.5, tint=(0.86, 0.8, 0.72), rough=0.7)
lib.box('ground', -60, 60, -40, 120, -0.1, 0.0, SNOW)
lib.box('lane', -1.6, 1.6, -40, 120, 0.0, 0.006, PATH)
SIDING = {}
def siding(col):
    k = tuple(col)
    if k not in SIDING: SIDING[k] = lib.pbr('sid%d' % len(SIDING), 'weathered_plank_siding', 1.0, paint=col, bump=0.6)
    return SIDING[k]
TRIM = mat('trim', (0.93, 0.92, 0.88), 0.5)
ROOFSNOW = lib.pbr('roofsnow', 'snow_02', 0.8, rough=0.5)
BRICK = lib.pbr('brick', 'brick_wall_02', 1.2)
GLASS = mat('pane', (0.35, 0.5, 0.65), 0.05, 0.6)
DOORS = {}
def doorm(col):
    k = tuple(col)
    if k not in DOORS: DOORS[k] = lib.pbr('door%d' % len(DOORS), 'wood_planks', 2.0, paint=col, bump=0.7)
    return DOORS[k]
BRASS = mat('brass', (0.85, 0.62, 0.25), 0.3, 1.0)


def colonial(name, x, y, w, d, h, col, door_col, rot=0, chimney=True):
    """1650s two-storey house, street side faces -y (before rot): painted clapboard, white trim, steep snowy gable roof,
    small multi-pane windows, centre door. Returns (root, door_centre_world, door_obj)."""
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root); root.location = (x, y, 0); root.rotation_euler[2] = math.radians(rot)
    def P(o): o.parent = root; return o
    P(lib.box(name + 'b', -w / 2, w / 2, -d / 2, d / 2, 0, h, siding(col)))
    rh = w * 0.38 if w < d else d * 0.55
    me = bpy.data.meshes.new(name + 'r'); bm = bmesh.new(); o = 0.25
    vs = [bm.verts.new(v) for v in ((-w / 2 - o, -d / 2 - o, h), (w / 2 + o, -d / 2 - o, h), (w / 2 + o, 0, h + rh), (-w / 2 - o, 0, h + rh),
                                     (-w / 2 - o, d / 2 + o, h), (w / 2 + o, d / 2 + o, h))]
    bm.faces.new((vs[0], vs[1], vs[2], vs[3])); bm.faces.new((vs[3], vs[2], vs[5], vs[4]))
    bm.to_mesh(me); bm.free(); r = bpy.data.objects.new(name + 'r', me); sc.collection.objects.link(r); P(r)
    sl = r.modifiers.new('s', 'SOLIDIFY'); sl.thickness = 0.18; sl.offset = 1; me.materials.append(ROOFSNOW)
    me2 = bpy.data.meshes.new(name + 'g'); bm = bmesh.new()                                  # gable ends (side walls)
    for sx in (-1, 1):
        a = bm.verts.new((sx * w / 2, -d / 2, h)); b_ = bm.verts.new((sx * w / 2, d / 2, h)); c = bm.verts.new((sx * w / 2, 0, h + rh)); bm.faces.new((a, b_, c))
    bm.to_mesh(me2); bm.free(); g = bpy.data.objects.new(name + 'g', me2); sc.collection.objects.link(g); P(g); me2.materials.append(siding(col))
    for (x0, x1) in ((-w / 2, -w / 2 + 0.12), (w / 2 - 0.12, w / 2)): P(lib.box(name + 'cb', x0, x1, -d / 2 - 0.03, -d / 2 + 0.01, 0, h, TRIM))   # corner boards
    P(lib.box(name + 'eave', -w / 2, w / 2, -d / 2 - 0.04, -d / 2 + 0.01, h - 0.16, h, TRIM))
    if chimney: P(lib.box(name + 'ch', 0.4 * w / 2 - 0.3, 0.4 * w / 2 + 0.3, -0.3, 0.3, h, h + rh + 0.9, BRICK))
    for k in (-1, 1):                                                                          # windows: 2 down, 3 up
        for fl, wz in ((0, 1.35), (1, h - 1.0)):
            xs = [k * w / 4] if fl == 0 else ([k * w / 3] + ([0] if k == 1 else []))
            for wx in xs:
                P(lib.box(name + 'wf', wx - 0.42, wx + 0.42, -d / 2 - 0.06, -d / 2 + 0.01, wz - 0.52, wz + 0.52, TRIM))
                P(lib.box(name + 'w', wx - 0.35, wx + 0.35, -d / 2 - 0.07, -d / 2 - 0.02, wz - 0.45, wz + 0.45, GLASS))
                P(lib.box(name + 'wm', wx - 0.015, wx + 0.015, -d / 2 - 0.085, -d / 2 - 0.06, wz - 0.45, wz + 0.45, TRIM))
                P(lib.box(name + 'wm', wx - 0.35, wx + 0.35, -d / 2 - 0.085, -d / 2 - 0.06, wz - 0.015, wz + 0.015, TRIM))
    P(lib.box(name + 'df', -0.58, 0.58, -d / 2 - 0.07, -d / 2 + 0.01, 0, 2.18, TRIM))
    dr = P(lib.box(name + 'door', -0.48, 0.48, -d / 2 - 0.1, -d / 2 - 0.04, 0.0, 2.08, doorm(door_col), bevel=0.01))
    P(lib.box(name + 'step', -0.75, 0.75, -d / 2 - 0.55, -d / 2, 0, 0.16, BRICK))
    P(lib.box(name + 'snowstep', -0.75, 0.75, -d / 2 - 0.55, -d / 2 - 0.1, 0.16, 0.19, SNOW))
    bpy.context.view_layer.update()
    return root, root.matrix_world @ Vector((0, -d / 2 - 0.1, 0)), dr


def fir(x, y, h):
    FIRM = mat('fir', (0.05, 0.3, 0.12), 0.8)
    for k, (z0, rr) in enumerate(((0.3, 0.32), (0.55, 0.25), (0.78, 0.17))):
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=h * rr, depth=h * 0.42, location=(x, y, h * z0 + h * 0.08)); bpy.context.object.data.materials.append(FIRM)
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=h * rr * 0.55, depth=h * 0.2, location=(x, y, h * z0 + h * 0.2)); bpy.context.object.data.materials.append(ROOFSNOW)
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=h * 0.04, depth=h * 0.2, location=(x, y, h * 0.1)); bpy.context.object.data.materials.append(mat('trunkv', (0.3, 0.18, 0.08), 0.9))


def fence(x0, x1, y):
    W = mat('picket', (0.92, 0.9, 0.85), 0.6); n = int(abs(x1 - x0) / 0.16)
    for i in range(n):
        x = x0 + i * 0.16; lib.box('pk', x - 0.04, x + 0.04, y - 0.015, y + 0.015, 0, 0.95, W)
    lib.box('rail', min(x0, x1), max(x0, x1), y + 0.015, y + 0.04, 0.3, 0.38, W); lib.box('rail', min(x0, x1), max(x0, x1), y + 0.015, y + 0.04, 0.7, 0.78, W)


def meeting_house(x, y):
    root, dc, dr = colonial('meet', x, y, 9.0, 7.0, 5.2, (0.93, 0.9, 0.82), (0.55, 0.08, 0.06), chimney=False)
    BELL = siding((0.93, 0.9, 0.82))
    lib.box('tur', x - 0.9, x + 0.9, y - 0.9, y + 0.9, 5.2 + 2.6, 5.2 + 4.6, BELL)
    lib.box('turr', x - 1.1, x + 1.1, y - 1.1, y + 1.1, 5.2 + 4.6, 5.2 + 4.8, TRIM)
    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=1.45, depth=2.4, location=(x, y, 5.2 + 6.0), rotation=(0, 0, math.pi / 4)); bpy.context.object.data.materials.append(ROOFSNOW)
    return dc


# ---------------- the street (same village in every shot) ----------------
random.seed(3)
PALETTE = [((0.72, 0.12, 0.08), (0.08, 0.3, 0.16)), ((0.88, 0.62, 0.12), (0.62, 0.06, 0.05)), ((0.12, 0.45, 0.48), (0.9, 0.75, 0.2)),
           ((0.25, 0.42, 0.7), (0.62, 0.06, 0.05)), ((0.62, 0.32, 0.16), (0.1, 0.35, 0.2)), ((0.9, 0.86, 0.75), (0.1, 0.25, 0.55))]
HOUSES = {}
for i, (side, yy) in enumerate(((-1, 4), (1, 6), (-1, 13), (1, 15), (-1, 22), (1, 24))):
    col, dcol = PALETTE[i]
    HOUSES[i] = colonial('h%d' % i, side * 6.5, yy, 7.0, 5.0, 5.0, col, dcol, rot=-90 * side)
MEET = meeting_house(0, 31)
colonial('hb0', -6.5, -5.5, 7.0, 5.0, 5.0, (0.3, 0.55, 0.35), (0.62, 0.06, 0.05), rot=90)
colonial('hb1', 6.5, -3.5, 7.0, 5.0, 5.0, (0.85, 0.5, 0.4), (0.1, 0.25, 0.55), rot=-90)
colonial('hb2', -1.0, -16.0, 8.0, 5.0, 5.0, (0.75, 0.62, 0.3), (0.62, 0.06, 0.05), rot=180)
for k in range(26): fir(random.choice((-1, 1)) * random.uniform(11, 30), random.uniform(-10, 60), random.uniform(4, 8))
for k in range(8): fir(random.uniform(-18, 18), random.uniform(38, 55), random.uniform(5, 9))
for k in range(14): fir(random.uniform(-25, 25), random.uniform(-32, -19), random.uniform(5, 9))


def picket_line(x, y0, y1):
    W = mat('picket2', (0.93, 0.91, 0.86), 0.6); n = int((y1 - y0) / 0.17)
    for i in range(n):
        y = y0 + i * 0.17; lib.box('pk', x - 0.015, x + 0.015, y - 0.04, y + 0.04, 0, 0.9, W)
    lib.box('rail', x + 0.015, x + 0.04, y0, y1, 0.3, 0.37, W); lib.box('rail', x + 0.015, x + 0.04, y0, y1, 0.68, 0.75, W)
for side in (-1, 1):
    for (y0, y1) in ((-6, 1.2), (8.8, 10.2), (17.8, 19.2)): picket_line(side * 2.4, y0, y1)

cam, tgt = lib.camera(32)
QA = {}


def frames(s):
    if ',' in s: return [int(x) for x in s.split(',')]
    a, _, b = s.partition('-'); return list(range(int(a), int(b or a) + 1))


# ---------------- shot: wreath ----------------
if SHOT == 'wreath':
    root, dcw, door = HOUSES[1]                      # house on the right (x=+6.5), street side faces -x
    nrm = (root.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()           # out of the door
    WC = dcw + nrm * 0.035 + Vector((0, 0, 1.52)); WR, Wr = 0.2, 0.055
    GREEN = mat('pine', (0.04, 0.26, 0.08), 0.8); BOW = mat('bow', (0.8, 0.04, 0.05), 0.5)
    bpy.ops.object.empty_add(location=WC); wpiv = bpy.context.object
    wpiv.rotation_euler = Vector((0, 0, 1)).rotation_difference(nrm).to_euler()  # local +z = out of the door (torus axis)
    bpy.ops.mesh.primitive_torus_add(major_radius=WR, minor_radius=Wr, major_segments=40, minor_segments=12); wr = bpy.context.object; wr.data.materials.append(GREEN)
    dm = wr.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('wt', 'CLOUDS'); tx.noise_scale = 0.02; dm.texture = tx; dm.strength = 0.012
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(0, -WR, 0.03)); bw = bpy.context.object; bw.scale = (1.7, 0.8, 0.7); bw.data.materials.append(BOW)
    for k in range(10):
        a = k * 2 * math.pi / 10 + 0.3
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.016, location=(WR * math.cos(a), WR * math.sin(a), Wr * 0.9)); bpy.context.object.data.materials.append(mat('berry', (0.75, 0.03, 0.04), 0.2))
        bpy.context.object.parent = wpiv
    for o in (wr, bw): o.parent = wpiv
    wpiv.location = WC; bpy.context.view_layer.update()
    rig, ms = people.make('constable', name='constable', subdiv=1); body = next(o for o in ms if 'body' in o.name.lower())
    face = -nrm                                                                  # he faces the door
    stand = dcw + nrm * 0.62
    side = Vector((-face.y, face.x, 0))                                         # 90 deg left of the facing direction
    p0 = stand + nrm * 1.3 - side * 1.0; p1 = stand + nrm * 0.25
    path = [(p0.x, p0.y), (p1.x, p1.y), (stand.x, stand.y), (stand.x + face.x, stand.y + face.y)]
    L = (p1 - p0).length + (stand - p1).length - 0.02
    TRV = [0.0]
    def spd(f):                                                                  # brake so he stops exactly at 'stand'
        v = min(1.3, max(0.0, (L - TRV[0]) * 2.2)); TRV[0] += v / FPS; return v
    OFF = {'L': 0.012, 'R': 0.012}; WQA = {}
    def wpose(f):                                                                # wreath: on the door, then lifted off and pulled back
        lift = sm((f - 36) / 6.0); pull = sm((f - 40) / 10.0)
        return WC + Vector((0, 0, 0.07 * lift)) + nrm * (0.17 * pull) - Vector((0, 0, 0.3 * pull))
    def extra(mv, f):
        P = mv.P; reach = sm((f - 24) / 9.0)
        settle_feet(P, sm((f - 21) / 6.0), face)
        if f < 22: return
        wl = wpose(f); wpiv.location = wl; wpiv.keyframe_insert('location', frame=f)
        lean(P, face, 4 + 4 * reach, neck=6)
        if f > 46: head_yaw(P, -28 * sm((f - 46) / 8.0))                       # looks round toward the camera
        Mw = rig.matrix_world; b = rig.pose.bones
        for it in range(4 if reach > 0.95 else 1):
            for s, sg in (('L', -1), ('R', 1)):
                axis = side * (-sg)                                               # his right is -side
                C = wl + axis * (WR + Wr + 0.016 + OFF[s])                         # palm centre outside the ring at 3 / 9 o'clock
                sh = Mw @ b[f'upperarm01.{s}'].head
                rest = sh + face * 0.15 + Vector((0, 0, -0.45)) + axis * 0.05
                tgt = rest.lerp(C, reach)
                grip.place_hand(P, s, tgt, (Z * 0.6 + face * 0.4), -axis, sh + axis * 0.5 + Vector((0, 0, -0.4)) - face * 0.2, grip=0.2 + 0.35 * reach)
            if reach < 0.95: break
            body.hide_viewport = False; bpy.context.view_layer.update(); ok = True; gs = []
            Mi = wpiv.matrix_world.inverted()
            for s in ('L', 'R'):
                hv, _ = grip._hand_verts(rig, body, s); d = 1.0
                for v in hv:
                    q = Mi @ v; d = min(d, math.sqrt((math.hypot(q.x, q.y) - WR) ** 2 + q.z ** 2) - Wr)
                gs.append(d)
                if d > 0.004: OFF[s] -= d - 0.001; ok = False
                elif d < -0.004: OFF[s] += -d; ok = False
            body.hide_viewport = True; WQA[f] = [round(x * 1000, 1) for x in gs]
            if ok: break
    M = locomotion.Mover(rig, locomotion.load_gaits()); M.plan(path, spd, extra=extra); M.bake(0, 72, fps=FPS)
    print('WREATH_FOOT_DRIFT', locomotion.foot_drift(rig, 0, 24), flush=True); print('WREATH_HANDS_mm', WQA, flush=True)
    camp = dcw + nrm * 0.75 - side * 2.3 + Vector((0, 0, 1.5))
    lib.key(cam, 'location', [(0, tuple(camp + nrm * 0.5 - side * 0.3)), (70, tuple(camp + side * 0.35))])
    lib.key(tgt, 'location', [(0, tuple(stand + nrm * 0.4 + Vector((0, 0, 1.35)))), (30, tuple(WC - Vector((0, 0, 0.1)))), (70, tuple(stand + Vector((0, 0, 1.4))))])
    cam.data.lens = 30; lib.shake(cam, 0.0015, 14, 2)

# ---------------- shot: puritans ----------------
if SHOT == 'puritans':
    walkers = []
    for kind, x, y0, v, ph in (('pur_m1', -0.45, -6.0, 1.15, 0.0), ('pur_f1', 0.35, -5.6, 1.1, 0.4), ('pur_m2', -0.3, -8.2, 1.2, 0.7), ('pur_f2', 0.5, -7.9, 1.12, 0.2)):
        rig, ms = people.make(kind, name=kind, subdiv=1)
        M = locomotion.Mover(rig, locomotion.load_gaits()); M.plan([(x, y0), (x * 0.6, y0 + 40)], (lambda vv: (lambda f: vv))(v), start_phase=ph); M.bake(0, 94, fps=FPS)
        print('FOOT_DRIFT', kind, locomotion.foot_drift(rig, 0, 94), flush=True)
    lib.key(cam, 'location', [(0, (1.3, -11.5, 1.9)), (92, (1.0, -4.4, 2.3))])
    lib.key(tgt, 'location', [(0, (0.0, -4.0, 1.3)), (92, (0.0, 9.0, 2.4))])
    cam.data.lens = 30; lib.shake(cam, 0.0012, 16, 5)

# ---------------- shot: wassail ----------------
if SHOT == 'wassail':
    root, dcw, door = HOUSES[0]                      # house on the left (x=-6.5), street side faces +x
    sun.rotation_euler = (math.radians(48), 0, math.radians(62))                # sun from the street onto this front
    nrm = (root.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
    side = Vector((-nrm.y, nrm.x, 0))
    hinge_p = dcw + side * 0.48
    bpy.ops.object.empty_add(location=hinge_p); hinge = bpy.context.object
    mw = door.matrix_world.copy(); door.parent = hinge; door.matrix_world = mw
    def door_ang(f): return math.radians(-70) * sm((f - 52) / 8.0)
    KN = [0.045]
    body_ = next(c for c in root.children if c.name == root.name + 'b')                                                   # cut a real doorway + warm, cream-lined hall behind it
    cutter = lib.box('dcut', -0.47, 0.47, -2.62, -1.0, 0.0, 2.06, None); cutter.parent = root; lib.cut(body_, cutter)
    CREAM = mat('hall', (0.93, 0.85, 0.68), 0.7)
    for (x0, x1, y0, y1, z0, z1) in ((-0.47, 0.47, -1.1, -1.0, 0, 2.06), (-0.5, -0.47, -2.5, -1.0, 0, 2.06), (0.47, 0.5, -2.5, -1.0, 0, 2.06), (-0.5, 0.5, -2.5, -1.0, 2.06, 2.1)):
        lib.box('hallw', x0, x1, y0, y1, z0, z1, CREAM).parent = root
    lib.box('hallf', -0.5, 0.5, -2.5, -1.0, 0.0, 0.02, lib.pbr('hallfl', 'wood_planks', 1.5)).parent = root
    hl = bpy.data.objects.new('hall_l', bpy.data.lights.new('hall_l', 'POINT')); sc.collection.objects.link(hl); hl.data.energy = 60; hl.data.color = (1.0, 0.75, 0.45)
    hl.location = root.matrix_world @ Vector((0, -1.5, 1.9))
    woman, wms = people.make('pur_f1', name='housewife', subdiv=1); wbody = next(o for o in wms if 'body' in o.name.lower())
    WP = Poser(woman)
    crowd = []
    for i, (kind, off_side, off_out, yaw_off, mc) in enumerate((('wass1', -0.8, 1.35, -20, (0.5, 0.28, 0.1)), ('wass2', 0.12, 0.78, 0, (0.62, 0.62, 0.66)), ('wass3', 0.9, 1.25, 25, (0.42, 0.22, 0.08)))):
        rig, ms = people.make(kind, name=kind, subdiv=1); body = next(o for o in ms if 'body' in o.name.lower())
        pos = dcw + nrm * off_out + side * off_side; pos.z = 0
        crowd.append(dict(rig=rig, P=Poser(rig), body=body, pos=pos, yaw=vecyaw(-nrm) + yaw_off - 40, mug=mug(mc, kind + 'mug'), k=i))
    def upd(f):
        t = f / FPS
        hinge.rotation_euler = (0, 0, door_ang(f))
        for C in crowd:
            P = C['P']; P.reset(); k = C['k']
            sway = math.sin(t * 3.2 + k * 2.1); bounce = abs(math.sin(t * 6.4 + k)) * 0.025
            yaw = C['yaw'] + 8 * sway + (-60 if k == 0 and t < 3.4 else 0) * 0                  # all face the door
            R3 = Matrix.Rotation(math.radians(yaw), 3, 'Z'); fwd = yawvec(yaw)
            P.root(R3, Vector((C['pos'].x, C['pos'].y, P.root_z + bounce)))
            lean(P, fwd, -6 + 5 * sway, neck=-10 + 6 * sway)
            hz = 1.38 + 0.08 * math.sin(t * 6.4 + k * 1.3)                                       # tankard raised for a toast, swinging
            c = C['pos'] + fwd * 0.3 - fwd.cross(Z) * 0.22 + Vector((0, 0, hz if k != 1 or t > 2.5 else 1.1))
            C['mug'].location = c; C['mug'].rotation_euler = (0, 0, math.atan2(fwd.cross(Z).y, fwd.cross(Z).x))
            QA[f'mug{k}'] = round(hand_on_mug(P, C['body'], C['pos'], c, fwd, s='L') * 1000, 1)
            sd = fwd.cross(Z)
            if k == 1 and t < 3.4:                                                                # knocks on the door with his left fist
                knock = abs(math.sin(t * 9)) if 0.6 < t < 3.4 else 0
                kn = dcw + Vector((0, 0, 1.25)) + nrm * (KN[0] + 0.07 * knock) - side * 0.1
                grip.place_hand(P, 'R', kn, Z * 0.3 - nrm, -nrm, C['pos'] + sd * 0.6 + Vector((0, 0, 0.9)), grip=0.9)
                if knock < 0.08:
                    hv, _ = grip._hand_verts(P.rig, C['body'], 'R'); QA['knuckle_door'] = round(min((v - dcw).dot(nrm) for v in hv) * 1000 - 0, 1)
            else:
                up = 0.5 + 0.5 * math.sin(t * 7.0 + k)
                if k == 0:                                                                       # fist on the hip, laughing
                    P.ik_arm('R', C['pos'] + sd * 0.25 + fwd * 0.02 + Vector((0, 0, 0.98)), C['pos'] + sd * 0.75 - fwd * 0.25 + Vector((0, 0, 1.1))); P.grip('R', 0.8)
                else:                                                                            # fist pumping above the head
                    P.ik_arm('R', C['pos'] + sd * 0.28 + fwd * 0.08 + Vector((0, 0, 1.7 + 0.2 * up)), C['pos'] + sd * 0.8 + Vector((0, 0, 1.4))); P.grip('R', 0.85)
        # housewife steps into the doorway when it opens
        WP.reset(); op = sm((f - 56) / 10.0)
        R3 = Matrix.Rotation(math.radians(vecyaw(nrm)), 3, 'Z')
        wp = dcw - nrm * (0.9 - 0.75 * op); WP.root(R3, Vector((wp.x, wp.y, WP.root_z)))
        lean(WP, nrm, -4 * op, neck=8 * op)
        WP.ik_arm('R', wp + nrm * 0.1 + side * 0.3 + Vector((0, 0, 1.15)), wp + side * 0.8 + Vector((0, 0, 1.0)))   # hand on the door edge
        WP.grip('R', 0.4)
        WP.ik_arm('L', wp - side * 0.23 + nrm * 0.05 + Vector((0, 0, 0.82)), wp - side * 0.6 + Vector((0, 0, 1.0)))
    bpy.app.handlers.frame_change_pre.append(lambda s, d=None: upd(s.frame_current))
    camp = dcw + nrm * 0.75 + side * 3.3 + Vector((0, 0, 1.5))                  # beside the door, along the wall: faces toward camera
    lib.key(cam, 'location', [(0, tuple(camp)), (96, tuple(camp - side * 0.6 + nrm * 0.15))])
    lib.key(tgt, 'location', [(0, tuple(dcw + nrm * 1.1 + Vector((0, 0, 1.35)))), (96, tuple(dcw + nrm * 0.8 + Vector((0, 0, 1.4))))])
    cam.data.lens = 28; lib.shake(cam, 0.003, 8, 4)

if os.environ.get('QAONLY'):
    if SHOT == 'wassail':
        sc.frame_set(20)
        for C in crowd: m = C['mug']; print('MUGDBG', m.name, m.name in bpy.data.objects, tuple(m.matrix_world.translation), m.hide_render, [x.name for x in m.data.materials], len(m.data.vertices), __import__('bpy_extras.object_utils').object_utils.world_to_camera_view(sc, sc.camera, m.matrix_world.translation), m.visible_camera, m.users_collection[0].name, flush=True)
    for f in range(0, int(os.environ.get('QAN', 72)), 4):
        sc.frame_set(f); print('QA', f, dict(QA), flush=True)
    sys.exit(0)
os.makedirs(OUT, exist_ok=True)
for f in frames(FR):
    p = f'{OUT}/f_{f:04d}.jpg'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    print('FRAME', f, dict(QA), flush=True)
