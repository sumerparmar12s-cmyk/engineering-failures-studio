"""Render the baked spotlight.blend with Cycles on Kaggle's free T4 GPU.
usage:  python3 kaggle_render.py upload                    -> create/version the private dataset <user>/spotlight-blend (work/spotlight.blend)
        python3 kaggle_render.py push PART START END [SAMPLES] [PCT] -> GPU kernel spotlight-render-PART renders frames START..END
        python3 kaggle_render.py status PART
        python3 kaggle_render.py pull PART OUTDIR
Each kernel encodes its frames to out/part.mp4 (CRF 12) so only one file is downloaded.
Needs KAGGLE_API_TOKEN in the environment. The token is never printed or written to the repo."""
import json, os, subprocess, sys, textwrap, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.dirname(HERE); WORK = os.path.join(R, 'work', 'kaggle')
DS = 'spotlight-blend'
def kaggle(*a):
    r = subprocess.run(['kaggle', *a], text=True, capture_output=True)
    if r.returncode: raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
    return r.stdout
def user():
    out = subprocess.run(['kaggle', 'config', 'view'], text=True, capture_output=True).stdout
    for line in out.splitlines():
        if line.strip().startswith('- username:'): return line.split(':', 1)[1].strip()
    raise SystemExit('could not read Kaggle username')
def upload():
    d = os.path.join(WORK, 'ds'); os.makedirs(d, exist_ok=True)
    dst = os.path.join(d, 'spotlight.blend')
    if os.path.exists(dst): os.remove(dst)
    os.link(os.path.join(R, 'work', 'spotlight.blend'), dst)
    json.dump(dict(title=DS, id=f'{user()}/{DS}', licenses=[dict(name='other')], isPrivate=True), open(os.path.join(d, 'dataset-metadata.json'), 'w'))
    st = subprocess.run(['kaggle', 'datasets', 'status', f'{user()}/{DS}'], text=True, capture_output=True).stdout
    if 'ready' in st: print(kaggle('datasets', 'version', '-p', d, '-m', 'new bake'))
    else: print(kaggle('datasets', 'create', '-p', d))
def push(part, a, b, samples=48, pct=100):
    cpu = os.environ.get('KACC') == 'none'
    w = os.path.join(WORK, f'k{part}'); os.makedirs(w, exist_ok=True)
    runner = textwrap.dedent(f'''
    import os, subprocess, urllib.request, tarfile, time, glob
    O = '/kaggle/working/out'; F = '/kaggle/tmp/frames'; os.makedirs(O, exist_ok=True); os.makedirs(F, exist_ok=True)
    log = open(O + '/log.txt', 'w')
    def sh(c): r = subprocess.run(c, shell=True, capture_output=True, text=True); log.write('$ ' + c + '\\n' + r.stdout[-3000:] + r.stderr[-3000:] + '\\n'); log.flush(); return r
    sh('nvidia-smi'); sh('ls -la /kaggle/input/*')
    if not os.path.exists('/kaggle/tmp/blender'):
        urllib.request.urlretrieve('https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz', '/kaggle/tmp/bl.tar.xz')
        tarfile.open('/kaggle/tmp/bl.tar.xz').extractall('/kaggle/tmp'); os.rename('/kaggle/tmp/blender-4.2.3-linux-x64', '/kaggle/tmp/blender')
    blend = glob.glob('/kaggle/input/**/spotlight.blend', recursive=True)[0]
    expr = """
import bpy
sc = bpy.context.scene
p = bpy.context.preferences.addons['cycles'].preferences
for dev in ('OPTIX', 'CUDA'):
    try:
        p.compute_device_type = dev; p.get_devices()
        if any(d.type == dev for d in p.devices): break
    except Exception as e: print('dev fail', dev, e)
for d in p.devices: d.use = d.type != 'CPU' or {cpu}
print('DEVICES', p.compute_device_type, [(d.name, d.type, d.use) for d in p.devices])
sc.cycles.device = 'CPU' if {cpu} else 'GPU'; sc.cycles.samples = {samples}; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.05 if {cpu} else 0.02
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = 'OPENIMAGEDENOISE' if {cpu} else 'OPTIX'
except Exception: pass
sc.render.resolution_percentage = {pct}; sc.render.use_persistent_data = True; sc.render.threads_mode = 'AUTO'
sc.frame_start = {a}; sc.frame_end = {b}; sc.render.filepath = '{{F}}/f_'
sc.render.image_settings.file_format = 'PNG'
"""
    t = time.time()
    r = subprocess.run(['/kaggle/tmp/blender/blender', '-b', blend, '--python-expr', expr, '-a'], capture_output=True, text=True)
    log.write('blender seconds: %.1f\\n' % (time.time() - t)); log.write(r.stdout[-5000:] + '\\n' + r.stderr[-3000:] + '\\n'); log.flush()
    sh('nproc; free -g'); sh('ffmpeg -y -framerate 24 -start_number {a} -i ' + F + '/f_%04d.png -c:v libx264 -crf 12 -preset slow -pix_fmt yuv420p ' + O + '/part.mp4')
    sh('ls ' + F + ' | wc -l')
    ''')
    open(os.path.join(w, 'run.py'), 'w').write(runner)
    meta = dict(id=f'{user()}/spotlight-render-{part}', title=f'spotlight-render-{part}', code_file='run.py', language='python', kernel_type='script',
                is_private=True, enable_gpu=not cpu, enable_internet=True, dataset_sources=[f'{user()}/{DS}'], competition_sources=[], kernel_sources=[])
    json.dump(meta, open(os.path.join(w, 'kernel-metadata.json'), 'w'), indent=1)
    print(kaggle('kernels', 'push', '-p', w) if cpu else kaggle('kernels', 'push', '-p', w, '--accelerator', 'NvidiaTeslaT4'))
if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'upload': upload()
    elif c == 'push': push(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), *(int(x) for x in sys.argv[5:7]))
    elif c == 'status': print(kaggle('kernels', 'status', f'{user()}/spotlight-render-{sys.argv[2]}'))
    elif c == 'pull': os.makedirs(sys.argv[3], exist_ok=True); print(kaggle('kernels', 'output', f'{user()}/spotlight-render-{sys.argv[2]}', '-p', sys.argv[3]))
