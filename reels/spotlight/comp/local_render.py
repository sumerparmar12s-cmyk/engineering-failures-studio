# Resumable local Cycles CPU render of the whole reel: frames already on disk are skipped.
# blender -b work/spotlight.blend --python comp/local_render.py -- OUTDIR PCT SPP
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
out, pct, spp = a[0], int(a[1]), int(a[2])
sc = bpy.context.scene; r = sc.render
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.samples = spp; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.05
sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
r.resolution_percentage = pct; r.use_overwrite = False; r.use_placeholder = True; r.use_persistent_data = True
r.image_settings.file_format = 'PNG'; r.filepath = out.rstrip('/') + '/f_####'
bpy.ops.render.render(animation=True)
