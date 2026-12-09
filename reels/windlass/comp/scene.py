"""Windlass reel key still: tractor stuck in wet mud, rope to a tree, farmer walking a bar around a post.
usage: blender -b --python scene.py -- OUT.png [samples]   env: PCT, SHOT"""
import bpy, sys, os, math, random, addon_utils
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '../../../tools3d'))
import tractor_example as tractor
argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[0]; SAMPLES = int(argv[1]) if len(argv) > 1 else 64
PH = '/home/user/engineering-failures-studio/.toolchain/ph'
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = int(os.environ.get('PCT', 100))
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
random.seed(7)
# ---------- sky: overcast farmland ----------
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = math.radians(float(os.environ.get('SKYROT', 60)))
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(f'{PH}/hdri/farmland_overcast_4k.hdr')
bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = 1.0; o = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], o.inputs[0])


# ---------- wet mud ground ----------
def wet_mud(name, folder, scale, disp):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; out = t.nodes['Material Output']
    tc = t.nodes.new('ShaderNodeTexCoord'); mpn = t.nodes.new('ShaderNodeMapping'); mpn.inputs['Scale'].default_value = (scale,) * 3; t.links.new(tc.outputs['UV'], mpn.inputs[0])
    def img(fn, cs):
        n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(f'{folder}/{fn}'); n.image.colorspace_settings.name = cs; t.links.new(mpn.outputs[0], n.inputs[0]); return n
    dif = img('Diffuse.jpg', 'sRGB'); rou = img('Rough.jpg', 'Non-Color'); dsp = img('Displacement.png', 'Non-Color')
    # puddles where the height map is low (plus a large noise so they come in patches)
    nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.35; nz.inputs['Detail'].default_value = 3; t.links.new(tc.outputs['Object'], nz.inputs[0])
    sub = t.nodes.new('ShaderNodeMath'); sub.operation = 'SUBTRACT'; t.links.new(nz.outputs[0], sub.inputs[0]); t.links.new(dsp.outputs[0], sub.inputs[1])
    ramp = t.nodes.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].position = 0.24; ramp.color_ramp.elements[1].position = 0.28; t.links.new(sub.outputs[0], ramp.inputs[0])
    dark = t.nodes.new('ShaderNodeMix'); dark.data_type = 'RGBA'; dark.blend_type = 'MULTIPLY'; dark.inputs['Factor'].default_value = 1
    t.links.new(dif.outputs[0], dark.inputs[6]); dark.inputs[7].default_value = (0.62, 0.42, 0.26, 1)          # everything a bit wet/dark
    col = t.nodes.new('ShaderNodeMix'); col.data_type = 'RGBA'; t.links.new(ramp.outputs[0], col.inputs['Factor'])
    t.links.new(dark.outputs[2], col.inputs[6]); col.inputs[7].default_value = (0.05, 0.04, 0.03, 1)
    t.links.new(col.outputs[2], b.inputs['Base Color'])
    rr = t.nodes.new('ShaderNodeMapRange'); rr.inputs[3].default_value = 0.3; rr.inputs[4].default_value = 0.8; t.links.new(rou.outputs[0], rr.inputs[0])
    rm = t.nodes.new('ShaderNodeMix'); rm.data_type = 'FLOAT'; t.links.new(ramp.outputs[0], rm.inputs['Factor']); t.links.new(rr.outputs[0], rm.inputs[2]); rm.inputs[3].default_value = 0.02
    t.links.new(rm.outputs[0], b.inputs['Roughness'])
    nm = t.nodes.new('ShaderNodeNormalMap'); t.links.new(img('nor_gl.jpg', 'Non-Color').outputs[0], nm.inputs[1])
    nmix = t.nodes.new('ShaderNodeMix'); nmix.data_type = 'VECTOR'; t.links.new(ramp.outputs[0], nmix.inputs['Factor'])
    t.links.new(nm.outputs[0], nmix.inputs[4]); t.links.new(tc.outputs['Normal'], nmix.inputs[5]); t.links.new(nmix.outputs[1], b.inputs['Normal'])
    dn = t.nodes.new('ShaderNodeDisplacement'); dn.inputs['Scale'].default_value = disp; t.links.new(dsp.outputs[0], dn.inputs['Height']); t.links.new(dn.outputs[0], out.inputs['Displacement'])
    m.displacement_method = 'BOTH'; return m


