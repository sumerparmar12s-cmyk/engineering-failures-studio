"""USGS National Map imagery (public domain) mosaic: tiles.py z lon0 lat0 lon1 lat1 out.jpg"""
import math, sys, os, subprocess
from PIL import Image
z = int(sys.argv[1]); lon0, lat0, lon1, lat1 = map(float, sys.argv[2:6]); out = sys.argv[6]
def t(lon, lat):
    n = 2 ** z; r = math.radians(lat)
    return (lon + 180) / 360 * n, (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * n
x0, y0 = t(lon0, lat0); x1, y1 = t(lon1, lat1)
C = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'dl', 'tiles')
os.makedirs(C, exist_ok=True)
X = range(int(min(x0, x1)), int(max(x0, x1)) + 1); Y = range(int(min(y0, y1)), int(max(y0, y1)) + 1)
im = Image.new('RGB', (256 * len(X), 256 * len(Y)))
jobs = []
for i, x in enumerate(X):
    for j, y in enumerate(Y):
        f = f'{C}/{z}_{x}_{y}.jpg'
        if not os.path.exists(f): jobs.append(subprocess.Popen(['curl', '-sfL', '-o', f, f'https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/tile/{z}/{y}/{x}']))
        if len(jobs) > 12: [p.wait() for p in jobs]; jobs = []
[p.wait() for p in jobs]
for i, x in enumerate(X):
    for j, y in enumerate(Y):
        try: im.paste(Image.open(f'{C}/{z}_{x}_{y}.jpg'), (256 * i, 256 * j))
        except Exception: pass
im.save(out, quality=92); print(out, im.size, 'tile0', X[0], Y[0])
