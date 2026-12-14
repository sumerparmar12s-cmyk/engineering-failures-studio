"""Human test still: MakeHuman (MPFB, CC0) man posed with CMU mocap, on a muddy farm track (Poly Haven CC0 assets), Cycles.
usage: blender -b --python scene.py -- OUT.png [bvh_frame] [samples]"""
import bpy, sys, os, math, random, addon_utils
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PH = '/home/user/engineering-failures-studio/.toolchain/ph'
OUT = argv[0]; BFRAME = int(argv[1]) if len(argv) > 1 else 120; SAMPLES = int(argv[2]) if len(argv) > 2 else 64
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True); addon_utils.enable('io_anim_bvh', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.animationservice import AnimationService
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = int(os.environ.get('PCT', 100)); sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
# ---------- sky ----------
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value[2] = math.radians(200)
env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(f'{PH}/hdri/farm_field_2k.hdr')
bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = 1.0; o = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], env.inputs[0]); nt.links.new(env.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], o.inputs[0])
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(140))); sun = bpy.context.object; sun.data.energy = 3.2; sun.data.angle = math.radians(2); sun.data.color = (1, 0.95, 0.88)
# ---------- ground: muddy track with real displacement ----------
def pbr(name, folder, scale=6.0, disp=0.06):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']; out = t.nodes['Material Output']
    tc = t.nodes.new('ShaderNodeTexCoord'); mpn = t.nodes.new('ShaderNodeMapping'); mpn.inputs['Scale'].default_value = (scale, scale, scale); t.links.new(tc.outputs['UV'], mpn.inputs[0])
    def img(fn, cs):
        n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(f'{folder}/{fn}'); n.image.colorspace_settings.name = cs; t.links.new(mpn.outputs[0], n.inputs[0]); return n
    t.links.new(img('Diffuse.jpg', 'sRGB').outputs[0], b.inputs['Base Color']); t.links.new(img('Rough.jpg', 'Non-Color').outputs[0], b.inputs['Roughness'])
    nm = t.nodes.new('ShaderNodeNormalMap'); t.links.new(img('nor_gl.jpg', 'Non-Color').outputs[0], nm.inputs[1]); t.links.new(nm.outputs[0], b.inputs['Normal'])
    dn = t.nodes.new('ShaderNodeDisplacement'); dn.inputs['Scale'].default_value = disp; t.links.new(img('Displacement.png', 'Non-Color').outputs[0], dn.inputs['Height']); t.links.new(dn.outputs[0], out.inputs['Displacement'])
    m.displacement_method = 'BOTH'; return m
MUD = pbr('mud', f'{PH}/tex/brown_mud_02', 5.0, 0.08); FIELD = pbr('field', f'{PH}/tex/brown_mud_leaves_01', 10.0, 0.05)
bpy.ops.mesh.primitive_plane_add(size=14, location=(0, 0, 0)); track = bpy.context.object; track.scale = (0.32, 1, 1); bpy.ops.object.transform_apply(scale=True)
bpy.ops.object.modifier_add(type='SUBSURF'); track.modifiers[-1].subdivision_type = 'SIMPLE'; track.modifiers[-1].levels = track.modifiers[-1].render_levels = 6
track.data.materials.append(MUD); track.cycles.use_adaptive_subdivision = False
bpy.ops.mesh.primitive_plane_add(size=80, location=(0, 0, -0.03)); field = bpy.context.object; field.data.materials.append(FIELD)
# ---------- props (Poly Haven models) ----------
def gltf(name, loc, rot=0, s=1.0):
    bpy.ops.import_scene.gltf(filepath=f'{PH}/models/{name}/{name}.gltf'); objs = bpy.context.selected_objects
    root = bpy.data.objects.new(name + '_root', None); sc.collection.objects.link(root)
    for ob in objs:
        if ob.parent is None: ob.parent = root
    root.location = loc; root.rotation_euler[2] = math.radians(rot); root.scale = (s, s, s); return root
gltf('old_tyre', (0.55, 1.4, 0.02), 30, 1.0); gltf('barrel_03', (-1.55, 3.2, 0), 10, 1.0); gltf('wooden_crate_01', (1.9, 4.2, 0), 25, 1.0)
gltf('rock_09', (-0.9, 0.2, 0), 0, 0.5)
# grass: instances of the grass clump on both sides of the track
g = gltf('grass_medium_01', (0, 0, 0)); gmesh = [c for c in g.children_recursive if c.type == 'MESH']
gmesh = [m for m in gmesh if 'tall' not in m.name]
for gm in gmesh:
    mw = gm.matrix_world.copy(); gm.parent = None; gm.matrix_world = mw
    for c in list(gm.users_collection): c.objects.unlink(gm)