MUD = wet_mud('mud', f'{PH}/tex/brown_mud_02', 7.0, 0.07)
bpy.ops.mesh.primitive_plane_add(size=24, location=(0, 6, 0)); ground = bpy.context.object
sub = ground.modifiers.new('sub', 'SUBSURF'); sub.subdivision_type = 'SIMPLE'; sub.levels = sub.render_levels = 7
ground.data.materials.append(MUD)
bpy.ops.mesh.primitive_plane_add(size=120, location=(0, 6, -0.04)); far = bpy.context.object
far.data.materials.append(wet_mud('field', f'{PH}/tex/brown_mud_leaves_01', 30.0, 0.0))


def gltf(name, loc, rot=0, s=1.0):
    bpy.ops.import_scene.gltf(filepath=f'{PH}/models/{name}/{name}.gltf'); objs = bpy.context.selected_objects
    root = bpy.data.objects.new(name + '_root', None); sc.collection.objects.link(root)
    for ob in objs:
        if ob.parent is None: ob.parent = root
    root.location = loc; root.rotation_euler[2] = math.radians(rot); root.scale = (s, s, s); return root


# ---------- the man (MakeHuman, CC0) ----------
info = HumanService._create_default_human_info_dict()
info['phenotype'].update(gender=1.0, age=0.68, muscle=0.85, weight=0.6, height=0.6, proportions=0.5, race=dict(asian=0.0, caucasian=0.85, african=0.15))
info.update(skin_mhmat='young_caucasian_male/young_caucasian_male.mhmat', skin_material_type='ENHANCED_SSS', eyes='high-poly/high-poly.mhclo',
            eyebrows='eyebrow010/eyebrow010.mhclo', eyelashes='eyelashes01/eyelashes01.mhclo', hair='short02/short02.mhclo',
            clothes=['male_worksuit01/male_worksuit01.mhclo', 'toigo_ankle_boots_male/toigo_ankle_boots_male.mhclo'], rig='default', alternative_materials={}, name='man',
            targets=[dict(target=t, value=v) for t, v in (('chin-width-incr', 0.6), ('chin-prominent-incr', 0.5), ('head-square', 0.6), ('neck-scale-horiz-incr', 0.5), ('eyebrows-trans-down', 0.4), ('nose-scale-horiz-incr', 0.3))])
st = HumanService.get_default_deserialization_settings(); st['subdiv_levels'] = 1
base = HumanService.deserialize_from_dict(info, st)
rig = base.parent if base.parent and base.parent.type == 'ARMATURE' else next(o for o in bpy.data.objects if o.type == 'ARMATURE')
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE')


def aim(name, d):
    pb = rig.pose.bones.get(name)
    if pb is None: print('MISSING', name); return
    bpy.context.view_layer.update(); M = pb.matrix.copy(); y = M.to_3x3().col[1].normalized(); q = y.rotation_difference(Vector(d).normalized())
    N = (q.to_matrix() @ M.to_3x3()).to_4x4(); N.translation = M.translation; pb.matrix = N


def ang(a, side=0.0): return (side, -math.sin(math.radians(a)), math.cos(math.radians(a)))


