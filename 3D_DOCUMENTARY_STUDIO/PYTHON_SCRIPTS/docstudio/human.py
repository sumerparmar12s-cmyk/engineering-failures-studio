"""MakeHuman (MPFB, CC0) farmer. make(name) -> (rig, meshes)"""
import bpy, addon_utils
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService


def make(name='man', subdiv=1, clothes=('male_worksuit01/male_worksuit01.mhclo', 'toigo_ankle_boots_male/toigo_ankle_boots_male.mhclo'), hair='short02/short02.mhclo'):
    info = HumanService._create_default_human_info_dict()
    info['phenotype'].update(gender=1.0, age=0.68, muscle=0.85, weight=0.6, height=0.6, proportions=0.5, race=dict(asian=0.0, caucasian=0.85, african=0.15))
    info.update(skin_mhmat='young_caucasian_male/young_caucasian_male.mhmat', skin_material_type='ENHANCED_SSS', eyes='high-poly/high-poly.mhclo',
                eyebrows='eyebrow010/eyebrow010.mhclo', eyelashes='eyelashes01/eyelashes01.mhclo', hair=hair,
                clothes=list(clothes), rig='default', alternative_materials={}, name=name,
                targets=[dict(target=t, value=v) for t, v in (('chin-width-incr', 0.6), ('chin-prominent-incr', 0.5), ('head-square', 0.6), ('neck-scale-horiz-incr', 0.5), ('eyebrows-trans-down', 0.4), ('nose-scale-horiz-incr', 0.3))])
    st = HumanService.get_default_deserialization_settings(); st['subdiv_levels'] = subdiv
    base = HumanService.deserialize_from_dict(info, st)
    rig = base.parent
    meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]
    return rig, meshes
