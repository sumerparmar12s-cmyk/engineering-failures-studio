"""Realistic camel: CC-BY 'Camel 1' by MOHMAX1 (Sketchfab 306bbbfa962a4a7ab22b701f6458f96c), normalised in assets/camel_norm.blend
(head +X, feet z=0, 2.3 m tall).  build() -> dict(rig, body, eyes, bones) with an auto-weighted armature, an opening jaw
(mouth slit + mouth cavity), fur material + short particle fur.  Pose helpers: pose(rig, frame, **angles)."""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix, Quaternion
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# bone table: name, head, tail, parent   (y>0 = camel's left)
def _bones():
    b = [('root', (-0.45, 0, 1.45), (-0.45, 0, 1.75), None),
         ('spine1', (-1.05, 0, 1.55), (-0.45, 0, 1.62), 'root'),
         ('spine2', (-0.45, 0, 1.62), (0.2, 0, 1.55), 'spine1'),
         ('chest', (0.2, 0, 1.55), (0.42, 0, 1.5), 'spine2'),
         ('hump', (-0.5, 0, 1.75), (-0.5, 0, 2.12), 'spine2'),
         ('neck1', (0.42, 0, 1.5), (0.62, 0, 1.57), 'chest'),
         ('neck2', (0.62, 0, 1.57), (0.76, 0, 1.74), 'neck1'),
         ('neck3', (0.76, 0, 1.74), (0.81, 0, 1.94), 'neck2'),
         ('neck4', (0.81, 0, 1.94), (0.8, 0, 2.12), 'neck3'),
         ('head', (0.8, 0, 2.12), (1.3, 0, 2.12), 'neck4'),
         ('jaw', (1.02, 0, 2.06), (1.33, 0, 2.06), 'head'),
         ('tail1', (-1.28, 0, 1.78), (-1.37, 0, 1.56), 'spine1'),
         ('tail2', (-1.37, 0, 1.56), (-1.37, 0, 1.38), 'tail1'),
         ('tail3', (-1.37, 0, 1.38), (-1.35, 0, 1.22), 'tail2')]
    for s, y in (('L', 1), ('R', -1)):
        b += [(f'ear{s}', (0.76, y * 0.1, 2.2), (0.72, y * 0.13, 2.3), 'head'),
              (f'fleg1{s}', (0.12, y * 0.24, 1.3), (0.08, y * 0.3, 0.62), 'chest'),
              (f'fleg2{s}', (0.08, y * 0.3, 0.62), (0.12, y * 0.33, 0.14), f'fleg1{s}'),
              (f'fleg3{s}', (0.12, y * 0.33, 0.14), (0.24, y * 0.35, 0.02), f'fleg2{s}'),
              (f'hleg1{s}', (-1.02, y * 0.24, 1.35), (-0.95, y * 0.28, 1.0), 'spine1'),
              (f'hleg2{s}', (-0.95, y * 0.28, 1.0), (-1.32, y * 0.32, 0.72), f'hleg1{s}'),
              (f'hleg3{s}', (-1.32, y * 0.32, 0.72), (-1.3, y * 0.34, 0.14), f'hleg2{s}'),
              (f'hleg4{s}', (-1.3, y * 0.34, 0.14), (-1.2, y * 0.36, 0.02), f'hleg3{s}')]
    return b


def _mouth_z(x):                    # mouth line (side view): corner (1.15, 2.072) -> tip (1.36, 2.098)
    return 2.072 + (x - 1.15) * (0.026 / 0.21)


