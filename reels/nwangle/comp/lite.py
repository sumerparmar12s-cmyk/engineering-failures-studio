"""import one Poly Haven tree glTF, decimate its meshes, save as work/lite_<name>.blend (keeps materials/textures linked from disk)"""
import bpy, sys, os
name, ratio = sys.argv[sys.argv.index('--') + 1], float(sys.argv[-1])
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PH = os.path.join(R, '..', '..', '.toolchain', 'ph')
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=f'{PH}/models/{name}/{name}.gltf')
for o in list(bpy.context.scene.objects):
    if o.type != 'MESH': continue
    n0 = len(o.data.polygons)
    if n0 > 20000:
        m = o.modifiers.new('d', 'DECIMATE'); m.ratio = ratio
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d')
    print('obj', o.name, n0, '->', len(o.data.polygons), [s.material.name for s in o.material_slots if s.material])
bpy.ops.wm.save_as_mainfile(filepath=f'{R}/work/lite_{name}.blend', compress=True); print('saved', name)