# pushing pose: leaning into the bar, left foot forward, right leg driving back (armature space: forward = -Y)
for i, b in enumerate(['spine05', 'spine04', 'spine03', 'spine02', 'spine01']): aim(b, ang(8 + 5 * i))
aim('neck01', ang(15)); aim('neck02', ang(10)); aim('head', ang(0))
aim('upperleg01.L', (0.05, -0.45, -0.9)); aim('upperleg02.L', (0.05, -0.45, -0.9)); aim('lowerleg01.L', (0.0, -0.05, -1)); aim('lowerleg02.L', (0.0, -0.05, -1)); aim('foot.L', (0, -1, -0.15))
aim('upperleg01.R', (-0.05, 0.32, -0.95)); aim('upperleg02.R', (-0.05, 0.32, -0.95)); aim('lowerleg01.R', (0.0, 0.6, -0.8)); aim('lowerleg02.R', (0.0, 0.6, -0.8)); aim('foot.R', (0, -0.55, -0.83))
for sd, L in ((1, 'L'), (-1, 'R')):
    aim(f'upperarm01.{L}', (0.12 * sd, -0.8, -0.55)); aim(f'upperarm02.{L}', (0.12 * sd, -0.8, -0.55))
    aim(f'lowerarm01.{L}', (-0.3 * sd, -0.93, 0.15)); aim(f'lowerarm02.{L}', (-0.3 * sd, -0.93, 0.15)); aim(f'wrist.{L}', (-0.2 * sd, -0.95, 0.0))
    for f in range(1, 6):
        for j in (1, 2, 3):
            pb = rig.pose.bones.get(f'finger{f}-{j}.{L}')
            if pb: pb.rotation_mode = 'XYZ'; pb.rotation_euler.x += math.radians(60 if f > 1 else 25)
bpy.ops.object.mode_set(mode='OBJECT')

# man walks toward -Y (towards the tractor side), standing beside the rope line
MAN = Vector((1.9, 6.0, 0)); rig.location = MAN; rig.rotation_euler[2] = math.pi
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
low = min((e.matrix_world @ v.co).z for ob in bpy.data.objects if ob.type == 'MESH' and ob.name.startswith('man') for e in [ob.evaluated_get(dg)] for v in e.data.vertices)
rig.location.z -= low + 0.01
bpy.context.view_layer.update()
hands = [rig.matrix_world @ rig.pose.bones[f'wrist.{L}'].tail for L in 'LR']; hm = (hands[0] + hands[1]) / 2
print('HANDS', hands)

# ---------- post + bar (the windlass) ----------
WOOD = tractor.pbr_box('wood', f'{PH}/tex/bark_brown_02', 3.0)
BAR = 2.0
post = Vector((hm.x - BAR + 0.15, hm.y, 0))
tractor.cyl('post', 0.06, hm.z + 0.15, (post.x, post.y, (hm.z + 0.15) / 2 - 0.05), WOOD, v=20)
tractor.cyl('bar', 0.04, BAR + 0.25, ((post.x + hm.x) / 2 + 0.05, hm.y, hm.z), WOOD, rot=(0, math.pi / 2, 0), v=16)

# ---------- tractor, stuck: rear end sunk, nose up ----------
T = tractor.build(PH)
TR = T['root']; TR.location = (post.x, 0.0, -0.26); TR.rotation_euler = (math.radians(-6.5), 0, math.radians(2))
for wh in T['rear']: wh.rotation_euler[0] = math.radians(random.uniform(0, 360))
# mud heaped against the rear wheels
for sd in (-1, 1):
    for k in range(9):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=random.uniform(0.12, 0.25), location=(post.x + sd * (tractor.TRACK / 2 + random.uniform(-0.25, 0.25)), random.uniform(-0.75, 0.75), 0.0))
        lump = bpy.context.object; lump.scale = (1.4, 1.6, 0.45); lump.data.materials.append(MUD)
        d = lump.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('cl', 'CLOUDS'); tx.noise_scale = 0.15; d.texture = tx; d.strength = 0.08

# ---------- tree the rope is tied to ----------
TREE = Vector((post.x + 0.2, 13.0, 0))
gltf('island_tree_01', TREE, 40, 1.15)
trunk_r = 0.24


