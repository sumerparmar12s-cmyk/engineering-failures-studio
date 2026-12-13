"""Christmas-ban reel people (modern family + 1659 Puritan constable) and 1919 Boston people (MakeHuman / MPFB 2, CC0). make(spec) -> (rig, meshes). Run directly for a daylight line-up proof:
blender -b --python comp/people.py -- OUT.jpg"""
import bpy, math, sys, os, addon_utils
from mathutils import Vector
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService

C = lambda n: f'{n}/{n}.mhclo'
# identity sheets (keep fixed so characters never change between shots)
SPECS = {
    'skid': dict(gender=1.0, age=0.14, weight=0.45, muscle=0.4, height=0.4, skin='young_caucasian_male', race=(0.0, 0.9, 0.1),
                 hair='short04', clothes=['elvs_crude_t-shirt_male', 'cortu_jeans_shorts'], targets=(('nose-scale-horiz-decr', 0.2),)),
    'smom': dict(gender=0.0, age=0.38, weight=0.48, muscle=0.4, height=0.45, skin='young_caucasian_female', race=(0.0, 0.9, 0.1),
                 hair='ponytail01', clothes=['joepal_crude_t-shirt_female', 'toigo_wool_pants', 'toigo_ballet_flats']),
    'sneigh': dict(gender=1.0, age=0.7, weight=0.62, muscle=0.5, height=0.52, skin='old_caucasian_male', race=(0.0, 0.95, 0.05),
                   hair='short01', clothes=['namuhekam_male_polo_shirt', 'cortu_cargo_pants', 'shoes02']),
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
    # --- tickle reel (2026 US college roommates) ---
    'roomie': dict(gender=1.0, age=0.28, weight=0.5, muscle=0.55, height=0.55, skin='young_caucasian_male2', race=(0.0, 0.9, 0.1),
                   hair='short02', clothes=['elvs_crude_t-shirt_male', 'cortu_jeans_shorts'],
                   paint={'t-shirt': (0.55, 0.56, 0.58)}, targets=(('chin-width-incr', 0.3), ('nose-scale-horiz-incr', 0.2))),
    'op': dict(gender=1.0, age=0.3, weight=0.45, muscle=0.6, height=0.6, skin='young_african_male', race=(0.0, 0.15, 0.85),
               hair='short01', clothes=['toigo_basic_tucked_t-shirt', 'cortu_cargo_pants', 'shoes06'],
               paint={'t-shirt': (0.06, 0.12, 0.3), 'cargo': (0.36, 0.33, 0.26)}),
    # --- Christmas-ban reel (bright, colourful): paint = solid fabric colour, texture keeps only its weave shading ---
    'dad': dict(gender=1.0, age=0.5, weight=0.55, muscle=0.55, height=0.55, skin='middleage_caucasian_male', race=(0.0, 0.9, 0.1),
                hair='short02', clothes=['toigo_fisherman_sweater', 'toigo_wool_pants', 'shoes02'],
                paint={'sweater': (0.62, 0.05, 0.05), 'pants': (0.16, 0.14, 0.13)}, targets=(('chin-width-incr', 0.3),)),
    'mom': dict(gender=0.0, age=0.45, weight=0.45, muscle=0.4, height=0.45, skin='young_caucasian_female', race=(0.0, 0.9, 0.1),
                hair='ponytail01', clothes=['female_elegantsuit01', 'toigo_flats'],
                paint={'elegantsuit': (0.04, 0.36, 0.12)}),
    'kid': dict(gender=1.0, age=0.16, weight=0.45, muscle=0.4, height=0.45, skin='young_caucasian_male', race=(0.0, 0.9, 0.1),
                hair='short03', clothes=['toigo_fisherman_sweater', 'toigo_wool_pants', 'shoes01'],
                paint={'sweater': (0.85, 0.55, 0.05), 'pants': (0.08, 0.14, 0.38)}),
    'constable': dict(gender=1.0, age=0.6, weight=0.5, muscle=0.6, height=0.65, skin='middleage_caucasian_male', race=(0.0, 0.95, 0.05),
                      hair='short04', clothes=['male_elegantsuit01', 'toigo_ankle_boots_male'], hat='capotain', collar=True,
                      paint={'elegantsuit': (0.2, 0.11, 0.06)}, targets=(('chin-prominent-incr', 0.5), ('nose-scale-vert-incr', 0.4))),
    # 1659 colonists: Puritans wore russet, green, blue, mustard (not all black) - kept bright on purpose
    'pur_m1': dict(gender=1.0, age=0.5, weight=0.5, muscle=0.55, height=0.55, skin='middleage_caucasian_male', race=(0.0, 0.95, 0.05),
                   hair='short02', clothes=['male_elegantsuit01', 'toigo_ankle_boots_male'], hat='capotain', collar=True,
                   paint={'elegantsuit': (0.12, 0.32, 0.14)}, targets=(('chin-width-incr', 0.4),)),
    'pur_m2': dict(gender=1.0, age=0.35, weight=0.45, muscle=0.6, height=0.5, skin='young_caucasian_male', race=(0.0, 0.9, 0.1),
                   hair='short03', clothes=['toigo_fisherman_sweater', 'toigo_wool_pants', 'toigo_ankle_boots_male'], hat='capotain', collar=True,
                   paint={'sweater': (0.55, 0.22, 0.07), 'pants': (0.3, 0.2, 0.1)}),
    'pur_f1': dict(gender=0.0, age=0.45, weight=0.5, muscle=0.4, height=0.45, skin='young_caucasian_female', race=(0.0, 0.9, 0.1),
                   hair='ponytail01', clothes=['female_elegantsuit01', 'toigo_flats'], coif=True, collar=True,
                   paint={'elegantsuit': (0.1, 0.2, 0.55)}),
    'pur_f2': dict(gender=0.0, age=0.3, weight=0.45, muscle=0.4, height=0.42, skin='young_caucasian_female', race=(0.0, 0.9, 0.1),
                   hair='ponytail01', clothes=['female_elegantsuit01', 'toigo_flats'], coif=True, collar=True,
                   paint={'elegantsuit': (0.62, 0.38, 0.06)}),
    # 1870 Boston schoolroom
    'pupil1': dict(gender=1.0, age=0.18, weight=0.45, muscle=0.4, height=0.45, skin='young_caucasian_male', race=(0.0, 0.9, 0.1),
                   hair='short02', clothes=['toigo_fisherman_sweater', 'toigo_wool_pants', 'shoes01'], paint={'sweater': (0.12, 0.3, 0.65), 'pants': (0.25, 0.2, 0.15)}),
    'pupil2': dict(gender=0.0, age=0.18, weight=0.45, muscle=0.35, height=0.45, skin='young_caucasian_female', race=(0.0, 0.9, 0.1),
                   hair='ponytail01', clothes=['female_elegantsuit01', 'toigo_flats'], paint={'elegantsuit': (0.7, 0.08, 0.1)}),
    'pupil3': dict(gender=1.0, age=0.17, weight=0.5, muscle=0.4, height=0.42, skin='young_caucasian_male2', race=(0.0, 0.95, 0.05),
                   hair='short03', clothes=['toigo_fisherman_sweater', 'toigo_wool_pants', 'shoes01'], paint={'sweater': (0.15, 0.48, 0.2), 'pants': (0.2, 0.18, 0.2)}),
    'pupil4': dict(gender=0.0, age=0.17, weight=0.45, muscle=0.35, height=0.42, skin='young_caucasian_female', race=(0.0, 0.9, 0.1),
                   hair='ponytail01', clothes=['female_elegantsuit01', 'toigo_flats'], paint={'elegantsuit': (0.85, 0.6, 0.1)}),
    'teacher': dict(gender=0.0, age=0.5, weight=0.5, muscle=0.4, height=0.5, skin='young_caucasian_female', race=(0.0, 0.9, 0.1),
                    hair='ponytail01', clothes=['female_elegantsuit01', 'toigo_flats'], paint={'elegantsuit': (0.45, 0.12, 0.4)}),
    'wass1': dict(gender=1.0, age=0.4, weight=0.6, muscle=0.6, height=0.5, skin='middleage_caucasian_male', race=(0.0, 0.9, 0.1),
                  hair='short01', clothes=['toigo_fisherman_sweater', 'toigo_wool_pants', 'toigo_ankle_boots_male'], hat='cap', cap_col=(0.6, 0.1, 0.08),
                  paint={'sweater': (0.15, 0.4, 0.2), 'pants': (0.35, 0.24, 0.12)}, targets=(('head-square', 0.4),)),
    'wass2': dict(gender=1.0, age=0.3, weight=0.4, muscle=0.5, height=0.55, skin='young_caucasian_male2', race=(0.0, 0.95, 0.05),
                  hair='short04', clothes=['toigo_fisherman_sweater', 'toigo_wool_pants', 'toigo_ankle_boots_male'], hat='cap', cap_col=(0.12, 0.2, 0.45),
                  paint={'sweater': (0.7, 0.45, 0.08), 'pants': (0.2, 0.15, 0.1)}),
    'wass3': dict(gender=1.0, age=0.55, weight=0.7, muscle=0.5, height=0.48, skin='middleage_caucasian_male', race=(0.0, 0.85, 0.15),
                  hair='short02', clothes=['toigo_fisherman_sweater', 'toigo_wool_pants', 'toigo_ankle_boots_male'], hat='cap', cap_col=(0.3, 0.2, 0.1),
                  paint={'sweater': (0.6, 0.08, 0.08), 'pants': (0.2, 0.2, 0.25)}, targets=(('chin-prominent-incr', 0.3),)),
    # --- 1970 Oregon beach (exploding whale reel): bright 70s colours ---
    'owner': dict(gender=1.0, age=0.55, weight=0.55, muscle=0.55, height=0.55, skin='middleage_caucasian_male', race=(0.0, 0.92, 0.08),
                  hair='short02', clothes=['male_casualsuit03', 'shoes02'], paint={'casualsuit': (0.08, 0.42, 0.45)}, targets=(('chin-width-incr', 0.3),)),
    'veteran': dict(gender=1.0, age=0.5, weight=0.5, muscle=0.7, height=0.6, skin='middleage_caucasian_male', race=(0.0, 0.9, 0.1),
                    hair='short01', clothes=['male_worksuit01', 'toigo_ankle_boots_male'], hat='cap', cap_col=(0.22, 0.26, 0.12),
                    paint={'worksuit': (0.3, 0.34, 0.14)}, targets=(('head-square', 0.5), ('chin-prominent-incr', 0.3))),
    'hw1': dict(gender=1.0, age=0.45, weight=0.6, muscle=0.75, height=0.55, skin='middleage_caucasian_male', race=(0.0, 0.9, 0.1),
                hair='short01', clothes=['male_worksuit01', 'toigo_ankle_boots_male'], hat='hardhat', hard_col=(0.95, 0.75, 0.05),
                paint={'worksuit': (0.85, 0.35, 0.05)}, targets=(('head-square', 0.4),)),
    'hw2': dict(gender=1.0, age=0.35, weight=0.5, muscle=0.65, height=0.5, skin='young_caucasian_male2', race=(0.0, 0.95, 0.05),
                hair='short03', clothes=['male_worksuit01', 'toigo_ankle_boots_male'], hat='hardhat', hard_col=(0.95, 0.95, 0.92),
                paint={'worksuit': (0.85, 0.35, 0.05)}),
    'cr_m1': dict(gender=1.0, age=0.4, weight=0.5, muscle=0.5, height=0.5, skin='young_caucasian_male', race=(0.0, 0.9, 0.1),
                  hair='short04', clothes=['male_casualsuit01', 'shoes01'], paint={'casualsuit': (0.8, 0.55, 0.06)}),
    'cr_m2': dict(gender=1.0, age=0.3, weight=0.45, muscle=0.5, height=0.55, skin='young_caucasian_male2', race=(0.0, 0.85, 0.15),
                  hair='short03', clothes=['male_casualsuit02', 'shoes01'], paint={'casualsuit': (0.7, 0.12, 0.08)}),
    'cr_f1': dict(gender=0.0, age=0.4, weight=0.45, muscle=0.4, height=0.45, skin='young_caucasian_female', race=(0.0, 0.9, 0.1),
                  hair='bob02', clothes=['female_casualsuit01', 'toigo_flats'], paint={'casualsuit': (0.12, 0.45, 0.7)}),
    'cr_f2': dict(gender=0.0, age=0.3, weight=0.4, muscle=0.4, height=0.48, skin='young_caucasian_female', race=(0.0, 0.9, 0.1),
                  hair='long01', clothes=['female_casualsuit02', 'toigo_flats'], paint={'casualsuit': (0.85, 0.4, 0.55)}),
    'cr_k1': dict(gender=1.0, age=0.15, weight=0.45, muscle=0.4, height=0.45, skin='young_caucasian_male', race=(0.0, 0.9, 0.1),
                  hair='short03', clothes=['toigo_fisherman_sweater', 'toigo_wool_pants', 'shoes01'], paint={'sweater': (0.15, 0.55, 0.25), 'pants': (0.1, 0.18, 0.45)}),
    # --- 1896 Crush, Texas (bright Sunday-best colours) ---
    'crush': dict(gender=1.0, age=0.5, weight=0.5, muscle=0.55, height=0.6, skin='middleage_caucasian_male', race=(0.0, 0.95, 0.05),
                  hair='short04', clothes=['male_elegantsuit01', 'toigo_ankle_boots_male'], hat='boater', straw=(0.95, 0.93, 0.88), band=(0.05, 0.05, 0.05), crown=0.1,
                  paint={'elegantsuit': (0.16, 0.17, 0.2)}, targets=(('chin-prominent-incr', 0.4), ('nose-scale-vert-incr', 0.2))),
    'eng1': dict(gender=1.0, age=0.4, weight=0.55, muscle=0.75, height=0.55, skin='middleage_caucasian_male', race=(0.0, 0.9, 0.1),
                 hair='short01', clothes=['male_worksuit01', 'toigo_ankle_boots_male'], hat='cap', cap_col=(0.2, 0.25, 0.45),
                 paint={'worksuit': (0.18, 0.3, 0.55)}, targets=(('head-square', 0.4),)),
    'eng_old': dict(gender=1.0, age=0.85, weight=0.55, muscle=0.6, height=0.55, skin='old_caucasian_male', race=(0.0, 0.92, 0.08),
                    hair='short02', clothes=['male_worksuit01', 'toigo_ankle_boots_male'], hat='cap', cap_col=(0.55, 0.55, 0.6),
                    paint={'worksuit': (0.25, 0.38, 0.62)}, targets=(('chin-prominent-incr', 0.3), ('nose-scale-vert-incr', 0.3))),
    'photog': dict(gender=1.0, age=0.4, weight=0.45, muscle=0.5, height=0.55, skin='young_caucasian_male2', race=(0.0, 0.95, 0.05),
                   hair='short03', clothes=['male_elegantsuit01', 'shoes02'], hat='boater', paint={'elegantsuit': (0.5, 0.36, 0.2)}),
    'sp_m1': dict(gender=1.0, age=0.45, weight=0.55, muscle=0.5, height=0.55, skin='middleage_caucasian_male', race=(0.0, 0.9, 0.1),
                  hair='short02', clothes=['male_elegantsuit01', 'shoes01'], hat='boater', band=(0.6, 0.06, 0.05), paint={'elegantsuit': (0.62, 0.5, 0.32)}),
    'sp_m2': dict(gender=1.0, age=0.3, weight=0.45, muscle=0.5, height=0.55, skin='young_african_male', race=(0.0, 0.1, 0.9),
                  hair='short01', clothes=['male_casualsuit02', 'shoes01'], hat='boater', paint={'casualsuit': (0.22, 0.35, 0.6)}),
    'sp_m3': dict(gender=1.0, age=0.6, weight=0.65, muscle=0.5, height=0.5, skin='middleage_caucasian_male', race=(0.0, 0.85, 0.15),
                  hair='short04', clothes=['male_casualsuit01', 'shoes01'], hat='fedora', paint={'casualsuit': (0.55, 0.12, 0.1)}),
    'sp_m4': dict(gender=1.0, age=0.25, weight=0.4, muscle=0.55, height=0.6, skin='young_caucasian_male', race=(0.0, 0.9, 0.1),
                  hair='short03', clothes=['toigo_fisherman_sweater', 'toigo_wool_pants', 'toigo_ankle_boots_male'], hat='cap', cap_col=(0.4, 0.3, 0.2),
                  paint={'sweater': (0.85, 0.85, 0.8), 'pants': (0.3, 0.25, 0.2)}),
    'sp_f1': dict(gender=0.0, age=0.35, weight=0.45, muscle=0.4, height=0.45, skin='young_caucasian_female', race=(0.0, 0.9, 0.1),
                  hair='ponytail01', clothes=['female_elegantsuit01', 'toigo_flats'], skirt=(0.95, 0.93, 0.88), hat='ladyhat', paint={'elegantsuit': (0.95, 0.93, 0.88)}),
    'sp_f2': dict(gender=0.0, age=0.45, weight=0.5, muscle=0.4, height=0.45, skin='middleage_african_female', race=(0.0, 0.1, 0.9),
                  hair='ponytail01', clothes=['female_elegantsuit01', 'toigo_flats'], skirt=(0.15, 0.45, 0.7), hat='ladyhat', band=(0.95, 0.75, 0.1), paint={'elegantsuit': (0.15, 0.45, 0.7)}),
    'sp_f3': dict(gender=0.0, age=0.28, weight=0.4, muscle=0.4, height=0.48, skin='young_caucasian_female', race=(0.0, 0.9, 0.1),
                  hair='ponytail01', clothes=['female_elegantsuit01', 'toigo_flats'], skirt=(0.9, 0.55, 0.6), hat='ladyhat', band=(0.1, 0.4, 0.8), paint={'elegantsuit': (0.9, 0.55, 0.6)}),
    'sp_f4': dict(gender=0.0, age=0.4, weight=0.5, muscle=0.4, height=0.45, skin='young_caucasian_female', race=(0.0, 0.9, 0.1),
                  hair='ponytail01', clothes=['female_elegantsuit01', 'toigo_flats'], skirt=(0.95, 0.78, 0.25), hat='ladyhat', band=(0.2, 0.55, 0.25), paint={'elegantsuit': (0.95, 0.78, 0.25)}),
    'sp_k1': dict(gender=1.0, age=0.15, weight=0.45, muscle=0.4, height=0.45, skin='young_caucasian_male', race=(0.0, 0.9, 0.1),
                  hair='short03', clothes=['toigo_fisherman_sweater', 'toigo_wool_pants', 'shoes01'], hat='cap', cap_col=(0.3, 0.25, 0.2),
                  paint={'sweater': (0.9, 0.85, 0.75), 'pants': (0.35, 0.25, 0.15)}),
}


