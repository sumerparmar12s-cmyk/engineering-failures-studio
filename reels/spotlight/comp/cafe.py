"""Spotlight reel: busy cafe set (CC0 Poly Haven props + procedural room) and MakeHuman people.
Import from a Blender script:  import cafe; S = cafe.build()  -> dict with people rigs, props, lights."""
import bpy, os, math, random, addon_utils
from mathutils import Vector
ROOT = '/home/user/engineering-failures-studio'
PH = f'{ROOT}/.toolchain/ph'
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService

# room: x from -6 to 6 (windows on +x side), y from -4 (camera side, open) to 6 (counter wall), z up
RX, RY0, RY1, RH = 6.0, -5.0, 6.0, 3.3


def sc(): return bpy.context.scene


# ---------------- materials ----------------
def pbr(name, folder, scale=1.0, tint=None, rough_mul=1.0, box=True):
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    tc = t.nodes.new('ShaderNodeTexCoord'); mp = t.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (scale,) * 3
    t.links.new(tc.outputs['Object' if box else 'UV'], mp.inputs[0])

    def img(fn, cs):
        p = f'{folder}/{fn}'
        if not os.path.exists(p): return None
        n = t.nodes.new('ShaderNodeTexImage'); n.image = bpy.data.images.load(p); n.image.colorspace_settings.name = cs
        if box: n.projection = 'BOX'; n.projection_blend = 0.2
        t.links.new(mp.outputs[0], n.inputs[0]); return n
    d = img('Diffuse.jpg', 'sRGB'); r = img('Rough.jpg', 'Non-Color'); n = img('nor_gl.jpg', 'Non-Color')
    if d:
        if tint:
            mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
            t.links.new(d.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1); t.links.new(mx.outputs[2], b.inputs['Base Color'])
        else: t.links.new(d.outputs[0], b.inputs['Base Color'])
    if r:
        mr = t.nodes.new('ShaderNodeMath'); mr.operation = 'MULTIPLY'; mr.inputs[1].default_value = rough_mul
        t.links.new(r.outputs[0], mr.inputs[0]); t.links.new(mr.outputs[0], b.inputs['Roughness'])
    if n:
        nm = t.nodes.new('ShaderNodeNormalMap'); t.links.new(n.outputs[0], nm.inputs[1]); t.links.new(nm.outputs[0], b.inputs['Normal'])
    return m


