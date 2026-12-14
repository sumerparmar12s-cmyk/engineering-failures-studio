"""USGS imagery layers (public domain) resampled to local metres around the KY/TN line point -> work/L1.jpg, work/L2.jpg"""
import math, subprocess, os, json
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LON0, LAT0 = -89.49298, 36.49755
KX = 111320 * math.cos(math.radians(LAT0)); KY = 110574
def layer(z, half, mpp, name):
    dlon = half / KX; dlat = half / KY; mos = f'{R}/work/mos{z}.jpg'
    subprocess.run(['python3', f'{R}/comp/tiles.py', str(z), str(LON0 - dlon), str(LAT0 + dlat), str(LON0 + dlon), str(LAT0 - dlat), mos], check=True)
    im = np.asarray(Image.open(mos), np.float32); n = 2 ** z
    def tile(lon, lat):
        r = math.radians(lat); return (lon + 180) / 360 * n, (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * n
    tx0 = int(tile(LON0 - dlon, LAT0)[0]); ty0 = int(tile(LON0, LAT0 + dlat)[1])
    N = int(2 * half / mpp); xs = (np.arange(N) + 0.5) * mpp - half; ys = half - (np.arange(N) + 0.5) * mpp
    lon = LON0 + xs / KX; lat = LAT0 + ys / KY
    px = ((lon + 180) / 360 * n - tx0) * 256; r = np.radians(lat); py = ((1 - np.log(np.tan(r) + 1 / np.cos(r)) / math.pi) / 2 * n - ty0) * 256
    PX, PY = np.meshgrid(px, py)
    out = np.stack([map_coordinates(im[..., c], [PY, PX], order=1, mode='nearest') for c in range(3)], -1)
    lum = out.mean(2); lo, hi = np.percentile(lum, [0.5, 99.7]); out = (out - lo) / (hi - lo) * 240 + 6
    g = out.mean(2, keepdims=True); out = g + (out - g) * 1.15
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(f'{R}/work/{name}.jpg', quality=92); print(name, N, 'px', mpp, 'm/px')
layer(13, 22000, 11.0, 'L1')
layer(10, 160000, 80.0, 'L2')