# ---------- rope ----------
def rope_mat():
    m = bpy.data.materials.new('rope'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    tcn = t.nodes.new('ShaderNodeTexCoord'); wv = t.nodes.new('ShaderNodeTexWave'); wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'
    wv.inputs['Scale'].default_value = 60; wv.inputs['Distortion'].default_value = 2; t.links.new(tcn.outputs['UV'], wv.inputs[0])
    mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; t.links.new(wv.outputs[1], mx.inputs['Factor'])
    mx.inputs[6].default_value = (0.32, 0.24, 0.13, 1); mx.inputs[7].default_value = (0.5, 0.4, 0.24, 1); t.links.new(mx.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.85
    bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.8; t.links.new(wv.outputs[1], bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal'])
    return m


ROPE = rope_mat()


def rope(name, pts, r=0.016):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts): p.co = (*q, 1)
    cu.splines[0].use_smooth = True
    ob = bpy.data.objects.new(name, cu); sc.collection.objects.link(ob); ob.data.materials.append(ROPE); return ob


bpy.context.view_layer.update()
hook = T['hook'].matrix_world.translation
RZ = 0.55                                      # height where the rope wraps the post
# tight rope tractor hook -> post, post -> tree (both runs slightly offset so they hug the post)
for sd in (-1, 1):
    a = Vector((hook.x + 0.01 * sd, hook.y + 0.06, hook.z)); b = Vector((post.x + 0.07 * sd, post.y - 0.05, RZ + 0.03 * sd))
    rope(f'rope_a{sd}', [a.lerp(b, i / 20) for i in range(21)])
    c = Vector((post.x + 0.07 * sd, post.y + 0.05, RZ - 0.03 * sd)); d = Vector((TREE.x + trunk_r * 0.9 * sd, TREE.y - 0.02, 0.75))
    rope(f'rope_b{sd}', [c.lerp(d, i / 20) for i in range(21)])
# coils wound on the post
coil = [(post.x + 0.085 * math.cos(t), post.y + 0.085 * math.sin(t), RZ - 0.09 + 0.18 * t / (2 * math.pi * 4)) for t in [i * 0.15 for i in range(int(2 * math.pi * 4 / 0.15))]]
rope('coil', coil, 0.017)
# loop around the tree trunk
rope('treeloop', [(TREE.x + (trunk_r + 0.02) * math.cos(t), TREE.y + (trunk_r + 0.02) * math.sin(t), 0.75 + 0.01 * math.sin(3 * t)) for t in [i * 0.2 for i in range(33)]])

# ---------- grass at the edges ----------
g = gltf('grass_medium_01', (0, 0, 0)); gmesh = [c for c in g.children_recursive if c.type == 'MESH' and 'tall' not in c.name]
col = bpy.data.collections.new('grass'); sc.collection.children.link(col)
for gm in gmesh:
    mw = gm.matrix_world.copy(); gm.parent = None; gm.matrix_world = mw
    for c in list(gm.users_collection): c.objects.unlink(gm)
    col.objects.link(gm)
bpy.context.view_layer.layer_collection.children['grass'].exclude = True
gmat = bpy.data.materials['grass_medium_01']; gt = gmat.node_tree; gb = next(n for n in gt.nodes if n.type == 'BSDF_PRINCIPLED')
an = gt.nodes.new('ShaderNodeTexImage'); an.image = bpy.data.images.load(f'{PH}/models/grass_medium_01/textures/alpha_1k.png'); an.image.colorspace_settings.name = 'Non-Color'
uvsrc = next(n for n in gt.nodes if n.type == 'TEX_IMAGE' and n is not an)
if uvsrc.inputs[0].links: gt.links.new(uvsrc.inputs[0].links[0].from_socket, an.inputs[0])
gt.links.new(an.outputs[0], gb.inputs['Alpha'])
for k in range(4000):
    x = random.uniform(-25, 25); y = random.uniform(-20, 40)
    if abs(x - post.x) < 3.2 and -4 < y < 15 and random.random() < 0.93: continue
    inst = bpy.data.objects.new('gi', None); inst.instance_type = 'COLLECTION'; inst.instance_collection = col; sc.collection.objects.link(inst)
    inst.location = (x, y, 0); inst.rotation_euler[2] = random.uniform(0, 6.28); s = random.uniform(0.9, 1.6); inst.scale = (s, s, s * random.uniform(0.9, 1.3))

# ---------- camera ----------
SHOT = os.environ.get('SHOT', 'key')
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.dof.use_dof = True; cd.dof.aperture_fstop = 5.6
if SHOT == 'key':        # low, in front of the farmer, tractor stuck behind him
    cd.lens = 20; cam.location = (post.x + 4.3, post.y + 2.1, 0.55); tgt = Vector((post.x + 0.3, post.y - 2.0, 0.85)); focus = hm
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler(); cd.dof.focus_distance = (focus - cam.location).length
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('STILL_DONE')