def flat(name, col, rough=0.5, metal=0.0, emit=None, strength=0.0, alpha=1.0, trans=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = strength
    if trans: b.inputs['Transmission Weight'].default_value = trans
    if alpha < 1: b.inputs['Alpha'].default_value = alpha
    return m


def box(name, size, loc, mat, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.scale = size; bpy.ops.object.transform_apply(scale=True)
    if bevel: bv = o.modifiers.new('bv', 'BEVEL'); bv.width = bevel; bv.segments = 3
    o.data.materials.append(mat); return o


def cyl(name, r, h, loc, mat, v=32, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=v, rotation=rot); o = bpy.context.object; o.name = name
    o.data.materials.append(mat); bpy.ops.object.shade_smooth(); return o


def gltf(name, loc, rot=0.0, s=1.0):
    bpy.ops.import_scene.gltf(filepath=f'{PH}/models/{name}/{name}.gltf'); objs = list(bpy.context.selected_objects)
    root = bpy.data.objects.new(name + '_root', None); sc().collection.objects.link(root)
    for ob in objs:
        if ob.parent is None: ob.parent = root
    root.location = loc; root.rotation_euler[2] = math.radians(rot); root.scale = (s, s, s); return root


def top_z(root):
    bpy.context.view_layer.update()
    return max((c.matrix_world @ Vector(v)).z for c in root.children_recursive if c.type == 'MESH' for v in c.bound_box)


# ---------------- small props made here ----------------
def mug(name, loc, col=(0.93, 0.92, 0.88), coffee=True):
    """Ceramic mug + coffee surface. Returns parent empty."""
    root = bpy.data.objects.new(name, None); sc().collection.objects.link(root); root.location = loc
    cer = bpy.data.materials.get('ceramic_' + name) or flat('ceramic_' + name, col, 0.15)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.042, depth=0.095, vertices=40, location=(0, 0, 0.0475)); body = bpy.context.object
    so = body.modifiers.new('so', 'SOLIDIFY'); so.thickness = 0.004; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.object.mode_set(mode='OBJECT')
    for f in body.data.polygons: f.select = f.normal.z > 0.9
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.delete(type='FACE'); bpy.ops.object.mode_set(mode='OBJECT')
    sub = body.modifiers.new('s', 'SUBSURF'); sub.levels = sub.render_levels = 2; bpy.ops.object.shade_smooth(); body.data.materials.append(cer); body.parent = root
    bpy.ops.mesh.primitive_torus_add(major_radius=0.026, minor_radius=0.006, location=(0.05, 0, 0.05), rotation=(math.pi / 2, 0, 0)); h = bpy.context.object
    h.scale = (0.8, 1.1, 1); bpy.ops.object.shade_smooth(); h.data.materials.append(cer); h.parent = root
    if coffee:
        cof = bpy.data.materials.get('coffee') or flat('coffee', (0.06, 0.025, 0.01), 0.05)
        bpy.ops.mesh.primitive_circle_add(radius=0.038, fill_type='NGON', location=(0, 0, 0.082)); c = bpy.context.object; c.data.materials.append(cof); c.parent = root
    return root


def plate(name, loc, r=0.11):
    m = bpy.data.materials.get('plate_white') or flat('plate_white', (0.95, 0.95, 0.93), 0.12)
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=0.014, vertices=48, location=loc); p = bpy.context.object; p.name = name
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    for f in p.data.polygons: f.select = f.normal.z > 0.9
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.inset(thickness=r * 0.3); bpy.ops.transform.translate(value=(0, 0, -0.006)); bpy.ops.object.mode_set(mode='OBJECT')
    bv = p.modifiers.new('bv', 'BEVEL'); bv.width = 0.004; bv.segments = 2; bpy.ops.object.shade_smooth(); p.data.materials.append(m); return p


def tray(name, loc):
    m = bpy.data.materials.get('tray') or flat('tray', (0.12, 0.08, 0.05), 0.35)
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); t = bpy.context.object; t.name = name; t.scale = (0.46, 0.34, 0.025)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='DESELECT'); bpy.ops.object.mode_set(mode='OBJECT')
    for f in t.data.polygons: f.select = f.normal.z > 0.9
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.inset(thickness=0.015); bpy.ops.transform.translate(value=(0, 0, -0.018)); bpy.ops.object.mode_set(mode='OBJECT')
    bv = t.modifiers.new('bv', 'BEVEL'); bv.width = 0.006; bv.segments = 3; t.data.materials.append(m); return t


def laptop(name, loc, rz=0.0):
    al = bpy.data.materials.get('alu') or flat('alu', (0.6, 0.6, 0.62), 0.3, 0.9)
    scr = bpy.data.materials.get('screen') or flat('screen', (0.02, 0.02, 0.03), 0.1, emit=(0.55, 0.65, 0.85), strength=1.2)
    root = bpy.data.objects.new(name, None); sc().collection.objects.link(root); root.location = loc; root.rotation_euler[2] = rz
    b = box(name + '_b', (0.32, 0.22, 0.012), (0, 0, 0.006), al, bevel=0.004); b.parent = root
    lid = box(name + '_l', (0.32, 0.008, 0.21), (0, 0.11, 0.105), al, bevel=0.003); lid.rotation_euler[0] = math.radians(-12); lid.parent = root
    s = box(name + '_s', (0.29, 0.002, 0.18), (0, 0.105, 0.11), scr); s.rotation_euler[0] = math.radians(-12); s.parent = root
    return root


def phone(name, loc, rot=(0, 0, 0), screen=(0.4, 0.5, 0.7)):
    blk = bpy.data.materials.get('phone_body') or flat('phone_body', (0.03, 0.03, 0.035), 0.25, 0.6)
    s = flat(name + '_scr', (0.02, 0.02, 0.02), 0.08, emit=screen, strength=1.5)
    root = bpy.data.objects.new(name, None); sc().collection.objects.link(root); root.location = loc; root.rotation_euler = rot
    b = box(name + '_b', (0.072, 0.15, 0.008), (0, 0, 0), blk, bevel=0.006); b.parent = root
    d = box(name + '_d', (0.066, 0.142, 0.001), (0, 0, 0.0045), s); d.parent = root
    return root


