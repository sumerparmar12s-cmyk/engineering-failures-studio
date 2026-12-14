import bpy,sys,math,mathutils
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
ms=[o for o in bpy.data.objects if o.type=='MESH']
pts=[o.matrix_world@mathutils.Vector(c) for o in ms for c in o.bound_box]
mn=mathutils.Vector([min(p[i] for p in pts) for i in range(3)]);mx=mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
c=(mn+mx)/2;r=(mx-mn).length/2
print('DIM',tuple(round(x,2) for x in (mx-mn)),'tris',sum(len(o.data.polygons) for o in ms))
sc=bpy.context.scene
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));sc.collection.objects.link(cam);sc.camera=cam
d=mathutils.Vector((1,-1.3,0.7)).normalized()
cam.location=c+d*r*2.6;cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler()
w=bpy.data.worlds.new('w');sc.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[1].default_value=1.0
w.node_tree.nodes['Background'].inputs[0].default_value=(0.8,0.85,0.9,1)
l=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN'));l.data.energy=3;l.rotation_euler=(0.7,0.3,0.5);sc.collection.objects.link(l)
sc.render.engine='CYCLES';sc.cycles.samples=12;sc.cycles.use_denoising=True;sc.render.resolution_x=480;sc.render.resolution_y=360
sc.render.filepath=a[1];bpy.ops.render.render(write_still=True)
