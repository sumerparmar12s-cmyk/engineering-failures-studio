"""Walk / run / walk-to-run locomotion along a path for MPFB 'default' rigs, built on mocap.py (CMU BVH).

No foot sliding by construction: the gait phase advances with the distance travelled (phase += ds / stride), so the stance
foot stays planted whatever the speed. Walk and run are phase-aligned (phase 0 = left foot lowest), so they can blend.

    G = load_gaits()                                   # {'walk': Gait, 'run': Gait}
    M = Mover(rig, G)
    M.plan(path=[(x,y),...], speed=lambda f: m/s, run=lambda f: 0..1, look=lambda f: yaw_deg)   # per-frame functions
    M.bake(f0, f1)                                     # keys every frame
    report = foot_drift(rig, f0, f1)                   # QA: max horizontal drift of a planted foot (m)
"""
import bpy, math
from mathutils import Vector, Matrix
import mocap
from mocap import Clip, Poser, SRC_FPS

MOC = '/home/user/engineering-failures-studio/.toolchain/mocap/'


class Gait:
    def __init__(self, bvh, min_loop=0.9):
        self.c = c = Clip(MOC + bvh, loop=False)
        n = c.n; lo, hi = int(n * 0.08), int(n * 0.92)
        vec = [c._pose_vec(i) for i in range(n)]; best = (1e9, lo, hi)
        for a in range(lo, max(lo + 1, lo + int(0.4 * SRC_FPS))):
            for b in range(a + int(min_loop * SRC_FPS), hi):
                d = sum((p - q) ** 2 for p, q in zip(vec[a], vec[b]))
                if d < best[0]: best = (d, a, b)
        _, c.a, c.b = best
        lp = c.frames[c.b]['Hips'][0] - c.frames[c.a]['Hips'][0]; lp.z = 0; c.fwd = lp.normalized()
        ang = math.atan2(c.fwd.x, -c.fwd.y); c.R0 = Matrix.Rotation(-ang, 3, 'Z')
        self.step = lp.length                              # clip units per loop (2 steps)
        self.hz = sorted(fr['Hips'][0].z for fr in c.frames[c.a:c.b])[(c.b - c.a) // 2]
        lz = [c.frames[i]['LeftFoot'][0].z for i in range(c.a, c.b)]
        self.ph0 = lz.index(min(lz)) / (c.b - c.a)        # phase of the left foot's lowest point
        self.leg = (c.frames[0]['LeftUpLeg'][0] - c.frames[0]['LeftFoot'][0]).length

    def sample(self, ph):
        """ph in [0,1) (0 = left foot planted) -> (dirs dict in canonical space (forward = -Y), hips offset vector)"""
        c = self.c; L = c.b - c.a; x = ((ph + self.ph0) % 1.0) * L
        i = c.a + int(x); u = x - int(x); j = min(i + 1, c.b)
        A, B = c.frames[i], c.frames[j]; o = c.frames[c.a]['Hips'][0]
        d = {m: (c.R0 @ (A[m][0].lerp(B[m][0], u) - o), c.R0 @ (A[m][1].lerp(B[m][1], u) - o)) for m in A}
        prog = Vector((0, -self.step * (x / L), 0))
        off = d['Hips'][0] - prog; off.z = A['Hips'][0].z * (1 - u) + B['Hips'][0].z * u - self.hz
        return d, off


_G = {}


def load_gaits(walk='07_01.bvh', run='09_01.bvh'):
    if not _G:
        _G['walk'] = Gait(walk, 0.9); _G['run'] = Gait(run, 0.5)
    return _G


def _blend(da, db, w):
    return {m: (da[m][0].lerp(db[m][0], w), da[m][1].lerp(db[m][1], w)) for m in da}


class Mover:
    def __init__(self, rig, gaits):
        self.rig = rig; self.G = gaits; self.P = Poser(rig)
        self.ratio = self.P.leg / gaits['walk'].leg
        rb = rig.data.bones                                     # rest pose stands on z=0: ball height above the sole
        self.sole = {s: (rig.matrix_world @ rb[f'foot.{s}'].tail_local).z for s in ('L', 'R')}

    def plan(self, path, speed, run=lambda f: 0.0, look=lambda f: 0.0, start_phase=0.0, extra=None):
        self.path = [Vector((p[0], p[1], 0)) for p in path]; self.speed = speed; self.run = run; self.look = look
        self.ph = start_phase; self.s = 0.0; self.extra = extra
        seg = [(self.path[i + 1] - self.path[i]).length for i in range(len(self.path) - 1)]
        self.cum = [0.0]
        for L in seg: self.cum.append(self.cum[-1] + L)

    def at(self, s):
        """position and unit direction on the path at arc length s (smooth corners by sampling ahead/behind)"""
        def pos(q):
            q = max(0.0, min(q, self.cum[-1] + 50))
            for i in range(len(self.cum) - 1):
                if q <= self.cum[i + 1] or i == len(self.cum) - 2:
                    a, b = self.path[i], self.path[i + 1]; L = max(1e-6, self.cum[i + 1] - self.cum[i])
                    return a.lerp(b, (q - self.cum[i]) / L)
        p = pos(s); dv = pos(s + 0.6) - pos(s - 0.6)
        return p, (dv.normalized() if dv.length > 1e-6 else Vector((0, -1, 0)))

    def twist(self, bone, deg):
        pb = self.rig.pose.bones.get(bone)
        if pb is None or abs(deg) < 1e-3: return
        h = pb.head.copy(); R = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, 'Z') @ Matrix.Translation(-h)
        pb.matrix = R @ pb.matrix; self.P.upd()

    def _pose(self, f, rec):
        P = self.P; d, R, hip, yaw = rec
        P.reset(); P.from_clip(d, R=R, hips_pos=hip)
        for bn, share in (('spine02', 0.07), ('spine01', 0.08), ('neck01', 0.25), ('neck02', 0.2), ('head', 0.4)):
            self.twist(bn, yaw * share)

    def bake(self, f0, f1, fps=30.0, lock=True, ground=0.0):
        """pass 1: gait poses + FK feet; contacts = ball of the foot low; pass 2: legs IK so a planted foot does not move"""
        G, P, k = self.G, self.P, self.ratio
        meshes = [o for o in self.rig.children if o.type == 'MESH']
        for o in meshes: o.hide_viewport = True
        bpy.context.view_layer.objects.active = self.rig
        if bpy.context.object and bpy.context.object.mode != 'POSE': bpy.ops.object.mode_set(mode='POSE')
        recs, fk = [], []
        for f in range(f0, f1 + 1):
            w = max(0.0, min(1.0, self.run(f)))
            v = self.speed(f); ds = v / fps
            stride = (G['walk'].step * (1 - w) + G['run'].step * w) * k
            dw, ow = G['walk'].sample(self.ph); dr, orr = G['run'].sample(self.ph)
            d = _blend(dw, dr, w); off = ow.lerp(orr, w)
            pos, fwd = self.at(self.s)
            ang = math.atan2(fwd.x, -fwd.y); R = Matrix.Rotation(ang, 3, 'Z')
            hip = pos + R @ Vector((off.x * k, off.y * k, 0)); hip.z = P.root_z + off.z * k + ground
            rec = (d, R, hip, self.look(f)); recs.append(rec)
            self._pose(f, rec)
            fk.append({s: (P.head(f'foot.{s}'), P.tail(f'foot.{s}'), P.head(f'lowerleg01.{s}'), fwd.copy()) for s in ('L', 'R')})
            self.s += ds; self.ph = (self.ph + ds / max(stride, 1e-3)) % 1.0
        n = len(recs); target = [dict() for _ in range(n)]
        if lock:
            for s in ('L', 'R'):
                zs = [fk[i][s][1].z for i in range(n)]
                lmin = [min(zs[max(0, i - 15): i + 16]) for i in range(n)]          # local minimum (walk and run differ)
                on = [zs[i] < lmin[i] + 0.035 for i in range(n)]
                for i in range(1, n - 1):                                            # close short lifts inside one stance
                    if on[i]: continue
                    a = i - 1
                    b = next((q for q in range(i + 1, min(n, i + 5)) if on[q]), None)
                    if on[a] and b is not None and ((fk[b][s][1] - fk[a][s][1]) * Vector((1, 1, 0))).length < 0.1:
                        for q in range(i, b): on[q] = True
                i = 0
                while i < n:
                    if not on[i]: i += 1; continue
                    j = i
                    while j + 1 < n and on[j + 1]: j += 1
                    m = (i + j) // 2; anchor = fk[m][s][1].copy(); anchor.z = ground + self.sole[s]
                    for q in range(max(0, i - 2), min(n, j + 3)):
                        wgt = 1.0 if i <= q <= j else 0.5
                        ball = fk[q][s][1]; ank = fk[q][s][0]
                        corr = anchor - ball if i <= q <= j else (anchor - ball) * wgt
                        if i <= q <= j: corr.z = max(corr.z, ground - ball.z)
                        target[q][s] = (ank + corr, fk[q][s][2], (ball - ank))
                    i = j + 1
        for idx, f in enumerate(range(f0, f1 + 1)):
            self._pose(f, recs[idx])
            for s, (ank_t, knee, footv) in target[idx].items():
                pole = knee + fk[idx][s][3] * 0.4
                P.ik_leg(s, ank_t, pole); P.aim(f'foot.{s}', footv)
            w = max(0.0, min(1.0, self.run(f)))
            for s in ('L', 'R'): P.grip(s, 0.3 + 0.25 * w)               # relaxed, loosely curled hands (mocap has no fingers)
            if self.extra: self.extra(self, f)
            P.key(f)
        bpy.ops.object.mode_set(mode='OBJECT')
        for o in meshes: o.hide_viewport = False


