"""Animation presets: camera moves + environmental effects. Frame-exact (keyed every frame), 30 fps.

Camera (all take the camera + its track target from lib.camera()):
    path(cam, tgt, keys)          keys = [(frame, cam_pos, target_pos, lens_mm), ...]  smoothstep between keys
    push_in(cam, tgt, f0, f1, pos, look, dist, lens)       slow documentary push toward a subject
    pull_back_reveal(cam, tgt, f0, f1, close, wide)        close (pos, look, lens) -> wide (pos, look, lens)
    orbit(cam, tgt, f0, f1, centre, radius, height, a0, a1, lens)
    crane(cam, tgt, f0, f1, pos, look, rise, lens)
    impact(cam, f0, dur, amp)     decaying shake on a hit (delta rotation)
    handheld(cam, amp, scale)     constant subtle hand-held noise  (= lib.shake)
Effects:
    fire / smoke / dust           lib.volume(...) presets below (procedural, no simulation bake)
    fade_volume(obj, keys)        key the density multiplier: [(frame, value), ...]
    falling_pieces(pieces, f_drop, ...)   gravity + tumble for debris / collapsing ground
    flicker(...)                  firelight = lib.flicker_light
    vanish(objs, f0, step, dur)   objects shrink away one by one (e.g. town removed)
Characters: docstudio/mocap.py (Poser: root, aim, ik_arm, ik_leg, grip, key) - see the Centralia yard.py for
walking step, falling, hanging on a root, and a two-person grab-and-pull."""
import bpy, math, random
from mathutils import Vector
import lib


def ease(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def path(cam, tgt, keys):
    for f in range(keys[0][0], keys[-1][0] + 1):
        for (fa, pa, ta, la), (fb, pb, tb, lb) in zip(keys, keys[1:]):
            if fa <= f <= fb:
                u = ease((f - fa) / max(1, fb - fa)); cam.location = Vector(pa).lerp(Vector(pb), u); tgt.location = Vector(ta).lerp(Vector(tb), u)
                cam.data.lens = la + (lb - la) * u
                cam.keyframe_insert('location', frame=f); tgt.keyframe_insert('location', frame=f); cam.data.keyframe_insert('lens', frame=f); break


def push_in(cam, tgt, f0, f1, pos, look, dist=0.25, lens=35):
    p = Vector(pos); l = Vector(look); d = (l - p).normalized() * dist
    path(cam, tgt, [(f0, p, l, lens), (f1, p + d, l, lens)])


def pull_back_reveal(cam, tgt, f0, f1, close, wide):
    path(cam, tgt, [(f0, *close), (f1, *wide)])


def orbit(cam, tgt, f0, f1, centre, radius, height, a0, a1, lens=35):
    c = Vector(centre)
    for f in range(f0, f1 + 1):
        a = math.radians(a0 + (a1 - a0) * ease((f - f0) / max(1, f1 - f0)))
        cam.location = c + Vector((radius * math.sin(a), -radius * math.cos(a), height)); tgt.location = c; cam.data.lens = lens
        cam.keyframe_insert('location', frame=f); tgt.keyframe_insert('location', frame=f)


def crane(cam, tgt, f0, f1, pos, look, rise=3.0, lens=28):
    p = Vector(pos); path(cam, tgt, [(f0, p, look, lens), (f1, p + Vector((0, 0, rise)), look, lens)])


def impact(cam, f0, dur=20, amp=0.05):
    for f in range(f0, f0 + dur):
        k = (1 - (f - f0) / dur) ** 2
        cam.delta_rotation_euler = (amp * k * math.sin(f * 2.3), amp * k * math.sin(f * 3.1 + 1), amp * 0.5 * k * math.sin(f * 1.7))
        cam.keyframe_insert('delta_rotation_euler', frame=f)
    cam.delta_rotation_euler = (0, 0, 0); cam.keyframe_insert('delta_rotation_euler', frame=f0 + dur); cam.keyframe_insert('delta_rotation_euler', frame=f0 - 1)


handheld = lib.shake


# ---------- effects presets ----------
def fire(name, loc, size, seed=0.0):
    """smouldering coal-mine fire: low flames, deep orange (1250 K), smoke on top. NOT a cartoon / lava look."""
    return lib.volume(name, loc, size, 'fire', dens=5.0, speed=1.1, scale=2.2, temp=1250, glow=5, seed=seed)


def campfire(name, loc, size, seed=0.0):
    return lib.volume(name, loc, size, 'fire', dens=4.0, speed=1.6, scale=3.0, temp=1500, glow=9, seed=seed)


def smoke_plume(name, loc, size, seed=0.0, grey=0.55):
    return lib.volume(name, loc, size, 'smoke', dens=0.9, speed=0.7, scale=0.9, seed=seed, smoke_col=(grey, grey, grey))


def ground_vent(name, loc, seed=0.0):
    """thin white steam/smoke from a crack in the ground (Centralia today)"""
    return lib.volume(name, (loc[0], loc[1], 1.3), (1.5, 1.5, 2.8), 'smoke', dens=0.9, speed=0.55, scale=1.6, seed=seed, smoke_col=(0.62, 0.6, 0.58))


def dust_puff(name, loc, size=(1.8, 1.8, 0.8), seed=0.0):
    return lib.volume(name, loc, size, 'smoke', dens=0.0, speed=0.6, scale=3.0, seed=seed, smoke_col=(0.5, 0.45, 0.38))


def fade_volume(obj, keys):
    """keys: [(frame, density multiplier)] - works on any lib.volume()"""
    m = [n for n in obj.data.materials[0].node_tree.nodes if n.type == 'MATH' and n.operation == 'MULTIPLY'][-1]
    for f, v in keys: m.inputs[1].default_value = v; m.inputs[1].keyframe_insert('default_value', frame=f)


def falling_pieces(pieces, f_drop, f_end, settle=(0.01, 0.03), spread=0.25, g=9.8, fps=30, seed=1):
    """pieces settle a little (cracks open) then fall with gravity and tumble; origin of each piece must be its centroid"""
    rnd = random.Random(seed)
    for p in pieces:
        c0 = p.location.copy(); r = c0.length; p.rotation_mode = 'XYZ'
        p.keyframe_insert('location', frame=0); p.keyframe_insert('rotation_euler', frame=0)
        s0 = max(1, f_drop - 13 + int(r * 10) + rnd.randint(0, 3))
        p.location = c0 + Vector((0, 0, -rnd.uniform(*settle))); p.rotation_euler = (rnd.uniform(-0.04, 0.04), rnd.uniform(-0.04, 0.04), 0)
        p.keyframe_insert('location', frame=s0); p.keyframe_insert('rotation_euler', frame=s0)
        td = f_drop - 3 + int(r * 6) + rnd.randint(0, 2)
        p.keyframe_insert('location', frame=td); p.keyframe_insert('rotation_euler', frame=td)
        tilt = (rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.5, 0.5))
        for f in range(td + 1, f_end, 2):
            t = (f - td) / fps
            p.location = c0 + Vector((-c0.x * spread * t, -c0.y * spread * t, -0.02 - 0.5 * g * t * t)); p.rotation_euler = tuple(a * t * 2.5 for a in tilt)
            p.keyframe_insert('location', frame=f); p.keyframe_insert('rotation_euler', frame=f)


flicker = lib.flicker_light


def vanish(objs, f0, step=4.5, dur=9):
    for i, o in enumerate(objs):
        a = f0 + int(i * step); o.scale = (1, 1, 1); o.keyframe_insert('scale', frame=a)
        o.scale = (0.001,) * 3; o.keyframe_insert('scale', frame=a + dur)