def fur_material(eye=False):
    m = bpy.data.materials.new('camel_fur'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes; L = nt.links
    bs = N['Principled BSDF']; tc = N.new('ShaderNodeAttribute'); tc.attribute_name = 'rest'

    def noise(scale, detail=8, rough=0.6, vec=None):
        n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
        n.inputs['Roughness'].default_value = rough; L.new(vec or tc.outputs['Vector'], n.inputs['Vector']); return n
    big, mid = noise(1.6), noise(9)
    ramp = N.new('ShaderNodeValToRGB'); el = ramp.color_ramp.elements
    el[0].color = (0.26, 0.15, 0.065, 1); el[0].position = 0.3; el[1].color = (0.46, 0.29, 0.13, 1); el[1].position = 0.75
    L.new(big.outputs['Fac'], ramp.inputs[0])
    # darker on top (hump, neck ridge), lighter belly/legs: gradient on object z
    sep = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Vector'], sep.inputs[0])
    mr = N.new('ShaderNodeMapRange'); mr.inputs['From Min'].default_value = 0.4; mr.inputs['From Max'].default_value = 2.1
    L.new(sep.outputs['Z'], mr.inputs['Value'])
    mix = N.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'
    L.new(mr.outputs['Result'], mix.inputs['Factor']); L.new(ramp.outputs['Color'], mix.inputs[6]); mix.inputs[7].default_value = (0.9, 0.82, 0.72, 1)
    mix2 = N.new('ShaderNodeMix'); mix2.data_type = 'RGBA'; mix2.blend_type = 'OVERLAY'; mix2.inputs['Factor'].default_value = 0.35
    L.new(mix.outputs[2], mix2.inputs[6]); L.new(mid.outputs['Color'], mix2.inputs[7])
    def dist_mask(pt, r0, r1):
        vm = N.new('ShaderNodeVectorMath'); vm.operation = 'DISTANCE'; vm.inputs[1].default_value = pt; L.new(tc.outputs['Vector'], vm.inputs[0])
        mr_ = N.new('ShaderNodeMapRange'); mr_.inputs['From Min'].default_value = r0; mr_.inputs['From Max'].default_value = r1
        mr_.inputs['To Min'].default_value = 1.0; mr_.inputs['To Max'].default_value = 0.0; L.new(vm.outputs['Value'], mr_.inputs['Value']); return mr_
    col = mix2.outputs[2]
    for pt, r0, r1, c, k in (((0.987, 0.1, 2.17), 0.05, 0.075, (0.09, 0.055, 0.03, 1), 0.8), ((0.987, -0.1, 2.17), 0.05, 0.075, (0.09, 0.055, 0.03, 1), 0.8),
                             ((1.33, 0, 2.1), 0.03, 0.14, (0.22, 0.14, 0.08, 1), 0.6)):
        dm = dist_mask(pt, r0, r1); mm = N.new('ShaderNodeMix'); mm.data_type = 'RGBA'
        ml = N.new('ShaderNodeMath'); ml.operation = 'MULTIPLY'; ml.inputs[1].default_value = k; L.new(dm.outputs['Result'], ml.inputs[0])
        L.new(ml.outputs[0], mm.inputs['Factor']); L.new(col, mm.inputs[6]); mm.inputs[7].default_value = c; col = mm.outputs[2]
    L.new(col, bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.85
    bs.inputs['Sheen Weight'].default_value = 0.6; bs.inputs['Sheen Roughness'].default_value = 0.4; bs.inputs['Sheen Tint'].default_value = (1.0, 0.85, 0.65, 1)
    bs.inputs['Subsurface Weight'].default_value = 0.04; bs.inputs['Subsurface Radius'].default_value = (0.5, 0.25, 0.15)
    # fine fur bump: stretched noise along the body
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (60, 60, 260); L.new(tc.outputs['Vector'], mp.inputs['Vector'])
    fn = noise(1.0, 4, 0.5, mp.outputs['Vector']); bump = N.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.25
    bump.inputs['Distance'].default_value = 0.004
    L.new(fn.outputs['Fac'], bump.inputs['Height']); L.new(bump.outputs['Normal'], bs.inputs['Normal'])
    return m


def eye_material():
    m = bpy.data.materials.new('camel_eye'); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (0.025, 0.012, 0.006, 1); bs.inputs['Roughness'].default_value = 0.12
    bs.inputs['Coat Weight'].default_value = 0.35; bs.inputs['Coat Roughness'].default_value = 0.02
    return m


def simple(name, col, rough=0.5, sss=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (*col, 1); bs.inputs['Roughness'].default_value = rough
    if sss: bs.inputs['Subsurface Weight'].default_value = sss
    return m


def build(loc=(0, 0, 0), yaw=0.0, fur=True, fur_count=60000):
    with bpy.data.libraries.load(f'{R}/assets/camel_norm.blend') as (src, dst): dst.objects = list(src.objects)
    objs = [o for o in dst.objects if o is not None]
    for o in objs: bpy.context.scene.collection.objects.link(o)
    body = [o for o in objs if o.get('part') == 'body'][0]; eyes = [o for o in objs if o.get('part') == 'eye']
    nails = [o for o in objs if o.get('part') == 'nail']
    bpy.ops.object.select_all(action='DESELECT')
    for o in nails + [body]: o.select_set(True)
    bpy.context.view_layer.objects.active = body; bpy.ops.object.join(); body.name = 'camel_body'
    # weld + smooth shading
    bm = bmesh.new(); bm.from_mesh(body.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0004)
    # cut the mouth slit: delete thin band of faces along the mouth line on the snout
    kill = []
    for f in bm.faces:
        c = f.calc_center_median()
        if 1.14 < c.x < 1.375 and abs(c.z - _mouth_z(c.x)) < 0.0055 and (abs(c.y) > 0.0 or True):
            kill.append(f)
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    for v in bm.verts:                       # straighten the lip edges
        if v.is_boundary and 1.13 < v.co.x < 1.38:
            d = v.co.z - _mouth_z(v.co.x)
            if abs(d) < 0.014: v.co.z = _mouth_z(v.co.x) + (0.004 if d > 0 else -0.004)
    bm.to_mesh(body.data); bm.free()
    for p in body.data.polygons: p.use_smooth = True
    at = body.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
    for i, v in enumerate(body.data.vertices): at.data[i].vector = v.co
    body.data.materials.clear(); body.data.materials.append(fur_material())
    for e in eyes: e.data.materials.clear(); e.data.materials.append(eye_material())
    # mouth cavity (dark pink), tongue, a row of lower teeth: visible only when the jaw opens
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(1.2, 0, 2.06), segments=32, ring_count=16)
    cav = bpy.context.object; cav.name = 'mouth_cavity'; cav.scale = (0.15, 0.05, 0.025)
    cav.data.materials.append(simple('mouth', (0.16, 0.03, 0.03), 0.35, 0.2)); bpy.ops.object.transform_apply(scale=True)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(1.16, 0, 2.045), segments=24, ring_count=12)
    tg = bpy.context.object; tg.name = 'tongue'; tg.scale = (0.1, 0.032, 0.01)
    tg.data.materials.append(simple('tongue', (0.28, 0.07, 0.07), 0.35, 0.3)); bpy.ops.object.transform_apply(scale=True)
    # heavy upper eyelids (fur) with long lashes; blink() rotates them over the eye
    lids = []
    LIDM = simple('lid', (0.2, 0.12, 0.06), 0.8)
    lm = bpy.data.materials.new('lash'); lm.use_nodes = True; lb = lm.node_tree.nodes['Principled BSDF']
    lb.inputs['Base Color'].default_value = (0.03, 0.02, 0.012, 1); lb.inputs['Roughness'].default_value = 0.5
    for sg in (1, -1):
        c = Vector((0.987, sg * 0.0938, 2.1707))
        me = bpy.data.meshes.new('lid'); bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=1.0)
        for v in bm.verts: v.co = Vector((v.co.x * 0.056, v.co.y * 0.0455, v.co.z * 0.0425))
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < 0.004 or v.co.y * sg < -0.03], context='VERTS')
        def place(ang):
            Rm = Matrix.Rotation(ang, 3, 'X'); return [c + Rm @ v.co for v in bm.verts]
        orig = [v.co.copy() for v in bm.verts]
        base, shut = place(sg * 0.85), place(sg * -0.5)
        for v, p_ in zip(bm.verts, base): v.co = p_
        bm.to_mesh(me); bm.free()
        lid = bpy.data.objects.new('lidL' if sg > 0 else 'lidR', me); bpy.context.scene.collection.objects.link(lid)
        for p_ in me.polygons: p_.use_smooth = True
        lid.shape_key_add(name='Basis'); sk = lid.shape_key_add(name='shut')
        for i, p_ in enumerate(shut): sk.data[i].co = p_
        sol = lid.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.004
        lid.data.materials.append(LIDM); lid.data.materials.append(lm)
        at2 = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
        for i, v in enumerate(me.vertices): at2.data[i].vector = v.co
        eg = lid.vertex_groups.new(name='edge')
        for i, q in enumerate(orig):
            if q.z < 0.012 and q.y * sg > 0.0: eg.add([i], 1.0, 'REPLACE')
        lp = lid.modifiers.new('lash', 'PARTICLE_SYSTEM').particle_system; ls = lp.settings
        ls.type = 'HAIR'; ls.count = 160; ls.use_advanced_hair = True; ls.normal_factor = 0.022; ls.factor_random = 0.004
        ls.root_radius = 0.0016; ls.tip_radius = 0.0; ls.material = 2; lp.vertex_group_density = 'edge'
        lid['sg'] = sg; lids.append(lid)
    # armature
    ad = bpy.data.armatures.new('camel_arm'); rig = bpy.data.objects.new('camel_rig', ad); bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for n, h, t, p in _bones():
        eb = ad.edit_bones.new(n); eb.head = h; eb.tail = t
        if p: eb.parent = ad.edit_bones[p]; eb.use_connect = False
        eb.roll = 0
    for n in ('root',): ad.edit_bones[n].use_deform = False
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT'); body.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type='ARMATURE_AUTO')
    # jaw weights by hand: everything below the mouth line in front of the corner
    vg = {g.name: g for g in body.vertex_groups}
    jaw, head = vg['jaw'], vg['head']
    for v in body.data.vertices:
        x, z = v.co.x, v.co.z
        if x > 1.0 and z < _mouth_z(max(x, 1.15)) + 0.002 and z > 1.9:
            w = min(1.0, max(0.0, (x - 1.04) / 0.1))
            # chin/jaw underside behind the corner follows partly
            jaw.add([v.index], w, 'REPLACE'); head.add([v.index], 1 - w, 'REPLACE')
            for g in body.vertex_groups:
                if g.name not in ('jaw', 'head'): g.remove([v.index])
        elif x > 0.95 and z > 1.98:
            jaw.remove([v.index]) if False else None
    for o, bn in ((cav, 'head'), (tg, 'jaw')) + tuple((e, 'head') for e in eyes + lids):
        mw = o.matrix_world.copy(); o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = bn
        o.matrix_world = mw
    if fur:
        ps = body.modifiers.new('fur', 'PARTICLE_SYSTEM').particle_system; st = ps.settings
        st.type = 'HAIR'; st.count = fur_count; st.hair_length = 0.018; st.use_advanced_hair = True
        st.child_type = 'INTERPOLATED'; st.rendered_child_count = 6; st.child_percent = 6
        st.root_radius = 0.0012; st.tip_radius = 0.0; st.radius_scale = 1.0
        st.normal_factor = 0.006; st.tangent_factor = 0.006; st.factor_random = 0.002; st.brownian_factor = 0.002
        st.kink = 'NO'; st.roughness_endpoint = 0.004; st.roughness_1 = 0.002
        st.material = 1
        lg = body.vertex_groups.new(name='fur_len')
        for v in body.data.vertices:
            x, z = v.co.x, v.co.z
            w = 0.35 if (x > 0.72 and z > 1.9) else (0.55 if z < 1.0 else (1.0 if z > 1.85 or (0.2 < x < 0.8) else 0.75))
            lg.add([v.index], w, 'REPLACE')
        ps.vertex_group_length = 'fur_len'
        hm = bpy.data.materials.new('camel_hair'); hm.use_nodes = True; nt = hm.node_tree
        nt.nodes.remove(nt.nodes['Principled BSDF']); hb = nt.nodes.new('ShaderNodeBsdfHairPrincipled')
        hb.parametrization = 'MELANIN'; hb.inputs['Melanin'].default_value = 0.42; hb.inputs['Melanin Redness'].default_value = 0.88
        hb.inputs['Roughness'].default_value = 0.45; hb.inputs['Random Roughness'].default_value = 0.3
        hb.inputs['Random Color'].default_value = 0.25
        nt.links.new(hb.outputs[0], nt.nodes['Material Output'].inputs['Surface']); body.data.materials.append(hm)
        # armature before the particle system so the fur follows the pose
        mods = body.modifiers; i = list(mods).index(mods['Armature'])
        if i > 0: bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_move_to_index(modifier='Armature', index=0)
    rig.location = loc; rig.rotation_euler = (0, 0, yaw)
    for b in rig.pose.bones: b.rotation_mode = 'QUATERNION'
    for l in lids: lid_open(l, 1, 0.0)
    return dict(rig=rig, body=body, eyes=eyes, cavity=cav, tongue=tg, lids=lids)


