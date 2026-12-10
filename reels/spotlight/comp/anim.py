"""Spotlight reel: full animated cafe scene, baked per frame (video time t -> story time s(t)).
usage: blender -b --python anim.py -- build OUT.blend          (bake everything, save)
       blender -b --python anim.py -- test OUTDIR PCT SAMPLES   (bake only FRAMES=..., render them)
env: FRAMES=1,30,60 (bake/render only these), LITE=1 (fewer extras)"""
import bpy, sys, os, math, random, json, time
from mathutils import Vector, Matrix, Quaternion, Euler
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '../../../tools3d'))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
bpy.ops.wm.read_factory_settings(use_empty=True)
import cafe, mocap
from bl_ext.user_default.mpfb.services.targetservice import TargetService
sc = bpy.context.scene
FPS = 24; DUR = 57.6; NF = int(DUR * FPS)
sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NF
MOCAP = f'{cafe.ROOT}/.toolchain/mocap'
EXPR = '/root/.config/blender/4.2/extensions/user_default/mpfb/data/targets/expression/units'
random.seed(11)


# ------------------------------------------------------------------ time
def ease(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def ramp(t, a, b): return ease((t - a) / (b - a)) if b > a else float(t >= a)
def lerp(a, b, u): return a + (b - a) * u


def story(t):
    """video time -> story time"""
    if t < 3.22: return 10.02 + t * 0.125          # cold open: the slip in super slow motion
    if t < 4.92: return 15.2 + (t - 3.22)          # flash-forward: everybody staring
    return t


# story events (seconds)
S = dict(walk=4.9, slip=9.95, butt=10.62, crash=10.95, stare=14.5, truth=18.7, spot2=37.5, spot2e=39.8,
         getup=45.6, stand=47.6, smile=48.6, walk2=50.2, cup=55.0, end=DUR)

# ------------------------------------------------------------------ set
WALL_X = cafe.RX
cafe.build_room()
P_ = {}
# counter props: espresso machine (procedural), cakes, display shelves, chalkboard, plants
steel = cafe.flat('steel', (0.8, 0.8, 0.82), 0.18, 1.0)
blk = cafe.flat('blackplastic', (0.02, 0.02, 0.02), 0.4)
em = cafe.box('espresso', (0.75, 0.5, 0.45), (-2.2, cafe.RY1 - 0.85, 1.1 + 0.225), steel, bevel=0.02)
for k in range(2):
    cafe.cyl(f'grouphead{k}', 0.045, 0.08, (-2.4 + 0.4 * k, cafe.RY1 - 1.13, 1.22), blk)
for k in range(5):
    cafe.mug(f'stack{k}', (-1.6, cafe.RY1 - 0.75, 1.1 + 0.1 * k)) if k < 3 else None
for k, n in enumerate(['carrot_cake', 'strawberry_chocolate_cake', 'croissant']):
    cafe.gltf(n, (-3.6 + 0.4 * k, cafe.RY1 - 0.95, 1.1), 20 * k, 1.0)      # left end, away from the barista's hands
cafe.gltf('wooden_display_shelves_01', (2.4, cafe.RY1 - 0.35, 0), 90, 1.0)
cafe.gltf('standing_chalkboard_01', (3.6, cafe.RY1 - 0.8, 0), 200, 1.0)
for k, (x, y) in enumerate([(WALL_X - 0.45, -3.2), (WALL_X - 0.45, 3.9), (-cafe.RX + 0.45, 4.6), (-cafe.RX + 0.45, -4.3)]):
    cafe.gltf('potted_plant_01' if k % 2 else 'potted_plant_02', (x, y, 0), 40 * k, 1.15)

# tables + chairs: explicit layout, clear aisle x in [-0.2, 2.0] from the counter (y 4.3) down to y -2.9
TAB = {'girl': (-1.05, -0.2), 'guy': (3.22, 1.7), 'kid': (3.25, -2.3), 'pair1': (-3.6, 2.6), 'single': (-3.7, -1.9),
       'pair2': (-1.3, -3.9), 'empty1': (3.4, 4.0), 'empty2': (-3.5, 0.4)}
TBL = {}
for k, (x, y) in TAB.items():
    # legs sit at (rot - 45) + k*90 deg: keep them between the sitters, never in front of their knees
    r = cafe.gltf('round_wooden_table_02', (x, y, 0), {'single': 60}.get(k, 0), 1.0); TBL[k] = Vector((x, y, 0.746))
CH = {}       # name -> (chair root, yaw) ; yaw = direction the sitter faces (0 = -Y)


def chair(name, table, face_deg, d=0.72):
    """chair at distance d from the table centre on the side opposite to where the sitter faces"""
    c = TBL[table]; a = math.radians(face_deg); f = Vector((math.sin(a), -math.cos(a), 0))
    p = Vector((c.x, c.y, 0)) - f * d
    root = cafe.gltf('dining_chair_02', (p.x, p.y, 0), face_deg, 1.0); CH[name] = (root, a, p); return root


# yaw: 0 faces -Y, 90 faces +X, -90 faces -X, 180 faces +Y
chair('girl', 'girl', 90)            # faces +X (towards the aisle)
chair('girl_b', 'girl', -90)
chair('guy', 'guy', -90, 0.85)           # faces -X (towards the aisle)
chair('kid', 'kid', -90, 0.78)
chair('p1a', 'pair1', 90, 0.88); chair('p1b', 'pair1', -90, 0.88)
chair('single', 'single', 60, 0.88)
chair('p2a', 'pair2', 0, 0.88); chair('p2b', 'pair2', 180, 0.88)
chair('e1a', 'empty1', 0); chair('e1b', 'empty1', 180)
chair('e2a', 'empty2', 90); chair('e2b', 'empty2', -90)

# lamps over the tables + warm points, soft ceiling fill, window light
for k in ('girl', 'guy', 'kid', 'pair1', 'single', 'pair2'):
    c = TBL[k]; cafe.gltf('hanging_industrial_lamp', (c.x, c.y, cafe.RH), 0, 1.0)
    bpy.ops.object.light_add(type='POINT', location=(c.x, c.y, cafe.RH - 1.45)); L = bpy.context.object; L.name = f'lamp_{k}'
    L.data.energy = 90; L.data.color = (1.0, 0.76, 0.5); L.data.shadow_soft_size = 0.12
FILL = []
for k, y in enumerate((-3.0, 0.5, 3.8)):
    bpy.ops.object.light_add(type='AREA', location=(0, y, cafe.RH - 0.3)); F = bpy.context.object; F.name = f'fill{k}'
    F.data.shape = 'RECTANGLE'; F.data.size = 9; F.data.size_y = 2.5; F.data.energy = 420; F.data.color = (1.0, 0.93, 0.85); FILL.append(F)
bpy.ops.object.light_add(type='AREA', location=(WALL_X + 0.3, 0.0, 1.9), rotation=(0, math.radians(90), 0)); WIN = bpy.context.object; WIN.name = 'window'
WIN.data.shape = 'RECTANGLE'; WIN.data.size = 11; WIN.data.size_y = 2.4; WIN.data.energy = 3500; WIN.data.color = (1.0, 0.9, 0.78)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(f'{cafe.PH}/hdri/comfy_cafe_2k.hdr')
WBG = nt.nodes.new('ShaderNodeBackground'); WBG.inputs[1].default_value = 0.5; o = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(env.outputs[0], WBG.inputs[0]); nt.links.new(WBG.outputs[0], o.inputs[0])
LAMPS = [o for o in bpy.data.objects if o.name.startswith('lamp_')]

# the spotlight (imagined): a real spot + a soft visible beam cone
SLIP = Vector((0.85, 0.05, 0))
REST = Vector((0.85, -0.77, 0))       # where he ends up sitting
bpy.ops.object.light_add(type='SPOT', location=(REST.x, REST.y + 0.3, cafe.RH - 0.15)); SPOT = bpy.context.object; SPOT.name = 'spot'
SPOT.data.spot_size = math.radians(30); SPOT.data.spot_blend = 0.25; SPOT.data.energy = 0; SPOT.data.color = (1.0, 0.95, 0.85); SPOT.data.shadow_soft_size = 0.05
SPOT.rotation_euler = ((Vector((REST.x, REST.y, 0.6)) - SPOT.location).to_track_quat('-Z', 'Y')).to_euler()
bm = bpy.data.materials.new('beam'); bm.use_nodes = True; bt = bm.node_tree; bt.nodes.clear()
lw = bt.nodes.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value = 0.35
mr = bt.nodes.new('ShaderNodeMath'); mr.operation = 'SUBTRACT'; mr.inputs[0].default_value = 1.0; bt.links.new(lw.outputs['Facing'], mr.inputs[1])
gr = bt.nodes.new('ShaderNodeTexCoord'); sep = bt.nodes.new('ShaderNodeSeparateXYZ'); bt.links.new(gr.outputs['Generated'], sep.inputs[0])
mm = bt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; bt.links.new(mr.outputs[0], mm.inputs[0]); bt.links.new(sep.outputs['Z'], mm.inputs[1])
BEAMK = bt.nodes.new('ShaderNodeMath'); BEAMK.operation = 'MULTIPLY'; BEAMK.inputs[1].default_value = 0.0; bt.links.new(mm.outputs[0], BEAMK.inputs[0])
es = bt.nodes.new('ShaderNodeEmission'); es.inputs[0].default_value = (1.0, 0.93, 0.8, 1); es.inputs[1].default_value = 1.2
tr = bt.nodes.new('ShaderNodeBsdfTransparent'); mx = bt.nodes.new('ShaderNodeMixShader')
bt.links.new(BEAMK.outputs[0], mx.inputs[0]); bt.links.new(tr.outputs[0], mx.inputs[1]); bt.links.new(es.outputs[0], mx.inputs[2])
out = bt.nodes.new('ShaderNodeOutputMaterial'); bt.links.new(mx.outputs[0], out.inputs[0])
bm.blend_method = 'BLEND' if hasattr(bm, 'blend_method') else None
top = SPOT.location; bot = Vector((REST.x, REST.y, 0.0)); hgt = (top - bot).length
bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=1.05, radius2=0.06, depth=hgt, end_fill_type='NOTHING', location=(top + bot) / 2)
BEAM = bpy.context.object; BEAM.name = 'beam'; BEAM.rotation_euler = ((top - bot).to_track_quat('Z', 'Y')).to_euler(); BEAM.data.materials.append(bm)
BEAM.visible_shadow = False
try: BEAM.visible_diffuse = False; BEAM.visible_glossy = False
except Exception: pass