# ---------------- people ----------------
CL = '/root/.config/blender/4.2/extensions/.user/user_default/mpfb/data/clothes'


def person(name, gender, age, race, skin, clothes, hair, weight=0.5, muscle=0.5, height=0.5, targets=(), brows='eyebrow001/eyebrow001.mhclo'):
    info = HumanService._create_default_human_info_dict()
    info['phenotype'].update(gender=gender, age=age, muscle=muscle, weight=weight, height=height, proportions=0.5, race=race)
    info.update(skin_mhmat=f'{skin}/{skin}.mhmat', skin_material_type='ENHANCED_SSS', eyes='high-poly/high-poly.mhclo',
                eyebrows=brows, eyelashes='eyelashes01/eyelashes01.mhclo', hair=f'{hair}/{hair}.mhclo' if hair else None,
                clothes=[f'{c}/{c}.mhclo' for c in clothes], rig='default', alternative_materials={}, name=name,
                targets=[dict(target=t, value=v) for t, v in targets])
    st = HumanService.get_default_deserialization_settings(); st['subdiv_levels'] = 1
    base = HumanService.deserialize_from_dict(info, st)
    rig = base.parent if base.parent and base.parent.type == 'ARMATURE' else None
    if rig is None:
        rig = [o for o in bpy.data.objects if o.type == 'ARMATURE'][-1]
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.parent == rig and not o.name.startswith(name): o.name = f'{name}_{o.name}'
    rig.name = name + '_rig'
    return rig


class Pose:
    """aim() bones of a MakeHuman 'default' rig in armature space (rig faces -Y, +Z up, +X = character's left)."""
    def __init__(self, rig): self.rig = rig

    def __enter__(self):
        bpy.context.view_layer.objects.active = self.rig; bpy.ops.object.mode_set(mode='POSE'); return self

    def __exit__(self, *a): bpy.ops.object.mode_set(mode='OBJECT')

    def aim(self, name, d):
        pb = self.rig.pose.bones.get(name)
        if pb is None: print('MISSING', name); return
        bpy.context.view_layer.update(); M = pb.matrix.copy(); y = M.to_3x3().col[1].normalized(); q = y.rotation_difference(Vector(d).normalized())
        N = (q.to_matrix() @ M.to_3x3()).to_4x4(); N.translation = M.translation; pb.matrix = N

    def twist(self, name, deg):
        pb = self.rig.pose.bones.get(name)
        if pb: pb.rotation_mode = 'XYZ'; pb.rotation_euler.y += math.radians(deg)

    def curl(self, side, amount=50, thumb=20):
        for f in range(1, 6):
            for j in (1, 2, 3):
                pb = self.rig.pose.bones.get(f'finger{f}-{j}.{side}')
                if pb: pb.rotation_mode = 'XYZ'; pb.rotation_euler.x += math.radians(amount if f > 1 else thumb)

    def sit(self, lean=8):
        """Seated: thighs forward, shins down."""
        for L, sx in (('L', 0.08), ('R', -0.08)):
            self.aim(f'upperleg01.{L}', (sx, -1, -0.05)); self.aim(f'upperleg02.{L}', (sx, -1, -0.05))
            self.aim(f'lowerleg01.{L}', (sx * 0.5, -0.12, -1)); self.aim(f'lowerleg02.{L}', (sx * 0.5, -0.12, -1)); self.aim(f'foot.{L}', (0, -1, -0.25))
        for i, b in enumerate(['spine05', 'spine04', 'spine03', 'spine02', 'spine01']):
            a = math.radians(lean + 2 * i); self.aim(b, (0, -math.sin(a), math.cos(a)))


def ground_rig(rig, z=0.0):
    """Move rig so its lowest mesh vertex sits at z."""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    low = min((e.matrix_world @ v.co).z for ob in bpy.data.objects if ob.type == 'MESH' and ob.parent == rig for e in [ob.evaluated_get(dg)] for v in e.data.vertices)
    rig.location.z += z - low


