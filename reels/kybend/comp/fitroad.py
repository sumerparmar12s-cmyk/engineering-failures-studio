"""snap the TIGER route onto the road visible in the USGS aerial (local offsets), densify to 2 m spacing -> work/route.json"""
import json, math, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, median_filter
g = json.load(open('work/geo.json')); H = g['half']
A = np.asarray(Image.open('work/aerial.jpg'), np.float32).mean(2); A = gaussian_filter(A, 1.5)
def samp(x, y): return map_coordinates(A, [H - np.asarray(y), np.asarray(x) + H], order=1)
P = np.array(g['route'])
# densify
seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
s = np.arange(0, seg[-1], 2.0); X = np.interp(s, seg, P[:, 0]); Y = np.interp(s, seg, P[:, 1])
X = gaussian_filter(X, 3, mode='nearest'); Y = gaussian_filter(Y, 3, mode='nearest')
T = np.stack([np.gradient(X), np.gradient(Y)], 1); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.stack([-T[:, 1], T[:, 0]], 1)
off = np.arange(-35, 36, 1.0); best = []
for i in range(len(X)):
    prof = samp(X[i] + N[i, 0] * off, Y[i] + N[i, 1] * off)
    # road = narrow bright ridge: compare to +-6 m neighbours
    ridge = prof - 0.5 * (np.interp(off - 6, off, prof) + np.interp(off + 6, off, prof))
    best.append(off[np.argmax(ridge)])
best = np.array(best)
o = median_filter(best, 31, mode='nearest'); o = gaussian_filter(o, 8, mode='nearest')
near = (np.abs(X) < 900) & (np.abs(Y) < 900)
print('offset stats', np.percentile(o[near], [5, 50, 95]))
X2 = X + N[:, 0] * o; Y2 = Y + N[:, 1] * o
json.dump({'pts': np.stack([X2, Y2], 1).round(3).tolist(), 'line_i': int(np.argmin(np.hypot(X2 - 0, Y2 - 0)))}, open('work/route.json', 'w'))
# debug overlay
im = Image.open('work/aerial.jpg').convert('RGB'); from PIL import ImageDraw; d = ImageDraw.Draw(im)
d.line([(x + H, H - y) for x, y in zip(X, Y)], fill=(255, 0, 0), width=2); d.line([(x + H, H - y) for x, y in zip(X2, Y2)], fill=(0, 255, 255), width=2)
im.crop((900, 900, 2100, 2100)).resize((800, 800)).save('/tmp/claude-0/fit.jpg')
