# exec'd at the end of anim.py (shares its globals). One camera per shot, bound with timeline markers.
def lead_pt(t, bone='spine01'):
    f = int(t * FPS) + 1; sc.frame_set(f); return LD['rig'].matrix_world @ LD['rig'].pose.bones[bone].head


def cam_shot(name, t0, t1, p0, p1, q0, q1, lens, fstop=4.0, focus=None, shake=1.0, follow=None):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
    cam = bpy.data.objects.new(name, cd); sc.collection.objects.link(cam)
    f0, f1 = int(t0 * FPS) + 1, max(int(t0 * FPS) + 1, int(t1 * FPS))
    for f in range(f0, f1 + 1):
        tt = (f - 1) / FPS; u = ease((f - f0) / max(1, f1 - f0))
        if follow:
            p, q = follow(tt)
        else:
            p = Vector(p0).lerp(Vector(p1), u); q = Vector(q0).lerp(Vector(q1), u)
        p = p + Vector((math.sin(tt * 1.3 + 1), math.sin(tt * 1.7 + 2), math.sin(tt * 1.1))) * 0.005 * shake
        cam.location = p; cam.rotation_euler = (q - p).to_track_quat('-Z', 'Y').to_euler()
        cam.rotation_euler.x += math.sin(tt * 2.3) * 0.002 * shake; cam.rotation_euler.z += math.sin(tt * 1.9 + 0.5) * 0.002 * shake
        cd.dof.focus_distance = ((Vector(focus(tt)) if focus else q) - p).length
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cd.keyframe_insert('dof.focus_distance', frame=f)
    mk = sc.timeline_markers.new(name, frame=f0); mk.camera = cam
    return cam


def head_of(k):
    return H[k]['rig'].pose.bones['head'].head


GIRL_H = CH['girl'][2] + Vector((0.08, 0, 1.22)); GUY_H = CH['guy'][2] + Vector((-0.08, 0, 1.25)); KID_H = CH['kid'][2] + Vector((-0.08, 0, 1.18))
SITH = Vector((REST.x, REST.y + 0.12, 0.8))
# where the things land (for the crash shot)
_c0 = _launch.get('c', Vector((SLIP.x, SLIP.y - 0.45, TRAY_H)))
LAND = _c0 + Vector((0.0, -1.5, -_c0.z + 0.05))
SH = []
SH.append(('c00_cold', 0.0, 3.22, (2.75, -2.35, 0.55), (2.55, -2.1, 0.62), (0.95, -0.35, 1.0), (0.95, -0.4, 0.95), 32, 3.2, None))
SH.append(('c01_stare', 3.22, 4.92, (0.9, -3.7, 0.7), (0.9, -3.1, 0.75), SITH, SITH, 30, 3.5, None))
SH.append(('c02_wide', 4.92, 7.6, (-3.4, -4.5, 2.6), (-2.7, -4.1, 2.35), (0.85, 3.2, 1.0), (0.85, 2.6, 1.0), 24, 8.0, None))
SH.append(('c03_track', 7.6, 9.6, None, None, None, None, 34, 3.2,
           lambda tt: (lambda c: (c + Vector((0.55, -2.5, 0.25)), c + Vector((0, 0, 0.05))))(lead_pt(tt))))
