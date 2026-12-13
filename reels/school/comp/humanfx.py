"""Realism helpers for MPFB people: strand hair (particle curves), skin micro-detail, fabric recolour, chest print decal, face poses.
Reusable (copy to 3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio when tested)."""
import bpy, math, bmesh
from mathutils import Vector, Euler, Quaternion


def _ev_verts(body):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg)
    return [body.matrix_world.inverted() @ (ev.matrix_world @ v.co) for v in ev.data.vertices]


def _calibrate(body, ps, target):
    """advanced hair length follows emitter velocity: rescale the velocity factors so mean strand length = target"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg)
    p = next(x for x in ev.particle_systems if x.name == ps.particle_system.name)
    ls = [(q.hair_keys[-1].co - q.hair_keys[0].co).length for q in list(p.particles)[::37] if len(q.hair_keys) > 1]
    if not ls: return
    k = target / (sum(ls) / len(ls)); s = ps.particle_system.settings
    s.normal_factor *= k; s.object_align_factor = tuple(x * k for x in s.object_align_factor); s.tangent_factor *= k


def _in_body(body):
    g = body.vertex_groups.get('body')
    if not g: return lambda v: True
    return lambda v: any(x.group == g.index for x in v.groups)


def strand_hair(body, length=0.045, melanin=0.75, redness=0.25, count=9000, children=14, comb=(0.0, 0.55, -0.15), front=0.05, name='hair',
                hairline=0.065, back_drop=0.13, curly=0.0):
    """particle hair on the scalp of an MPFB body (object space, -Y is the face side in MPFB)"""
    me = body.data; ok = _in_body(body); vs = [v.co for v in me.vertices if ok(v)]
    zt = max(v.z for v in vs); head = [v for v in vs if v.z > zt - 0.25]
    cx = sum(v.x for v in head) / len(head)
    ymin = min(v.y for v in vs if v.z > zt - 0.12); ymax = max(v.y for v in vs if v.z > zt - 0.12); cy = (ymin + ymax) / 2; ry = (ymax - ymin) / 2
    vg = body.vertex_groups.new(name=name + '_scalp')
    for v in me.vertices:
        if not ok(v): continue
        p = v.co; dz = zt - p.z; fy = (p.y - cy) / ry          # fy -1 face side, +1 back of head
        lim = hairline + (back_drop - hairline) * max(0.0, min(1.0, (fy + 0.4) / 1.2))
        if fy < -0.75: lim = min(lim, hairline * 0.7)        # forehead hairline
        if dz < lim:
            vg.add([v.index], max(0.0, min(1.0, (lim - dz) / 0.012)), 'REPLACE')
    ps = body.modifiers.new(name, 'PARTICLE_SYSTEM'); body.modifiers.move(len(body.modifiers) - 1, len(body.modifiers) - 1)
    p = ps.particle_system; p.vertex_group_density = vg.name; s = p.settings
    s.type = 'HAIR'; s.count = count; s.hair_length = length; s.use_advanced_hair = True
    s.emit_from = 'FACE'; s.use_emit_random = True
    s.normal_factor = 0.35; s.object_align_factor = comb
    s.child_type = 'INTERPOLATED'; s.child_percent = 3; s.rendered_child_count = children
    s.clump_factor = 0.35; s.clump_shape = 0.2; s.roughness_1 = 0.004; s.roughness_1_size = 1.0; s.roughness_endpoint = 0.004; s.roughness_2 = 0.002
    if curly: s.kink = 'CURL'; s.kink_amplitude = 0.004 * curly; s.kink_frequency = 18
    s.root_radius = 1.0; s.tip_radius = 0.2; s.radius_scale = 0.0009; s.display_step = 3; s.render_step = 4
    s.child_length = 0.95; s.child_length_threshold = 0.3
    m = bpy.data.materials.new(name + '_mat'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    h = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); h.parametrization = 'MELANIN'
    h.inputs['Melanin'].default_value = melanin; h.inputs['Melanin Redness'].default_value = redness
    h.inputs['Roughness'].default_value = 0.35; h.inputs['Radial Roughness'].default_value = 0.4; h.inputs['Coat'].default_value = 0.1
    hi = nt.nodes.new('ShaderNodeHairInfo'); h.inputs['Random Roughness'].default_value = 0.3
    nt.links.new(h.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0])
    body.data.materials.append(m); s.material = len(body.data.materials)
    _calibrate(body, ps, length)
    return ps


def stubble(body, melanin=0.8, count=7000, name='stubble'):
    me = body.data; ok = _in_body(body); vs = [v.co for v in me.vertices if ok(v)]; zt = max(v.z for v in vs)
    head = [v for v in vs if v.z > zt - 0.26]; cx = sum(v.x for v in head) / len(head)
    ymin = min(v.y for v in head)
    vg = body.vertex_groups.new(name=name)
    for v in me.vertices:
        if not ok(v): continue
        p = v.co; dz = zt - p.z
        if 0.165 < dz < 0.245 and p.y < ymin + 0.07 and abs(p.x - cx) < 0.065:
            vg.add([v.index], 1.0, 'REPLACE')
    ps = body.modifiers.new(name, 'PARTICLE_SYSTEM'); p = ps.particle_system; p.vertex_group_density = vg.name; s = p.settings
    s.type = 'HAIR'; s.count = count; s.hair_length = 0.0025; s.use_advanced_hair = True; s.normal_factor = 1; s.child_type = 'NONE'
    s.root_radius = 1; s.tip_radius = 0.3; s.radius_scale = 0.0005; s.render_step = 2
    m = bpy.data.materials.new(name + '_m'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n)
    h = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); h.parametrization = 'MELANIN'; h.inputs['Melanin'].default_value = melanin
    nt.links.new(h.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0])
    body.data.materials.append(m); s.material = len(body.data.materials)
    _calibrate(body, ps, 0.0025)
    return ps


def skin_detail(body, bump=0.08, rough=0.42, flush=0.0):
    """add pores / micro bump and roughness variation inside the MPFB skin group"""
    for slot in body.material_slots:
        m = slot.material
        if not m or not m.use_nodes: continue
        grp = next((n for n in m.node_tree.nodes if n.type == 'GROUP'), None)
        t = grp.node_tree if grp else m.node_tree
        b = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not b or t.get('detail'): continue
        t['detail'] = 1
        tc = t.nodes.new('ShaderNodeTexCoord')
        nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 900; nz.inputs['Detail'].default_value = 4
        t.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        vo = t.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 1400; t.links.new(tc.outputs['Object'], vo.inputs['Vector'])
        mx = t.nodes.new('ShaderNodeMath'); mx.operation = 'MULTIPLY'; t.links.new(nz.outputs['Fac'], mx.inputs[0]); t.links.new(vo.outputs['Distance'], mx.inputs[1])
        bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.0005
        t.links.new(mx.outputs[0], bp.inputs['Height'])
        if b.inputs['Normal'].is_linked: t.links.new(b.inputs['Normal'].links[0].from_socket, bp.inputs['Normal'])
        t.links.new(bp.outputs[0], b.inputs['Normal'])
        n2 = t.nodes.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 60; t.links.new(tc.outputs['Object'], n2.inputs['Vector'])
        mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value = rough - 0.08; mr.inputs[4].default_value = rough + 0.1
        t.links.new(n2.outputs['Fac'], mr.inputs[0]); t.links.new(mr.outputs[0], b.inputs['Roughness'])


def fabric(o, rgb, scale=900, rough=0.85, sheen=0.5):
    """replace a clothing material with coloured knit fabric (keeps the original normal map if any)"""
    for slot in o.material_slots:
        m = bpy.data.materials.new(o.name + '_fab'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
        b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Sheen Tint'].default_value = (1, 1, 1, 1)
        old = slot.material
        if old and old.use_nodes:
            nm = next((n for n in old.node_tree.nodes if n.type == 'NORMAL_MAP'), None)
        tc = t.nodes.new('ShaderNodeTexCoord'); wv = t.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = scale; wv.wave_type = 'BANDS'
        wv.inputs['Distortion'].default_value = 2; t.links.new(tc.outputs['Object'], wv.inputs['Vector'])
        nz = t.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 25; t.links.new(tc.outputs['Object'], nz.inputs['Vector'])
        mx = t.nodes.new('ShaderNodeMath'); mx.operation = 'ADD'; t.links.new(wv.outputs['Fac'], mx.inputs[0]); t.links.new(nz.outputs['Fac'], mx.inputs[1])
        bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.15; t.links.new(mx.outputs[0], bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal'])
        cm = t.nodes.new('ShaderNodeMix'); cm.data_type = 'RGBA'; cm.blend_type = 'MULTIPLY'; cm.inputs['Factor'].default_value = 0.25
        cm.inputs[6].default_value = (*rgb, 1); t.links.new(nz.outputs['Color'], cm.inputs[7]); t.links.new(cm.outputs[2], b.inputs['Base Color'])
        slot.material = m


def chest_print(shirt, rig, img_path, width=0.2, z_off=0.0, name='print'):
    """flat print on the shirt front: plane shrink-wrapped onto the shirt, parented to the upper spine bone"""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ev = shirt.evaluated_get(dg)
    vs = [ev.matrix_world @ v.co for v in ev.data.vertices]
    zt = max(v.z for v in vs); zb = min(v.z for v in vs); cx = sum(v.x for v in vs) / len(vs)
    zc = zb + (zt - zb) * 0.68 + z_off
    band = [v for v in vs if abs(v.z - zc) < 0.03 and abs(v.x - cx) < 0.05]; yf = min(v.y for v in band)
    img = bpy.data.images.load(img_path); asp = img.size[1] / img.size[0]
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=24, y_subdivisions=12, size=1); p = bpy.context.object; p.name = name
    p.scale = (width, width * asp, 1); p.rotation_euler = (math.radians(90), 0, 0); p.location = (cx, yf - 0.03, zc)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    sw = p.modifiers.new('sw', 'SHRINKWRAP'); sw.target = shirt; sw.wrap_method = 'PROJECT'; sw.use_project_y = True
    sw.use_negative_direction = True; sw.use_positive_direction = True; sw.offset = 0.0015
    m = bpy.data.materials.new(name); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    tx = t.nodes.new('ShaderNodeTexImage'); tx.image = img
    t.links.new(tx.outputs['Color'], b.inputs['Base Color']); t.links.new(tx.outputs['Alpha'], b.inputs['Alpha']); b.inputs['Roughness'].default_value = 0.6
    m.blend_method = 'HASHED' if hasattr(m, 'blend_method') else None
    p.data.materials.append(m)
    mw = p.matrix_world.copy(); p.parent = rig; p.parent_type = 'BONE'; p.parent_bone = 'spine02'
    bpy.context.view_layer.update(); p.matrix_world = mw
    return p


def bone(rig, n): return rig.pose.bones.get(n)


def rot(rig, n, x=0, y=0, z=0, f=None):
    b = rig.pose.bones.get(n)
    if not b: return
    b.rotation_mode = 'XYZ'; b.rotation_euler = (x, y, z)
    if f is not None: b.keyframe_insert('rotation_euler', frame=f)


def face(rig, f=None, jaw=0.0, smile=0.0, squint=0.0, brow=0.0, sgn=1.0, lev=1.0):
    """jaw: open (rad, ~0.3 wide), smile: mouth corners back/up 0..1, squint: eyes squeezed 0..1 (calibrated on the MPFB default rig)"""
    rot(rig, 'jaw', x=jaw, f=f)
    for s in ('L', 'R'):
        m = 1 if s == 'L' else -1
        rot(rig, f'risorius02.{s}', z=sgn * m * 0.5 * smile, f=f); rot(rig, f'risorius03.{s}', z=sgn * m * 0.5 * smile, f=f)
        rot(rig, f'levator05.{s}', x=lev * 0.35 * smile, f=f); rot(rig, f'levator06.{s}', x=lev * 0.3 * smile, f=f)
        rot(rig, f'orbicularis03.{s}', x=-0.4 * squint, f=f); rot(rig, f'orbicularis04.{s}', x=0.4 * squint, f=f)
        rot(rig, f'temporalis01.{s}', x=0.2 * brow, f=f)


def aim(rig, n, d, f=None, roll=0.0):
    """point bone n along direction d (armature space, ignoring parent pose); keyed if f is given"""
    from mathutils import Vector, Quaternion
    b = rig.pose.bones.get(n)
    if not b: return
    ml = b.bone.matrix_local.to_3x3(); yr = ml.col[1].normalized()
    q = yr.rotation_difference(Vector(d).normalized())
    loc = ml.inverted() @ q.to_matrix() @ ml
    qq = loc.to_quaternion()
    if roll: qq = qq @ Quaternion((0, 1, 0), roll)
    b.rotation_mode = 'QUATERNION'; b.rotation_quaternion = qq
    if f is not None: b.keyframe_insert('rotation_quaternion', frame=f)


def scalp_tint(body, vg='hair_scalp', rgb=(0.05, 0.03, 0.015), power=0.6):
    """darken the skin under strand hair (no bald/orange patches where the strands thin out)"""
    for slot in body.material_slots:
        m = slot.material
        if not m or not m.use_nodes: continue
        grp = next((n for n in m.node_tree.nodes if n.type == 'GROUP'), None)
        t = grp.node_tree if grp else m.node_tree
        b = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not b or t.get('scalp'): continue
        t['scalp'] = 1
        at = t.nodes.new('ShaderNodeAttribute'); at.attribute_name = vg
        pw = t.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = power; pw.use_clamp = True
        t.links.new(at.outputs['Fac'], pw.inputs[0])
        mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['B'].default_value = (*rgb, 1)
        t.links.new(pw.outputs[0], mx.inputs['Factor'])
        bc = b.inputs['Base Color']
        if bc.is_linked: t.links.new(bc.links[0].from_socket, mx.inputs['A'])
        else: mx.inputs['A'].default_value = bc.default_value
        t.links.new(mx.outputs['Result'], bc)
        sw = t.nodes.new('ShaderNodeMath'); sw.operation = 'MULTIPLY'; t.links.new(pw.outputs[0], sw.inputs[0]); sw.inputs[1].default_value = -1
        sa = t.nodes.new('ShaderNodeMath'); sa.operation = 'ADD'; sa.use_clamp = True; t.links.new(sw.outputs[0], sa.inputs[0])
        sb = b.inputs['Subsurface Weight']; sa.inputs[1].default_value = sb.default_value
        if not sb.is_linked: t.links.new(sa.outputs[0], sb)
