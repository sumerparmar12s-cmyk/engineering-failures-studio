import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
sc = bpy.context.scene; sc.render.resolution_percentage = int(a[0]); sc.cycles.samples = int(a[1])
sc.render.use_overwrite = False; sc.render.use_placeholder = True; sc.cycles.use_persistent_data = True
sc.cycles.adaptive_threshold = 0.03