SH.append(('c04_feet', 9.6, 10.15, (1.6, -0.55, 0.2), (1.55, -0.5, 0.2), (0.85, 0.15, 0.12), (0.85, 0.05, 0.12), 40, 2.8, None))
SH.append(('c05_fall', 10.15, 10.94, (2.95, -1.75, 0.7), (2.9, -1.7, 0.7), (0.85, -0.45, 0.6), (0.85, -0.55, 0.5), 28, 4.0, None))
SH.append(('c06_crash', 10.94, 12.6, (REST.x + 1.25, REST.y - 2.3, 0.32), (REST.x + 1.15, REST.y - 2.2, 0.34), REST + Vector((-0.1, -0.5, 0.32)), REST + Vector((-0.1, -0.5, 0.34)), 30, 4.0, None))
SH.append(('c07_mess', 12.6, 14.36, (2.3, -3.1, 1.9), (2.05, -2.8, 1.8), (0.85, -1.2, 0.35), (0.85, -1.15, 0.4), 26, 5.6, None))
SH.append(('c08_staring', 14.36, 16.4, (2.6, -2.2, 1.35), (2.7, -2.3, 1.4), (-1.8, 0.4, 1.0), (-1.8, 0.3, 1.0), 24, 8.0, None))
SH.append(('c09_nervous', 16.4, 18.66, (0.95, -2.05, 0.95), (0.93, -1.85, 0.93), SITH, SITH, 55, 2.8, None))
SH.append(('c10_truth', 18.66, 19.8, (0.85, -3.0, 1.9), (0.85, -4.3, 2.8), (0.85, -0.8, 0.6), (0.85, -0.6, 0.7), 24, 8.0, None))
SH.append(('c11_girl', 19.8, 21.36, (-0.15, -0.75, 1.2), (-0.2, -0.7, 1.2), GIRL_H, GIRL_H, 42, 2.8, None))
SH.append(('c12_girl2', 21.36, 23.88, (-0.25, 0.25, 1.18), (-0.3, 0.2, 1.18), GIRL_H + Vector((0.05, 0, -0.06)), GIRL_H + Vector((0.05, 0, -0.06)), 50, 2.8, None))
SH.append(('c13_guy', 23.88, 26.74, (2.75, 1.35, 1.25), (2.8, 1.4, 1.25), GUY_H + Vector((-0.1, 0, -0.1)), GUY_H + Vector((-0.1, 0, -0.1)), 42, 2.8, None))
SH.append(('c14_kid', 26.74, 28.04, (2.45, -1.55, 1.3), (2.55, -1.6, 1.28), KID_H, KID_H, 32, 4.0, None))
SH.append(('c15_kid2', 28.04, 31.04, (2.75, -2.65, 1.25), (2.8, -2.62, 1.25), KID_H + Vector((0, 0, 0.04)), KID_H + Vector((0, 0, 0.04)), 45, 2.8, None))
SH.append(('c16_glance', 31.04, 33.34, (REST.x + 0.45, REST.y - 0.35, 1.02), (REST.x + 0.5, REST.y - 0.4, 1.04), KID_H + Vector((0, 0, -0.12)), KID_H + Vector((0, 0, -0.12)), 58, 3.2, None))
SH.append(('c17_back', 33.34, 34.6, (-0.15, -0.75, 1.2), (-0.2, -0.7, 1.2), GIRL_H, GIRL_H, 42, 2.8, None))
SH.append(('c18_pan', 34.6, 37.48, (-2.6, -4.5, 1.6), (1.4, -4.5, 1.6), (-2.0, 1.0, 1.0), (3.4, 1.0, 1.0), 28, 8.0, None))
SH.append(('c19_spot', 37.48, 39.84, (0.85, -2.9, 3.0), (0.85, -2.7, 2.95), (0.85, -0.8, 0.3), (0.85, -0.8, 0.3), 22, 8.0, None))
SH.append(('c20_crane', 39.84, 45.12, (-3.0, -4.4, 1.2), (-2.0, -4.2, 2.9), (1.0, 0.5, 0.8), (1.0, 0.2, 0.7), 22, 11.0, None))
SH.append(('c21_getup', 45.12, 48.4, (1.3, -3.45, 1.0), (1.2, -3.2, 1.25), (0.85, -0.95, 0.55), (0.85, -1.15, 1.2), 32, 4.0, None))
SH.append(('c22_smile', 48.4, 50.16, (0.95, -2.45, 1.62), (0.93, -2.3, 1.63), (0.85, -1.17, 1.62), (0.85, -1.17, 1.63), 60, 2.8, None))
SH.append(('c23_walk', 50.16, T_ARR, None, None, None, None, 30, 5.6,
           lambda tt: (lambda c: (c + Vector((1.6, -1.5, 0.45)), c + Vector((0, 0.3, 0.1))))(lead_pt(tt))))
SH.append(('c24_counter', T_ARR, DUR, (2.5, 4.35, 1.5), (3.3, 2.6, 2.6), (0.2, 4.8, 1.4), (0.2, 4.0, 1.1), 30, 5.6, None))
for name, t0, t1, p0, p1, q0, q1, lens, fs, fol in SH:
    cam_shot(name, t0, t1, p0, p1, q0, q1, lens, fs, follow=fol)
sc.camera = bpy.data.objects['c00_cold']
# screen positions (0..1, y up) of the heads during the 'what they are really thinking' shots, for the thought bubbles
from bpy_extras.object_utils import world_to_camera_view
SCR = {}
if not os.environ.get('FRAMES'):
    for f in range(int(19.8 * FPS) + 1, int(34.6 * FPS) + 1, 3):
        sc.frame_set(f); cam = [c for n, t0, t1, *_ in SH if t0 <= (f - 1) / FPS < t1 for c in [bpy.data.objects[n]]][0]
        SCR[f] = {k: tuple(round(x, 4) for x in world_to_camera_view(sc, cam, H[k]['rig'].matrix_world @ H[k]['rig'].pose.bones['head'].tail)) for k in ('girl', 'guy', 'kid') if k in H}
json.dump(dict(fps=FPS, frames=NF, S=S, T_ARR=T_ARR, shots=[(n, t0, t1) for n, t0, t1, *_ in SH], heads=SCR), open(f'{ROOT}/work/timeline.json', 'w'), indent=1)