def _coif(rig, name, body):
    """white linen coif (1650s woman's cap): covers the back and top of the head, open at the face"""
    import bmesh
    linen = bpy.data.materials.new(name + '_coif'); linen.use_nodes = True; b = linen.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.92, 0.9, 0.85, 1); b.inputs['Roughness'].default_value = 0.75
    cx, cy, zt, hx, hy0, hy1 = _headbox(body); ry = (hy1 - hy0) / 2
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0); o = bpy.context.object
    o.scale = (hx + 0.018, ry + 0.02, 0.125); o.location = (cx, cy + 0.008, zt - 0.1); bpy.ops.object.transform_apply(scale=True)
    bm = bmesh.new(); bm.from_mesh(o.data)
    kill = [v for v in bm.verts if v.co.y < -ry * 0.25 or v.co.z < -0.06]          # open face, stops at the neck
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(o.data); bm.free()
    for pp in o.data.polygons: pp.use_smooth = True
    sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.004; o.data.materials.append(linen)
    _parent([o], rig, 'head'); return [o]


def _headbox(body):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg)
    vs = [ev.matrix_world @ v.co for v in ev.data.vertices]
    zt = max(v.z for v in vs); topv = [v for v in vs if v.z > zt - 0.03]
    cx = sum(v.x for v in topv) / len(topv)
    head = [v for v in vs if v.z > zt - 0.12]
    hx = max(abs(v.x - cx) for v in head); hy0 = min(v.y for v in head); hy1 = max(v.y for v in head)
    return cx, (hy0 + hy1) / 2, zt, hx, hy0, hy1


