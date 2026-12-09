import bpy, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tractor
PH = '/home/user/engineering-failures-studio/.toolchain/ph'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(sys.argv[-1]); sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 1080, 1920; sc.render.resolution_percentage = 30; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(f'{PH}/hdri/farmland_overcast_4k.hdr'); nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0])
bpy.ops.mesh.primitive_plane_add(size=40); bpy.context.object.data.materials.append(tractor.flat('g', (0.15, 0.11, 0.08), 0.9))
T = tractor.build(PH); T['root'].rotation_euler[2] = math.radians(0)
cd = bpy.data.cameras.new('c'); cd.lens = 30; cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = Vector((float(os.environ.get('CX', 3.2)), float(os.environ.get('CY', 4.4)), 1.3)); tgt = Vector((0, 1.0, 0.9)); cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = sys.argv[-2]; bpy.ops.render.render(write_still=True)
