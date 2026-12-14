"""S11: after Boston, plans need an engineer's sign-off. A drafting table, a tank drawing, a hand presses an approval seal.
usage: blender -b --python comp/desk.py -- stamp FRAMES OUTDIR [pct] [spp]   (15 fps)    QAONLY=1 prints contact QA
Contacts measured every frame: right palm on the stamp knob (skin-to-sphere), stamp face on the paper, left palm on the paper."""
import bpy, math, os, sys
from mathutils import Vector, Matrix
sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, grip, people
from mocap import Poser
import subprocess

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = lib.args(); SHOT = A[0] if A else 'stamp'
FR = A[1] if len(A) > 1 else '0'; OUT = A[2] if len(A) > 2 else '/tmp/dk'
PCT = int(A[3]) if len(A) > 3 else 40; SPP = int(A[4]) if len(A) > 4 else 16
sc = lib.setup(pct=PCT, spp=SPP); sc.render.fps = 15
lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 0.35, rot=120)
# office: warm window light from the left, soft fill
sun = bpy.data.objects.new('win', bpy.data.lights.new('win', 'AREA')); sc.collection.objects.link(sun)
sun.data.energy = 900; sun.data.size = 2.5; sun.data.color = (1.0, 0.9, 0.78); sun.location = (-2.2, 0.6, 2.4)
sun.rotation_euler = (0, math.radians(-50), math.radians(10))
fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'AREA')); sc.collection.objects.link(fill)
fill.data.energy = 120; fill.data.size = 3; fill.location = (1.8, -1.6, 2.2); fill.rotation_euler = (math.radians(50), 0, math.radians(40))

TOP = 0.78
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def img_mat(name, path, alpha=False, rough=0.8):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    tx = t.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(path)
    t.links.new(tx.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = rough
    if alpha:
        mx = t.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'; mx.inputs[1].default_value = 0.0; mx.name = 'reveal'
        t.links.new(tx.outputs['Alpha'], mx.inputs[0]); t.links.new(mx.outputs[0], b.inputs['Alpha'])
    return m


os.makedirs(f'{R}/work', exist_ok=True)
subprocess.run(['/usr/bin/python3', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'desk_art.py')], check=True)
WOOD = lib.pbr('desk', 'dark_planks', 0.6, tint=(0.75, 0.6, 0.5))
lib.box('desktop', -0.9, 0.9, -0.45, 0.6, TOP - 0.04, TOP, WOOD)
lib.box('floor', -6, 6, -6, 6, -0.02, 0, lib.pbr('floor', 'dark_planks', 1.2))
lib.box('backwall', -6, 6, 2.2, 2.3, 0, 3.2, lib.flat('plaster', (0.55, 0.5, 0.42), 0.9))
PAPER = img_mat('paper', f'{R}/work/drawing.png', rough=0.85)
bpy.ops.mesh.primitive_plane_add(size=1); paper = bpy.context.object; paper.scale = (0.72, 0.51, 1); paper.location = (0.0, 0.08, TOP + 0.0006)
paper.data.materials.append(PAPER)
_pt = PAPER.node_tree; _p0 = next(n for n in _pt.nodes if n.type == 'TEX_IMAGE')
_p1 = _pt.nodes.new('ShaderNodeTexImage'); _p1.image = bpy.data.images.load(f'{R}/work/drawing_sealed.png')
_pm = _pt.nodes.new('ShaderNodeMix'); _pm.data_type = 'RGBA'; _pm.name = 'reveal_p'; _pm.inputs[0].default_value = 0.0
_pt.links.new(_p0.outputs['Color'], _pm.inputs[6]); _pt.links.new(_p1.outputs['Color'], _pm.inputs[7]); _pt.links.new(_pm.outputs[2], _pt.nodes['Principled BSDF'].inputs['Base Color'])
SEALM = img_mat('sealink', f'{R}/work/seal.png', alpha=True, rough=0.6)
_t = SEALM.node_tree; _g = _t.nodes.new('ShaderNodeGamma'); _g.inputs[1].default_value = 2.2   # deeper ink (it read pink under the bright desk light)
_tx = next(n for n in _t.nodes if n.type == 'TEX_IMAGE'); _t.links.new(_tx.outputs['Color'], _g.inputs[0]); _hs = _t.nodes.new('ShaderNodeHueSaturation'); _hs.inputs['Value'].default_value = 0.8; _hs.inputs['Saturation'].default_value = 1.2
_t.links.new(_g.outputs[0], _hs.inputs['Color']); _t.links.new(_hs.outputs[0], _t.nodes['Principled BSDF'].inputs['Base Color'])   # AgX turns a bright red pink
SEALM.blend_method = 'BLEND' if hasattr(SEALM, 'blend_method') else None
bpy.ops.mesh.primitive_plane_add(size=1); sealp = bpy.context.object; sealp.scale = (0.055, 0.055, 1)
SEAL_XY = Vector((0.27, -0.1)); sealp.location = (SEAL_XY.x, SEAL_XY.y, TOP + 0.003); sealp.data.materials.append(SEALM)
# the stamp: turned wooden knob + neck, wooden block, rubber face
SW = lib.flat('stampwood', (0.28, 0.15, 0.07), 0.45); RUB = lib.flat('rubber', (0.25, 0.04, 0.04), 0.8)
stamp = bpy.data.objects.new('stamp', None); sc.collection.objects.link(stamp)
KR, NECK, BLK = 0.026, 0.055, 0.022
def part(op, mat, loc, **kw):
    op(**kw); o = bpy.context.object; o.data.materials.append(mat); o.location = loc; o.parent = stamp
    for p in o.data.polygons: p.use_smooth = True
    return o
