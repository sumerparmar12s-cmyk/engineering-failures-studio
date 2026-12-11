"""Reusable posing helpers (tested on the Christmas-ban reel): measured mug grip (hand_on_mug), lean, head_yaw, settle_feet (end a Mover walk in a relaxed stance), procedural mug. Import inside Blender after lib + grip."""
import bpy, bmesh, math
from mathutils import Vector, Matrix
import lib, grip
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
sm = lambda x: 0.0 if x <= 0 else 1.0 if x >= 1 else x * x * (3 - 2 * x)
lerp = lambda a, b, u: a + (b - a) * u
MUGR, MUGH = 0.042, 0.1


def mat(name, col, rough=0.35, metal=0.0, emit=0.0):
    m = lib.flat(name, col, rough, metal)
    if emit:
        b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m


def yawvec(deg): a = math.radians(deg); return Vector((math.sin(a), -math.cos(a), 0))     # rest faces -Y (deg 0)
def vecyaw(v): return math.degrees(math.atan2(v.x, -v.y))


def lean(P, fwd, deg, neck=0.0):
    a = math.radians(deg); d = Z * math.cos(a) + fwd * math.sin(a)
    for b in ('spine05', 'spine04', 'spine03', 'spine02', 'spine01'): P.aim(b, d)
    an = math.radians(neck); dn = Z * math.cos(an) + fwd * math.sin(an)
    for b in ('neck01', 'neck02', 'neck03', 'head'): P.aim(b, dn)


def twist(P, bone, deg):
    pb = P.rig.pose.bones.get(bone)
    if pb is None or abs(deg) < 1e-3: return
    h = pb.head.copy(); pb.matrix = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, 'Z') @ Matrix.Translation(-h) @ pb.matrix; P.upd()


def head_yaw(P, deg):
    deg = max(-80.0, min(80.0, deg))
    for bn, sh in (('spine02', 0.1), ('spine01', 0.1), ('neck01', 0.25), ('neck02', 0.2), ('head', 0.35)): twist(P, bn, deg * sh)


def mug(col, name, pewter=False):
    m = mat(name, col, 0.25, 0.9 if pewter else 0.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=MUGR, depth=MUGH); o = bpy.context.object; o.data.materials.append(m)
    bm_ = bmesh.new(); bm_.from_mesh(o.data); bmesh.ops.delete(bm_, geom=[f for f in bm_.faces if f.normal.z > 0.9], context='FACES'); bm_.to_mesh(o.data); bm_.free()
    for pp in o.data.polygons: pp.use_smooth = abs(pp.normal.z) < 0.5
    s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = 0.004
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=MUGR - 0.005, depth=0.004, location=(0, 0, MUGH / 2 - 0.02)); c = bpy.context.object
    c.data.materials.append(mat(name + 'c', (0.45, 0.2, 0.06), 0.3)); c.parent = o
    bpy.ops.mesh.primitive_torus_add(major_radius=0.028, minor_radius=0.007, location=(MUGR + 0.012, 0, 0), rotation=(math.pi / 2, 0, 0)); h = bpy.context.object
    h.data.materials.append(m); h.parent = o
    return o


def hand_on_mug(P, body, pos, c, fwd, s='R', off=0.012, g=0.55):
    """hand s wraps the mug from its outer side: palm faces the mug axis, fingers round the front.
    Measured fit: no hand skin inside the mug wall (< -3 mm), nearest skin within +4 mm. Returns min gap (m)."""
    out = fwd.cross(Z) if s == 'R' else -fwd.cross(Z)
    mn = 1.0
    for _ in range(12):
        grip.place_hand(P, s, c + out * (MUGR + off), fwd - Z * 0.15, -out, pos + out * 0.6 - fwd * 0.2 + Vector((0, 0, 0.9)), grip=g)
        hv, _ = grip._hand_verts(P.rig, body, s)
        d = [((v - c) * Vector((1, 1, 0))).length - MUGR for v in hv if abs(v.z - c.z) < MUGH / 2 + 0.005]
        if not d: break
        mn = min(d); nin = sum(1 for x in d if x < -0.004)
        if nin > 3 and g > 0.2: g -= 0.06; continue
        if mn < -0.003: off += -mn; continue
        if mn > 0.004: off -= min(0.01, mn - 0.001); continue
        break
    return mn


def settle_feet(P, w, fwd, width=0.11):
    """blend both feet (after a Mover stop, w 0..1) from the frozen mid-stride pose to a relaxed stance under the hips;
    the pelvis rises back to standing height so the knees straighten"""
    if w <= 0: return
    A = {s: (P.head(f'foot.{s}'), P.tail(f'foot.{s}') - P.head(f'foot.{s}')) for s in ('L', 'R')}
    pb = P.rig.pose.bones['root']; M = pb.matrix.copy(); M.translation.z = lerp(M.translation.z, P.root_z - 0.01, w); pb.matrix = M; P.upd()
    hip = P.head('root'); right = fwd.cross(Z)
    for s, sg in (('L', -1), ('R', 1)):
        ank, fv = A[s]
        tgt = Vector((hip.x, hip.y, 0)) + right * (sg * width) - fwd * 0.03; tgt.z = ank.z
        p = ank.lerp(tgt, w); P.ik_leg(s, p, p + fwd * 0.5 + Vector((0, 0, 0.5)))
        P.aim(f'foot.{s}', fv.normalized().lerp((fwd - Z * 0.35).normalized(), w))
