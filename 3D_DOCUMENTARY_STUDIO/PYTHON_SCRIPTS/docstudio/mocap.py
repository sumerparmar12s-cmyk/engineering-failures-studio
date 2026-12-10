"""Mocap for MPFB 'default' rigs (CMU BVH, direction matching: rest-pose independent).

Clip(path)            : loads a BVH once, samples every source frame, finds a seamless loop (for walks).
Clip.sample(t, loop)  : dict bone -> (head, tail) in clip space at time t seconds (looping adds the walked distance).
Poser(rig)            : sets the rig pose from directions:  root(rot3, pos), aim(bone, dir), ik_arm(side, target, pole).
                        The rig object must stay at the world origin with identity transform; move the body with root().
retarget(...)         : old convenience wrapper (keys a straight walk)."""
import bpy, math
from mathutils import Vector, Matrix, Quaternion

CMU_SCALE = 0.056444
SRC_FPS = 120.0
MAP = [
    ('LowerBack', ['spine05', 'spine04']), ('Spine', ['spine03']), ('Spine1', ['spine02', 'spine01']),
    ('Neck', ['neck01', 'neck02']), ('Neck1', ['neck03']), ('Head', ['head']),
]
for s, S in (('L', 'Left'), ('R', 'Right')):
    MAP += [(f'{S}UpLeg', [f'upperleg01.{s}', f'upperleg02.{s}']), (f'{S}Leg', [f'lowerleg01.{s}', f'lowerleg02.{s}']),
            (f'{S}Foot', [f'foot.{s}']),
            (f'{S}Shoulder', [f'clavicle.{s}', f'shoulder01.{s}']), (f'{S}Arm', [f'upperarm01.{s}', f'upperarm02.{s}']),
            (f'{S}ForeArm', [f'lowerarm01.{s}', f'lowerarm02.{s}']), (f'{S}Hand', [f'wrist.{s}'])]
ORDER = [b for _, bs in MAP for b in bs]          # parents before children (MAP is written top-down per chain)


def frame_of(lat, up):
    z = up.normalized(); x = (lat - lat.dot(z) * z).normalized(); y = z.cross(x)
    return Matrix((x, y, z)).transposed()


