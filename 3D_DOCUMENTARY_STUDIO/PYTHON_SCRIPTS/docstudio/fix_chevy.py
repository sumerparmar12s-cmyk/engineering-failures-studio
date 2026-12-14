"""Classic C10: white paint with clear coat, dark tinted glass. blender -b assets/chevy_new.blend --python comp/fix_chevy.py"""
import bpy
for m in bpy.data.materials:
    if not m.use_nodes: continue
    p = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
    if not p: continue
    if m.name.startswith('Car_Paint') and 'Ruined' not in m.name and 'Burnt' not in m.name:
        for l in list(p.inputs['Base Color'].links): m.node_tree.links.remove(l)
        p.inputs['Base Color'].default_value = (0.86, 0.85, 0.81, 1); p.inputs['Roughness'].default_value = 0.28
        p.inputs['Coat Weight'].default_value = 1.0; p.inputs['Coat Roughness'].default_value = 0.04; p.inputs['Metallic'].default_value = 0.0
    if m.name == 'Windows':
        p.inputs['Base Color'].default_value = (0.03, 0.035, 0.04, 1); p.inputs['Roughness'].default_value = 0.02
        p.inputs['Transmission Weight'].default_value = 0.6; p.inputs['Alpha'].default_value = 1.0; p.inputs['Coat Weight'].default_value = 1.0
bpy.ops.wm.save_mainfile(compress=True); print('CHEVY FIXED')