col = bpy.data.collections.new('grass'); sc.collection.children.link(col)
for gm in gmesh: col.objects.link(gm)
bpy.context.view_layer.layer_collection.children['grass'].exclude = True
random.seed(3)
for k in range(5000):
    side = random.choice((-1, 1)); x = side * random.uniform(1.75, 14); y = random.uniform(-40, 6)
    if abs(x) < 2.6 and random.random() < 0.6: continue
    if (x - 1.6) ** 2 + (y - 2.75) ** 2 < 1.5: continue
    inst = bpy.data.objects.new('gi', None); inst.instance_type = 'COLLECTION'; inst.instance_collection = col; sc.collection.objects.link(inst)
    inst.location = (x, y, 0); inst.rotation_euler[2] = random.uniform(0, 6.28); s = random.uniform(0.9, 1.5); inst.scale = (s, s, s * random.uniform(0.9, 1.3))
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
from mathutils import Matrix
print('BONES', [b.name for b in rig.pose.bones][:200])
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE')
def aim(name, d):
    pb = rig.pose.bones.get(name)
    if pb is None: print('MISSING', name); return
    bpy.context.view_layer.update(); M = pb.matrix.copy(); y = M.to_3x3().col[1].normalized(); q = y.rotation_difference(Vector(d).normalized())
    R3 = q.to_matrix() @ M.to_3x3(); N = R3.to_4x4(); N.translation = M.translation; pb.matrix = N
def ang(a, side=0.0, fwd=-1): return (side, fwd * math.sin(math.radians(a)), math.cos(math.radians(a)))
POSE = os.environ.get('POSE', 'reach')
if POSE == 'reach':     # bent over the tyre, both hands reaching down to grab it
    for i, b in enumerate(['spine05', 'spine04', 'spine03', 'spine02', 'spine01']): aim(b, ang(18 + 10 * i))
    aim('neck01', ang(55)); aim('neck02', ang(50)); aim('head', ang(40))
    for sd, L in ((1, 'L'), (-1, 'R')):
        aim(f'upperleg01.{L}', (0.14 * sd, -0.85, -0.5)); aim(f'upperleg02.{L}', (0.14 * sd, -0.85, -0.5))
        aim(f'lowerleg01.{L}', (0.03 * sd, 0.5, -0.86)); aim(f'lowerleg02.{L}', (0.03 * sd, 0.5, -0.86)); aim(f'foot.{L}', (0.05 * sd, -1, -0.2))
        aim(f'upperarm01.{L}', (0.2 * sd, -0.3, -0.93)); aim(f'upperarm02.{L}', (0.2 * sd, -0.3, -0.93))
        aim(f'lowerarm01.{L}', (0.05 * sd, -0.45, -0.89)); aim(f'lowerarm02.{L}', (0.05 * sd, -0.45, -0.89)); aim(f'wrist.{L}', (0.0, -0.5, -0.86))
        for f in range(1, 6):
            for j in (1, 2, 3):
                pb = rig.pose.bones.get(f'finger{f}-{j}.{L}')
                if pb: pb.rotation_mode = 'XYZ'; pb.rotation_euler.x += math.radians(35 if f > 1 else 15)
bpy.ops.object.mode_set(mode='OBJECT')
# tint clothes: teal t-shirt, blue denim trousers
def tint(obj_kw, col):
    for ob in bpy.data.objects:
        if obj_kw in ob.name.lower() and ob.type == 'MESH':
            for m in ob.data.materials:
                if not m or not m.use_nodes: continue
                t = m.node_tree; b = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                if not b: continue
                lk = b.inputs['Base Color'].links; mix = t.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0
                mix.inputs[7].default_value = (*col, 1)
                if lk: t.links.new(lk[0].from_socket, mix.inputs[6])
                else: mix.inputs[6].default_value = b.inputs['Base Color'].default_value
                t.links.new(mix.outputs[2], b.inputs['Base Color'])

rig.location = (0.35, 0.55, 0); rig.rotation_euler[2] = math.radians(185)
bpy.context.view_layer.update()
mins = min((rig.matrix_world @ Vector(v.co)).z for v in []) if False else None
# put feet on the ground: lowest evaluated vertex of the body
dg = bpy.context.evaluated_depsgraph_get(); low = min((e.matrix_world @ v.co).z for ob in bpy.data.objects if ob.type == 'MESH' and ob.name.startswith('man') for e in [ob.evaluated_get(dg)] for v in e.data.vertices); rig.location.z -= low - 0.03
hw = [rig.matrix_world @ rig.pose.bones[f'wrist.{L}'].tail for L in 'LR']; mid = (hw[0] + hw[1]) / 2
tyre = bpy.data.objects['old_tyre_root']; tyre.location = (mid.x, mid.y + 0.05, max(0.02, mid.z - 0.33)); print('HANDS', hw, 'TYRE', tyre.location)
# ---------- camera: low, close, like a doc reenactment ----------
cd = bpy.data.cameras.new('cam'); cd.lens = 32; cd.dof.use_dof = True; cd.dof.aperture_fstop = 4.0
cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (1.6, 2.75, 0.7); tgt = Vector((0.45, 0.95, 0.62)); cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler(); cd.dof.focus_distance = (tgt - cam.location).length
dg = bpy.context.evaluated_depsgraph_get()
for ob in bpy.data.objects:
    if ob.type == 'MESH' and ob.visible_get():
        e = ob.evaluated_get(dg); zs = [(e.matrix_world @ v.co).z for v in e.data.vertices]
        if zs: print('ZZ', ob.name, round(min(zs), 3), round(max(zs), 3), len(zs))
if os.environ.get('NORENDER'): sys.exit(0)
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('STILL_DONE')
