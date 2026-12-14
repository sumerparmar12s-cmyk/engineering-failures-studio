"""Web-Mercator Sentinel-2 cloudless (EOX 2016, CC-BY 4.0) layers stored with their mercator origin.
World coords = X = (mx - mx0) * k, Y = (my - my0) * k, k = cos(LAT0), origin at the Lake of the Woods NW point."""
import math, subprocess, os, json, sys
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LON0, LAT0 = -95.1532, 49.3843
def mk(z, lon0, lat0, lon1, lat1, name):
    mos = f'{R}/work/{name}.jpg'
    o = subprocess.run(['python3', f'{R}/comp/tiles.py', str(z), str(lon0), str(lat0), str(lon1), str(lat1), mos], check=True, capture_output=True, text=True).stdout
    tx0, ty0 = map(int, o.split('tile0')[1].split())
    res = 2 * math.pi * 6378137.0 / 256 / 2 ** z
    meta = dict(img=f'{name}.jpg', mx_left=tx0 * 256 * res - math.pi * 6378137.0, my_top=math.pi * 6378137.0 - ty0 * 256 * res, res=res)
    json.dump(meta, open(f'{R}/work/{name}.json', 'w')); print(name, meta, flush=True)
if __name__ == '__main__':
    for a in sys.argv[1:]:
        if a == 'LA': mk(14, -95.36, 49.45, -94.92, 49.22, 'LA')       # Angle close-up
        if a == 'LR': mk(12, -95.95, 49.85, -94.0, 48.55, 'LR')        # Lake of the Woods
        if a == 'LM': mk(8, -104.5, 52.0, -86.0, 42.5, 'LM')           # Minnesota + Manitoba
        if a == 'LUS': mk(5, -150, 75, -45, 12, 'LUS')                 # North America