def bone_head(rig, b):
    bpy.context.view_layer.update(); return rig.matrix_world @ rig.pose.bones[b].head


def bone_tail(rig, b):
    bpy.context.view_layer.update(); return rig.matrix_world @ rig.pose.bones[b].tail


# ---------------- the room ----------------
def build_room():
    floor = pbr('floor', f'{PH}/tex/laminate_floor_02', 0.6, tint=(0.95, 0.85, 0.75), rough_mul=0.7)
    brick = pbr('brick', f'{PH}/tex/red_brick_03', 0.45)
    plaster = flat('plaster', (0.86, 0.80, 0.70), 0.85)
    wood_dark = pbr('wood_dark', f'{PH}/tex/dark_wooden_planks', 0.8)
    box('floor', (2 * RX + 2, RY1 - RY0 + 4, 0.1), (0, (RY0 + RY1) / 2, -0.05), floor)
    box('ceiling', (2 * RX + 2, RY1 - RY0 + 4, 0.1), (0, (RY0 + RY1) / 2, RH + 0.05), flat('ceil', (0.32, 0.26, 0.2), 0.9))
    box('wall_back', (2 * RX, 0.2, RH), (0, RY1 + 0.1, RH / 2), brick)
    box('wall_left', (0.2, RY1 - RY0 + 4, RH), (-RX - 0.1, (RY0 + RY1) / 2, RH / 2), plaster)
    box('wall_front', (2 * RX, 0.2, RH), (0, RY0 - 2.1, RH / 2), plaster)
    # wainscot on left wall
    box('wainscot', (0.05, RY1 - RY0 + 4, 1.0), (-RX + 0.02, (RY0 + RY1) / 2, 0.5), wood_dark)
    # window wall (+x): frames + glass, warm bright street outside
    frame = flat('frame', (0.05, 0.05, 0.05), 0.4, 0.6)
    glass = flat('glass', (1, 1, 1), 0.0, trans=1.0)
    box('win_sill', (0.3, RY1 - RY0 + 4, 0.9), (RX + 0.1, (RY0 + RY1) / 2, 0.45), wood_dark)
    box('win_top', (0.3, RY1 - RY0 + 4, 0.5), (RX + 0.1, (RY0 + RY1) / 2, RH - 0.25), plaster)
    y = RY0 - 2
    while y < RY1 + 1:
        box('mullion', (0.08, 0.08, RH - 1.4), (RX + 0.05, y, 0.9 + (RH - 1.4) / 2), frame); y += 1.6
    box('transom', (0.08, RY1 - RY0 + 4, 0.06), (RX + 0.05, (RY0 + RY1) / 2, 2.2), frame)
    outside = flat('outside', (0.9, 0.85, 0.75), 1.0, emit=(1.0, 0.86, 0.66), strength=2.2)
    box('street', (0.1, 40, 8), (RX + 5, 2, 3), outside)
    # some silhouettes of trees/buildings outside (soft through DOF)
    bld = flat('bld', (0.55, 0.45, 0.38), 0.9, emit=(0.75, 0.62, 0.5), strength=1.0)
    for k in range(7):
        box(f'bld{k}', (0.3, random.uniform(2, 4), random.uniform(2.5, 6)), (RX + 4.5, -8 + k * 3.6, 0), bld)
    # ceiling beams
    beam = pbr('beam', f'{PH}/tex/dark_wooden_planks', 1.0)
    for k in range(7):
        box(f'beam{k}', (2 * RX, 0.22, 0.28), (0, RY0 - 1 + k * 1.9, RH - 0.14), beam)
    # counter along the back wall
    box('counter', (5.0, 0.7, 1.05), (-1.6, RY1 - 1.0, 0.525), wood_dark, bevel=0.01)
    box('counter_top', (5.1, 0.78, 0.05), (-1.6, RY1 - 1.0, 1.075), flat('marble', (0.92, 0.9, 0.86), 0.15), bevel=0.01)
    return dict(floor=floor)


