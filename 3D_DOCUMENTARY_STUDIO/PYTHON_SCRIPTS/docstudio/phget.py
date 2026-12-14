"""Poly Haven CC0 downloader: phget.py tex NAME [res] | model NAME [res] | hdri NAME [res]"""
import json, subprocess, sys, os
PH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '.toolchain', 'ph')
def get(url, out):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if not os.path.exists(out): subprocess.run(['curl', '-sfL', '-o', out, url], check=True)
kind, name = sys.argv[1], sys.argv[2]; res = sys.argv[3] if len(sys.argv) > 3 else {'tex': '2k', 'model': '1k', 'hdri': '2k'}[kind]
f = json.loads(subprocess.run(['curl', '-sf', f'https://api.polyhaven.com/files/{name}'], capture_output=True, check=True).stdout)
if kind == 'tex':
    for m, ext in (('Diffuse', 'jpg'), ('Rough', 'jpg'), ('nor_gl', 'jpg'), ('Displacement', 'png')):
        if m in f: get(f[m][res][ext]['url'], f'{PH}/tex/{name}/{m}.{ext}')
elif kind == 'model':
    g = f['gltf'][res]['gltf']; get(g['url'], f'{PH}/models/{name}/{name}.gltf')
    for p, v in g.get('include', {}).items(): get(v['url'], f'{PH}/models/{name}/{p}')
    if 'Alpha' in f and res in f['Alpha']:          # foliage cards: the glTF does not ship the alpha map
        a = f['Alpha'][res]; a = a.get('png') or a.get('jpg'); get(a['url'], f'{PH}/models/{name}/textures/alpha_{res}.png')
else:
    get(f['hdri'][res]['hdr']['url'], f'{PH}/hdri/{name}_{res}.hdr')
print('ok', kind, name)
