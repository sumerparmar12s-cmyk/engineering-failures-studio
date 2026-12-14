import bpy,sys,mathutils
f=sys.argv[sys.argv.index('--')+1]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f)
for o in bpy.data.objects:
    if o.type!='MESH': print('  ',o.type,o.name,'parent',o.parent.name if o.parent else None); continue
    pts=[o.matrix_world@mathutils.Vector(c) for c in o.bound_box]
    mn=[round(min(p[i] for p in pts),3) for i in range(3)]; mx=[round(max(p[i] for p in pts),3) for i in range(3)]
    print(o.name,len(o.data.polygons),mn,mx,[m.name for m in o.data.materials])
