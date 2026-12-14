"""Key still / pose test. blender -b --python keystill.py -- OUT.png [SAMPLES] [PCT]   env SHOT=wide|fall"""
import bpy, sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[0]; SAMPLES = int(argv[1]) if len(argv) > 1 else 32; PCT = int(argv[2]) if len(argv) > 2 else 50
bpy.ops.wm.read_factory_settings(use_empty=True)
import cafe, people
from mathutils import Vector
SHOT = os.environ.get('SHOT', 'wide')
P = cafe.build_cafe()
cafe.render_setup('CYCLES', SAMPLES, PCT)
tables = P['tables']; chairs = P['chairs']


def chair_at(table_idx, j=0):
    cs = [c for c in chairs if c[1] == table_idx]; return cs[j % len(cs)]


def seated(rig, tidx, j=0, lean=8):
    with cafe.Pose(rig) as p:
        p.sit(lean)
        for L, sd in (('L', 1), ('R', -1)):      # forearms on the table
            p.aim(f'upperarm01.{L}', (0.15 * sd, -0.35, -0.92)); p.aim(f'upperarm02.{L}', (0.15 * sd, -0.35, -0.92))
            p.aim(f'lowerarm01.{L}', (-0.35 * sd, -0.93, 0.08)); p.aim(f'lowerarm02.{L}', (-0.35 * sd, -0.93, 0.08))
            p.curl(L, 25, 10)
    ch, k, a = chair_at(tidx, j)
    people.seat(rig, ch, a + 180)
    return ch


# --- cast ---
girl = people.make_girl(); seated(girl, 4, 0, 6)
with cafe.Pose(girl) as p: p.twist('neck02', 35); p.twist('head', 25)
guy = people.make_guy(); seated(guy, 2, 0, 12)
kid = people.make_kid(); seated(kid, 3, 1, 4)
lead = people.make_lead()
if SHOT == 'fall':
    with cafe.Pose(lead) as p:            # slipping backwards: right foot shoots forward-up, torso tips back, both arms fly up
        for i, bn in enumerate(['spine05', 'spine04', 'spine03', 'spine02', 'spine01']):
            a = math.radians(-6 + 3 * i); p.aim(bn, (0.0, -math.sin(a), math.cos(a)))
        p.aim('neck01', (0, -0.25, 0.97)); p.aim('neck02', (0, -0.4, 0.92)); p.aim('head', (0.08, -0.55, 0.83))
        p.aim('upperleg01.R', (-0.1, -0.85, -0.35)); p.aim('upperleg02.R', (-0.1, -0.85, -0.35))
        p.aim('lowerleg01.R', (-0.08, -0.9, -0.05)); p.aim('lowerleg02.R', (-0.08, -0.9, -0.05)); p.aim('foot.R', (0, -0.3, 0.95))
        p.aim('upperleg01.L', (0.12, -0.25, -0.96)); p.aim('upperleg02.L', (0.12, -0.25, -0.96))
        p.aim('lowerleg01.L', (0.06, 0.62, -0.78)); p.aim('lowerleg02.L', (0.06, 0.62, -0.78)); p.aim('foot.L', (0, -0.9, -0.4))
        p.aim('upperarm01.L', (0.55, -0.55, 0.6)); p.aim('upperarm02.L', (0.55, -0.55, 0.6))
        p.aim('lowerarm01.L', (0.3, -0.7, 0.65)); p.aim('lowerarm02.L', (0.3, -0.7, 0.65)); p.curl('L', 8, 5)
        p.aim('upperarm01.R', (-0.55, -0.55, 0.6)); p.aim('upperarm02.R', (-0.55, -0.55, 0.6))
        p.aim('lowerarm01.R', (-0.25, -0.6, 0.75)); p.aim('lowerarm02.R', (-0.25, -0.6, 0.75)); p.aim('wrist.R', (-0.1, -0.7, 0.7)); p.curl('R', 20, 10)
    lead.location = (1.6, 0.9, 0); lead.rotation_euler = (math.radians(-28), 0, math.radians(-45))   # whole body tipping backwards
    cafe.ground_rig(lead)
    lead.location.z += 0.06                # airborne moment
    hR = cafe.bone_tail(lead, 'wrist.R'); hd = cafe.bone_head(lead, 'head')
    hm = hR