# wet spot that makes him slip (a little spilled water)
water = cafe.flat('water', (0.8, 0.8, 0.8), 0.02, trans=0.0); water.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.35
water.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 1.0
bpy.ops.mesh.primitive_circle_add(vertices=48, radius=0.32, fill_type='NGON', location=(SLIP.x + 0.05, SLIP.y - 0.05, 0.0015)); WET = bpy.context.object; WET.name = 'wetspot'
WET.scale = (1.0, 0.7, 1); d = WET.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('wet', 'CLOUDS'); tx.noise_scale = 0.1; d.texture = tx; d.strength = 0.0
WET.data.materials.append(water)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=6); bpy.ops.object.mode_set(mode='OBJECT')
for v in WET.data.vertices:
    r = v.co.length; a = math.atan2(v.co.y, v.co.x); v.co *= 0.75 + 0.25 * math.sin(3 * a + 1) * 0.5 + 0.15 * math.sin(7 * a)

# ------------------------------------------------------------------ people
import people


def person(maker, subdiv=1):
    rig = maker(); meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]
    body = next(o for o in meshes if o.name.endswith('.body'))
    return rig, meshes, body


def extra(name, gender, age, race, skin, clothes, hair, w=0.5):
    return lambda: cafe.person(name, gender, age, race, skin, clothes, hair, weight=w)


R_ = people.race
CAST = {
    'lead': people.make_lead, 'girl': people.make_girl, 'guy': people.make_guy, 'kid': people.make_kid,
    'barista': extra('barista', 0.0, 0.42, R_(caucasian=0.8, asian=0.2), 'young_caucasian_female', ['female_casualsuit02', 'shoes04'], 'bob02', 0.45),
    'p1a': extra('p1a', 0.0, 0.62, R_(african=0.9, caucasian=0.1), 'middleage_african_female', ['female_casualsuit01', 'shoes04'], 'afro01', 0.6),
    'p1b': extra('p1b', 1.0, 0.55, R_(caucasian=0.9, asian=0.1), 'young_caucasian_male', ['namuhekam_male_polo_shirt', 'toigo_wool_pants', 'shoes01'], 'short01', 0.55),
    'single': extra('single', 1.0, 0.88, R_(caucasian=1.0), 'old_caucasian_male', ['male_elegantsuit01', 'shoes01'], 'short02', 0.55),
    'p2a': extra('p2a', 0.0, 0.45, R_(asian=0.9, caucasian=0.1), 'young_asian_female', ['female_sportsuit01', 'shoes05'], 'long01', 0.45),
    'p2b': extra('p2b', 1.0, 0.47, R_(african=0.7, caucasian=0.3), 'young_african_male', ['male_casualsuit03', 'shoes02'], 'short03', 0.5),
}
if os.environ.get('LITE'):
    for k in ('p1a', 'p1b', 'single', 'p2a', 'p2b'): CAST.pop(k)
H = {}
for k, mk in CAST.items():
    rig, meshes, body = person(mk); P = mocap.Poser(rig)
    H[k] = dict(rig=rig, meshes=meshes, body=body, P=P)
    rig.location = (0, 0, 0)
RACEDIR = {'lead': 'caucasian', 'girl': 'african', 'guy': 'caucasian', 'kid': 'asian', 'barista': 'caucasian'}
for k in ('lead', 'girl', 'guy', 'kid', 'barista'):
    b = H[k]['body']
    for tn in ('mouth-corner-puller', 'mouth-open', 'eyebrows-left-up', 'eyebrows-right-up', 'eye-left-opened-up', 'eye-right-opened-up',
               'eye-left-closure', 'eye-right-closure', 'eyebrows-left-inner-up', 'eyebrows-right-inner-up', 'mouth-compression'):
        TargetService.load_target(b, f'{EXPR}/{RACEDIR[k]}/{tn}.target.gz', weight=0.0, name=tn)


def face(k, f, **kv):
    kb = H[k]['body'].data.shape_keys.key_blocks
    for n, v in kv.items():
        n = n.replace('_', '-'); kb[n].value = v; kb[n].keyframe_insert('value', frame=f)


def blink(t, seed):
    rnd = random.Random(seed); ts = []; x = rnd.uniform(0.3, 2.5)
    while x < DUR + 5: ts.append(x); x += rnd.uniform(2.2, 4.8)
    return max([max(0.0, 1 - abs(t - b) / 0.09) for b in ts] + [0.0])


def Rz(a): return Matrix.Rotation(a, 3, 'Z')
def Rx(a): return Matrix.Rotation(a, 3, 'X')


def look_at_bones(P, target, amount=1.0, eyes=True, yaw=None):
    """turn neck + head toward a world point (real yaw + pitch, spread over the neck), eyes follow fully"""
    if amount < 1e-3: return
    eL, eR = P.head('eye.L'), P.head('eye.R'); mid = (eL + eR) / 2
    hb = P.head('head'); up = (P.tail('head') - hb).normalized()
    lat = (eL - eR).normalized(); F = up.cross(lat).normalized()       # current face direction
    if F.dot(mid - hb) < 0: F = -F
    D = (Vector(target) - mid).normalized()
    # limit: no more than ~80 deg of yaw / 45 deg of pitch
    q = F.rotation_difference(D)
    ang = q.angle
    if ang > math.radians(85): q = Quaternion(q.axis, math.radians(85))
    q = Quaternion().slerp(q, amount)
    for b, k in (('neck01', 0.2), ('neck02', 0.25), ('neck03', 0.25), ('head', 0.3)):
        pb = P.rig.pose.bones[b]; qk = Quaternion().slerp(q, k)
        M = pb.matrix.copy(); N = (qk.to_matrix() @ M.to_3x3()).to_4x4(); N.translation = M.translation; pb.matrix = N; P.upd()
    if eyes:
        for s in ('L', 'R'):
            e = P.head(f'eye.{s}'); P.aim(f'eye.{s}', (Vector(target) - e).normalized())


def in_hand(ob, f, P, s, face_target, out=0.022):
    """phone lying in the palm (long side along the hand, back on the palm); the wrist rolls so the screen turns toward face_target"""
    pb = P.rig.pose.bones[f'wrist.{s}']

    def frame():
        hb = P.head(f'wrist.{s}'); ht = P.tail(f'wrist.{s}'); y = (ht - hb).normalized()
        c = P.tail(f'finger3-3.{s}') - P.head(f'finger3-1.{s}'); n = c - c.dot(y) * y
        return hb, ht, y, (n.normalized() if n.length > 1e-6 else Vector((0, 0, 1)))
    hb, ht, y, n = frame(); d = Vector(face_target) - ht; d = d - d.dot(y) * y
    if d.length > 1e-6:
        d.normalize(); ang = min(n.angle(d), math.radians(100)) * 0.85; q0 = pb.rotation_quaternion.copy(); best = None
        for sg in (1, -1):
            pb.rotation_quaternion = q0 @ Quaternion((0, 1, 0), sg * ang); P.upd(); sc_ = frame()[3].dot(d)
            if best is None or sc_ > best[0]: best = (sc_, sg)
        pb.rotation_quaternion = q0 @ Quaternion((0, 1, 0), best[1] * ang); P.upd()
        hb, ht, y, n = frame()
    x = y.cross(n); M = Matrix((x, y, n)).transposed().to_4x4()
    M.translation = ht.lerp(P.head(f'finger3-1.{s}'), 0.5) + n * out + y * 0.015
    ob.matrix_world = M; ob.keyframe_insert('location', frame=f); ob.keyframe_insert('rotation_euler', frame=f)


def hand_to(P, s, tip, hand_dir, pole, grip=0.4, L=None):
    """place the hand so its fingertips reach 'tip' pointing along hand_dir"""
    hd = Vector(hand_dir).normalized(); wrist = Vector(tip) - hd * 0.15
    P.ik_arm(s, wrist, pole); P.aim(f'wrist.{s}', hd); P.grip(s, grip)


