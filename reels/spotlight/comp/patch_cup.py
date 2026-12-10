"""Post-bake fix on work/spotlight.blend (run once after every build): the lead takes the new cup by its HANDLE.
The barista's slide ends with the handle turned toward him; his right arm is re-posed with IK so the fingers go through
the handle (palm toward the cup body, fingers pointing across it), then he lifts it; the cup follows the handle point."""
import bpy, json, math, os, sys
from mathutils import Vector, Euler, Quaternion, Matrix
R_ = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(R_, '..', '..', 'tools3d'))
from mocap import Poser
TL = json.load(open(f'{R_}/work/timeline.json')); S = TL['S']; FPS = TL['fps']
sc = bpy.context.scene; cup = bpy.data.objects['mug_new']; rig = bpy.data.objects['lead_rig']; RY1 = 6.0
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE')
P = Poser(rig); pb = rig.pose.bones
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
fr = lambda t: int(t * FPS) + 1
c_start = Vector((-0.2, RY1 - 1.0, 1.1)); C0 = Vector((0.6, RY1 - 1.27, 1.098)); Y0, YAW = 0.3, -math.pi / 2   # handle (+x local) -> -y, toward him
CS = 1.25; HOFF = Vector((0, -0.05, 0.05)) * CS; GRIPZ = 0.0                     # handle centre relative to the cup origin (after YAW)
HD = Vector((-1.0, 0.0, -0.12)).normalized()           # fingers point across the handle (along its hole)
cup.scale = (1.1, 1.1, 1.1)
ARM = ['upperarm01.R', 'upperarm02.R', 'lowerarm01.R', 'lowerarm02.R', 'wrist.R'] + [f'finger{k}-{j}.R' for k in range(1, 6) for j in (1, 2, 3)]
# 1) the slide (barista): handle turns toward him while it slides
for f in range(fr(S['cup'] - 1.2), fr(S['cup'] + 0.05)):
    u = ease(((f - 1) / FPS - (S['cup'] - 1.0)) / 1.0)
    cup.location = c_start.lerp(C0, u); cup.rotation_euler = Euler((0, 0, Y0 + (YAW - Y0) * u))
    cup.keyframe_insert('location', frame=f); cup.keyframe_insert('rotation_euler', frame=f)


def palm_n():
    hb, ht = P.head('wrist.R'), P.tail('wrist.R'); y = (ht - hb).normalized(); c = P.tail('finger3-3.R') - P.head('finger3-1.R')
    n = c - c.dot(y) * y; return (n.normalized() if n.length > 1e-6 else Vector((0, 0, -1))), y


# 2) he rests his right hand flat on the counter beside the mug (no pick-up: nothing can sink into the cup)
HD2 = Vector((-0.15, 1.0, -0.2)).normalized(); TIP = C0 + Vector((0.16, -0.03, 0.034))
for f in range(fr(S['cup'] + 0.05), sc.frame_end + 1):
    sc.frame_set(f); t = (f - 1) / FPS; take = ease((t - (S['cup'] + 0.05)) / 0.5)
    sh = P.head('upperarm01.R'); W0 = P.tail('lowerarm02.R'); d0 = (P.tail('wrist.R') - P.head('wrist.R')).normalized()
    up = 0.0
    for it in range(4):            # fingertips (and their pads) stay on top of the counter, never inside it
        P.ik_arm('R', W0.lerp(TIP - HD2 * 0.165 + Vector((0, 0, up)), take), sh + Vector((0.45, -0.1, -0.6)))
        P.aim('wrist.R', d0.lerp(HD2, take)); P.grip('R', 0.12 * take + 0.3 * (1 - take))
        low = min(min(P.head(f'finger{k}-{j}.R').z, P.tail(f'finger{k}-{j}.R').z) for k in range(1, 6) for j in (1, 2, 3))
        if low >= 1.1 + 0.014 - 1e-4 or take < 0.5: break
        up += 1.1 + 0.014 - low
    for b in ARM: pb[b].keyframe_insert('rotation_quaternion', frame=f)
    cup.location = C0; cup.rotation_euler = Euler((0, 0, YAW))
    cup.keyframe_insert('location', frame=f); cup.keyframe_insert('rotation_euler', frame=f)
bpy.ops.object.mode_set(mode='OBJECT')
for ob in (cup, rig):
    for fc in ob.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
bpy.ops.wm.save_mainfile(compress=True); print('PATCHED')
