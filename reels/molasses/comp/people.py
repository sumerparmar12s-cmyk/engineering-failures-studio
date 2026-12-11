"""1919 Boston people (MakeHuman / MPFB 2, CC0). make(spec) -> (rig, meshes). Run directly for a daylight line-up proof:
blender -b --python comp/people.py -- OUT.jpg"""
import bpy, math, sys, os, addon_utils
from mathutils import Vector
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService

C = lambda n: f'{n}/{n}.mhclo'
# identity sheets (keep fixed so characters never change between shots)
SPECS = {
    'worker': dict(age=0.55, weight=0.55, muscle=0.75, height=0.55, skin='middleage_caucasian_male', race=(0.0, 0.92, 0.08),
                   hair='short02', clothes=['toigo_fisherman_sweater', 'toigo_wool_pants', 'toigo_ankle_boots_male'], hat='cap', cap_col=(0.12, 0.11, 0.1),
                   tint={'sweater': (0.62, 0.25, 0.55)},
                   targets=(('chin-width-incr', 0.4), ('nose-scale-horiz-incr', 0.3), ('head-square', 0.4))),
    'clerk': dict(age=0.45, weight=0.45, muscle=0.5, height=0.6, skin='young_caucasian_male2', race=(0.0, 0.95, 0.05),
                  hair='short04', clothes=['male_elegantsuit01', 'toigo_ankle_boots_male'], hat='fedora', targets=(('chin-prominent-incr', 0.4), ('eyebrows-trans-down', 0.3))),
    'docker': dict(age=0.6, weight=0.65, muscle=0.85, height=0.5, skin='middleage_caucasian_male', race=(0.0, 0.85, 0.15),
                   hair='short01', clothes=['male_worksuit01', 'toigo_ankle_boots_male'], hat='cap', cap_col=(0.2, 0.17, 0.13),
                   tint={'worksuit': (0.5, 0.45, 0.38)},
                   targets=(('head-square', 0.6), ('neck-scale-horiz-incr', 0.5))),
    'painter': dict(age=0.5, weight=0.5, muscle=0.6, height=0.5, skin='middleage_caucasian_male', race=(0.0, 0.9, 0.1),
                    hair='short04', clothes=['male_worksuit01', 'toigo_ankle_boots_male'], hat='cap', cap_col=(0.55, 0.52, 0.47),
                    tint={'worksuit': (0.5, 0.25, 1.6)}, targets=(('chin-prominent-incr', 0.3), ('nose-scale-horiz-incr', 0.4))),
    'youth': dict(age=0.3, weight=0.4, muscle=0.5, height=0.45, skin='young_caucasian_male', race=(0.0, 0.9, 0.1),
                  hair='short03', clothes=['toigo_fisherman_sweater', 'toigo_wool_pants', 'toigo_ankle_boots_male'], hat='cap', cap_col=(0.25, 0.22, 0.2),
                  tint={'sweater': (0.08, 0.35, 0.7), 'pants': (0.5, 0.6, 1.3)}, targets=(('chin-width-incr', 0.2),)),
}


def _cap(rig, col, name, body):
    """1910s flat cap: flattened crown + short stiff brim, placed on the top of the skull and parented to the head bone"""
    import bmesh
    m = bpy.data.materials.new(name + '_capm'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.85
    nz = m.node_tree.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 180; bp = m.node_tree.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.25
    m.node_tree.links.new(nz.outputs['Fac'], bp.inputs['Height']); m.node_tree.links.new(bp.outputs[0], b.inputs['Normal'])
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg)
    vs = [ev.matrix_world @ v.co for v in ev.data.vertices]          # evaluated: phenotype shape keys applied
    zt = max(v.z for v in vs); topv = [v for v in vs if v.z > zt - 0.03]
    cx = sum(v.x for v in topv) / len(topv); cy = sum(v.y for v in topv) / len(topv)
    head = [v for v in vs if v.z > zt - 0.12]
    hx = max(abs(v.x - cx) for v in head); hy0 = min(v.y for v in head); hy1 = max(v.y for v in head)
    top = Vector((cx, (hy0 + hy1) / 2 + 0.005, zt))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=14, radius=1, location=(0, 0, 0)); cr = bpy.context.object
    bm = bmesh.new(); bm.from_mesh(cr.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.05], context='VERTS'); bm.to_mesh(cr.data); bm.free()
    cr.scale = (hx + 0.022, (hy1 - hy0) / 2 + 0.03, 0.075); cr.location = top + Vector((0, 0.0, -0.05))
    cr.rotation_euler = (math.radians(6), 0, 0)
    sl = cr.modifiers.new('s', 'SOLIDIFY'); sl.thickness = 0.006
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=1, depth=0.008, location=top + Vector((0, hy0 - top.y - 0.02, -0.055))); br = bpy.context.object
    br.scale = (hx * 0.95, 0.06, 1); br.rotation_euler = (math.radians(-10), 0, 0)
    bpy.context.view_layer.update()
    for o in (cr, br):
        o.data.materials.append(m); mw = o.matrix_world.copy()
        o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = 'head'; bpy.context.view_layer.update(); o.matrix_world = mw
    return [cr, br]


