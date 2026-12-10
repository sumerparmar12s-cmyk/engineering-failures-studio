"""Restore the asset cache from ASSETS/manifest.json (fresh container). Skips files that already exist.

    python3 3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/fetch_assets.py            # everything in the manifest
    python3 3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/fetch_assets.py tex:cliff_side model:pine_roots   # only these
    python3 3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/fetch_assets.py --add tex rock_face_03 2k          # new asset: download + record

Poly Haven only (CC0, no account). Packs (MakeHuman, mocap, Kokoro) come from `bash tools3d/setup3d.sh`."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
MAN = os.path.join(ROOT, '3D_DOCUMENTARY_STUDIO', 'ASSETS', 'manifest.json'); PHGET = os.path.join(HERE, 'docstudio', 'phget.py')


def have(v):
    return os.path.exists(os.path.join(ROOT, v['cache'])) and (v['kind'] != 'tex' or len(os.listdir(os.path.join(ROOT, v['cache']))) >= 2)


def get(kind, name, res):
    subprocess.run([sys.executable, PHGET, kind, name, res], check=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['--add']:
        kind, name = a[1], a[2]; res = a[3] if len(a) > 3 else {'tex': '2k', 'model': '1k', 'hdri': '2k'}[kind]
        get(kind, name, res); subprocess.run([sys.executable, os.path.join(HERE, 'asset_manifest.py')], check=True); sys.exit(0)
    man = json.load(open(MAN)); n = 0
    for k, v in sorted(man.items()):
        if a and k not in a: continue
        if v['kind'] not in ('tex', 'model', 'hdri'): continue
        if have(v): continue
        print('fetch', k); get(v['kind'], v['name'], v['res']); n += 1
    print('done,', n, 'downloaded; packs: run `bash tools3d/setup3d.sh` if .toolchain/mpfb or kokoro is missing')
