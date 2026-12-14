"""Scan the local asset cache and (re)write the studio asset manifest + per-category index pages.

    python3 3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/asset_manifest.py

The big binary files (textures, models, HDRIs, MakeHuman packs) live in the shared cache `.toolchain/`
(gitignored: several GB). The MANIFEST is what is saved permanently in git: name, kind, resolution, category,
source URL and licence of every external asset. `fetch_assets.py` restores the cache from it in a fresh
container, skipping anything already present (no repeated downloads).
Existing manifest entries are kept (merge), so assets removed from the cache are not forgotten."""
import json, os, glob
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
STUDIO = os.path.join(ROOT, '3D_DOCUMENTARY_STUDIO'); PH = os.path.join(ROOT, '.toolchain', 'ph')
MAN = os.path.join(STUDIO, 'ASSETS', 'manifest.json')
VEG = ('grass', 'tree', 'shrub', 'fern', 'root', 'sapling', 'stump', 'moss', 'plant', 'bush', 'flower', 'leaf', 'branch', 'dandelion', 'nettle')
ENV = ('rock', 'boulder', 'cliff', 'coast', 'mountain')


def category(kind, name):
    if kind == 'hdri': return 'ENVIRONMENTS'
    if kind == 'tex': return 'TEXTURES'
    n = name.lower()
    if any(k in n for k in VEG): return 'VEGETATION'
    if any(k in n for k in ENV): return 'ENVIRONMENTS'
    return 'PROPS'


def res_of(path):
    for r in ('8k', '4k', '2k', '1k'):
        if r in os.path.basename(path): return r
    return None


def scan():
    out = {}
    for d in sorted(glob.glob(f'{PH}/tex/*')):
        n = os.path.basename(d); out[f'tex:{n}'] = dict(kind='tex', name=n, res='2k', files=sorted(os.listdir(d)))
    for d in sorted(glob.glob(f'{PH}/models/*')):
        n = os.path.basename(d); tx = glob.glob(f'{d}/textures/*'); r = next((res_of(t) for t in tx if res_of(t)), '1k')
        out[f'model:{n}'] = dict(kind='model', name=n, res=r)
    for f in sorted(glob.glob(f'{PH}/hdri/*.hdr')):
        b = os.path.basename(f)[:-4]; n, r = b.rsplit('_', 1); out[f'hdri:{n}'] = dict(kind='hdri', name=n, res=r)
    for k, v in out.items():
        v.update(category=category(v['kind'], v['name']), source=f"https://polyhaven.com/a/{v['name']}", licence='CC0 1.0 (Poly Haven)',
                 cache=os.path.relpath({'tex': f"{PH}/tex/{v['name']}", 'model': f"{PH}/models/{v['name']}", 'hdri': f"{PH}/hdri/{v['name']}_{v['res']}.hdr"}[v['kind']], ROOT))
    return out


FIXED = {
    'pack:makehuman_mpfb': dict(kind='pack', name='MakeHuman MPFB 2 + system assets (skins, hair, clothes, eyes)', category='CHARACTERS',
                                source='https://static.makehumancommunity.org/mpfb.html', licence='CC0 1.0 (assets) / GPL (add-on code)', cache='.toolchain/mpfb',
                                restore='bash tools3d/setup3d.sh'),
    'pack:cmu_mocap': dict(kind='pack', name='CMU motion capture BVH clips (walk, run, jump...)', category='CHARACTERS', source='http://mocap.cs.cmu.edu/',
                           licence='free to use (CMU Graphics Lab: "may be used for any purpose")', cache='.toolchain/mocap', restore='bash tools3d/setup3d.sh'),
    'pack:kokoro': dict(kind='pack', name='Kokoro TTS v1.0 ONNX + voices (voice am_michael)', category='AUDIO', source='https://github.com/thewh1teagle/kokoro-onnx',
                        licence='Apache 2.0', cache='.toolchain/kokoro', restore='bash tools3d/setup3d.sh'),
    'pack:fonts': dict(kind='pack', name='Bebas Neue, Oswald, Playfair Display, Courier Prime, Special Elite', category='GRAPHICS', source='https://fonts.google.com',
                       licence='SIL Open Font License 1.1', cache='3D_DOCUMENTARY_STUDIO/GRAPHICS_TEMPLATES/fonts', restore='in git'),
    'pack:eox_s2': dict(kind='pack', name='Sentinel-2 cloudless 2016 satellite tiles (maps)', category='GRAPHICS', source='https://s2maps.eu',
                        licence='CC BY 4.0 - credit: "Sentinel-2 cloudless - https://s2maps.eu by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016)"',
                        cache='reels/<reel>/dl/tiles', restore='GRAPHICS_TEMPLATES/tiles.py downloads on demand'),
    'pack:tiger': dict(kind='pack', name='US Census TIGER/Line boundaries, water', category='GRAPHICS', source='https://www.census.gov/geographies/mapping-files.html',
                       licence='Public domain (US Government work)', cache='reels/<reel>/dl', restore='per-reel geodata.py'),
}


def main():
    old = json.load(open(MAN)) if os.path.exists(MAN) else {}
    new = dict(old); new.update(scan()); new.update(FIXED)
    os.makedirs(os.path.dirname(MAN), exist_ok=True); json.dump(new, open(MAN, 'w'), indent=1, sort_keys=True)
    cats = {}
    for k, v in new.items(): cats.setdefault(v['category'], []).append(v)
    for c, items in cats.items():
        folder = {'TEXTURES': 'TEXTURES', 'AUDIO': 'AUDIO_LIBRARY', 'GRAPHICS': 'GRAPHICS_TEMPLATES'}.get(c, f'ASSETS/{c}')
        p = os.path.join(STUDIO, folder, 'INDEX.md'); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w') as f:
            f.write(f'# {c} - asset index (auto-generated by PYTHON_SCRIPTS/asset_manifest.py, do not edit by hand)\n\n')
            f.write('Files live in the cache path shown (restore with `python3 3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/fetch_assets.py`).\n\n')
            f.write('| name | kind | res | cache path | licence | source |\n|---|---|---|---|---|---|\n')
            for v in sorted(items, key=lambda v: v['name']):
                f.write(f"| {v['name']} | {v['kind']} | {v.get('res', '')} | `{v['cache']}` | {v['licence']} | {v['source']} |\n")
    print('manifest:', len(new), 'entries;', {c: len(i) for c, i in cats.items()})


if __name__ == '__main__': main()