def foot_drift(rig, f0, f1, thr=0.012, verbose=False):
    """QA: for each foot, contact = lowest 'toe' bone point within thr of its minimum height; returns max horizontal
    drift (m) inside any contact run, per side"""
    sc = bpy.context.scene; res = {}
    for s in ('L', 'R'):
        pts = []
        for f in range(f0, f1 + 1):
            sc.frame_set(f); pb = rig.pose.bones[f'foot.{s}']
            pts.append((rig.matrix_world @ pb.tail).copy())                 # ball of the foot
        worst = 0.0; run0 = None; zz = [p.z for p in pts]
        for i, p in enumerate(pts + [Vector((0, 0, 99))]):
            on = i < len(pts) and p.z < min(zz[max(0, i - 15): i + 16]) + thr
            if on and run0 is None: run0 = i
            if not on and run0 is not None:
                a = pts[run0]; dr = max(((q - a) * Vector((1, 1, 0))).length for q in pts[run0:i])
                worst = max(worst, dr)
                if verbose: print('CONTACT', s, f0 + run0, f0 + i - 1, round(dr, 3), 'z', round(min(q.z for q in pts[run0:i]), 3))
                run0 = None
        res[s] = round(worst, 3)
    return res


def contacts(rig, f0, f1, thr=0.012):
    """foot-strike frames for sound sync: [(frame, side, world position)]"""
    sc = bpy.context.scene; out = []
    for s in ('L', 'R'):
        pts = []
        for f in range(f0, f1 + 1):
            sc.frame_set(f); pts.append((rig.matrix_world @ rig.pose.bones[f'foot.{s}'].tail).copy())
        zz = [p.z for p in pts]; prev = False
        for i, p in enumerate(pts):
            on = p.z < min(zz[max(0, i - 15): i + 16]) + thr
            if on and not prev: out.append((f0 + i, s, tuple(round(v, 2) for v in p)))
            prev = on
    return sorted(out)
