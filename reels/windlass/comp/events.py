# blender -b work/windlass.blend --python comp/events.py -- work/events.json
# per-frame data for the sound design: camera, tractor, Mike's feet/pelvis, post/bar/coil state
import bpy, sys, json
out = sys.argv[sys.argv.index('--') + 1]
sc = bpy.context.scene; rig = bpy.data.objects['man']
TR = bpy.data.objects['tractor']
pp = bpy.data.objects['post_pivot']; bs = bpy.data.objects['bar_slide']; coil = bpy.data.objects['coil']
rows = []
for f in range(sc.frame_start, sc.frame_end + 1):
    sc.frame_set(f)
    W = rig.matrix_world
    def bw(n, tail=False):
        pb = rig.pose.bones[n]; return list(W @ (pb.tail if tail else pb.head))
    rows.append(dict(f=f, cam=sc.camera.name, campos=list(sc.camera.matrix_world.translation), tr=list(TR.matrix_world.translation),
                     fl=bw('foot.L'), fr=bw('foot.R'), tl=bw('toe1-1.L') if 'toe1-1.L' in rig.pose.bones else bw('foot.L', True),
                     tR=bw('toe1-1.R') if 'toe1-1.R' in rig.pose.bones else bw('foot.R', True), pel=bw('pelvis'),
                     postz=pp.location.z, postrot=pp.rotation_euler.z, slide=bs.location.x, coil=coil.data.bevel_factor_end,
                     hidden=rig.hide_render))
json.dump(rows, open(out, 'w'))
print('EVENTS', len(rows), TR.name)
