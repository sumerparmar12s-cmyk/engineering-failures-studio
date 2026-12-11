"""Satellite mosaics for the Boston map move (Sentinel-2 cloudless 2016 by EOX, CC BY 4.0). Stores mercator origin per layer."""
import math, subprocess, os, json
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.makedirs(f'{R}/work', exist_ok=True)
def mk(z, lon0, lat0, lon1, lat1, name):
    mos = f'{R}/work/{name}.jpg'
    o = subprocess.run(['python3', f'{R}/comp/tiles.py', str(z), str(lon0), str(lat0), str(lon1), str(lat1), mos], check=True, capture_output=True, text=True).stdout
    tx0, ty0 = map(int, o.split('tile0')[1].split())
    res = 2 * math.pi * 6378137.0 / 256 / 2 ** z
    meta = dict(img=f'{name}.jpg', mx_left=tx0 * 256 * res - math.pi * 6378137.0, my_top=math.pi * 6378137.0 - ty0 * 256 * res, res=res)
    json.dump(meta, open(f'{R}/work/{name}.json', 'w')); print(name, meta, flush=True)
mk(5, -135, 62, -55, 8, 'MUS')
mk(8, -76.5, 45.5, -66.5, 39.0, 'MNE')          # New England
mk(11, -71.75, 42.75, -70.4, 42.0, 'MBOS')      # Boston area
mk(14, -71.105, 42.395, -71.0, 42.34, 'MCITY')  # downtown + North End
