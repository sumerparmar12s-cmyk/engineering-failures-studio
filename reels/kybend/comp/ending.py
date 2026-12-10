"""Ending 3D shot: golden hour, the same red pickup heading home NORTHBOUND out of Tennessee, passing the
KENTUCKY / STATE LINE sign. Built on work/hook.blend -> work/end.blend (72 frames, low chase camera).
blender -b work/hook.blend --python comp/ending.py"""
import bpy, json, math, os
from mathutils import Vector, Matrix, Euler
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sc = bpy.context.scene; FPS = 24; NE = 72; V = 17.0 / FPS
G = json.load(open(f'{R}/work/route.json')); P = [Vector((x, y, 0)) for x, y in G['pts']]
CUM = [0.0]
for a, b in zip(P, P[1:]): CUM.append(CUM[-1] + (b - a).length)
def at(s):
    s = max(0.0, min(CUM[-1] - 1e-3, s)); lo, hi = 0, len(CUM) - 1
    while hi - lo > 1:
        m = (lo + hi) // 2
        if CUM[m] <= s: lo = m
        else: hi = m
    u = (s - CUM[lo]) / (CUM[hi] - CUM[lo]); return P[lo].lerp(P[hi], u), (P[hi] - P[lo]).normalized()
def right(t): return Vector((t.y, -t.x, 0))
S_LINE = CUM[min(range(len(P)), key=lambda i: abs(P[i].y) + (0 if abs(P[i].x) < 80 else 1e3))]
SIGN = S_LINE - 6
# golden hour: sun low in the west, warm; sky dimmed + warmed
sun = bpy.data.objects['sun']; sun.data.energy = 4.6; sun.data.color = (1.0, 0.56, 0.27); sun.data.angle = math.radians(0.8)
sun.rotation_euler = Euler((math.radians(83), 0, math.radians(180 - 250)))        # source azimuth 262 deg (W), 9 deg up
wn = sc.world.node_tree; bg = wn.nodes['Background']; src = bg.inputs[0].links[0].from_socket
mix = wn.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0
wn.links.new(src, mix.inputs[6]); mix.inputs[7].default_value = (1.0, 0.6, 0.36, 1); wn.links.new(mix.outputs[2], bg.inputs[0])
bg.inputs[1].default_value = 0.42
# truck: re-key northbound (rear axle at s, front at s - WB), opposite lane
TR = bpy.data.objects['truck']; BODY = bpy.data.objects['truck_body']
WH = {g: bpy.data.objects['truck_' + g] for g in ('FL', 'FR', 'RL', 'RR')}
for o in [TR, BODY] + list(WH.values()): o.animation_data_clear()
WB = WH['FL'].location.y - WH['RL'].location.y; RW = 0.429; LANE = 1.45
WL0 = {g: o.location.copy() for g, o in WH.items()}
S0 = SIGN + WB + V * 39                                 # the front bumper reaches the sign at f40
def srear(f): return S0 - V * (f - 1)
def pose(f):
    s = srear(f); pr, tr = at(s); pf, tf = at(s - WB)
    pr = pr - right(tr) * LANE; pf = pf - right(tf) * LANE
    fwd = (pf - pr).normalized(); mid = (pr + pf) / 2; tn = -tf
    yaw = math.atan2(fwd.y, fwd.x) - math.pi / 2
    steer = math.atan2(fwd.x * tn.y - fwd.y * tn.x, fwd.dot(tn)); return mid, yaw, steer, s, fwd
for f in range(1, NE + 1):
    mid, yaw, steer, s, fwd = pose(f); t = f / FPS
    TR.location = mid; TR.rotation_euler = (0, 0, yaw); TR.keyframe_insert('location', frame=f); TR.keyframe_insert('rotation_euler', frame=f)
    bob = 0.006 * math.sin(t * 2 * math.pi * 1.7 + 0.4) + 0.003 * math.sin(t * 2 * math.pi * 4.3) + 0.002 * math.sin(t * 2 * math.pi * 7.1 + 1)
    BODY.location = (0, 0, bob); BODY.rotation_euler = (0.003 * math.sin(t * 8.2 + 2), 0.0025 * math.sin(t * 6.9), 0)
    BODY.keyframe_insert('location', frame=f); BODY.keyframe_insert('rotation_euler', frame=f)
    for g, o in WH.items():
        o.location = WL0[g]; o.rotation_euler = (-(S0 - s) / RW, 0, steer if g[0] == 'F' else 0.0)
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
# camera: low chase from behind-left that slowly falls back and rises, the sign sliding past on the right
for m in list(sc.timeline_markers): sc.timeline_markers.remove(m)
c = bpy.data.objects.new('ce', bpy.data.cameras.new('ce')); sc.collection.objects.link(c)
c.data.lens = 20; c.data.sensor_fit = 'VERTICAL'; c.data.sensor_height = 24; c.data.clip_start = 0.05; c.data.clip_end = 5000
c.data.dof.use_dof = True; c.data.dof.aperture_fstop = 4.0
for f in range(1, NE + 1):
    u = (f - 1) / (NE - 1)
    sc_ = S0 + 7.0 - V * 0.92 * (f - 1); pc, tc = at(sc_)
    p = pc - right(tc) * (LANE + 2.4) + Vector((0, 0, 1.0 + 1.1 * u * u))
    mid, yaw, steer, s, fwd = pose(f)
    tgt = mid + fwd * (2.0 + 5.0 * u) + Vector((0, 0, 1.15 + 0.4 * u))
    c.location = p; c.rotation_euler = (tgt - p).to_track_quat('-Z', 'Y').to_euler()
    c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_euler', frame=f)
    c.data.dof.focus_distance = (mid - p).length; c.data.dof.keyframe_insert('focus_distance', frame=f)
for ob in [TR, BODY, c] + list(WH.values()):
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
sc.camera = c; sc.frame_start = 1; sc.frame_end = NE
bpy.ops.wm.save_as_mainfile(filepath=f'{R}/work/end.blend'); print('saved end', S_LINE, S0)
