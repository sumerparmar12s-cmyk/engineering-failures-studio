"""Direction-matching retarget: CMU BVH (any subject) -> MPFB 'default' rig.
Each MPFB bone is aimed along the world direction of the matching mocap bone, so rest-pose differences don't matter.
retarget(rig, bvh_path, frames_out, fps_out, start_frame=1, path=fn) -> keys the rig.
path(i, p_hips_xy, yaw) lets the caller bend/move the trajectory (default: identity)."""
import bpy, math
from mathutils import Vector, Matrix, Quaternion

CMU_SCALE = 0.056444
# (mocap bone, [mpfb bones aimed along it])
MAP = [
    ('LowerBack', ['spine05', 'spine04']), ('Spine', ['spine03']), ('Spine1', ['spine02', 'spine01']),
    ('Neck', ['neck01', 'neck02']), ('Neck1', ['neck03']), ('Head', ['head']),
]
for s, S in (('L', 'Left'), ('R', 'Right')):
    MAP += [(f'{S}UpLeg', [f'upperleg01.{s}', f'upperleg02.{s}']), (f'{S}Leg', [f'lowerleg01.{s}', f'lowerleg02.{s}']),
            (f'{S}Foot', [f'foot.{s}']),
            (f'{S}Shoulder', [f'clavicle.{s}', f'shoulder01.{s}']), (f'{S}Arm', [f'upperarm01.{s}', f'upperarm02.{s}']),
            (f'{S}ForeArm', [f'lowerarm01.{s}', f'lowerarm02.{s}']), (f'{S}Hand', [f'wrist.{s}'])]


def load_bvh(path):
    before = set(bpy.data.objects)
    bpy.ops.import_anim.bvh(filepath=path, global_scale=CMU_SCALE, rotate_mode='NATIVE', axis_forward='-Z', axis_up='Y', update_scene_fps=False, update_scene_duration=False)
    ob = next(o for o in bpy.data.objects if o not in before)
    ob.hide_render = True
    a = ob.animation_data.action
    f0, f1 = a.frame_range
    return ob, int(f0), int(f1)


def bvh_dirs(ob):
    """world-space bone segments of the mocap armature at the current frame"""
    M = ob.matrix_world; out = {}
    for pb in ob.pose.bones:
        out[pb.name] = (M @ pb.head, M @ pb.tail)
    return out


def frame_of(lat, up):
    """rotation matrix whose X = lat, Z = up (orthonormalised)"""
    z = up.normalized(); x = (lat - lat.dot(z) * z).normalized(); y = z.cross(x)
    return Matrix((x, y, z)).transposed()


def retarget(rig, bvh_path, n_out, fps_out, start=1, src_start=None, speed=1.0, path=None, mesh_objs=()):
    sc = bpy.context.scene
    bv, f0, f1 = load_bvh(bvh_path)
    src_fps = 120.0
    if src_start is None: src_start = f0
    for o in mesh_objs: o.hide_viewport = True               # keep depsgraph light while keying
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE')
    for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'
    rig_inv = rig.matrix_world.inverted()
    # rest frame of the MPFB pelvis
    rb = rig.data.bones
    lat_r = (rb['upperleg01.L'].head_local - rb['upperleg01.R'].head_local)
    up_r = (rb['spine04'].head_local - rb['spine05'].head_local)
    F_rest = frame_of(lat_r, up_r)
    leg_rig = (rb['upperleg01.L'].head_local - rb['foot.L'].head_local).length
    # mocap leg length at rest
    sc.frame_set(src_start); d = bvh_dirs(bv)
    leg_bvh = (d['LeftUpLeg'][0] - d['LeftFoot'][0]).length
    ratio = leg_rig / leg_bvh
    hips0 = d['Hips'][0].copy()
    root_rest = rb['root'].matrix_local.copy()
    for i in range(n_out):
        fsrc = src_start + i * speed * src_fps / fps_out
        sc.frame_set(int(fsrc), subframe=fsrc - int(fsrc)); d = bvh_dirs(bv)
        hips = d['Hips'][0]
        rel = (hips - hips0) * ratio; rel.z = hips.z * ratio
        R = Matrix.Identity(3); off = Vector((0, 0, 0))
        if path: R, off = path(i, rel)                         # caller's transform of the trajectory (rotation 3x3, new hips position)
        else: off = Vector((rel.x, rel.y, rel.z))
        # root: orientation from pelvis frame
        lat = d['LeftUpLeg'][0] - d['RightUpLeg'][0]; up = d['Spine'][0] - d['LowerBack'][0]
        F = R @ frame_of(lat, up)
        rot = F @ F_rest.inverted()
        root = rig.pose.bones['root']
        Mroot = (rot.to_4x4() @ Matrix.Translation(-root_rest.translation) @ root_rest)
        hip_rest_off = rb['root'].head_local
        Mroot.translation = rig_inv @ off if False else off - (rot @ Vector((0, 0, 0)))
        Mroot.translation = off
        root.matrix = Mroot
        bpy.context.view_layer.update()
        for src, dsts in MAP:
            if src not in d: continue
            h, t = d[src]; v = R @ (t - h)
            if v.length < 1e-6: continue
            for b in dsts:
                pb = rig.pose.bones.get(b)
                if pb is None: continue
                M = pb.matrix.copy(); y = M.to_3x3().col[1].normalized(); q = y.rotation_difference(v.normalized())
                N = (q.to_matrix() @ M.to_3x3()).to_4x4(); N.translation = M.translation; pb.matrix = N
                bpy.context.view_layer.update()
        fr = start + i
        root.keyframe_insert('location', frame=fr); root.keyframe_insert('rotation_quaternion', frame=fr)
        for src, dsts in MAP:
            for b in dsts:
                pb = rig.pose.bones.get(b)
                if pb: pb.keyframe_insert('rotation_quaternion', frame=fr)
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in mesh_objs: o.hide_viewport = False
    bpy.data.objects.remove(bv)
    return ratio
