"""Render the lock scene with Blender 4.2 EEVEE on Kaggle's free GPU.
usage:  python3 kaggle_render.py push "ARGS..."   -> creates + runs a GPU kernel: blender -b --python lock3d.py -- ARGS
          e.g. push "still /kaggle/working/out/test.png 600"     or   push "anim /kaggle/working/out/frames 0 899"
        python3 kaggle_render.py status                   -> kernel status
        python3 kaggle_render.py pull OUTDIR              -> download the kernel output (log + renders)
anim mode also encodes out/frames into out/lock_raw.mp4 (CRF 12) so only one file needs downloading.
Needs KAGGLE_API_TOKEN in the environment (Kaggle CLI >= 1.8). The token is never printed or written to the repo."""
import json, os, subprocess, sys, textwrap
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(os.path.dirname(HERE), 'work', 'kaggle'); SLUG = 'lock-xray-render'
SCENE = os.path.join(HERE, 'lock3d.py')
def kaggle(*a): return subprocess.run(['kaggle', *a], check=True, text=True, capture_output=True).stdout
def user():
    out = subprocess.run(['kaggle', 'config', 'view'], text=True, capture_output=True).stdout
    for line in out.splitlines():
        if line.strip().startswith('- username:'): return line.split(':', 1)[1].strip()
    raise SystemExit('could not read Kaggle username (is KAGGLE_API_TOKEN set?)')
def push(args):
    os.makedirs(WORK, exist_ok=True); src = open(SCENE).read()
    runner = textwrap.dedent(f'''
    import os, subprocess, urllib.request, tarfile, time, glob, json
    O = '/kaggle/working/out'; os.makedirs(O, exist_ok=True); os.makedirs('/kaggle/tmp/hdri', exist_ok=True)
    log = open(O + '/log.txt', 'w')
    def sh(c): r = subprocess.run(c, shell=True, capture_output=True, text=True); log.write('$ ' + c + '\\n' + r.stdout[-4000:] + r.stderr[-4000:] + '\\n'); log.flush(); return r
    sh('nvidia-smi')
    # EEVEE needs OpenGL through EGL: make sure GLVND + the NVIDIA EGL vendor file exist
    sh('apt-get install -y -q libegl1 libgl1 libglvnd0 libopengl0 libxkbcommon0 libxi6 libxxf86vm1 libxfixes3 libxrender1 libsm6 >/dev/null 2>&1 || (apt-get update -q >/dev/null 2>&1; apt-get install -y -q libegl1 libgl1 libglvnd0 libopengl0 libxkbcommon0 libxi6 libxxf86vm1 libxfixes3 libxrender1 libsm6)')
    nv = glob.glob('/usr/lib/x86_64-linux-gnu/libEGL_nvidia.so*') + glob.glob('/usr/local/nvidia/lib64/libEGL_nvidia.so*') + glob.glob('/usr/lib64/libEGL_nvidia.so*')
    log.write('nvidia egl: %s\\n' % nv)
    if nv:
        os.makedirs('/usr/share/glvnd/egl_vendor.d', exist_ok=True)
        json.dump(dict(file_format_version='1.0.0', ICD=dict(library_path=os.path.basename(nv[0]))), open('/usr/share/glvnd/egl_vendor.d/10_nvidia.json', 'w'))
        os.environ['LD_LIBRARY_PATH'] = os.path.dirname(nv[0]) + ':' + os.environ.get('LD_LIBRARY_PATH', '')
    BL = 'https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz'
    if not os.path.exists('/kaggle/tmp/blender'):
        urllib.request.urlretrieve(BL, '/kaggle/tmp/bl.tar.xz'); tarfile.open('/kaggle/tmp/bl.tar.xz').extractall('/kaggle/tmp'); os.rename('/kaggle/tmp/blender-4.2.3-linux-x64', '/kaggle/tmp/blender')
    urllib.request.urlretrieve('https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/studio_small_09_1k.hdr', '/kaggle/tmp/hdri/studio.hdr')
    open('/kaggle/tmp/lock3d.py', 'w').write({src!r}.replace("f'{{R}}/hdri/studio.hdr'", "'/kaggle/tmp/hdri/studio.hdr'"))
    t = time.time()
    cmd = ['/kaggle/tmp/blender/blender', '-b', '--python', '/kaggle/tmp/lock3d.py', '--'] + {args.split()!r}
    r = subprocess.run(cmd, capture_output=True, text=True)
    log.write('blender seconds: %.1f\\n' % (time.time() - t)); log.write(r.stdout[-6000:] + '\\n' + r.stderr[-3000:] + '\\n'); log.flush()
    if os.path.isdir(O + '/frames'):
        sh('ffmpeg -y -framerate 30 -start_number 0 -i ' + O + '/frames/f_%04d.png -c:v libx264 -crf 12 -preset slow -pix_fmt yuv420p ' + O + '/lock_raw.mp4')
        sh('cd ' + O + ' && ls frames | wc -l && rm -rf frames')
    ''')
    open(os.path.join(WORK, 'run.py'), 'w').write(runner)
    meta = dict(id=f'{user()}/{SLUG}', title=SLUG, code_file='run.py', language='python', kernel_type='script', is_private=True,
                enable_gpu=True, enable_internet=True, dataset_sources=[], competition_sources=[], kernel_sources=[])
    json.dump(meta, open(os.path.join(WORK, 'kernel-metadata.json'), 'w'), indent=1)
    print(kaggle('kernels', 'push', '-p', WORK, '--accelerator', 'NvidiaTeslaT4'))
if __name__ == '__main__':
    if sys.argv[1] == 'push': push(sys.argv[2] if len(sys.argv) > 2 else 'still /kaggle/working/out/test.png 600')
    elif sys.argv[1] == 'status': print(kaggle('kernels', 'status', f'{user()}/{SLUG}'))
    elif sys.argv[1] == 'pull': os.makedirs(sys.argv[2], exist_ok=True); print(kaggle('kernels', 'output', f'{user()}/{SLUG}', '-p', sys.argv[2]))
