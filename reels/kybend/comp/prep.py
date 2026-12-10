"""Prepare real-world data around the KY/TN line on Kentucky Bend Rd / TN-22:
USGS aerial mosaic (public domain) in local metres + route polyline (Census TIGER) -> work/aerial.jpg, work/geo.json"""
import json, math, subprocess, os
import numpy as np
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LON0, LAT0 = -89.49298, 36.49755          # where TN-22 becomes Kentucky Bend Rd (state line)
Z = 16; HALF = 1500.0
KX = 111320 * math.cos(math.radians(LAT0)); KY = 110574
def ll2m(lon, lat): return (lon - LON0) * KX, (lat - LAT0) * KY
dlon = HALF / KX; dlat = HALF / KY
mos = f'{R}/work/mos16.jpg'
subprocess.run(['python3', f'{R}/comp/tiles.py', str(Z), str(LON0 - dlon), str(LAT0 + dlat), str(LON0 + dlon), str(LAT0 - dlat), mos], check=True)
im = np.asarray(Image.open(mos), np.float32)
n = 2 ** Z
def tile(lon, lat):
    r = math.radians(lat); return (lon + 180) / 360 * n, (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * n
tx0 = int(tile(LON0 - dlon, LAT0)[0]); ty0 = int(tile(LON0, LAT0 + dlat)[1])
# resample mosaic into a north-up local metre grid, 1 m/px, 3000x3000
N = 3000; xs = (np.arange(N) + 0.5) - HALF; ys = HALF - (np.arange(N) + 0.5)
lon = LON0 + xs / KX; lat = LAT0 + ys / KY
px = ((lon + 180) / 360 * n - tx0) * 256
r = np.radians(lat); py = ((1 - np.log(np.tan(r) + 1 / np.cos(r)) / math.pi) / 2 * n - ty0) * 256
from scipy.ndimage import map_coordinates
PX, PY = np.meshgrid(px, py)
out = np.stack([map_coordinates(im[..., c], [PY, PX], order=1, mode='nearest') for c in range(3)], -1)
# the Tennessee half comes from a hazier image: match its colour statistics to the Kentucky half (seam lies on the state line)
row0 = int(HALF)          # y = 0 metres -> row HALF
seam = None
d = np.abs(np.diff(out.mean(2), axis=0)).mean(1); s0 = row0 - 60 + int(np.argmax(d[row0 - 60:row0 + 60])); print('seam row', s0, 'expected', row0)
ky = out[:s0 - 5]; tn = out[s0 + 1:]
for c in range(3):
    a, b = ky[..., c], tn[..., c]
    out[s0 + 1:, :, c] = (b - b.mean()) / (b.std() + 1e-3) * a.std() + a.mean()
# punch up the hazy aerial: per-channel 1-99 % stretch, a little saturation, unsharp
lum = out.mean(2); lo, hi = np.percentile(lum, [1, 99.5]); out = (out - lo) / (hi - lo) * 238 + 6
gry = out.mean(2, keepdims=True); out = gry + (out - gry) * 1.18
from PIL import ImageFilter
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(2, 80, 2)).save(f'{R}/work/aerial.jpg', quality=93)
# route: Kentucky Bend Rd (north -> line) then TN-22 (line -> south-west)
rd8 = json.load(open(f'{R}/dl/roads8.geojson')); rd6 = json.load(open(f'{R}/dl/roads6.geojson'))
kb = next(f for f in rd8['features'] if f['properties']['NAME'] == 'Kentucky Bend Rd')['geometry']['coordinates']
tn = next(f for f in rd6['features'] if f['properties']['NAME'] == 'State Rte 22')['geometry']['coordinates']
kb = kb[::-1]; tn = tn[::-1]          # kb now north->line? check ends
if math.dist(kb[-1], (LON0, LAT0)) > math.dist(kb[0], (LON0, LAT0)): kb = kb[::-1][::-1]
pts = [ll2m(*p) for p in kb] + [ll2m(*p) for p in tn[1:]]
if pts[0][1] < pts[-1][1]: pass
pts = [p for p in pts if abs(p[0]) < HALF - 50 and abs(p[1]) < HALF - 50]
json.dump({'route': pts, 'half': HALF, 'seam_row': s0}, open(f'{R}/work/geo.json', 'w'))
print('route', len(pts), pts[0], pts[-1])