class Clip:
    def __init__(self, path, loop=True):
        sc = bpy.context.scene; before = set(bpy.data.objects)
        bpy.ops.import_anim.bvh(filepath=path, global_scale=CMU_SCALE, rotate_mode='NATIVE', axis_forward='-Z', axis_up='Y',
                                update_scene_fps=False, update_scene_duration=False)
        ob = next(o for o in bpy.data.objects if o not in before)
        f0, f1 = (int(x) for x in ob.animation_data.action.frame_range)
        keep = {'Hips', 'LeftUpLeg', 'RightUpLeg', 'Spine', 'LowerBack'} | {m for m, _ in MAP}
        self.frames = []
        cur = sc.frame_current
        for f in range(f0, f1 + 1):
            sc.frame_set(f); M = ob.matrix_world
            self.frames.append({pb.name: ((M @ pb.head).copy(), (M @ pb.tail).copy()) for pb in ob.pose.bones if pb.name in keep})
        sc.frame_set(cur); bpy.data.objects.remove(ob)
        self.n = len(self.frames)
        h = [fr['Hips'][0] for fr in self.frames]
        disp = h[-1] - h[0]; disp.z = 0
        self.fwd = disp.normalized() if disp.length > 0.3 else Vector((0, -1, 0))
        self.hips_z = sorted(x.z for x in h)[len(h) // 2]
        self.a, self.b = 0, self.n - 1
        if loop: self._find_loop()
        # canonical frame: walking direction of the loop -> -Y (the way MPFB characters face)
        lp = self.frames[self.b]['Hips'][0] - self.frames[self.a]['Hips'][0]; lp.z = 0
        if lp.length > 0.3: self.fwd = lp.normalized()
        ang = math.atan2(self.fwd.x, -self.fwd.y)          # angle from -Y to fwd
        self.R0 = Matrix.Rotation(-ang, 3, 'Z') if lp.length > 0.3 else Matrix.Identity(3)
        # walked distance per loop (along fwd)
        self.step = (self.frames[self.b]['Hips'][0] - self.frames[self.a]['Hips'][0]).dot(self.fwd)

    def _pose_vec(self, i):
        fr = self.frames[i]; v = []
        for m in ('LeftUpLeg', 'LeftLeg', 'RightUpLeg', 'RightLeg', 'LeftArm', 'RightArm', 'LeftForeArm', 'RightForeArm'):
            d = (fr[m][1] - fr[m][0]).normalized(); v += [d.x, d.y, d.z]
        return v

    def _find_loop(self):
        """pick a <-> b (b-a >= 0.9 s) whose poses match best, skipping the first/last 10 %"""
        lo, hi = int(self.n * 0.1), int(self.n * 0.9); best = (1e9, 0, self.n - 1)
        vecs = [self._pose_vec(i) for i in range(self.n)]
        for a in range(lo, lo + int(0.35 * SRC_FPS)):
            for b in range(a + int(0.9 * SRC_FPS), hi):
                d = sum((p - q) ** 2 for p, q in zip(vecs[a], vecs[b]))
                if d < best[0]: best = (d, a, b)
        _, self.a, self.b = best

    def sample(self, t):
        """t seconds since the start of the loop -> (dirs dict, hips pos with accumulated walk, frame index)"""
        L = self.b - self.a; x = t * SRC_FPS; k = int(x // L); r = x - k * L
        i = self.a + int(r); u = r - int(r); j = min(i + 1, self.b)
        A, B = self.frames[i], self.frames[j]
        o = self.frames[self.a]['Hips'][0]; R0 = self.R0
        d = {m: (R0 @ (A[m][0].lerp(B[m][0], u) - o), R0 @ (A[m][1].lerp(B[m][1], u) - o)) for m in A}
        hips = d['Hips'][0] + Vector((0, -self.step * k, 0))
        hips.z = A['Hips'][0].z * (1 - u) + B['Hips'][0].z * u
        return d, hips


class Poser:
    def __init__(self, rig):
        self.rig = rig; rb = rig.data.bones
        for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'
        self.F_rest = frame_of(rb['upperleg01.L'].head_local - rb['upperleg01.R'].head_local, rb['spine04'].head_local - rb['spine05'].head_local)
        self.root_rest = rb['root'].matrix_local.copy()
        self.root_z = rb['root'].head_local.z
        self.leg = (rb['upperleg01.L'].head_local - rb['foot.L'].head_local).length

    def upd(self): bpy.context.view_layer.update()

    def reset(self):
        for pb in self.rig.pose.bones:
            pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)

    def root(self, rot3, pos):
        """rot3: rotation applied to the rest pelvis frame; pos: world position of the root bone head"""
        M = (rot3 @ self.root_rest.to_3x3()).to_4x4(); M.translation = pos
        self.rig.pose.bones['root'].matrix = M; self.upd()

    def aim(self, name, d, roll_ref=None):
        pb = self.rig.pose.bones.get(name)
        if pb is None or Vector(d).length < 1e-6: return
        M = pb.matrix.copy(); y = M.to_3x3().col[1].normalized(); q = y.rotation_difference(Vector(d).normalized())
        N = (q.to_matrix() @ M.to_3x3()).to_4x4(); N.translation = M.translation; pb.matrix = N; self.upd()

    def head(self, name): return self.rig.pose.bones[name].head.copy()

    def tail(self, name): return self.rig.pose.bones[name].tail.copy()

    def from_clip(self, d, R=Matrix.Identity(3), hips_pos=None, skip=()):
        """pose the whole body from a Clip sample; R rotates clip space into the world, hips_pos = world root position"""
        lat = d['LeftUpLeg'][0] - d['RightUpLeg'][0]; up = d['Spine'][0] - d['LowerBack'][0]
        F = R @ frame_of(lat, up)
        self.root(F @ self.F_rest.inverted(), hips_pos)
        for src, dsts in MAP:
            h, t = d[src]; v = R @ (t - h)
            for b in dsts:
                if b not in skip: self.aim(b, v)

    def ik(self, b1, b2, b3, b4, target, pole):
        """two-segment IK: (b1,b2) upper chain, (b3,b4) lower chain; reach target with the elbow/knee towards pole"""
        S = self.head(b1); L1 = (self.tail(b2) - S).length; L2 = (self.tail(b4) - self.head(b3)).length
        T = Vector(target); D = T - S; dist = min(D.length, (L1 + L2) * 0.999); D = D.normalized()
        a = (L1 * L1 + dist * dist - L2 * L2) / (2 * L1 * dist); a = max(-1, min(1, a))
        p = Vector(pole) - S; p = (p - p.dot(D) * D).normalized()
        E = S + D * (L1 * a) + p * (L1 * math.sqrt(max(0, 1 - a * a)))
        self.aim(b1, E - S); self.aim(b2, E - self.head(b2))
        self.aim(b3, T - E); self.aim(b4, T - self.head(b4))
        return E

    def ik_arm(self, s, target, pole):
        return self.ik(f'upperarm01.{s}', f'upperarm02.{s}', f'lowerarm01.{s}', f'lowerarm02.{s}', target, pole)

    def ik_leg(self, s, target, pole):
        return self.ik(f'upperleg01.{s}', f'upperleg02.{s}', f'lowerleg01.{s}', f'lowerleg02.{s}', target, pole)

    def grip(self, s, amount):
        for f in range(1, 6):
            for j in (1, 2, 3):
                pb = self.rig.pose.bones.get(f'finger{f}-{j}.{s}')
                if pb: pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(amount * (70 if f > 1 else 30)))
        self.upd()

    def key(self, frame):
        for pb in self.rig.pose.bones:
            if pb.name == 'root' or pb.name in ORDER or pb.name.startswith('finger') or pb.name in ('neck03',):
                pb.keyframe_insert('rotation_quaternion', frame=frame)
        self.rig.pose.bones['root'].keyframe_insert('location', frame=frame)


def retarget(rig, bvh_path, n_out, fps_out, start=1, mesh_objs=()):
    clip = Clip(bvh_path); P = Poser(rig)
    for o in mesh_objs: o.hide_viewport = True
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE')
    ratio = P.leg / (clip.frames[0]['LeftUpLeg'][0] - clip.frames[0]['LeftFoot'][0]).length
    for i in range(n_out):
        d, hips = clip.sample(i / fps_out)
        pos = Vector((hips.x * ratio, hips.y * ratio, P.root_z + (hips.z - clip.hips_z) * ratio))
        P.from_clip(d, hips_pos=pos); P.key(start + i)
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in mesh_objs: o.hide_viewport = False
    return ratio