def seat_pose(k, t, arms=None, lean=8.0, look=None, look_amt=1.0, breathe=1.0, feet_fwd=0.37, _lift=0.0, _it=0):
    """seated on its chair; arms: side -> (target, pole, grip)"""
    if k == 'kid' and _it == 0: feet_fwd += 0.03       # shorter legs: feet a bit forward so the calves clear the seat edge
    h = H[k]; P = h['P']; root, yaw, cp = CH[k]
    R = Rz(yaw); L = lambda v: R @ Vector(v)
    br = math.sin(t * 2 * math.pi / 3.8 + hash(k) % 7) * breathe
    hip = cp + L((0, 0.09, 0)) + Vector((0, 0, 0.455 + 0.095 + 0.003 * br + _lift))
    P.root(R, hip)
    for i, b in enumerate(['spine05', 'spine04', 'spine03', 'spine02', 'spine01']):
        a = math.radians(lean * (0.3 + 0.18 * i) + 0.5 * br); P.aim(b, L((0, -math.sin(a), math.cos(a))))
    P.aim('neck01', L((0, -0.12, 1))); P.aim('neck02', L((0, -0.1, 1))); P.aim('neck03', L((0, -0.05, 1))); P.aim('head', L((0, -0.08, 1)))
    arms_in, look_in = arms, look
    if callable(look): look = look(P, L)
    if look is not None: look_at_bones(P, look, look_amt)      # head first, so hands that go to the face/hair find it where it ends up
    if callable(arms): arms = arms(P, L)
    for s, sd in (('L', 1), ('R', -1)):
        hj = P.head(f'upperleg01.{s}')
        foot = hip + L((0.13 * sd, -feet_fwd, 0)); foot.z = 0.085
        P.ik_leg(s, foot, hj + L((0.05 * sd, -1.0, 0.4)))
        P.aim(f'foot.{s}', L((0.06 * sd, -1, -0.32)))
        if arms and s in arms and len(arms[s]) == 4:
            tgt, pole, g, hd = arms[s]; hand_to(P, s, tgt, hd, pole, g)
        elif arms and s in arms:
            tgt, pole, g = arms[s]; P.ik_arm(s, tgt, pole); P.aim(f'wrist.{s}', (tgt - P.head(f'lowerarm02.{s}')) + L((0, 0, -0.02))); P.grip(s, g)
        else:   # hands resting on the thighs
            tgt = hip + L((0.16 * sd, -0.3, 0.06)); sh = P.head(f'upperarm01.{s}')
            P.ik_arm(s, tgt, sh + L((0.4 * sd, 0.3, -0.6))); P.aim(f'wrist.{s}', L((0.05 * sd, -1, -0.15))); P.grip(s, 0.35)
    if _it < 3 and k in SEAT_S:      # thighs/buttocks rest ON the cushion (~1 cm give), never sink into it
        Ri = np.array(R.inverted()); c_ = np.array(cp); W_ = _skin(P.rig, SEAT_S[k])
        lq = (W_ - c_) @ Ri.T; m_ = (np.abs(lq[:, 0]) < 0.21) & (lq[:, 1] > 0.03) & (lq[:, 1] < 0.2) & (lq[:, 2] > 0.25)
        zmin = float(W_[m_, 2].min()) if m_.any() else 9.0
        if os.environ.get('SEATDBG'): print('SEATDBG', k, _it, round(_lift, 3), round(zmin, 3))
        if zmin < SEAT_TOP - 0.02 and _lift < 0.2:
            P.reset(); seat_pose(k, t, arms_in, lean, look_in, look_amt, breathe, feet_fwd, _lift=min(0.2, _lift + SEAT_TOP - 0.01 - zmin), _it=_it + 1)


def stand_pose(P, pos, yaw, t, lean=0.0, arms=None, look=None, look_amt=1.0, crouch=0.0, stance=0.13):
    R = Rz(yaw); L = lambda v: R @ Vector(v); br = math.sin(t * 2 * math.pi / 3.6)
    P.root(R, Vector((pos.x, pos.y, P.root_z - crouch + 0.004 * br)))
    for i, b in enumerate(['spine05', 'spine04', 'spine03', 'spine02', 'spine01']):
        a = math.radians(lean * (0.4 + 0.15 * i) + 0.6 * br); P.aim(b, L((0, -math.sin(a), math.cos(a))))
    P.aim('neck01', L((0, -0.1, 1))); P.aim('neck02', L((0, -0.08, 1))); P.aim('neck03', L((0, -0.04, 1))); P.aim('head', L((0, -0.05, 1)))
    if callable(arms): arms = arms(P, L)
    for s, sd in (('L', 1), ('R', -1)):
        hj = P.head(f'upperleg01.{s}'); foot = Vector((pos.x, pos.y, 0)) + L((stance * sd, 0.02, 0)); foot.z = 0.085
        P.ik_leg(s, foot, hj + L((0.08 * sd, -1, 0)))
        P.aim(f'foot.{s}', L((0.08 * sd, -1, -0.3)))
        if arms and s in arms and len(arms[s]) == 4:
            tgt, pole, g, hd = arms[s]; hand_to(P, s, tgt, hd, pole, g)
        elif arms and s in arms:
            tgt, pole, g = arms[s]; P.ik_arm(s, tgt, pole); P.aim(f'wrist.{s}', tgt - P.head(f'lowerarm02.{s}')); P.grip(s, g)
        else:
            P.aim(f'upperarm01.{s}', L((0.18 * sd, 0.02, -1))); P.aim(f'upperarm02.{s}', L((0.18 * sd, 0.02, -1)))
            P.aim(f'lowerarm01.{s}', L((0.1 * sd, -0.2, -1))); P.aim(f'lowerarm02.{s}', L((0.1 * sd, -0.2, -1))); P.aim(f'wrist.{s}', L((0.05 * sd, -0.15, -1))); P.grip(s, 0.3)
    if look is not None: look_at_bones(P, look, look_amt)


# ------------------------------------------------------------------ props
TRAY = cafe.tray('tray', (0, 0, 0))
MUG = cafe.mug('mug_lead', (0, 0, 0))
PLATE = cafe.plate('plate_lead', (0, 0, 0))
CROI = cafe.gltf('croissant', (0, 0, 0), 0, 1.0)
GLASS = None
# plate shards: the plate cut into wedges (hidden until it breaks)
SHARDS = []
for i in range(7):
    sh = cafe.plate(f'shard{i}', (0, 0, 0)); bm_ = sh.data
    import bmesh
    b = bmesh.new(); b.from_mesh(bm_)
    a0 = 2 * math.pi * i / 7 + random.uniform(-0.15, 0.15); a1 = 2 * math.pi * (i + 1) / 7 + random.uniform(-0.15, 0.15)
    for v in list(b.verts):
        a = math.atan2(v.co.y, v.co.x) % (2 * math.pi); lo = a0 % (2 * math.pi); hi = a1 % (2 * math.pi)
        inside = (lo <= a <= hi) if lo < hi else (a >= lo or a <= hi)
        if not inside and v.co.xy.length > 0.012: b.verts.remove(v)
    b.to_mesh(bm_); b.free(); SHARDS.append(sh)
# props on tables
LAP = cafe.laptop('laptop', (TBL['girl'].x + 0.05, TBL['girl'].y, TBL['girl'].z), math.radians(-90))     # screen faces the girl (-X side)
PH_GUY = cafe.phone('phone_guy', (0, 0, 0), screen=(0.85, 0.85, 0.9))
PH_KID = cafe.phone('phone_kid', (0, 0, 0), screen=(0.6, 0.7, 0.9))
cafe.mug('mug_girl', (TBL['girl'].x + 0.05, TBL['girl'].y + 0.25, TBL['girl'].z))
cafe.mug('mug_guy', (TBL['guy'].x - 0.1, TBL['guy'].y - 0.22, TBL['guy'].z))
cafe.mug('mug_kid', (TBL['kid'].x + 0.05, TBL['kid'].y + 0.24, TBL['kid'].z))
for k, dx in (('pair1', 0.2), ('pair1', -0.2), ('single', 0.0), ('pair2', 0.15), ('pair2', -0.15)):
    cafe.mug(f'mug_{k}{dx}', (TBL[k].x + dx, TBL[k].y + 0.05 * (1 if dx >= 0 else -1), TBL[k].z))
cafe.plate('plate_p1', (TBL['pair1'].x, TBL['pair1'].y - 0.15, TBL['pair1'].z + 0.007))
cafe.gltf('carrot_cake', (TBL['pair2'].x, TBL['pair2'].y, TBL['pair2'].z), 30, 0.55)
NEWCUP = cafe.mug('mug_new', (0, 0, 0))

# coffee: splash drops (metaballs) + growing puddle
cofm = cafe.flat('coffee_liq', (0.07, 0.03, 0.012), 0.03); cofm.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.7
mbd = bpy.data.metaballs.new('splash'); mbd.resolution = 0.02; mbd.render_resolution = 0.006; mbd.threshold = 0.6
SPL = bpy.data.objects.new('splash', mbd); sc.collection.objects.link(SPL); SPL.data.materials.append(cofm)
NDROP = 46; DROPS = []
for i in range(NDROP):
    el = mbd.elements.new(); el.radius = 0.0; DROPS.append(el)
bpy.ops.mesh.primitive_circle_add(vertices=64, radius=1.0, fill_type='NGON', location=(0, 0, 0.002)); PUD = bpy.context.object; PUD.name = 'puddle'
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.subdivide(number_cuts=4); bpy.ops.object.mode_set(mode='OBJECT')
rr = random.Random(5)
for v in PUD.data.vertices:
    a = math.atan2(v.co.y, v.co.x); v.co *= 0.8 + 0.12 * math.sin(3 * a + 2) + 0.08 * math.sin(7 * a) + 0.05 * math.sin(13 * a + 1)