def _parent(objs, rig, bone):
    bpy.context.view_layer.update()
    for o in objs:
        mw = o.matrix_world.copy(); o.parent = rig; o.parent_type = 'BONE'; o.parent_bone = bone
        bpy.context.view_layer.update(); o.matrix_world = mw


def _boater(rig, name, body, col=(0.86, 0.72, 0.42), band=(0.08, 0.1, 0.3), wide=False, crown=0.085):
    """1890s straw boater (flat crown, flat brim, ribbon band); wide=True: lady's wide-brim summer hat with a ribbon + flower"""
    import bmesh
    st = bpy.data.materials.new(name + '_straw'); st.use_nodes = True; t = st.node_tree; b = t.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.7
    wv = t.nodes.new('ShaderNodeTexWave'); wv.inputs['Scale'].default_value = 60; wv.wave_type = 'RINGS'
    bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.3; t.links.new(wv.outputs['Fac'], bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal'])
    bm_ = bpy.data.materials.new(name + '_ribbon'); bm_.use_nodes = True; bm_.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*band, 1)
    cx, cy, zt, hx, hy0, hy1 = _headbox(body); ry = (hy1 - hy0) / 2
    base = Vector((cx, cy + 0.008, zt - 0.055))
    rx = hx + 0.012; rr = ry + 0.012
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=1, depth=crown, location=base + Vector((0, 0, crown / 2))); cr = bpy.context.object
    cr.scale = (rx, rr, 1); bpy.ops.object.transform_apply(scale=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1, depth=0.006, location=base + Vector((0, 0, 0.004))); br = bpy.context.object
    k = 2.3 if wide else 1.55; br.scale = (rx * k, rr * k, 1); bpy.ops.object.transform_apply(scale=True)
    if wide: br.rotation_euler.x = math.radians(-6)
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=1, depth=0.028, location=base + Vector((0, 0, 0.022))); rb = bpy.context.object
    rb.scale = (rx + 0.003, rr + 0.003, 1); bpy.ops.object.transform_apply(scale=True)
    objs = [cr, br, rb]
    for o in (cr, br): o.data.materials.append(st)
    rb.data.materials.append(bm_)
    if wide:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.03, location=base + Vector((rx * 0.8, -rr * 0.5, 0.03))); fl = bpy.context.object
        fm = bpy.data.materials.new(name + '_flower'); fm.use_nodes = True; fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.95, 0.35, 0.45, 1)
        fl.data.materials.append(fm); objs.append(fl)
    for o in objs:
        for pp in o.data.polygons: pp.use_smooth = abs(pp.normal.z) < 0.5
    _parent(objs, rig, 'head'); return objs