part(bpy.ops.mesh.primitive_cylinder_add, RUB, (0, 0, 0.002), vertices=40, radius=0.05, depth=0.004)
part(bpy.ops.mesh.primitive_cylinder_add, SW, (0, 0, 0.004 + BLK / 2), vertices=40, radius=0.054, depth=BLK)
part(bpy.ops.mesh.primitive_cylinder_add, SW, (0, 0, 0.004 + BLK + NECK / 2), vertices=24, radius=0.011, depth=NECK)
part(bpy.ops.mesh.primitive_uv_sphere_add, SW, (0, 0, 0.004 + BLK + NECK + KR * 0.8), segments=32, ring_count=16, radius=KR)
KNOB_Z = 0.004 + BLK + NECK + KR * 0.8

rig, ms = people.make('clerk', name='engineer', subdiv=1)
P = Poser(rig); body = next(o for o in ms if o.name.endswith('.body'))


def sm(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def stamp_h(t):
    """stamp face height above the paper: hover, come down, press (0), lift and move aside"""
    if t < 1.0: return 0.12
    if t < 1.45: return 0.12 * (1 - sm((t - 1.0) / 0.45))
    if t < 1.95: return 0.0
    return 0.13 * sm((t - 1.95) / 0.5)


def stamp_xy(t):
    return SEAL_XY + Vector((-0.2, -0.06)) * sm((t - 2.1) / 0.9)       # aside to the clerk's left, away from the lens (QA: it blocked the seal)


def lean_spine(P, deg):
    a = math.radians(deg); d = Z * math.cos(a) + Y * math.sin(a)
    for b in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01'): P.aim(b, d)
    an = math.radians(deg + 25); dn = Z * math.cos(an) + Y * math.sin(an)
    for b in ('neck01', 'neck02', 'neck03', 'head'): P.aim(b, dn)


def knob_gap():
    bpy.context.view_layer.update()
    hv, _ = grip._hand_verts(rig, body, 'R'); c = stamp.matrix_world @ Vector((0, 0, KNOB_Z))
    d = [(v - c).length - KR for v in hv]
    return min(d), sum(1 for x in d if x < -0.006)


def lpalm_paper():
    hv, _ = grip._hand_verts(rig, body, 'L'); return min(v.z for v in hv) - (TOP + 0.0006)


def update(f):
    t = f / 15.0
    h = stamp_h(t); xy = stamp_xy(t)
    squash = 0.0015 if 1.45 <= t < 1.95 else 0.0
    stamp.location = (xy.x, xy.y, TOP + 0.0006 + h - squash * 0)             # rubber face rests exactly on the paper while pressing
    P.reset(); P.root(Matrix.Rotation(0, 3, 'Z') @ Matrix.Rotation(math.pi, 3, 'Z'), Vector((0.12, -0.62, P.root_z)))
    lean_spine(P, 36 + 2 * sm((t - 1.0) / 0.45) - 2 * sm((t - 1.95) / 0.5))
    c = stamp.matrix_world @ Vector((0, 0, KNOB_Z))
    off, g = 0.012, 0.75
    for _ in range(18):                                                    # palm cupped over the knob, fingers curled round it, nothing inside
        grip.place_hand(P, 'R', c + Vector((0, -0.012, KR + off)), Y - 0.6 * Z, -Z + 0.25 * Y, Vector((0.6, -0.9, 1.1)), grip=g)
        mn, nin = knob_gap()
        if nin > 0 and g > 0.45: g -= 0.05; continue
        if mn < -0.003: off += min(0.01, -mn); continue
        if mn > 0.004: off -= min(0.01, mn - 0.001); continue
        break
    lz = TOP + 0.03
    for _ in range(10):                                                    # left hand holds the sheet flat
        grip.place_hand(P, 'L', Vector((-0.16, -0.06, lz)), Y + 0.2 * X, -Z, Vector((-0.7, -0.9, 1.1)), grip=0.1)
        dz = 0.002 - lpalm_paper()
        if abs(dz) < 0.002: break
        lz += dz * 1.2
    rv = SEALM.node_tree.nodes['reveal']; rv.inputs[1].default_value = 0.0      # seal is inked into the paper texture instead (QA: the overlay plane read pink/glassy)
    PAPER.node_tree.nodes['reveal_p'].inputs[0].default_value = 1.0 if t >= 1.95 else 0.0


def qa(f):
    t = f / 15.0; mn, nin = knob_gap()
    return dict(f=f, t=round(t, 2), knob_min=round(mn, 4), knob_inside=nin, stamp_face_gap=round(stamp_h(t), 4), lpalm_paper=round(lpalm_paper(), 4))


cam, tgt = lib.camera(50)
lib.key(cam, 'location', [(0, (0.95, -0.55, 1.25)), (40, (0.75, -0.42, 1.12)), (69, (0.5, -0.25, 1.02))])
lib.key(tgt, 'location', [(0, (0.12, 0.0, TOP + 0.05)), (40, (0.24, -0.08, TOP + 0.03)), (69, (0.27, -0.1, TOP))])
cam.data.dof.use_dof = True; cam.data.dof.focus_object = tgt; cam.data.dof.aperture_fstop = 4.0
bpy.app.handlers.frame_change_pre.append(lambda s, d=None: update(s.frame_current))
if os.environ.get('QAONLY'):
    for f in range(0, 70, 3): sc.frame_set(f); print('QA', qa(f), flush=True)
    sys.exit(0)


def frames(s):
    if ',' in s: return [int(x) for x in s.split(',')]
    a, _, b = s.partition('-'); return list(range(int(a), int(b or a) + 1))


os.makedirs(OUT, exist_ok=True)
for f in frames(FR):
    p = f'{OUT}/f_{f:04d}.jpg'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
    print('FRAME', f, flush=True)
