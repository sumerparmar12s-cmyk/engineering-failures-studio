"""Render presets. Use: import render_presets as R; R.apply('preview' | 'final' | 'final_gpu' | 'still').
From the command line on any saved .blend:
    blender -b scene.blend --python render_presets.py -- final 0 146 out/frames
(renders frames F0..F1 as JPEG to OUTDIR, skips frames that already exist = resume-safe).

Measured on this cloud container (4 CPU cores, no GPU), 1080x1920 9:16 reel:
  preview  : 25% res,  8 spp           ~10-20 s/frame   (checks only)
  final    : 50% res, 16 spp + OIDN    ~40-70 s/frame   (CPU delivery; upscaled 2x in the edit)
  final_gpu: 100% res, 64 spp + OIDN, OptiX/CUDA  (Kaggle T4 or a local RTX card: ~5-20 s/frame)
Colour: AgX, look 'Medium High Contrast'. 30 fps. JPEG q93 frames (PNG for stills with alpha)."""
import bpy, os, sys

PRESETS = {
    'preview': dict(pct=25, spp=8, denoise=True, gpu=False),
    'final': dict(pct=50, spp=16, denoise=True, gpu=False),
    'final_gpu': dict(pct=100, spp=64, denoise=True, gpu=True),
    'still': dict(pct=100, spp=96, denoise=True, gpu=False),
}


def enable_gpu():
    """OptiX if available (RTX), else CUDA (Kaggle T4 also does OptiX). Falls back to CPU silently."""
    try:
        p = bpy.context.preferences.addons['cycles'].preferences
        for kind in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
            try:
                p.compute_device_type = kind; p.get_devices()
                devs = [d for d in p.devices if d.type == kind]
                if devs:
                    for d in p.devices: d.use = d.type == kind
                    bpy.context.scene.cycles.device = 'GPU'; print('GPU:', kind, [d.name for d in devs]); return kind
            except Exception: pass
    except Exception as e: print('no GPU prefs', e)
    bpy.context.scene.cycles.device = 'CPU'; return 'CPU'


def apply(name='final', sc=None):
    sc = sc or bpy.context.scene; p = PRESETS[name]
    sc.render.engine = 'CYCLES'; sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
    sc.render.resolution_percentage = p['pct']; sc.cycles.samples = p['spp']; sc.cycles.use_denoising = p['denoise']
    sc.cycles.adaptive_threshold = 0.03; sc.render.fps = 30
    sc.cycles.max_bounces = 6; sc.cycles.volume_bounces = 1; sc.cycles.volume_step_rate = 4.0
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93
    sc.render.use_overwrite = False; sc.render.use_placeholder = True; sc.cycles.use_persistent_data = True
    if p['gpu']: enable_gpu()
    return p


def render_range(f0, f1, outdir):
    os.makedirs(outdir, exist_ok=True); sc = bpy.context.scene
    for f in range(f0, f1 + 1):
        path = f'{outdir}/f_{f:04d}.jpg'
        if os.path.exists(path): continue
        sc.frame_set(f); sc.render.filepath = path; bpy.ops.render.render(write_still=True)


if __name__ == '__main__' and '--' in sys.argv:
    a = sys.argv[sys.argv.index('--') + 1:]
    apply(a[0]); render_range(int(a[1]), int(a[2]), a[3])