PUD.data.materials.append(cofm)

# ------------------------------------------------------------------ physics of the flying things (precomputed)
G = 9.81
FLOOR = 0.0


def ballistic(p0, v0, t0, t, rest_z, bounce=0.25, fric=0.5):
    """position at time t of a body launched at t0; bounces once, then slides to rest"""
    if t <= t0: return Vector(p0), False
    dt = t - t0; p = Vector(p0) + Vector(v0) * dt + Vector((0, 0, -0.5 * G * dt * dt))
    # first contact
    a = -0.5 * G; b = v0[2]; c = p0[2] - rest_z
    tc = (-b - math.sqrt(max(0, b * b - 4 * a * c))) / (2 * a)
    if dt < tc: return p, False
    pc = Vector(p0) + Vector(v0) * tc + Vector((0, 0, -0.5 * G * tc * tc))
    vz = -(v0[2] - G * tc) * bounce; vh = Vector((v0[0], v0[1], 0)) * fric
    d2 = dt - tc; tb = 2 * vz / G
    if d2 < tb:
        q = pc + vh * d2 + Vector((0, 0, vz * d2 - 0.5 * G * d2 * d2)); return q, True
    # slide with decay
    d3 = d2 - tb; base = pc + vh * tb; slide = vh * (1 - math.exp(-d3 * 4)) / 4
    q = base + slide; q.z = rest_z; return q, True


def tc_of(p0, v0, rest_z):
    a = -0.5 * G; b = v0[2]; c = p0[2] - rest_z
    return (-b - math.sqrt(max(0, b * b - 4 * a * c))) / (2 * a)


# ------------------------------------------------------------------ the lead: walk + slip + floor + get up + walk back
LD = H['lead']; PL = LD['P']
# floor guard: sample skin/clothes/shoe vertices per bone (rest pose, bone space) so each posed frame can be lifted out of the floor
import numpy as np
def _shown(o, names):
    """vertex filter: True for vertices that survive the mesh's render MASK modifiers (helpers and skin under clothes are hidden)"""
    mk = [(m.vertex_group, m.invert_vertex_group, m.threshold) for m in o.modifiers if m.type == 'MASK' and m.mode == 'VERTEX_GROUP' and m.show_render]
    def ok(v):
        for vg, inv, th in mk:
            if any(names.get(g.group) == vg and g.weight > th for g in v.groups) == inv: return False
        return True
    return ok
