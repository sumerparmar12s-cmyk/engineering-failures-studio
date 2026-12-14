"""Quick test: cafe room only. blender -b --python test_room.py -- OUT.png ENGINE SAMPLES PCT"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
argv = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
import cafe
from mathutils import Vector
P = cafe.build_cafe()
cafe.render_setup(argv[1], int(argv[2]), int(argv[3]))
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); bpy.context.scene.collection.objects.link(cam); bpy.context.scene.camera = cam
cd.lens = 24; cam.location = (0.5, -4.5, 1.5); tgt = Vector((-0.5, 3, 1.0))
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
bpy.context.scene.render.filepath = argv[0]; bpy.ops.render.render(write_still=True); print('DONE')
