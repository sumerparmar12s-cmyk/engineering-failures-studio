"""Cameras for every shot + render. Runs on the saved scene:
blender -b airbag.blend --python shots.py -- MODE ARGS
  MODE still OUT.png FRAME [PCT]      one frame (quick check)
  MODE sheet OUTDIR [PCT]             one frame from the middle of every shot -> OUTDIR/shot_XX.png
  MODE anim OUTDIR F0 F1 [PCT]        frames F0..F1 -> OUTDIR/f_0001.png ... (skips existing)
env ENGINE=EEVEE|CYCLES (default EEVEE), SPP (samples)"""
import bpy, sys, os, json, math
from mathutils import Vector, Matrix, Euler
HERE = os.path.dirname(os.path.abspath(sys.argv[sys.argv.index('--python') + 1]))
argv = sys.argv[sys.argv.index('--') + 1:]; MODE = argv[0]
W = os.environ.get('WORK', os.path.join(HERE, '../work'))
TL = json.load(open(f'{W}/timeline.json')); LY = json.load(open(f'{W}/layout.json')); SEG = json.load(open(f'{W}/segments.json'))
ST = [s['start'] for s in SEG]
sc = bpy.context.scene; FPS = sc.render.fps; F = lambda s: int(round(s * FPS)) + 1
V = lambda a: Vector(a)
WC, NRM, UPW, HEAD, BAGC, POLE = V(LY['WC']), V(LY['nrm']), V(LY['up_w']), V(LY['head']), V(LY['BAGC']), V(LY['POLE'])
CAR = bpy.data.objects['CAR']
SIDE = NRM.cross(UPW).normalized()

ENGINE = os.environ.get('ENGINE', 'EEVEE')
if ENGINE == 'EEVEE':
    sc.render.engine = 'BLENDER_EEVEE_NEXT'; ee = sc.eevee
    ee.taa_render_samples = int(os.environ.get('SPP', 64)); ee.use_raytracing = True; ee.use_shadows = True
    ee.volumetric_tile_size = '4'; ee.volumetric_samples = 96; ee.use_volumetric_shadows = True
    ee.use_gtao = True; ee.fast_gi_method = 'GLOBAL_ILLUMINATION'
    try: ee.ray_tracing_options.resolution_scale = '1'
    except Exception: pass
else:
    sc.render.engine = 'CYCLES'; sc.cycles.samples = int(os.environ.get('SPP', 48)); sc.cycles.use_denoising = True
    sc.cycles.device = os.environ.get('DEVICE', 'CPU')
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.35
sc.render.image_settings.file_format = 'PNG'


def car_pt(p, f):
    """car-local point -> world at frame f"""
    sc.frame_set(f); return CAR.matrix_world @ V(p)