TINT = {}   # kind -> {mesh-name-substring: (hue, sat, val)}


def _tint(o, hsv):
    for ms in o.material_slots:
        m = ms.material
        if not m or not m.use_nodes: continue
        t = m.node_tree; b = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not b or not b.inputs['Base Color'].is_linked: continue
        l = b.inputs['Base Color'].links[0]; hs = t.nodes.new('ShaderNodeHueSaturation')
        hs.inputs['Hue'].default_value, hs.inputs['Saturation'].default_value, hs.inputs['Value'].default_value = hsv
        t.links.new(l.from_socket, hs.inputs['Color']); t.links.new(hs.outputs['Color'], b.inputs['Base Color'])


def make(kind, name=None, subdiv=0, loc=(0, 0, 0)):
    s = SPECS[kind]; name = name or kind
    info = HumanService._create_default_human_info_dict()
    a, c, f = s['race']
    info['phenotype'].update(gender=1.0, age=s['age'], muscle=s['muscle'], weight=s['weight'], height=s['height'], proportions=0.5, race=dict(asian=a, caucasian=c, african=f))
    clothes = [C(x) for x in s['clothes']] + ([C('fedora01')] if s.get('hat') == 'fedora' else [])
    info.update(skin_mhmat=f"{s['skin']}/{s['skin']}.mhmat", skin_material_type='ENHANCED_SSS', eyes='high-poly/high-poly.mhclo',
                eyebrows='eyebrow010/eyebrow010.mhclo', eyelashes='eyelashes01/eyelashes01.mhclo', hair=C(s['hair']),
                clothes=clothes, rig='default', alternative_materials={}, name=name,
                targets=[dict(target=t, value=v) for t, v in s.get('targets', ())])
    st = HumanService.get_default_deserialization_settings(); st['subdiv_levels'] = subdiv
    base = HumanService.deserialize_from_dict(info, st)
    rig = base.parent
    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]
    for o in meshes:
        for key, hsv in s.get('tint', {}).items():
            if key in o.name.lower(): _tint(o, hsv)
    if s.get('hat') == 'cap':
        body = next(o for o in meshes if o.name.lower().endswith('body') or 'body' in o.name.lower())
        meshes += _cap(rig, s.get('cap_col', (0.15, 0.14, 0.12)), name, body)
    return rig, meshes


if __name__ == '__main__' and '--' in sys.argv:
    sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio'); import lib
    out = lib.args()[0]
    sc = lib.setup(pct=50, spp=24, w=1920, h=1080)
    lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 1.0, rot=200)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy = 3.5; sun.rotation_euler = (math.radians(60), 0, math.radians(-20))
    lib.box('ground', -10, 10, -10, 10, -0.1, 0, lib.flat('g', (0.35, 0.34, 0.32), 0.9))
    for i, k in enumerate(SPECS):
        rig, ms = make(k, subdiv=1)
        rig.location = (-2.4 + i * 1.6, 0, 0)
    cam, tgt = lib.camera(50); cam.location = (0, -7.5, 1.3); tgt.location = (0, 0, 0.95)
    sc.render.filepath = out; bpy.ops.render.render(write_still=True)
