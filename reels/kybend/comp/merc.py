"""Web-Mercator USGS layers stored with their mercator origin, for big views (US, Kentucky).
World coords used everywhere = local metres: X = (mx - mx0) * k, Y = (my - my0) * k with k = cos(LAT0) (true scale at the Bend)."""
import math, subprocess, os, json, sys
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LON0, LAT0 = -89.49298, 36.49755
def merc(lon, lat):
    return math.radians(lon) * 6378137.0, math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) * 6378137.0
def mk(z, lon0, lat0, lon1, lat1, name):
    mos = f'{R}/work/{name}.jpg'
    o = subprocess.run(['python3', f'{R}/comp/tiles.py', str(z), str(lon0), str(lat0), str(lon1), str(lat1), mos], check=True, capture_output=True, text=True).stdout
    tx0, ty0 = map(int, o.split('tile0')[1].split())
    res = 2 * math.pi * 6378137.0 / 256 / 2 ** z                         # mercator metres per pixel
    mx_left = tx0 * 256 * res - math.pi * 6378137.0; my_top = math.pi * 6378137.0 - ty0 * 256 * res
    meta = dict(img=f'{name}.jpg', mx_left=mx_left, my_top=my_top, res=res)
    json.dump(meta, open(f'{R}/work/{name}.json', 'w')); print(name, meta)
if __name__ == '__main__':
    mk(5, -127, 50, -66, 24, 'LUS')
    mk(8, -90.6, 39.4, -81.5, 34.6, 'LKY')
