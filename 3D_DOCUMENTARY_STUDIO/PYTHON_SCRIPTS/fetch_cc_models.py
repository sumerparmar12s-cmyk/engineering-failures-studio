"""Restore the CC-BY Sketchfab models used by the studio (via the public Objaverse mirror on Hugging Face).
    python3 3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/fetch_cc_models.py            # all
    python3 3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/fetch_cc_models.py elephant   # one
Files go to .toolchain/cc_models/<name>.glb (gitignored). Licences + credits: ASSETS/cc_models.json.
Then normalise to real size: blender -b --python 3D_DOCUMENTARY_STUDIO/PYTHON_SCRIPTS/docstudio/prep_model.py -- <name>"""
import json, os, sys, urllib.request
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
M = json.load(open(os.path.join(ROOT, '3D_DOCUMENTARY_STUDIO', 'ASSETS', 'cc_models.json')))
OUT = os.path.join(ROOT, '.toolchain', 'cc_models'); os.makedirs(OUT, exist_ok=True)
for name, e in M.items():
    if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
    p = os.path.join(OUT, f'{name}.glb')
    if os.path.exists(p): print('have', name); continue
    urllib.request.urlretrieve('https://huggingface.co/datasets/allenai/objaverse/resolve/main/' + e['objaverse_path'], p); print('got', name)