def build_cafe(seed=3):
    random.seed(seed)
    build_room()
    P = {}
    # counter props
    P['cart'] = gltf('CoffeeCart_01', (-3.2, RY1 - 1.0, 1.1), 0, 1.0)
    gltf('wooden_display_shelves_01', (1.6, RY1 - 0.3, 0), 180, 1.0)
    gltf('standing_chalkboard_01', (2.4, RY1 - 1.4, 0), 200, 1.0)
    for k, n in enumerate(['carrot_cake', 'strawberry_chocolate_cake', 'croissant']):
        gltf(n, (-0.8 + 0.45 * k, RY1 - 1.0, 1.1), random.uniform(0, 360), 1.0)
    for k in range(3):
        gltf('potted_plant_02' if k % 2 else 'potted_plant_01', (RX - 0.5, -1 + 3.2 * k, 0), random.uniform(0, 360), 1.2)
    # tables: (x, y, kind)
    T = [(-3.6, 2.6), (-0.4, 2.8), (2.9, 2.2), (-3.4, -0.6), (0.4, -0.4), (3.6, -1.2), (-1.6, -3.4), (2.0, -3.6)]
    P['tables'] = []
    for k, (x, y) in enumerate(T):
        t = gltf('round_wooden_table_01' if k % 2 == 0 else 'round_wooden_table_02', (x, y, 0), random.uniform(0, 360), 1.0)
        P['tables'].append((t, Vector((x, y, top_z(t)))))
    # hanging lamps + warm lights over tables
    for k, (x, y) in enumerate(T[:6]):
        gltf('hanging_industrial_lamp', (x, y, RH), 0, 1.0)
        bpy.ops.object.light_add(type='POINT', location=(x, y, RH - 0.9)); L = bpy.context.object; L.data.energy = 120; L.data.color = (1.0, 0.78, 0.52); L.data.shadow_soft_size = 0.15
    # big soft window light
    bpy.ops.object.light_add(type='AREA', location=(RX + 0.3, 0.5, 1.9), rotation=(0, math.radians(90), 0)); A = bpy.context.object
    A.data.shape = 'RECTANGLE'; A.data.size = 10; A.data.size_y = 2.4; A.data.energy = 4000; A.data.color = (1.0, 0.9, 0.78)
    # soft ceiling fill (big panels, like skylights)
    for k, y in enumerate((-2.5, 1.0, 4.0)):
        bpy.ops.object.light_add(type='AREA', location=(0, y, RH - 0.05)); F = bpy.context.object
        F.data.shape = 'RECTANGLE'; F.data.size = 9; F.data.size_y = 2.5; F.data.energy = 450; F.data.color = (1.0, 0.93, 0.85)
    # chairs around each table
    for k, (t, c) in enumerate(P['tables']):
        for j in range(2 if k % 3 else 3):
            a = random.uniform(0, 360) + j * (360 / (2 if k % 3 else 3))
            v = Vector((math.sin(math.radians(a)), -math.cos(math.radians(a)), 0)) * 0.62
            ch = gltf('dining_chair_02', (c.x + v.x, c.y + v.y, 0), a + 180, 1.0)
            P.setdefault('chairs', []).append((ch, k, a))
    # world: interior HDRI for reflections, low
    w = bpy.data.worlds.new('w'); sc().world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(f'{PH}/hdri/comfy_cafe_2k.hdr')
    bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = 0.6; o = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(env.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], o.inputs[0])
    return P


def chair(loc, face, kind='dining_chair_02'):
    """Chair at loc whose seat faces direction angle 'face' (deg, 0 = facing -Y)."""
    return gltf(kind, loc, face, 1.0)


def render_setup(engine='EEVEE', samples=64, pct=100):
    s = sc(); s.render.resolution_x, s.render.resolution_y = 1080, 1920; s.render.resolution_percentage = pct
    s.view_settings.view_transform = 'AgX'; s.view_settings.look = 'AgX - Medium High Contrast'
    if engine == 'CYCLES':
        s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = samples; s.cycles.use_denoising = True
    else:
        s.render.engine = 'BLENDER_EEVEE_NEXT'; e = s.eevee; e.taa_render_samples = samples
        e.use_raytracing = True; e.ray_tracing_options.resolution_scale = '2'; e.use_shadows = True
        e.use_gtao = True; e.fast_gi_distance = 2.0
        try: e.use_volumetric_shadows = False
        except Exception: pass
