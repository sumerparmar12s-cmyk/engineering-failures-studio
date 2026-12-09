"""Render a Blender scene on Kaggle's free GPU.
usage:  python3 kaggle_render.py push SCENE.py "ARGS..."   -> creates + runs a GPU kernel that renders with Blender 4.2 (CUDA)
        python3 kaggle_render.py status                     -> kernel status
        python3 kaggle_render.py pull OUTDIR                -> download the rendered files
Needs KAGGLE_API_TOKEN in the environment (Kaggle CLI >= 1.8). The token is never printed or written to the repo."""
import json, os, subprocess, sys, textwrap
HERE = os.path.dirname(os.path.abspath(__file__)); WORK = os.path.join(os.path.dirname(HERE), 'work', 'kaggle'); SLUG = 'lock-xray-render'
def kaggle(*a): return subprocess.run(['kaggle', *a], check=True, text=True, capture_output=True).stdout
def user():
    # the API answers with the token's own username
    out = subprocess.run(['kaggle', 'config', 'view'], text=True, capture_output=True).stdout
    for line in out.splitlines():
        if line.strip().startswith('- username:'): return line.split(':', 1)[1].strip()
    raise SystemExit('could not read Kaggle username (is KAGGLE_API_TOKEN set?)')
def push(scene, args):
    os.makedirs(WORK, exist_ok=True); src = open(scene).read()
    runner = textwrap.dedent(f'''
    import os, subprocess, urllib.request, tarfile
    os.makedirs('/kaggle/working/out', exist_ok=True); os.makedirs('/kaggle/tmp/hdri', exist_ok=True)
    BL = 'https://download.blender.org/release/Blender4.2/blender-4.2.3-linux-x64.tar.xz'
    if not os.path.exists('/kaggle/tmp/blender'):
        urllib.request.urlretrieve(BL, '/kaggle/tmp/bl.tar.xz'); tarfile.open('/kaggle/tmp/bl.tar.xz').extractall('/kaggle/tmp'); os.rename('/kaggle/tmp/blender-4.2.3-linux-x64', '/kaggle/tmp/blender')
    urllib.request.urlretrieve('https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/studio_small_09_1k.hdr', '/kaggle/tmp/hdri/studio.hdr')
    open('/kaggle/tmp/comp_scene.py', 'w').write({src!r}.replace("f'{{R}}/hdri/studio.hdr'", "'/kaggle/tmp/hdri/studio.hdr'"))
    gpu = "import bpy; p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='CUDA'; p.get_devices(); [setattr(d,'use',True) for d in p.devices]"
    open('/kaggle/tmp/gpu.py', 'w').write(gpu)
    cmd = ['/kaggle/tmp/blender/blender', '-b', '--python', '/kaggle/tmp/gpu.py', '--python', '/kaggle/tmp/comp_scene.py', '--'] + {args.split()!r}
    print(subprocess.run(cmd, capture_output=True, text=True).stdout[-3000:])
    ''')
    open(os.path.join(WORK, 'run.py'), 'w').write(runner)
    meta = dict(id=f'{user()}/{SLUG}', title=SLUG, code_file='run.py', language='python', kernel_type='script', is_private=True,
                enable_gpu=True, enable_internet=True, dataset_sources=[], competition_sources=[], kernel_sources=[])
    json.dump(meta, open(os.path.join(WORK, 'kernel-metadata.json'), 'w'), indent=1)
    print(kaggle('kernels', 'push', '-p', WORK))
if __name__ == '__main__':
    if sys.argv[1] == 'push': push(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else '')
    elif sys.argv[1] == 'status': print(kaggle('kernels', 'status', f'{user()}/{SLUG}'))
    elif sys.argv[1] == 'pull': os.makedirs(sys.argv[2], exist_ok=True); print(kaggle('kernels', 'output', f'{user()}/{SLUG}', '-p', sys.argv[2]))