else:
    with cafe.Pose(lead) as p:                # standing, carrying a tray in front
        for L, sd in (('L', 1), ('R', -1)):
            p.aim(f'upperarm01.{L}', (0.12 * sd, -0.25, -0.96)); p.aim(f'upperarm02.{L}', (0.12 * sd, -0.25, -0.96))
            p.aim(f'lowerarm01.{L}', (-0.2 * sd, -0.98, 0.05)); p.aim(f'lowerarm02.{L}', (-0.2 * sd, -0.98, 0.05))
            p.aim(f'wrist.{L}', (-0.1 * sd, -0.99, 0.0)); p.curl(L, 15, 5)
    lead.location = (1.7, 0.9, 0); lead.rotation_euler[2] = math.radians(160)
    cafe.ground_rig(lead)
    hL = cafe.bone_tail(lead, 'wrist.L'); hR = cafe.bone_tail(lead, 'wrist.R'); hm = (hL + hR) / 2
    tr = cafe.tray('tray', (hm.x, hm.y, hm.z + 0.01)); tr.rotation_euler[2] = lead.rotation_euler[2]
    cafe.mug('mug1', (hm.x - 0.1, hm.y, hm.z + 0.012)); cafe.plate('plate1', (hm.x + 0.1, hm.y + 0.02, hm.z + 0.02))

# table props near seated people
t = tables[4][1]; cafe.laptop('lap', (t.x, t.y, t.z), 0)
t = tables[2][1]; cafe.phone('gphone', (t.x + 0.1, t.y, t.z + 0.005)); cafe.mug('mug2', (t.x - 0.15, t.y + 0.1, t.z))
t = tables[3][1]; cafe.mug('mug3', (t.x, t.y - 0.1, t.z))

cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); bpy.context.scene.collection.objects.link(cam); bpy.context.scene.camera = cam
cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.8
if SHOT == 'wide':
    cd.lens = 22; cam.location = (2.6, -4.2, 1.45); tgt = Vector((0.3, 1.5, 0.9)); focus = lead.location + Vector((0, 0, 1.2))
elif SHOT == 'fall':
    cd.lens = 32; cam.location = (2.75, -2.1, 0.7); tgt = Vector((lead.location.x + 0.35, lead.location.y, 1.05)); focus = hd + Vector((0, -0.4, 0))
    cd.dof.aperture_fstop = 3.2
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler(); cd.dof.focus_distance = (focus - cam.location).length

if SHOT == 'fall':
    bpy.context.view_layer.update()
    def vp(u, v, d):
        """point at screen coords u,v in [-1,1] (x right, y up), d metres in front of the camera"""
        fr = [cam.matrix_world @ c for c in cd.view_frame(scene=bpy.context.scene)]  # tr, br, bl, tl
        o = cam.matrix_world.translation; ctr = sum(fr, Vector()) / 4
        right = (fr[0] - fr[3]) / 2; up = (fr[0] - fr[1]) / 2
        p = ctr - right * u + up * v; return o + (p - o).normalized() * d * (p - o).length / (ctr - o).length
    dist = (hd - cam.location).length
    tr = cafe.tray('tray', vp(0.5, 0.2, dist * 0.75)); tr.rotation_euler = (math.radians(60), math.radians(-30), math.radians(25))
    m = cafe.mug('mug1', vp(-0.45, 0.42, dist * 0.7)); m.rotation_euler = (math.radians(115), math.radians(-25), math.radians(15))
    cof = cafe.flat('coffee_liq', (0.09, 0.04, 0.015), 0.04); cof.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.6
    mb = bpy.data.metaballs.new('splash'); mb.resolution = 0.008; mb.render_resolution = 0.005
    mo = bpy.data.objects.new('splash', mb); bpy.context.scene.collection.objects.link(mo); mo.data.materials.append(cof)
    o = m.location + Vector((0, 0, 0.07)); random.seed(4)
    for i in range(70):                    # a wide splash sheet + chunks breaking off, leaving the mug mouth
        t = i / 69; w = 0.03 + 0.12 * t
        pnt = o + Vector((0.25 * t + random.uniform(-w, w), -0.05 * t + random.uniform(-0.03, 0.03), 0.18 * math.sin(t * 2.4) + random.uniform(-w, w) * 0.5))
        el = mb.elements.new(); el.co = pnt; el.radius = 0.05 * (1 - 0.55 * t) + random.uniform(0, 0.012)
    for i in range(60):
        el = mb.elements.new(); el.co = o + Vector((random.uniform(-0.1, 0.55), random.uniform(-0.15, 0.1), random.uniform(-0.15, 0.4))); el.radius = random.uniform(0.01, 0.024)
    pl = cafe.plate('plate1', vp(0.5, 0.62, dist * 0.85)); pl.rotation_euler = (math.radians(-65), math.radians(35), 0)
    cr = cafe.gltf('croissant', vp(0.05, 0.78, dist * 0.75), 30, 1.0); cr.rotation_euler = (math.radians(40), math.radians(70), 0)
bpy.context.scene.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('DONE')
