"""Render chosen frames from the built .blend: blender -b work/spotlight.blend --python comp/frames.py -- OUTDIR PCT SPP T1,T2,... (seconds)"""
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]; od, pct, spp = a[0], int(a[1]), int(a[2]); sc = bpy.context.scene
os.makedirs(od, exist_ok=True); sc.render.resolution_percentage = pct; sc.cycles.samples = spp; sc.cycles.device = 'CPU'
for t in [float(x) for x in a[3].split(',')]:
    f = int(t * sc.render.fps) + 1; sc.frame_set(f); sc.render.filepath = os.path.join(od, f't_{f:04d}.png'); bpy.ops.render.render(write_still=True)