def _floor_samples(h, per=160):
    rig = h['rig']; rnd = random.Random(3); out = {}
    for o in h['meshes']:
        if any(x in o.name for x in ('eyelash', 'eyebrow', 'high-poly')): continue
        Mo = o.matrix_world; names = {g.index: g.name for g in o.vertex_groups}; shown = _shown(o, names)
        for v in o.data.vertices:
            if not v.groups or not shown(v): continue
            gb = [g for g in v.groups if names.get(g.group) in rig.data.bones]
            if not gb: continue
            g = max(gb, key=lambda g: g.weight); bn = names[g.group]
            if g.weight < 0.4 or bn == 'root': continue      # root-weighted helper verts do not follow the real mesh
            out.setdefault(bn, []).append(Mo @ v.co)
    S_ = {}
    for bn, pts in out.items():
        if per: pts = sorted(pts, key=lambda q: q.z)[:per // 2] + rnd.sample(pts, min(len(pts), per // 2))
        inv = (rig.matrix_world @ rig.data.bones[bn].matrix_local).inverted()
        S_[bn] = np.array([list(inv @ q) + [1.0] for q in pts])
    return S_
FLOOR_S = _floor_samples(LD, 0)
SEAT_TOP = 0.455
def _skin_samples(h, prefixes):
    """vertices near the seat with ALL their bone weights (normalised), for exact linear-blend skinning in numpy"""
    rig = h['rig']; V = []; Wb = {}
    for o in h['meshes']:
        if any(x in o.name for x in ('eyelash', 'eyebrow', 'high-poly', 'eye', 'teeth', 'tongue')): continue
        Mo = o.matrix_world; names = {g.index: g.name for g in o.vertex_groups}; shown = _shown(o, names)
        for v in o.data.vertices:
            if not shown(v): continue
            gs = [(names[g.group], g.weight) for g in v.groups if names.get(g.group) in rig.data.bones and g.weight > 0]
            if not gs or any(bn == 'root' for bn, _ in gs) or not any(bn.startswith(prefixes) for bn, _ in gs): continue
            tot = sum(w for _, w in gs); i = len(V); V.append(list(Mo @ v.co) + [1.0])
            for bn, w in gs: Wb.setdefault(bn, []).append((i, w / tot))
    V = np.array(V); out = {}
    for bn, lst in Wb.items():
        idx = np.array([i for i, _ in lst]); w = np.array([w for _, w in lst])
        inv = np.array((rig.matrix_world @ rig.data.bones[bn].matrix_local).inverted())
        out[bn] = (idx, w, V[idx] @ inv.T)
    return (len(V), out)
def _skin(rig, S_):
    n, out = S_; P_ = np.zeros((n, 3))
    for bn, (idx, w, A) in out.items():
        M = np.array(rig.matrix_world @ rig.pose.bones[bn].matrix); P_[idx] += w[:, None] * (A @ M.T)[:, :3]
    return P_
SEAT_S = {k: _skin_samples(H[k], ('upperleg01', 'upperleg02', 'pelvis', 'spine05', 'spine04')) for k in ('girl', 'guy', 'kid', 'p1a', 'p1b', 'single', 'p2a', 'p2b') if k in H}
def floor_guard(P, clear=0.003):
    rig = P.rig; zmin = 9.0
    for bn, A in FLOOR_S.items():
        M = np.array(rig.matrix_world @ rig.pose.bones[bn].matrix); zmin = min(zmin, float((A @ M[2]).min()))
    if zmin < clear:
        pb = rig.pose.bones['root']; Mr = pb.matrix.copy(); Mr.translation.z += clear - zmin; pb.matrix = Mr; P.upd()
    return zmin
clip = mocap.Clip(f'{MOCAP}/07_01.bvh')
RATIO = PL.leg / (clip.frames[0]['LeftUpLeg'][0] - clip.frames[0]['LeftFoot'][0]).length
LOOP_T = (clip.b - clip.a) / mocap.SRC_FPS
SPEED = clip.step * RATIO / LOOP_T              # m/s of the clip
WALK_K = 0.6                                     # careful steps with a full tray
W1_START = Vector((0.85, 4.15, 0))               # in front of the counter end, facing -Y
W1_DIST = (W1_START - SLIP).length - 0.25        # stop the walk cycle a little before the wet spot
W1_DUR = W1_DIST / (SPEED * WALK_K)
W1_T0 = S['slip'] - W1_DUR                       # so the slip happens on time
print('clip speed', round(SPEED, 2), 'walk1 starts', round(W1_T0, 2))


def tray_handles(center, yaw):
    R = Rz(yaw); return [center + R @ Vector((sd * 0.24, 0.0, 0.0)) for sd in (1, -1)]


TRAY_H = 1.02         # tray height while walking


def lead_walk(t, start, yaw, t0, k=WALK_K, tray=True, cup=False):
    P = PL; R = Rz(yaw)
    d, hips = clip.sample((t - t0) * k)
    pos = start + R @ Vector((hips.x, hips.y, 0)) * RATIO
    pos.z = P.root_z + (hips.z - clip.hips_z) * RATIO
    P.from_clip({m: (R @ h, R @ tl) for m, (h, tl) in d.items()}, hips_pos=pos)
    L = lambda v: R @ Vector(v)
    if tray:
        c = Vector((pos.x, pos.y, 0)) + L((0, -0.42, 0)); c.z = TRAY_H + 0.008 * math.sin((t - t0) * k * 2 * math.pi / LOOP_T * 2)
        hs = tray_handles(c, yaw)
        for s, sd, hp in (('L', 1, hs[0]), ('R', -1, hs[1])):
            sh = P.head(f'upperarm01.{s}')
            P.ik_arm(s, hp + Vector((0, 0, -0.025)), sh + L((0.35 * sd, 0.25, -0.7))); P.aim(f'wrist.{s}', L((0.15 * sd, -0.9, 0.12))); P.grip(s, 0.55)
        look_at_bones(P, c + L((0, -1.8, -0.6)), 0.6)
        return pos, c
    if cup:
        sh = P.head('upperarm01.R'); tgt = Vector((pos.x, pos.y, 0)) + L((-0.2, -0.28, 1.0))
        P.ik_arm('R', tgt, sh + L((-0.4, 0.3, -0.6))); P.aim('wrist.R', L((-0.1, -0.6, 0.6))); P.grip('R', 0.75)
        return pos, tgt
    return pos, None


# key poses of the fall, as local bone directions (character faces -Y, +X = his left)
def ldir(*v): return Vector(v).normalized()


FALL = {
    # 0: foot starts to shoot forward, arms jerk up
    0: dict(pitch=-6, z=0.0, fwd=0.05, dirs={
        'upperleg01.R': ldir(-0.06, -0.5, -0.86), 'lowerleg01.R': ldir(-0.04, -0.55, -0.83), 'foot.R': ldir(0, -0.85, 0.2),
        'upperleg01.L': ldir(0.08, 0.1, -1), 'lowerleg01.L': ldir(0.05, 0.3, -0.95), 'foot.L': ldir(0, -1, -0.3),
        'upperarm01.L': ldir(0.45, -0.6, 0.0), 'lowerarm01.L': ldir(0.3, -0.75, 0.5), 'upperarm01.R': ldir(-0.45, -0.6, 0.0), 'lowerarm01.R': ldir(-0.3, -0.75, 0.5)}),
    # 1: airborne, body tipping back, right leg high, arms flung up
    1: dict(pitch=-32, z=-0.12, fwd=0.32, dirs={
        'upperleg01.R': ldir(-0.1, -0.88, -0.3), 'lowerleg01.R': ldir(-0.08, -0.92, 0.0), 'foot.R': ldir(0, -0.3, 0.95),
        'upperleg01.L': ldir(0.12, -0.35, -0.93), 'lowerleg01.L': ldir(0.06, 0.6, -0.8), 'foot.L': ldir(0, -0.9, -0.4),
        'upperarm01.L': ldir(0.6, -0.45, 0.65), 'lowerarm01.L': ldir(0.35, -0.5, 0.8), 'upperarm01.R': ldir(-0.6, -0.45, 0.65), 'lowerarm01.R': ldir(-0.35, -0.5, 0.8)}),
    # 2: butt hits the floor, hands go back to catch
    2: dict(pitch=-24, z=None, fwd=0.62, dirs={
        'upperleg01.R': ldir(-0.12, -0.95, 0.25), 'lowerleg01.R': ldir(-0.05, -0.9, -0.42), 'foot.R': ldir(0, -0.6, 0.8),
        'upperleg01.L': ldir(0.14, -0.9, 0.35), 'lowerleg01.L': ldir(0.06, -0.85, -0.5), 'foot.L': ldir(0, -0.5, 0.86),
        'upperarm01.L': ldir(0.35, 0.55, -0.75), 'lowerarm01.L': ldir(0.15, 0.35, -0.92), 'upperarm01.R': ldir(-0.35, 0.55, -0.75), 'lowerarm01.R': ldir(-0.15, 0.35, -0.92)}),
}
SIT_Z = 0.125           # hip joint height while sitting on the floor


def lead_fall(t):
    """slip at S['slip'] -> on the floor at S['butt'] -> settle"""
    P = PL; yaw = 0.0; R = Rz(yaw); L = lambda v: R @ Vector(v)
    t0 = S['slip']; t1 = t0 + 0.28; t2 = S['butt']; t3 = t2 + 0.35
    if t < t1: a, b, u = FALL[0], FALL[1], ease((t - t0) / (t1 - t0)) * 0.5
    elif t < t2: a, b, u = FALL[0], FALL[1], 0.5 + 0.5 * ease((t - t1) / (t2 - t1))
    else: a, b, u = FALL[1], FALL[2], ease((t - t2) / (t3 - t2))
    pitch = math.radians(lerp(a['pitch'], b['pitch'], u))
    fwd = lerp(a['fwd'], b['fwd'], u)
    # root height: standing -> airborne -> floor (gravity-like in the second half)
    stand_z = P.root_z
    if t < t2:
        x = (t - t0) / (t2 - t0); z = stand_z - (stand_z - SIT_Z) * (x ** 2.2) + 0.05 * math.sin(math.pi * x) * (1 - x)
    else:
        z = SIT_Z + 0.03 * math.exp(-(t - t2) * 9) * abs(math.sin((t - t2) * 22))       # small bounce
    pos = Vector((SLIP.x, SLIP.y - 0.2, 0)) + L((0, -fwd, 0)); pos.z = z
    rot = R @ Matrix.Rotation(pitch, 3, 'X')
    P.root(rot, pos)
    sp = math.radians(lerp(-4, -10, u))
    for i, bn in enumerate(['spine05', 'spine04', 'spine03', 'spine02', 'spine01']):
        P.aim(bn, rot @ Vector((0, -math.sin(sp + 0.06 * i), math.cos(sp + 0.06 * i))))
    for bn in set(a['dirs']) | set(b['dirs']):
        v = (a['dirs'].get(bn, b['dirs'].get(bn))).lerp(b['dirs'].get(bn, a['dirs'].get(bn)), u)
        w = R @ v
        for x in ([bn, bn.replace('01', '02')] if '01' in bn else [bn]): P.aim(x, w)
    P.grip('L', 0.2); P.grip('R', 0.2)
    P.aim('neck01', rot @ Vector((0, -0.3, 1))); P.aim('neck02', rot @ Vector((0, -0.45, 1))); P.aim('neck03', rot @ Vector((0, -0.5, 1)))
    P.aim('head', rot @ Vector((0, -0.6, 1)))
    if t >= t2 - 0.05:      # hands planted behind him on the floor
        for s, sd in (('L', 1), ('R', -1)):
            hp = Vector((pos.x, pos.y, 0)) + L((0.26 * sd, 0.2, 0)); hp.z = 0.065
            sh = P.head(f'upperarm01.{s}'); k = ease((t - (t2 - 0.05)) / 0.2)
            cur = P.tail(f'lowerarm02.{s}')
            P.ik_arm(s, cur.lerp(hp, k), sh + L((0.6 * sd, 0.1, 0.2))); P.aim(f'wrist.{s}', L((0.25 * sd, 0.95, -0.28))); P.grip(s, 0.1)
    return pos


def floor_sit(t, look=None, look_amt=1.0, knees=0.0, lean_back=20.0):
    """sitting on the floor after the fall; knees 0 = legs out, 1 = knees up (feet near the butt)"""
    P = PL; R = Rz(0.0); L = lambda v: R @ Vector(v)
    pos = Vector((SLIP.x, SLIP.y - 0.2, 0)) + L((0, -FALL[2]['fwd'], 0)); pos.z = SIT_Z
    br = math.sin(t * 2 * math.pi / 2.6) * 0.004
    rot = R @ Matrix.Rotation(math.radians(-lean_back), 3, 'X')
    P.root(rot, pos + Vector((0, 0, br)))
    for i, bn in enumerate(['spine05', 'spine04', 'spine03', 'spine02', 'spine01']):
        a = math.radians(-lean_back * 0.6 + 6 * i); P.aim(bn, L((0, -math.sin(a), math.cos(a))))
    P.aim('neck01', L((0, -0.2, 1))); P.aim('neck02', L((0, -0.2, 1))); P.aim('neck03', L((0, -0.15, 1))); P.aim('head', L((0, -0.25, 1)))
    for s, sd in (('L', 1), ('R', -1)):
        hj = P.head(f'upperleg01.{s}')
        far = Vector((pos.x, pos.y, 0)) + L((0.17 * sd, -0.86, 0)); near = Vector((pos.x, pos.y, 0)) + L((0.16 * sd, -0.42, 0))
        ft = far.lerp(near, knees); ft.z = 0.07 + 0.02 * (1 - knees)
        P.ik_leg(s, ft, hj + L((0.1 * sd, -0.6, 1.0)))
        P.aim(f'foot.{s}', L((0.05 * sd, -0.55 + 0.4 * knees, 0.8 - 1.1 * knees)))
        hp = Vector((pos.x, pos.y, 0)) + L((0.27 * sd, 0.22, 0)); hp.z = 0.065
        sh = P.head(f'upperarm01.{s}'); P.ik_arm(s, hp, sh + L((0.7 * sd, 0.2, 0.1))); P.aim(f'wrist.{s}', L((0.25 * sd, 0.95, -0.28))); P.grip(s, 0.1)
    if look is not None: look_at_bones(P, look, look_amt)
    return pos


def lead_getup(t):
    """t from S['getup'] to S['stand']: knees up -> lean forward over feet, one hand on knee -> stand"""
    P = PL; R = Rz(0.0); L = lambda v: R @ Vector(v)
    g0 = S['getup']; g1 = g0 + 0.6; g2 = g1 + 0.7; g3 = S['stand']
    base = Vector((SLIP.x, SLIP.y - 0.2, 0)) + L((0, -FALL[2]['fwd'], 0))
    feet = {s: base + L((0.16 * sd, -0.42, 0)) for s, sd in (('L', 1), ('R', -1))}
    if t < g1:
        return floor_sit(t, look=base + L((0, -1.2, 0.1)), knees=ease((t - g0) / (g1 - g0)), lean_back=20 - 8 * ease((t - g0) / (g1 - g0)))
    # root travels from the floor over the feet and up
    u = ease((t - g1) / (g3 - g1))
    start = base + Vector((0, 0, SIT_Z)); mid = base + L((0, -0.36, 0)) + Vector((0, 0, 0.46)); end = base + L((0, -0.40, 0)) + Vector((0, 0, P.root_z))
    if u < 0.5: pos = start.lerp(mid, ease(u / 0.5))
    else: pos = mid.lerp(end, ease((u - 0.5) / 0.5))
    lean = lerp(-8, 42, ease(u / 0.45)) if u < 0.45 else lerp(42, 3, ease((u - 0.45) / 0.55))
    P.root(R, pos)
    for i, bn in enumerate(['spine05', 'spine04', 'spine03', 'spine02', 'spine01']):
        a = math.radians(lean * (0.5 + 0.14 * i)); P.aim(bn, L((0, -math.sin(a), math.cos(a))))
    P.aim('neck01', L((0, -0.1, 1))); P.aim('neck02', L((0, -0.05, 1))); P.aim('neck03', L((0, 0.0, 1))); P.aim('head', L((0, -0.2 + 0.15 * u, 1)))
    for s, sd in (('L', 1), ('R', -1)):
        hj = P.head(f'upperleg01.{s}'); ft = feet[s].copy(); ft.z = 0.085
        P.ik_leg(s, ft, hj + L((0.12 * sd, -1.0, 0.3)))
        P.aim(f'foot.{s}', L((0.06 * sd, -1, -0.3)))
        sh = P.head(f'upperarm01.{s}')
        if u < 0.45:     # push off the floor behind, then hands to knees
            hp = base + L((0.27 * sd, 0.22, 0)); hp.z = 0.065
            knee = P.tail(f'upperleg02.{s}') + L((0, -0.05, 0.06))
            k = ease(u / 0.45); P.ik_arm(s, hp.lerp(knee, k), sh + L((0.6 * sd, 0.2, -0.2))); P.aim(f'wrist.{s}', L((0.25 * sd, 0.95, -0.28)).lerp(L((0.1 * sd, -0.6, -0.8)), k)); P.grip(s, 0.3)
        else:
            knee = P.tail(f'upperleg02.{s}') + L((0, -0.06, 0.07)); hang = Vector((P.head(f'upperleg01.{s}').x, P.head(f'upperleg01.{s}').y, 0)) + L((0.08 * sd, -0.08, P.root_z - 0.12))
            k = ease((u - 0.45) / 0.55); P.ik_arm(s, knee.lerp(hang, k), sh + L((0.5 * sd, 0.4, -0.5))); P.grip(s, 0.3)
    look_at_bones(P, base + L((0, -2.5, 1.0 + 0.5 * u)), 0.5)
    return pos


STAND_POS = Vector((SLIP.x, SLIP.y - 0.2, 0)) + Vector((0, -FALL[2]['fwd'] - 0.40, 0))


def lead_after(t):
    """standing up: dusts off his jeans, smiles; at walk2 he walks back to the counter"""
    P = PL; yaw = 0.0; R = Rz(yaw); L = lambda v: R @ Vector(v)
    if t < S['walk2']:
        arms = None
        d0 = S['stand'] + 0.15
        if d0 <= t < d0 + 0.9:          # two quick brushes on the jeans
            ph = (t - d0) / 0.9; s = 'R' if ph < 0.5 else 'L'; sd = -1 if s == 'R' else 1
            q = (ph % 0.5) / 0.5; y = lerp(-0.08, 0.06, math.sin(q * math.pi))
            hip = STAND_POS + Vector((0, 0, P.root_z))
            arms = lambda P, L, s=s, sd=sd, q=q, hip=hip: {s: (hip + L((0.16 * sd, -0.13, -0.2 - 0.12 * q)), P.head(f'upperarm01.{s}') + L((0.4 * sd, 0.3, -0.5)), 0.2)}
        stand_pose(P, STAND_POS, yaw, t, lean=6 if t < d0 + 1 else 1, arms=arms)
        lk = STAND_POS + L((0, -2.5, 1.55)) if t > S['smile'] - 0.3 else STAND_POS + L((0.6, -1.2, 0.2))
        look_at_bones(P, lk, 0.8)
        return STAND_POS
    # walks back to the counter (he turned during the cut), stops there and takes the new cup
    if t < T_ARR: return lead_walk(t, W2_START, math.pi, S['walk2'], k=0.95, tray=False)[0]
    R2 = Rz(math.pi); L2 = lambda v: R2 @ Vector(v)
    take = ramp(t, S['cup'] + 0.05, S['cup'] + 0.45); lift = ramp(t, S['cup'] + 0.6, S['cup'] + 1.2)
    def arms(P, L, take=take, lift=lift):
        sh = P.head('upperarm01.R'); rest = sh + L((-0.12, 0.02, -0.55)); cup = NEWCUP_END + Vector((0.0, -0.06, 0.06))
        hold = sh + L((-0.05, -0.32, -0.28))
        tg = rest.lerp(cup, take) if lift <= 0 else cup.lerp(hold, lift)
        return {'R': (tg, sh + L((-0.5, 0.3, -0.5)), 0.75 * max(take, lift))}
    stand_pose(P, COUNTER_POS, math.pi, t, lean=4, arms=arms, look=NEWCUP_END + Vector((0, 0, 0.05)) if t < S['cup'] + 1.3 else BARISTA_HEAD, look_amt=0.8)
    return COUNTER_POS


W2_START = STAND_POS.copy()
COUNTER_POS = Vector((0.85, 4.28, 0))
W2_DIST = (COUNTER_POS - W2_START).length
T_ARR = S['walk2'] + W2_DIST / (SPEED * 0.95)
NEWCUP_END = Vector((0.6, cafe.RY1 - 1.27, 1.1))
BARISTA_HEAD = Vector((-0.6, cafe.RY1 - 0.4, 1.62))
print('arrive at counter', round(T_ARR, 2))

# ------------------------------------------------------------------ the bake
for k in H:
    for o in H[k]['meshes']: o.hide_viewport = True
TARGET_HEAD = lambda: PL.head('head')
prev_vis = {}


def vis(ob, f, v):
    if prev_vis.get(ob.name) != v:
        for o in [ob] + list(ob.children_recursive):
            o.hide_render = not v; o.hide_viewport = not v
            o.keyframe_insert('hide_render', frame=f); o.keyframe_insert('hide_viewport', frame=f)
        prev_vis[ob.name] = v


def key_obj(ob, f, loc=None, rot=None, scl=None):
    if loc is not None: ob.location = loc; ob.keyframe_insert('location', frame=f)
    if rot is not None: ob.rotation_euler = rot; ob.keyframe_insert('rotation_euler', frame=f)
    if scl is not None: ob.scale = scl; ob.keyframe_insert('scale', frame=f)


def glance(t, windows, ramp_t=0.35):
    """0..1 amount of looking at the lead for a list of (start, end) story times"""
    a = 0.0
    for s0, s1 in windows: a = max(a, ramp(t, s0, s0 + ramp_t) * (1 - ramp(t, s1, s1 + ramp_t)))
    return a


STARE = (S['stare'], S['truth'] - 0.1)
GL = {   # who looks at him and when (story time)
    'girl': [(S['crash'] + 0.05, S['crash'] + 2.1), STARE, (19.95, 20.9), (31.3, 33.4)],
    'guy': [(S['crash'] + 0.25, S['crash'] + 1.6), STARE, (31.6, 33.6)],
    'kid': [(S['crash'] + 0.15, S['crash'] + 1.9), STARE, (32.0, 33.8)],
    'barista': [(S['crash'] + 0.1, S['crash'] + 2.6), STARE],
    'p1a': [(S['crash'] + 0.2, S['crash'] + 1.5), STARE], 'p1b': [(S['crash'] + 0.3, S['crash'] + 1.4), STARE],
    'single': [(S['crash'] + 0.4, S['crash'] + 1.8), STARE], 'p2a': [(S['crash'] + 0.2, S['crash'] + 1.6), STARE], 'p2b': [STARE],
}

# launch of the tray things (story time)
T_REL = S['slip'] + 0.16
_launch = {}


FEET = {}
def bake_frame(f):
    t = (f - 1) / FPS; s = story(t)
    # ---------------- lead
    PL.reset()
    if s < W1_T0:
        stand_pose(PL, W1_START, 0.0, s, arms=None)
        cpos = W1_START + Vector((0, -0.42, TRAY_H)); hs = tray_handles(cpos, 0.0)
        for sd_, side, hp in ((1, 'L', hs[0]), (-1, 'R', hs[1])):
            PL.ik_arm(side, hp + Vector((0, 0, -0.025)), PL.head(f'upperarm01.{side}') + Vector((0.35 * sd_, 0.25, -0.7))); PL.grip(side, 0.55)
        tray_c = cpos
    elif s < S['slip']:
        _, tray_c = lead_walk(s, W1_START, 0.0, W1_T0)
    elif s < S['butt'] + 0.4:
        lead_fall(s); tray_c = None
    elif s < S['getup']:
        lk = None; amt = 0.0
        if s < S['stare']: lk = Vector((SLIP.x + 0.2, -1.7, 0.0)); amt = 0.8          # looks at the mess
        elif s < S['truth']:                                                          # nervous look around
            ph = (s - S['stare']) / (S['truth'] - S['stare'])
            lk = Vector((lerp(-2.5, 3.5, 0.5 + 0.5 * math.sin(ph * 5.5)), lerp(-1, 2, ph), 0.9)); amt = 0.9
        else: lk = Vector((SLIP.x, -2.0, 0.2)); amt = 0.5
        floor_sit(s, look=lk, look_amt=amt)
        tray_c = None
    elif s < S['stand']:
        lead_getup(s); tray_c = None
    else:
        lead_after(s); tray_c = None
    floor_guard(PL)
    PL.key(f)
    bpy.context.view_layer.update(); FEET[f] = [round(PL.head(b).z, 4) for b in ('foot.L', 'foot.R', 'toe1-1.L', 'toe1-1.R')] + [round(s, 3)]
    for bn in ('eye.L', 'eye.R', 'jaw'):
        pb = LD['rig'].pose.bones[bn]; pb.keyframe_insert('rotation_quaternion', frame=f)
    # lead face
    shock = ramp(s, S['slip'], S['slip'] + 0.12) * (1 - ramp(s, S['crash'] + 1.2, S['crash'] + 2.0))
    nerv = ramp(s, S['stare'], S['stare'] + 0.4) * (1 - ramp(s, S['truth'], S['truth'] + 0.5))
    smile = ramp(s, S['smile'], S['smile'] + 0.5) * 0.85 + (ramp(s, S['cup'] + 0.2, S['cup'] + 0.6) * 0.25)
    bl = blink(s, 1) * (1 - shock)
    face('lead', f, mouth_open=0.55 * shock, eyebrows_left_up=0.8 * shock + 0.4 * nerv, eyebrows_right_up=0.8 * shock + 0.4 * nerv,
         eye_left_opened_up=0.7 * shock + 0.3 * nerv, eye_right_opened_up=0.7 * shock + 0.3 * nerv, mouth_corner_puller=min(1, smile),
         eye_left_closure=bl, eye_right_closure=bl, eyebrows_left_inner_up=0.5 * nerv, eyebrows_right_inner_up=0.5 * nerv, mouth_compression=0.4 * nerv)
    # ---------------- tray things
    if s < S['slip'] + 0.16:
        if tray_c is None:
            hs_ = [PL.tail('wrist.L'), PL.tail('wrist.R')]; tray_c = (hs_[0] + hs_[1]) / 2 + Vector((0, 0, 0.03))
        key_obj(TRAY, f, loc=tray_c, rot=Euler((0, 0, 0)))
        key_obj(MUG, f, loc=tray_c + Vector((-0.1, 0.02, 0.012)), rot=Euler((0, 0, 0.4)))
        key_obj(PLATE, f, loc=tray_c + Vector((0.11, 0.0, 0.016)), rot=Euler((0, 0, 0)))
        key_obj(CROI, f, loc=tray_c + Vector((0.11, 0.0, 0.026)), rot=Euler((0, 0, 0.5)))
        _launch['c'] = tray_c.copy()
        vis(SPL, f, False); vis(PUD, f, False)
        for sh in SHARDS: vis(sh, f, False)
    else:
        c0 = _launch.get('c', Vector((SLIP.x, SLIP.y - 0.45, TRAY_H)))
        things = [  # obj, offset on tray, velocity, spin (rad/s xyz), rest height, final rot
            (TRAY, Vector((0, 0, 0)), Vector((0.15, -1.45, 2.1)), Vector((5.5, 1.2, 0.5)), 0.012, None),
            (MUG, Vector((-0.1, 0.02, 0.012)), Vector((-0.35, -1.9, 2.6)), Vector((7.5, -3.0, 1.0)), 0.042, (math.pi / 2, 0, 1.2)),
            (PLATE, Vector((0.11, 0, 0.016)), Vector((0.55, -1.6, 2.9)), Vector((-4.0, 6.0, 0.0)), 0.007, None),
            (CROI, Vector((0.11, 0, 0.026)), Vector((0.85, -1.7, 3.3)), Vector((3.0, 8.0, 2.0)), 0.03, None),
        ]
        for ob, off, v0, spin, rz, frot in things:
            p0 = c0 + off; dt = s - T_REL
            p, landed = ballistic(p0, v0, T_REL, s, rz, bounce=0.18 if ob is not PLATE else 0.0, fric=0.35)
            tcn = tc_of(p0, v0, rz)
            if ob is TRAY:     # lands upside down
                if dt < tcn: rot = Euler((spin.x * dt, spin.y * dt, spin.z * dt))
                else: rot = Euler((math.pi, 0.25, 0.6))
            elif ob is MUG:    # lands on its side and rolls a bit
                if dt < tcn: rot = Euler((spin.x * dt, spin.y * dt, spin.z * dt))
                else:
                    roll = 2.0 * (1 - math.exp(-(dt - tcn) * 3)); rot = Euler((math.pi / 2, roll, 1.2))
            else:
                rot = Euler((spin.x * min(dt, tcn), spin.y * min(dt, tcn), spin.z * min(dt, tcn))) if dt < tcn else (Euler((0, 0, 1.0)) if ob is PLATE else Euler((0, 0, 2.2)))
            key_obj(ob, f, loc=p, rot=rot)
            if ob is PLATE:
                broke = dt >= tcn
                vis(PLATE, f, not broke)
                for i, sh in enumerate(SHARDS):
                    vis(sh, f, broke)
                    if broke:
                        rr_ = random.Random(i * 13); pc = p0 + v0 * tcn + Vector((0, 0, -0.5 * G * tcn * tcn)); pc.z = 0.007
                        a = 2 * math.pi * (i + 0.5) / 7; dv = Vector((math.cos(a), math.sin(a), 0)) * rr_.uniform(0.6, 1.3) + Vector((v0.x, v0.y, 0)) * 0.25
                        q, _ = ballistic(pc + Vector((0, 0, 0.01)), dv + Vector((0, 0, rr_.uniform(0.6, 1.2))), 0, dt - tcn, 0.007, bounce=0.1, fric=0.4)
                        key_obj(sh, f, loc=q, rot=Euler((0, 0, rr_.uniform(0, 6) + 3 * min(dt - tcn, 0.4))))
        # coffee: drops leave the mug during flight, splash on the floor; puddle grows
        mug_p0 = c0 + Vector((-0.1, 0.02, 0.1)); vm = Vector((-0.35, -1.9, 2.6)); tcm = tc_of(mug_p0, vm, 0.042)
        dt = s - T_REL; vis(SPL, f, dt < tcm + 0.9)
        for i, el in enumerate(DROPS):
            rr_ = random.Random(100 + i); te = rr_.uniform(0.0, 0.25)      # time the drop leaves the mug
            if dt < te: el.radius = 0.0; continue
            pm, _ = ballistic(mug_p0, vm, 0, te, 0.042)
            v = vm * rr_.uniform(0.7, 1.05) + Vector((rr_.uniform(-0.5, 0.5), rr_.uniform(-0.4, 0.4), rr_.uniform(-0.6, 0.3)))
            q, landed = ballistic(pm, v, te, dt, 0.004, bounce=0.0, fric=0.15)
            el.co = q; el.radius = (rr_.uniform(0.012, 0.03) if i > 6 else 0.045) * (0.35 if landed else 1.0)
            el.keyframe_insert('co', frame=f); el.keyframe_insert('radius', frame=f)
        pud_c = mug_p0 + vm * tcm + Vector((0, 0, -0.5 * G * tcm * tcm)); pud_c.z = 0.0015
        g = ease((dt - tcm) / 1.4) if dt > tcm else 0.0
        vis(PUD, f, dt > tcm)
        key_obj(PUD, f, loc=pud_c + Vector((-0.05, -0.12, 0)), scl=(0.05 + 0.38 * g, 0.05 + 0.3 * g, 1))
    # new cup at the end: barista slides it, lead picks it up
    if s < S['cup'] - 1.2: vis(NEWCUP, f, False)
    else:
        vis(NEWCUP, f, True)
        c_start = Vector((-0.2, cafe.RY1 - 1.0, 1.1)); c_end = NEWCUP_END
        if s < S['cup'] + 0.45: key_obj(NEWCUP, f, loc=c_start.lerp(c_end, ease((s - (S['cup'] - 1.0)) / 1.0)), rot=Euler((0, 0, 0.3)))
        else:
            hp = PL.tail('wrist.R'); hb = PL.head('wrist.R'); fw = (hp - hb).normalized()
            key_obj(NEWCUP, f, loc=hp + fw * 0.03 + Vector((0.0, 0.0, -0.075)), rot=Euler((0, 0, 0.3)))
    # ---------------- seated people
    head_lead = PL.head('head')
    for k in [x for x in ('girl', 'guy', 'kid', 'p1a', 'p1b', 'single', 'p2a', 'p2b') if x in H]:
        P = H[k]['P']; P.reset(); root, yaw, cp = CH[k]; R = Rz(yaw); L = lambda v, R=R: R @ Vector(v)
        g = glance(s, GL.get(k, []))
        arms = None; look = None; amt = 1.0
        if k == 'girl':      # typing; rubs her forehead when she thinks about the interview
            kb = LAP.location + Vector((0, 0, 0.012))
            ty = math.sin(s * 23) * 0.006
            worry = ramp(s, 21.9, 22.4) * (1 - ramp(s, 23.4, 23.9))
            def arms(P, L, kb=kb, ty=ty, worry=worry):
                kd = L((0, -1, -0.35))
                a = {'L': (kb + L((0.08, 0.02 + ty, 0.01)), P.head('upperarm01.L') + L((0.5, 0.3, -0.6)), 0.3, kd),
                     'R': (kb + L((-0.08, 0.02 - ty, 0.01)), P.head('upperarm01.R') + L((-0.5, 0.3, -0.6)), 0.3, kd)}
                if worry > 0:
                    fh = P.head('head') + L((-0.02, -0.1, 0.12)); hdir = L((0.35, 0.2, 1.0))
                    a['R'] = (a['R'][0].lerp(fh, worry), P.head('upperarm01.R') + L((-0.5, 0.0, -0.6)), 0.3, kd.lerp(hdir, worry))
                return a
            look = kb + L((0, 0.15, 0.18)); amt = 1.0
            seat_pose(k, s, arms=arms, lean=14, look=look, look_amt=amt)
        elif k == 'guy':     # phone in the right hand, stressed; rubs his neck at the bill
            worry = ramp(s, 25.0, 25.4) * (1 - ramp(s, 26.4, 26.8))
            _ph = {}
            def arms(P, L, worry=worry, _ph=_ph):
                php = P.head('upperarm01.R') + L((0.1, -0.36, -0.1)); _ph['p'] = php
                a = {'R': (php, P.head('upperarm01.R') + L((-0.5, 0.2, -0.6)), 0.75)}
                if worry > 0:
                    chin = P.head('head') + L((0.0, -0.12, -0.03)); rest = P.head('upperarm01.L') + L((0.1, -0.3, -0.45))   # knuckles under his chin, elbow on the table
                    a['L'] = (rest.lerp(chin, worry), P.head('upperarm01.L') + L((0.25, -0.35, -0.8)), 0.75, L((0.0, -0.2, -1.0)).lerp(L((-0.45, -0.25, 0.85)), worry))
                return a
            seat_pose(k, s, arms=arms, lean=16, look=lambda P, L: P.head('upperarm01.R') + L((0.1, -0.36, -0.08)))
            in_hand(PH_GUY, f, P, 'R', P.head('head') + L((0, -0.3, 0.0)))
        elif k == 'kid':     # selfie camera in the left hand at face height, right hand fixes his hair
            fix = ramp(s, 28.3, 28.6) * (1 - ramp(s, 30.6, 31.0))
            _ph = {}
            def arms(P, L, fix=fix, s=s, _ph=_ph):
                php = P.head('upperarm01.L') + L((0.1, -0.42, 0.06)); _ph['p'] = php
                a = {'L': (php, P.head('upperarm01.L') + L((0.5, 0.2, -0.7)), 0.7)}
                if fix > 0:
                    rest = P.head('upperarm01.R') + L((-0.1, -0.3, -0.45))
                    hr = P.tail('head') + L((-0.035, 0.035 + 0.03 * math.sin(s * 7), -0.005))     # fingertips run back over the top of his hair
                    a['R'] = (rest.lerp(hr, fix), P.head('upperarm01.R') + L((-0.7, 0.3, 0.1)), 0.15, L((0.0, 0.1, -1.0)).lerp(L((0.1, 0.85, -0.5)), fix))
                return a
            seat_pose(k, s, arms=arms, lean=6, look=lambda P, L: P.head('upperarm01.L') + L((0.1, -0.42, 0.06)))
            in_hand(PH_KID, f, P, 'L', P.head('head') + L((0, -0.12, 0.08)))
        else:               # extras: chat with their partner / sip coffee
            other = {'p1a': 'p1b', 'p1b': 'p1a', 'p2a': 'p2b', 'p2b': 'p2a'}.get(k)
            look = (CH[other][2] + Vector((0, 0, 1.2))) if other else (TBL[k if k in TBL else 'single'] + Vector((0, 0, 0.0)))
            if k == 'single': look = TBL['single'] + Vector((0.1, 0, 0.05))
            tb = TBL[{'p1a': 'pair1', 'p1b': 'pair1', 'p2a': 'pair2', 'p2b': 'pair2'}.get(k, 'single')]
            arms = lambda P, L, tb=tb: {'R': (tb + L((-0.12, 0.31, 0.05)), P.head('upperarm01.R') + L((-0.5, 0.3, -0.6)), 0.6)}
            seat_pose(k, s, arms=arms, lean=10, look=look, feet_fwd=0.42)
        if g > 0: look_at_bones(P, head_lead, g)
        P.key(f)
        for bn in ('eye.L', 'eye.R'): H[k]['rig'].pose.bones[bn].keyframe_insert('rotation_quaternion', frame=f)
        if k in ('girl', 'guy', 'kid'):
            bl = blink(s, hash(k) % 97)
            st = ramp(s, S['stare'], S['stare'] + 0.3) * (1 - ramp(s, S['truth'], S['truth'] + 0.4))
            wor = (ramp(s, 21.9, 22.4) * (1 - ramp(s, 23.4, 23.9))) if k == 'girl' else ((ramp(s, 24.4, 24.9) * (1 - ramp(s, 26.4, 26.8))) if k == 'guy' else 0)
            sm = (ramp(s, 29.3, 29.8) * (1 - ramp(s, 30.6, 31.0)) * 0.6) if k == 'kid' else 0
            face(k, f, eye_left_closure=bl, eye_right_closure=bl, eyebrows_left_up=0.5 * st, eyebrows_right_up=0.5 * st,
                 eyebrows_left_inner_up=0.7 * wor, eyebrows_right_inner_up=0.7 * wor, mouth_compression=0.5 * wor, mouth_corner_puller=sm)
    # ---------------- barista (behind the counter)
    if 'barista' in H:
        P = H['barista']['P']; P.reset(); bpos = Vector((-0.6, cafe.RY1 - 0.35, 0)); byaw = 0.0
        arms = None
        if S['cup'] - 1.4 <= s < S['cup'] + 0.3:        # slides the new cup across the counter
            cpp = NEWCUP.location.copy() if s >= S['cup'] - 1.2 else Vector((-0.2, cafe.RY1 - 1.0, 1.1))
            arms = lambda P, L, cpp=cpp: {'R': (cpp + Vector((0.0, 0.06, 0.07)), P.head('upperarm01.R') + Vector((-0.5, 0.3, -0.5)), 0.6)}
        else:
            arms = lambda P, L: {'L': (Vector((-1.4, cafe.RY1 - 0.95, 1.19)), P.head('upperarm01.L') + Vector((0.5, 0.3, -0.5)), 0.5),
                                 'R': (Vector((-1.0, cafe.RY1 - 0.95, 1.18)), P.head('upperarm01.R') + Vector((-0.5, 0.3, -0.5)), 0.5)}
        stand_pose(P, bpos, byaw, s, lean=10, arms=arms, look=Vector((-1.2, cafe.RY1 - 1.0, 1.1)), look_amt=0.7)
        g = glance(s, GL['barista'])
        if s > S['cup'] - 2.0: g = max(g, ramp(s, S['cup'] - 2.0, S['cup'] - 1.6))
        if g > 0: look_at_bones(P, head_lead, g)
        P.key(f); [P.rig.pose.bones[bn].keyframe_insert('rotation_quaternion', frame=f) for bn in ('eye.L', 'eye.R')]
        bl = blink(s, 55); sm = ramp(s, S['cup'] - 1.0, S['cup'] - 0.5) * 0.8
        face('barista', f, eye_left_closure=bl, eye_right_closure=bl, mouth_corner_puller=sm)
    # ---------------- lights: imagined spotlight
    dim = max(ramp(s, S['stare'], S['stare'] + 0.35) * (1 - ramp(s, S['truth'], S['truth'] + 0.4)),
              ramp(s, S['spot2'], S['spot2'] + 0.35) * (1 - ramp(s, S['spot2e'], S['spot2e'] + 0.4)))
    for F in FILL: F.data.energy = 420 * (1 - 0.82 * dim); F.data.keyframe_insert('energy', frame=f)
    WIN.data.energy = 3500 * (1 - 0.8 * dim); WIN.data.keyframe_insert('energy', frame=f)
    for Lm in LAMPS: Lm.data.energy = 90 * (1 - 0.7 * dim); Lm.data.keyframe_insert('energy', frame=f)
    WBG.inputs[1].default_value = 0.5 * (1 - 0.8 * dim); WBG.inputs[1].keyframe_insert('default_value', frame=f)
    SPOT.data.energy = 2600 * dim; SPOT.data.keyframe_insert('energy', frame=f)
    BEAMK.inputs[1].default_value = 0.22 * dim; BEAMK.inputs[1].keyframe_insert('default_value', frame=f)
    vis(BEAM, f, dim > 0.01)


bpy.context.view_layer.update()
for k in H:
    bpy.context.view_layer.objects.active = H[k]['rig']
bpy.ops.object.mode_set(mode='POSE')
FR = [int(x) for x in os.environ['FRAMES'].split(',')] if os.environ.get('FRAMES') else range(1, NF + 1)
_t0 = time.time()
for f in FR:
    bake_frame(f)
    if f % 24 == 0: print('baked', f, '/', NF, round(time.time() - _t0, 1), flush=True)
bpy.ops.object.mode_set(mode='OBJECT')
if not os.environ.get('FRAMES'): json.dump(FEET, open(f'{ROOT}/work/feet.json', 'w'))
for k in H:
    for o in H[k]['meshes']: o.hide_viewport = False
# linear interpolation everywhere (baked per frame)
for a in bpy.data.actions:
    for fc in a.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
for ob in bpy.data.objects:
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            if fc.data_path in ('hide_render', 'hide_viewport'):
                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

# ------------------------------------------------------------------ cameras
exec(open(os.path.join(HERE, 'shots.py')).read())

cafe.render_setup('CYCLES', 48, 100)
sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.4
if argv and argv[0] == 'test':
    od = argv[1]; os.makedirs(od, exist_ok=True)
    sc.render.resolution_percentage = int(argv[2]); sc.cycles.samples = int(argv[3])
    for f in FR:
        sc.frame_set(f)
        print('DBG', f, sc.camera.name, tuple(round(x, 2) for x in sc.camera.location), 'lead', tuple(round(x, 2) for x in LD['rig'].pose.bones['root'].head),
              'tray', tuple(round(x, 2) for x in TRAY.location), 'mug', tuple(round(x, 2) for x in MUG.location), flush=True)
        if os.environ.get('NORENDER'): continue
        sc.render.filepath = os.path.join(od, f't_{f:04d}.png'); bpy.ops.render.render(write_still=True)
if argv and argv[0] == 'build':
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(argv[1]), compress=True)
print('ANIM_DONE')
