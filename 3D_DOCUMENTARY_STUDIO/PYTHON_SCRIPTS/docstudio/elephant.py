"""Reusable realistic elephant rig controller (Asian elephant, CC-BY 'Elephant CYCLE' by exegetpro).
Loads assets/elephant.blend into the current scene. Front = +X, feet at z=0, 3.0 m tall.
Deform chains are doubled in the source rig (X and X.001); every helper drives both.
  E = load(loc, yaw)                      -> dict(top, arm)
  trunk(E, f, curl, lift, side, tip)      trunk pose (radians spread over 5 segments)
  head(E, f, pitch, yaw, roll); ears(E, f, flap); tail(E, f, swing); breathe(...)
  idle(E, f0, f1, seed)                   realistic standing idle: ear fans, tail swish, weight shift, trunk sway
  walk(E, f0, f1, ...)                    plays the source walk cycle (NLA, cyclic) with matching ground travel"""
import bpy, math, os, random
from mathutils import Quaternion, Vector, Euler
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BL = os.environ.get('ELEPHANT_BLEND', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '.toolchain', 'cc_models', 'elephant.blend')))


def load(loc=(0, 0, 0), yaw=0.0, name='ELE', skin_gain=2.1):
    with bpy.data.libraries.load(BL, link=False) as (src, dst): dst.objects = src.objects
    for o in dst.objects: bpy.context.scene.collection.objects.link(o)
    top = next(o for o in dst.objects if o.parent is None)
    arm = next(o for o in dst.objects if o.type == 'ARMATURE')
    top.location = (top.location.x + loc[0], top.location.y + loc[1], loc[2])
    top.rotation_euler.z += yaw
    walk_act = arm.animation_data.action if arm.animation_data else None
    if arm.animation_data: arm.animation_data.action = None
    for b in arm.pose.bones: b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0); b.scale = (1, 1, 1)
    for o in dst.objects:
        if o.type == 'MESH':
            o.data.polygons.foreach_set('use_smooth', [True] * len(o.data.polygons))
            if not any(m.type == 'SUBSURF' for m in o.modifiers):
                s = o.modifiers.new('sub', 'SUBSURF'); s.levels = 1; s.render_levels = 1
    for o in dst.objects:                                   # lift the (dark) albedo to a natural grey-brown
        if o.type != 'MESH': continue
        for m in o.data.materials:
            if not m or not m.use_nodes or m.get('gain'): continue
            nt = m.node_tree; p = next((x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'), None)
            if not p or not p.inputs['Base Color'].links: continue
            src = p.inputs['Base Color'].links[0].from_socket
            hs = nt.nodes.new('ShaderNodeHueSaturation'); hs.inputs['Value'].default_value = skin_gain; hs.inputs['Saturation'].default_value = 0.9
            nt.links.new(src, hs.inputs['Color']); nt.links.new(hs.outputs['Color'], p.inputs['Base Color']); m['gain'] = 1
    return dict(top=top, arm=arm, walk=walk_act, meshes=[o for o in dst.objects if o.type == 'MESH'])


def _b(E, n):
    pb = E['arm'].pose.bones
    return [b for b in (pb.get(f'{n}_Armature'), pb.get(f'{n.replace(".", ".", 1)}.001_Armature' if '.' not in n else f'{n}.001_Armature')) if b] + \
           ([pb.get(f'{n.split(".")[0]}.001.{n.split(".")[1]}_Armature')] if '.' in n and pb.get(f'{n.split(".")[0]}.001.{n.split(".")[1]}_Armature') else [])


def _bones(E, n):
    pb = E['arm'].pose.bones; out = []
    for cand in (f'{n}_Armature', f'{n}.001_Armature'):
        if pb.get(cand): out.append(pb[cand])
    if '.' in n:                                                           # Uho1.L -> Uho1.L.001
        c = pb.get(f'{n}.001_Armature')
        if c and c not in out: out.append(c)
    return out


def rot(E, n, f, x=0.0, y=0.0, z=0.0, key=True):
    q = Euler((x, y, z), 'XYZ').to_quaternion()
    for b in _bones(E, n):
        b.rotation_quaternion = q
        if key: b.keyframe_insert('rotation_quaternion', frame=f)


TR = ['Hobot1', 'Hobot2', 'Hobot3', 'Hobot4', 'Hobot5']
W = [0.12, 0.18, 0.22, 0.24, 0.24]


def trunk(E, f, curl=0.0, side=0.0, twist=0.0, lift=0.0):
    """curl>0 curls the trunk tip up/back toward the mouth, side>0 swings to the elephant's left.
    lift raises the whole trunk from the root."""
    for i, (n, w) in enumerate(zip(TR, W)):
        x = curl * w * 2.0 + (lift if i == 0 else 0)
        rot(E, n, f, x=x, y=twist * w, z=side * w * 2.0)


def head(E, f, pitch=0.0, yaw=0.0, roll=0.0):
    rot(E, 'Golova', f, x=pitch, y=roll, z=yaw); rot(E, 'Sheya', f, x=pitch * 0.4, z=yaw * 0.4)


def ears(E, f, flapL=0.0, flapR=0.0):
    rot(E, 'Uho1.L', f, z=-flapL * 0.5); rot(E, 'Uho2.L', f, z=-flapL * 0.6)
    rot(E, 'Uho1.R', f, z=flapR * 0.5); rot(E, 'Uho2.R', f, z=flapR * 0.6)


def tail(E, f, swing=0.0):
    for i, n in enumerate(['Hvost1', 'Hvost2', 'Hvost3', 'Hvost4']): rot(E, n, f, z=swing * (0.3 + 0.25 * i))


def idle(E, f0, f1, seed=1, ear_amp=0.35, tail_amp=0.35, trunk_sway=True, head_bob=True):
    """procedural idle layer for ears, tail (trunk/head only when the shot does not drive them)"""
    rnd = random.Random(seed); f = f0
    while f <= f1:
        t = f / 30.0
        fl = ear_amp * (0.5 + 0.5 * math.sin(t * 2 * math.pi * 0.55 + seed)) ** 2
        fr = ear_amp * (0.5 + 0.5 * math.sin(t * 2 * math.pi * 0.55 + seed + 0.5)) ** 2
        ears(E, f, fl, fr)
        tail(E, f, tail_amp * math.sin(t * 2 * math.pi * 0.7 + seed) + 0.1 * math.sin(t * 5.1))
        if trunk_sway: trunk(E, f, curl=0.12 * math.sin(t * 1.9 + seed), side=0.18 * math.sin(t * 1.3 + seed * 2))
        if head_bob: head(E, f, pitch=0.03 * math.sin(t * 1.6), yaw=0.04 * math.sin(t * 0.9 + seed))
        f += 4


def walk(E, f0, f1, speed=1.0):
    """NLA strip of the source walk cycle, repeated; returns metres travelled per frame (measure once)."""
    arm = E['arm']; ad = arm.animation_data or arm.animation_data_create()
    tr = ad.nla_tracks.new(); a = E['walk']
    st = tr.strips.new('walk', int(f0), a); st.repeat = max(1, (f1 - f0) / (a.frame_range[1] - a.frame_range[0]) * speed)
    st.scale = 1.0 / speed; st.blend_type = 'REPLACE'
    return st