def lid_open(l, f, close):
    """close 0.0 = relaxed heavy lid, 1 = shut"""
    k = l.data.shape_keys.key_blocks['shut']; k.value = close; k.keyframe_insert('value', frame=f)


def blink(C, f):
    for l in C['lids']:
        for df, c in ((-1, 0.0), (1, 1.0), (3, 1.0), (6, 0.0)): lid_open(l, f + df, c)


# ---------------- posing ----------------
def rot(rig, bone, f, pitch=0.0, yaw=0.0, roll=0.0):
    """rotate a bone about ARMATURE axes through its head: pitch>0 = nose/tail-tip down (about +Y), yaw>0 = toward +Y side
    (about +Z), roll about +X. radians; keyframed as a local quaternion"""
    pb = rig.pose.bones[bone]; pb.rotation_mode = 'QUATERNION'
    M = pb.bone.matrix_local.to_3x3()
    Rw = (Quaternion((0, 0, 1), yaw) @ Quaternion((0, 1, 0), pitch) @ Quaternion((1, 0, 0), roll)).to_matrix()
    pb.rotation_quaternion = (M.inverted() @ Rw @ M).to_quaternion(); pb.keyframe_insert('rotation_quaternion', frame=f)


def neck(rig, f, dip=0.0, turn=0.0, head_pitch=0.0, head_turn=0.0, jaw=0.0, tilt=0.0):
    """dip > 0 lowers the head (spread over the 4 neck bones); turn > 0 swings head to the camel's left; jaw opens (rad)"""
    w = (0.18, 0.3, 0.3, 0.22)
    for i, k in enumerate(w): rot(rig, f'neck{i + 1}', f, pitch=dip * k, yaw=turn * k)
    rot(rig, 'head', f, pitch=head_pitch, yaw=head_turn, roll=tilt); rot(rig, 'jaw', f, pitch=jaw)