# shot list: (t0, t1, parent_to_car, loc0, loc1, tgt0, tgt1, lens, fstop, shake)
SH = [
    (0.0, ST[2] - 0.05, True, (0.08, -0.8, 1.32), (0.02, -0.62, 1.3), (-0.35, 6, 0.95), (-0.45, 6, 0.9), 22, 4.0, 0.010),     # over the shoulder, ice + pole ahead
    (ST[2] - 0.05, ST[3] - 0.05, True, (0.32, 0.62, 1.34), (0.22, 0.5, 1.33), HEAD + V((0, 0.02, -0.12)), HEAD + V((0, 0.02, -0.12)), 35, 2.8, 0.006),  # Jake, close
    (ST[3] - 0.05, TL['impact'] - 0.25, False, POLE + V((1.7, 2.6, 0.35)), POLE + V((1.5, 2.3, 0.4)), None, None, 26, 5.6, 0.004),  # low, by the pole: car slides in (slow-mo)
    (TL['impact'] - 0.25, ST[5] - 0.05, False, POLE + V((-1.9, 1.2, 0.85)), POLE + V((-1.6, 0.9, 0.8)), POLE + V((0.35, -0.3, 0.5)), POLE + V((0.4, -0.5, 0.6)), 26, 5.6, 0.008),  # hit + x-ray, sensor
    (ST[5] - 0.05, ST[7] - 0.05, True, (-1.9, 3.6, 2.1), (-1.5, 1.6, 1.9), V(LY['sensor']), V(LY['ecu']) + V((0, 0, 0.3)), 24, 8.0, 0.004),  # signal runs to the control box
    (ST[7] - 0.05, ST[8] - 0.05, True, WC + V((0.5, 0.15, 0.2)), WC + V((0.38, 0.1, 0.15)), WC, WC, 38, 4.0, 0.003),   # steering hub (x-ray)
    (ST[8] - 0.05, ST[9] - 0.05, True, WC + V((0.3, -0.16, 0.12)), WC + V((0.21, -0.12, 0.08)), WC + NRM * 0.02, WC + NRM * 0.04, 50, 4.0, 0.002),  # inflator macro
    (ST[9] - 0.05, ST[10] - 0.05, True, (0.42, 0.48, HEAD.z - 0.02), (0.36, 0.4, HEAD.z - 0.04), (HEAD + BAGC) / 2 + V((0, 0, -0.14)), (HEAD + BAGC) / 2 + V((0, 0, -0.14)), 24, 2.8, 0.005),  # BURST (key shot)
    (ST[10] - 0.05, ST[12] - 0.05, True, (0.3, 0.86, 1.33), (-0.08, 0.86, 1.36), BAGC + V((0, -0.1, 0)), BAGC + V((0, -0.15, 0.03)), 24, 4.0, 0.003),  # from the dash, looking back
    (ST[12] - 0.05, ST[13] - 0.05, True, WC + V((0.42, 0.12, -0.05)), WC + V((0.34, 0.1, -0.02)), WC + NRM * 0.08 + SIDE * -0.12, WC + NRM * 0.08 + SIDE * -0.12, 30, 4.0, 0.003),  # vents
    (ST[13] - 0.05, ST[14] - 0.05, True, (-1.35, 0.28, 1.2), (-1.25, 0.2, 1.18), (-0.37, 0.3, 1.12), (-0.37, 0.3, 1.1), 30, 4.0, 0.003),  # side, through the x-ray door
    (ST[14] - 0.05, ST[17] - 0.05, True, (0.28, -0.95, 1.26), (0.22, -0.8, 1.22), (-0.3, 0.4, 1.0), (-0.3, 0.4, 1.02), 22, 5.6, 0.004),  # powder, wide
    (ST[17] - 0.05, TL['end'] + 1, True, (0.2, 0.68, 1.08), (0.08, 0.52, 1.02), (-0.33, 0.2, 0.92), (-0.33, 0.2, 0.92), 38, 2.8, 0.002),  # seatbelt
]
cams = []
for i, (t0, t1, par, l0, l1, g0, g1, lens, fs, shake) in enumerate(SH):
    cd = bpy.data.cameras.new(f'cam{i:02d}'); cam = bpy.data.objects.new(f'cam{i:02d}', cd); sc.collection.objects.link(cam)
    cd.lens = lens; cd.dof.use_dof = True; cd.dof.aperture_fstop = fs; cd.clip_start = 0.02; cd.sensor_fit = 'VERTICAL'; cd.sensor_height = 36
    f0, f1 = F(t0), max(F(t1) - 1, F(t0))
    for f in range(f0 - 1, f1 + 2):
        u = min(1, max(0, (f - f0) / max(1, f1 - f0))); u = u * u * (3 - 2 * u)
        loc = V(l0).lerp(V(l1), u)
        if g0 is None:                         # follow the car (front-left corner)
            tgt = car_pt((-0.3, 1.4, 0.7), f); loc_w = loc
        else:
            tgt = V(g0).lerp(V(g1), u)
            if par: loc_w = car_pt(loc, f); tgt = car_pt(tgt, f)
            else: loc_w = loc
        n = math.sin(f * 1.7) * 0.6 + math.sin(f * 0.53 + i) * 0.4
        cam.location = loc_w + V((shake * n, shake * math.sin(f * 1.1 + 2), shake * 0.6 * math.cos(f * 0.9)))
        cam.rotation_euler = (tgt - loc_w).to_track_quat('-Z', 'Y').to_euler(); cd.dof.focus_distance = max(0.1, (tgt - loc_w).length)
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cd.keyframe_insert('dof.focus_distance', frame=f)
    mk = sc.timeline_markers.new(f'S{i:02d}', frame=f0); mk.camera = cam; cams.append((f0, f1, cam))
sc.camera = cams[0][2]
# the hub's inflator light and the bag shouldn't wash the face in the key shot; keep as built
sc.render.resolution_percentage = int(argv[-1]) if MODE in ('still', 'sheet') and len(argv) > (3 if MODE == 'still' else 2) else 100


def render(f, path):
    sc.frame_set(f); cam = [c for f0, f1, c in cams if f0 <= f][-1]; sc.camera = cam
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)


if MODE == 'still':
    render(int(argv[2]), argv[1])
elif MODE == 'sheet':
    os.makedirs(argv[1], exist_ok=True)
    only = os.environ.get('ONLY')
    for i, (f0, f1, cam) in enumerate(cams):
        if only and str(i) not in only.split(','): continue
        render((f0 + f1) // 2, f'{argv[1]}/shot_{i:02d}.png')
elif MODE == 'anim':
    out, a, b = argv[1], int(argv[2]), int(argv[3]); os.makedirs(out, exist_ok=True)
    if len(argv) > 4: sc.render.resolution_percentage = int(argv[4])
    for f in range(a, b + 1):
        p = f'{out}/f_{f:04d}.png'
        if not os.path.exists(p): render(f, p)
print('SHOTS_DONE')
