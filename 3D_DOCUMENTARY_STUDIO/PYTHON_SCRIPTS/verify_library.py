"""Reopen a studio .blend, check that every texture file is found, and render a small proof image next to it.
    blender -b FILE.blend --python 3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/verify_library.py -- OUT.jpg [pct]"""
import bpy, os, sys
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; pct = int(a[1]) if len(a) > 1 else 15
miss = [im.filepath for im in bpy.data.images if im.source == 'FILE' and not os.path.exists(bpy.path.abspath(im.filepath))]
print('VERIFY', os.path.basename(bpy.data.filepath), 'objects', len(bpy.data.objects), 'materials', len(bpy.data.materials),
      'images', len(bpy.data.images), 'missing', len(miss), miss[:5])
sc = bpy.context.scene; sc.render.resolution_percentage = pct; sc.cycles.samples = 8; sc.render.use_placeholder = False; sc.render.use_overwrite = True
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
print('VERIFY_OK' if not miss and os.path.exists(out) else 'VERIFY_FAIL')