def _skirt(rig, name, body, col):
    """1890s floor-length skirt: flared cone from the waist to just above the ground, parented to the hip (root) bone"""
    import bmesh
    m = bpy.data.materials.new(name + '_skirt'); m.use_nodes = True; t = m.node_tree; b = t.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.8; b.inputs['Sheen Weight'].default_value = 0.4
    nz = t.nodes.new('ShaderNodeTexWave'); nz.inputs['Scale'].default_value = 14; nz.inputs['Distortion'].default_value = 3; nz.bands_direction = 'X'
    bp = t.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.06; t.links.new(nz.outputs['Fac'], bp.inputs['Height']); t.links.new(bp.outputs[0], b.inputs['Normal'])
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg)
    vs = [ev.matrix_world @ v.co for v in ev.data.vertices]
    hip = rig.matrix_world @ rig.pose.bones['root'].head
    zw = hip.z + 0.12
    cx, cy = hip.x, hip.y - 0.01; rx, ry = 0.195, 0.155
    me = bpy.data.meshes.new(name + '_skirt'); o = bpy.data.objects.new(name + '_skirt', me); bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new(); seg = 40; rows = []
    for j, u in enumerate((0.0, 0.15, 0.4, 0.7, 1.0)):
        z = zw - (zw - 0.04) * u; k = 1 + 0.75 * u ** 1.3
        rows.append([bm.verts.new((cx + rx * k * math.cos(2 * math.pi * i / seg) * (1 + 0.04 * u * math.sin(i * 1.7)),
                                   cy + ry * k * 1.1 * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for a_, b_ in zip(rows, rows[1:]):
        for i in range(seg): bm.faces.new([a_[i], a_[(i + 1) % seg], b_[(i + 1) % seg], b_[i]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    for pp in me.polygons: pp.use_smooth = True
    o.modifiers.new('s', 'SOLIDIFY').thickness = 0.008; o.data.materials.append(m)
    _parent([o], rig, 'root'); return [o]


def _capotain(rig, name, body):
    """1650s Puritan capotain: tall, slightly tapered crown, flat brim, ribbon band with a brass buckle (dark brown felt, not black)"""
    felt = bpy.data.materials.new(name + '_felt'); felt.use_nodes = True; b = felt.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.11, 0.075, 0.05, 1); b.inputs['Roughness'].default_value = 0.8
    band = bpy.data.materials.new(name + '_band'); band.use_nodes = True; band.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.05, 0.04, 0.035, 1)
    brass = bpy.data.materials.new(name + '_brass'); brass.use_nodes = True; bb = brass.node_tree.nodes['Principled BSDF']
    bb.inputs['Base Color'].default_value = (0.85, 0.62, 0.25, 1); bb.inputs['Metallic'].default_value = 1.0; bb.inputs['Roughness'].default_value = 0.3
    cx, cy, zt, hx, hy0, hy1 = _headbox(body); ry = (hy1 - hy0) / 2
    base = Vector((cx, cy + 0.005, zt - 0.055))
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=1.0, radius2=0.86, depth=1.0); cr = bpy.context.object
    cr.scale = (hx + 0.02, ry + 0.022, 0.2); cr.location = base + Vector((0, 0, 0.1)); cr.data.materials.append(felt)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1.0, depth=0.008); br = bpy.context.object
    br.scale = (hx + 0.085, ry + 0.09, 1); br.location = base + Vector((0, 0, 0.004)); br.data.materials.append(felt)
    bpy.ops.mesh.primitive_cone_add(vertices=40, radius1=1.0, radius2=0.97, depth=1.0); bd = bpy.context.object
    bd.scale = (hx + 0.024, ry + 0.026, 0.035); bd.location = base + Vector((0, 0, 0.026)); bd.data.materials.append(band)
    bpy.ops.mesh.primitive_cube_add(size=1); bk = bpy.context.object
    bk.scale = (0.035, 0.006, 0.03); bk.location = base + Vector((0, hy0 - cy - 0.026, 0.026)); bk.data.materials.append(brass)
    for o in (cr, br, bd):
        for pp in o.data.polygons: pp.use_smooth = True
    objs = [cr, br, bd, bk]; _parent(objs, rig, 'head'); return objs


def _collar(rig, name, body):
    """white falling-band collar on the chest, under the chin"""
    linen = bpy.data.materials.new(name + '_linen'); linen.use_nodes = True; b = linen.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (0.9, 0.88, 0.82, 1); b.inputs['Roughness'].default_value = 0.7
    bpy.context.view_layer.update(); M = rig.matrix_world; pb = rig.pose.bones
    n = M @ pb['neck01'].head; s1 = M @ pb['spine01'].head
    dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg)
    zc = n.z - 0.02
    ring = [ev.matrix_world @ v.co for v in ev.data.vertices if abs((ev.matrix_world @ v.co).z - zc) < 0.012 and abs((ev.matrix_world @ v.co).x - n.x) < 0.12]
    fy = min(v.y for v in ring) if ring else n.y - 0.08
    import bmesh
    me = bpy.data.meshes.new(name + '_collar'); o = bpy.data.objects.new(name + '_collar', me); bpy.context.scene.collection.objects.link(o)
    bm = bmesh.new()
    pts = [(-0.07, 0.0, 0.0), (0.07, 0.0, 0.0), (0.09, -0.01, -0.11), (-0.09, -0.01, -0.11)]
    vs = [bm.verts.new(Vector((n.x + x, fy - 0.03 + y - 0.035 * (z / -0.13), zc + z))) for x, y, z in pts]
    bm.faces.new(vs); bm.to_mesh(me); bm.free()
    sd = o.modifiers.new('s', 'SOLIDIFY'); sd.thickness = 0.004; o.data.materials.append(linen)
    _parent([o], rig, 'spine01'); return [o]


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


def _hardhat(rig, col, name, body):
    """1970 hard hat: smooth dome with a centre ridge and a short all-round brim (glossy plastic)"""
    import bmesh
    m = bpy.data.materials.new(name + '_hh'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.35
    cx, cy, zt, hx, hy0, hy1 = _headbox(body); ry = (hy1 - hy0) / 2
    top = Vector((cx, (hy0 + hy1) / 2 + 0.005, zt))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1); cr = bpy.context.object
    bm = bmesh.new(); bm.from_mesh(cr.data); bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.02], context='VERTS'); bm.to_mesh(cr.data); bm.free()
    cr.scale = (hx + 0.03, ry + 0.035, 0.115); cr.location = top + Vector((0, 0, -0.085))
    cr.modifiers.new('s', 'SOLIDIFY').thickness = 0.006
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=1, depth=0.008); br = bpy.context.object
    br.scale = (hx + 0.05, ry + 0.07, 1); br.location = top + Vector((0, -0.012, -0.083))
    bpy.ops.mesh.primitive_cube_add(size=1); rd = bpy.context.object
    rd.scale = (0.022, 2 * ry + 0.06, 0.02); rd.location = top + Vector((0, 0, 0.022))
    for o in (cr, br, rd):
        o.data.materials.append(m)
        for pp in o.data.polygons: pp.use_smooth = True
    objs = [cr, br, rd]; _parent(objs, rig, 'head'); return objs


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


