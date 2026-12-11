"""Hand placement + measured hand contact for MPFB 'default' rigs (tested on the Molasses rescue shot).

  place_hand(P, s, palm_target, finger_dir, palm_normal, pole, grip=0.55)
      IK the arm so the PALM CENTRE (not the wrist) lands on palm_target, the fingers point along finger_dir and the palm
      faces palm_normal; iterates on the measured error, so the result is exact to < 2 mm.
  palm(P, s) -> (centre, finger_dir, normal)          measured from the posed bones
  hand_gap(rig_a, mesh_a, s_a, rig_b, mesh_b, s_b)    -> (min skin-to-skin distance in m, palm-centre distance)
      evaluated (deformed) body meshes, skin vertices near each palm, KD-tree nearest distance.
QA rule (studio standard): while a grip is held, the skin gap must stay <= 0.02 m on every frame; print it per frame.
"""
import bpy, math
from mathutils import Vector, Matrix, kdtree


def palm(P, s):
    b = P.rig.pose.bones; M = P.rig.matrix_world
    w = M @ b[f'wrist.{s}'].head; f3 = M @ b[f'finger3-1.{s}'].head
    m1 = M @ b[f'metacarpal1.{s}'].tail; m4 = M @ b[f'metacarpal4.{s}'].tail
    c = (w + f3) * 0.5
    fd = (f3 - w).normalized(); t2p = (m4 - m1)
    n = fd.cross(t2p).normalized()
    if s == 'L': n = -n
    return c, fd, n


def _rot_bone_world(P, name, R3, about):
    pb = P.rig.pose.bones[name]; Mw = P.rig.matrix_world; Mi = Mw.inverted()
    Mb = Mw @ pb.matrix
    T = Matrix.Translation(about) @ R3.to_4x4() @ Matrix.Translation(-about)
    pb.matrix = Mi @ T @ Mb; P.upd()


def place_hand(P, s, palm_target, finger_dir, palm_normal, pole, grip=0.55, iters=4):
    Mi = P.rig.matrix_world.inverted()
    fd = Vector(finger_dir).normalized(); nd = Vector(palm_normal); nd = (nd - nd.dot(fd) * fd).normalized()
    tgt = Vector(palm_target) - fd * 0.045
    for _ in range(iters):
        P.ik_arm(s, Mi @ tgt, Mi @ Vector(pole))
        # fingers along fd
        pb = P.rig.pose.bones[f'wrist.{s}']
        c, f_now, n_now = palm(P, s)
        q = f_now.rotation_difference(fd); _rot_bone_world(P, f'wrist.{s}', q.to_matrix(), P.rig.matrix_world @ pb.head)
        # roll about fd so the palm faces nd
        c, f_now, n_now = palm(P, s)
        a = math.atan2(fd.dot(n_now.cross(nd)), n_now.dot(nd))
        _rot_bone_world(P, f'wrist.{s}', Matrix.Rotation(a, 3, fd), P.rig.matrix_world @ pb.head)
        P.grip(s, grip)
        c, _, _ = palm(P, s)
        err = Vector(palm_target) - c
        if err.length < 0.002: break
        tgt = tgt + err
    return (Vector(palm_target) - palm(P, s)[0]).length


_HANDIDX = {}


def _hand_index(mesh, s):
    """vertex indices skinned (weight > 0.4) to the hand bones of side s: wrist, metacarpals, fingers"""
    key = (mesh.name, s)
    if key not in _HANDIDX:
        gi = {g.index for g in mesh.vertex_groups if g.name.endswith('.' + s) and g.name.split('.')[0].startswith(('wrist', 'metacarpal', 'finger'))}
        _HANDIDX[key] = [v.index for v in mesh.data.vertices if sum(g.weight for g in v.groups if g.group in gi) > 0.4]
    return _HANDIDX[key]


def _hand_verts(rig, mesh, s, radius=0.13):
    """deformed skin vertices of the hand, picked by skin weights (MASK modifiers are switched off for the read so the
    evaluated vertex order matches the base mesh; viewport subdivision is 0 on MPFB bodies)"""
    b = rig.pose.bones; M = rig.matrix_world
    c = (M @ b[f'wrist.{s}'].head + M @ b[f'finger3-1.{s}'].head) * 0.5
    masks = [m for m in mesh.modifiers if m.type == 'MASK' and m.show_viewport]
    for m in masks: m.show_viewport = False
    try:
        dg = bpy.context.evaluated_depsgraph_get(); dg.update(); ev = mesh.evaluated_get(dg); W = ev.matrix_world
        idx = _hand_index(mesh, s)
        if idx and len(ev.data.vertices) == len(mesh.data.vertices):
            out = [W @ ev.data.vertices[i].co for i in idx]
        else:
            out = [W @ v.co for v in ev.data.vertices if (W @ v.co - c).length < radius]
    finally:
        for m in masks: m.show_viewport = True
    return out, c


def hand_gap(rig_a, mesh_a, s_a, rig_b, mesh_b, s_b):
    va, ca = _hand_verts(rig_a, mesh_a, s_a); vb, cb = _hand_verts(rig_b, mesh_b, s_b)
    if not va or not vb: return 9.0, (ca - cb).length
    kd = kdtree.KDTree(len(vb))
    for i, v in enumerate(vb): kd.insert(v, i)
    kd.balance()
    return min(kd.find(v)[2] for v in va), (ca - cb).length
