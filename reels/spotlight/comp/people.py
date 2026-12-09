"""Cast of the Spotlight reel + seating helpers."""
import bpy, math
from mathutils import Vector
import cafe

AS = dict(asian=0.0, caucasian=0.0, african=0.0)


def race(**k): d = dict(AS); d.update(k); return d


def make_lead():      # "you": young man, casual
    return cafe.person('lead', 1.0, 0.5, race(caucasian=0.6, african=0.25, asian=0.15), 'young_caucasian_male2',
                       ['male_casualsuit05', 'shoes02'], 'short04', weight=0.5, muscle=0.6, height=0.55,
                       targets=(('chin-prominent-incr', 0.3),))


def make_girl():      # job-interview girl, smart casual
    return cafe.person('girl', 0.0, 0.48, race(caucasian=0.3, asian=0.1, african=0.6), 'young_african_female',
                       ['female_elegantsuit01', 'shoes03'], 'ponytail01', weight=0.45, muscle=0.4, height=0.5)


def make_guy():       # middle-aged man, car payment
    return cafe.person('guy', 1.0, 0.72, race(caucasian=0.9, asian=0.1), 'middleage_caucasian_male',
                       ['male_casualsuit01', 'shoes01'], 'short02', weight=0.68, muscle=0.5, height=0.5,
                       targets=(('head-square', 0.4),))


def make_kid():       # teen boy, hair check
    return cafe.person('kid', 1.0, 0.28, race(asian=0.7, caucasian=0.3), 'young_asian_male',
                       ['toigo_basic_tucked_t-shirt', 'cortu_cargo_pants', 'shoes05'], 'short03', weight=0.4, muscle=0.4, height=0.45)


def seat(rig, chair_root, chair_rot_deg, seat_h=0.47, back=0.06):
    """Place a rig (already in a sitting pose) on a chair: pelvis over the seat, facing the chair's front (-Y rotated)."""
    a = math.radians(chair_rot_deg)
    rig.rotation_euler[2] = a
    fwd = Vector((math.sin(a), -math.cos(a), 0))
    c = chair_root.location
    bpy.context.view_layer.update()
    rig.location = (0, 0, 0); bpy.context.view_layer.update()
    pel = rig.matrix_world @ rig.pose.bones['root'].head
    tgt = Vector((c.x, c.y, 0)) - fwd * back
    rig.location = Vector((tgt.x - pel.x, tgt.y - pel.y, seat_h + 0.09 - pel.z))
