# blender -b work/windlass2.blend --python comp/bbox.py -- work/bbox.json : Mike's on-screen box per frame (pixels, 1080x1920)
import bpy, sys, json
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]; sc = bpy.context.scene
meshes = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('man')]
rows = []
for f in range(sc.frame_start, sc.frame_end + 1):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); cam = sc.camera
    xs, ys = [], []
    rig = bpy.data.objects['man']; W = rig.matrix_world
    hidden = all(o.hide_render for o in meshes)
    pts = [] if hidden else [W @ b.head for b in rig.pose.bones] + [W @ b.tail for b in rig.pose.bones if b.name.startswith('head')]
    for q in pts:
        p = world_to_camera_view(sc, cam, q)
        if p.z > 0.05 and -0.3 < p.x < 1.3 and -0.3 < p.y < 1.3: xs.append(p.x * 1080); ys.append((1 - p.y) * 1920)
    rows.append([min(xs), min(ys), max(xs), max(ys), sum(p.z for p in [world_to_camera_view(sc, cam, W @ rig.pose.bones['root'].head)])] if len(xs) >= 4 else None)
json.dump(rows, open(out, 'w')); print('BBOX', len(rows), [m.name for m in meshes])