def _paint(o, rgb):
    for ms in o.material_slots:
        m = ms.material
        if not m or not m.use_nodes: continue
        t = m.node_tree; b = next((n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not b: continue
        src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].is_linked else None
        mr = t.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value = 0.6; mr.inputs[4].default_value = 1.15
        if src is not None:
            bw = t.nodes.new('ShaderNodeRGBToBW'); t.links.new(src, bw.inputs[0]); t.links.new(bw.outputs[0], mr.inputs[0])
        else: mr.inputs[0].default_value = 0.6
        mx = t.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
        mx.inputs[6].default_value = (*rgb, 1); t.links.new(mr.outputs[0], mx.inputs[7]); t.links.new(mx.outputs[2], b.inputs['Base Color'])


def make(kind, name=None, subdiv=0, loc=(0, 0, 0)):
    s = SPECS[kind]; name = name or kind
    info = HumanService._create_default_human_info_dict()
    a, c, f = s['race']
    info['phenotype'].update(gender=s.get('gender', 1.0), age=s['age'], muscle=s['muscle'], weight=s['weight'], height=s['height'], proportions=0.5, race=dict(asian=a, caucasian=c, african=f))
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
        for key, rgb in s.get('paint', {}).items():
            if key in o.name.lower(): _paint(o, rgb)
    if s.get('hat') == 'cap':
        body = next(o for o in meshes if 'body' in o.name.lower())
        meshes += _cap(rig, s.get('cap_col', (0.15, 0.14, 0.12)), name, body)
    body = next(o for o in meshes if 'body' in o.name.lower())
    if s.get('hat') == 'capotain': meshes += _capotain(rig, name, body)
    if s.get('hat') == 'hardhat': meshes += _hardhat(rig, s.get('hard_col', (0.95, 0.75, 0.05)), name, body)
    if s.get('hat') == 'boater': meshes += _boater(rig, name, body, s.get('straw', (0.86, 0.72, 0.42)), s.get('band', (0.08, 0.1, 0.3)), False, s.get('crown', 0.085))
    if s.get('hat') == 'ladyhat': meshes += _boater(rig, name, body, s.get('straw', (0.92, 0.85, 0.65)), s.get('band', (0.85, 0.2, 0.3)), True, 0.07)
    if s.get('skirt'): meshes += _skirt(rig, name, body, s['skirt'])
    if s.get('collar'): meshes += _collar(rig, name, body)
    if s.get('coif'): meshes += _coif(rig, name, body)
    return rig, meshes


if __name__ == '__main__' and '--' in sys.argv:
    sys.path.insert(0, '/home/user/engineering-failures-studio/3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio'); import lib
    out = lib.args()[0]
    sc = lib.setup(pct=50, spp=24, w=1920, h=1080)
    lib.world('kloofendal_48d_partly_cloudy_puresky_2k.hdr', 1.0, rot=200)
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy = 3.5; sun.rotation_euler = (math.radians(60), 0, math.radians(-20))
    lib.box('ground', -10, 10, -10, 10, -0.1, 0, lib.flat('g', (0.35, 0.34, 0.32), 0.9))
    kinds = lib.args()[1:] or ['dad', 'mom', 'kid', 'constable']
    for i, k in enumerate(kinds):
        rig, ms = make(k, subdiv=1)
        rig.location = (-1.8 + i * 1.2, 0, 0)
    cam, tgt = lib.camera(50); cam.location = (0, -7.5, 1.3); tgt.location = (0, 0, 0.95)
    sc.render.filepath = out; bpy.ops.render.render(write_still=True)
