"""Bring the user's photos to life: depth-based 3D camera (parallax + dolly) and moving parts cut out of the photos.
Everything works in photo pixel coords (941x1672); internally at UP x resolution."""
import os, math, numpy as np, cv2
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IW, IH, UP = 941, 1672, 2
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x): x = clamp(x); c = 1.5; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
_C = {}
def photo(i):
    if ('p', i) not in _C:
        im = cv2.cvtColor(cv2.imread(f'{R}/pics/{i:02d}.png'), cv2.COLOR_BGR2RGB)
        _C[('o', i)] = im
        up = cv2.resize(im, (IW * UP, IH * UP), interpolation=cv2.INTER_LANCZOS4)
        bl = cv2.GaussianBlur(up, (0, 0), 1.6); up = cv2.addWeighted(up, 1.6, bl, -0.6, 0)     # light sharpening after upscale
        _C[('p', i)] = up
        d = np.load(f'{R}/work/depth/{i:02d}.npy'); _C[('d', i)] = cv2.resize(cv2.GaussianBlur(d, (0, 0), 1.5), (IW * UP, IH * UP), interpolation=cv2.INTER_LINEAR)
    return _C[('p', i)], _C[('d', i)]
def orig(i): photo(i); return _C[('o', i)]
def sky(im):
    r, g, b = [im[..., k].astype(np.int16) for k in range(3)]; return (b > r + 35) & (b > 175) & (g > 160) & (g > r)
def box(x0, y0, x1, y1):
    m = np.zeros((IH, IW), bool); m[max(0, y0):y1, max(0, x0):x1] = True; return m
def clean(m, k=3):
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((k, k), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); return m.astype(bool)
def up(m): return cv2.resize(m.astype(np.float32), (IW * UP, IH * UP), interpolation=cv2.INTER_LINEAR)
def sky_rows(i, x0=0, x1=IW):
    """per-row sky colour (median of nearby sky pixels in that row, smoothed), for clean fills behind moved parts"""
    if ('sr', i, x0, x1) not in _C:
        im = orig(i)[:, x0:x1]; sk = sky(im); out = np.zeros((IH, 3), np.float32); last = np.array([150, 200, 245], np.float32)
        for y in range(IH):
            px = im[y][sk[y]]
            if len(px) > 8: last = np.median(px, 0).astype(np.float32)
            out[y] = last
        out = cv2.GaussianBlur(out[:, None, :], (1, 0), 25)[:, 0, :] if False else np.stack([np.convolve(np.pad(out[:, c], 40, mode='edge'), np.ones(81) / 81, 'valid') for c in range(3)], 1)
        _C[('sr', i, x0, x1)] = out
    return _C[('sr', i, x0, x1)]
def plate_bg(i, mask, key, telea=None):
    """photo with `mask` removed: sky colour behind it, Telea inpaint inside the `telea` region (non-sky surroundings); cached"""
    if ('bg', key) not in _C:
        im = orig(i).copy(); m = cv2.dilate(mask.astype(np.uint8) * 255, np.ones((15, 15), np.uint8))
        xs = np.where(m.any(0))[0]; skyf = np.repeat(sky_rows(i, max(0, xs.min() - 160), min(IW, xs.max() + 160))[:, None, :], IW, 1).astype(np.uint8); im[m > 0] = skyf[m > 0]
        if telea is not None:
            mt = (m > 0) & telea; mt8 = mt.astype(np.uint8) * 255
            im = cv2.inpaint(im, mt8, 7, cv2.INPAINT_TELEA)
        small = im
        bg = cv2.resize(small, (IW * UP, IH * UP), interpolation=cv2.INTER_CUBIC); full = photo(i)[0]
        mm = up(cv2.dilate(m, np.ones((5, 5), np.uint8)) > 0)[..., None]; bg = (bg * mm + full * (1 - mm)).astype(np.uint8)
        _C[('bg', key)] = bg
    return _C[('bg', key)]
# ---------------- layers ----------------
def layer(i, mask, key, feather=2.0):
    if ('L', key) not in _C:
        a = cv2.GaussianBlur(up(mask), (0, 0), feather); _C[('L', key)] = a
    return _C[('L', key)]
def warp_affine(img, M, size=None, border=cv2.BORDER_CONSTANT, interp=cv2.INTER_CUBIC):
    h, w = img.shape[:2]; return cv2.warpAffine(img, M, size or (w, h), flags=interp, borderMode=border)
def comp(bg, fg, a):
    a = a[..., None] if a.ndim == 2 else a; return (fg * a + bg * (1 - a)).astype(np.float32)
def move_layer(i, mask, key, M, base=None, dbase=None, telea=None):
    """move the masked part by affine M (in photo px); returns (img, depth)"""
    full, dep = photo(i); a = layer(i, mask, key); S = np.array([[UP, 0, 0], [0, UP, 0], [0, 0, 1]], np.float32)
    M3 = np.vstack([M, [0, 0, 1]]).astype(np.float32); MU = (S @ M3 @ np.linalg.inv(S))[:2]
    bg = plate_bg(i, mask, key, telea) if base is None else base; db = dep if dbase is None else dbase
    fg = warp_affine(full, MU); fa = warp_affine(a, MU); fd = warp_affine(dep, MU)
    img = comp(bg.astype(np.float32), fg.astype(np.float32), fa); d = db * (1 - fa) + fd * fa
    return img, d
def rot(cx, cy, deg, sx=1.0, sy=1.0, tx=0.0, ty=0.0):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    A = np.array([[c * sx, -s * sy], [s * sx, c * sy]]); t = np.array([cx, cy]) - A @ np.array([cx, cy]) + [tx, ty]
    return np.hstack([A, t[:, None]]).astype(np.float32)
# ---------------- pin columns (move pins up/down inside their chambers, springs stretch) ----------------
def columns(img, dep, cols, y0, ya, yb, y1, dys, hw=34, spring_below=True):
    """cols: x centres. pins occupy [ya, yb]; [y0, ya] and [yb, y1] are the stretchy parts. dy>0 moves pins down."""
    H_, W_ = img.shape[:2]; mx = np.tile(np.arange(W_, dtype=np.float32), (H_, 1)); my = np.tile(np.arange(H_, dtype=np.float32)[:, None], (1, W_))
    wt = np.zeros((H_, W_), np.float32); yy = np.arange(H_, dtype=np.float32) / UP
    for cx, dy in zip(cols, dys):
        # piecewise-linear dst->src map along y
        ys_dst = np.array([0, y0, ya + dy, yb + dy, y1, IH], np.float32); ys_src = np.array([0, y0, ya, yb, y1, IH], np.float32)
        src = np.interp(yy, ys_dst, ys_src) * UP
        x0, x1 = int((cx - hw - 6) * UP), int((cx + hw + 6) * UP)
        xs = np.arange(x0, x1); fw = np.clip(np.minimum(xs - x0, x1 - 1 - xs) / (6 * UP), 0, 1)
        my[:, x0:x1] = my[:, x0:x1] * (1 - fw) + src[:, None] * fw
    o = cv2.remap(img.astype(np.float32), mx, my, cv2.INTER_CUBIC); d = cv2.remap(dep, mx, my, cv2.INTER_LINEAR)
    return o, d
# ---------------- 3D camera: depth parallax + dolly, backward warp ----------------
_G = {}
def camera(img, dep, s, u, v, px, py, f, dolly, W, H):
    """s = screen px per photo px; (u,v) photo point at screen centre; (px,py) parallax (photo px per unit depth from focus f);
    dolly = extra scale per unit depth (near grows faster than far). Returns RGB uint8 WxH."""
    if (W, H) not in _G: _G[(W, H)] = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    X, Y = _G[(W, H)]
    bx = (X - W / 2) / s + u; by = (Y - H / 2) / s + v; sx, sy = bx.copy(), by.copy()
    for _ in range(4):
        d = cv2.remap(dep, sx * UP, sy * UP, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) - f
        k = 1 + dolly * d
        sx = u + (bx - u) / k - px * d; sy = v + (by - v) / k - py * d
    o = cv2.remap(img.astype(np.float32), sx * UP, sy * UP, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    return np.clip(o, 0, 255).astype(np.uint8), (sx, sy)
def project(dep, s, u, v, px, py, f, dolly, W, H, x, y):
    """forward map of a photo point to the screen (for overlays)"""
    d = float(dep[int(clamp(y, 0, IH - 1)) * UP, int(clamp(x, 0, IW - 1)) * UP]) - f; k = 1 + dolly * d
    return (x + px * d - u) * k * s + W / 2, (y + py * d - v) * k * s + H / 2
# ---------------- particles (drawn on screen) ----------------
def flakes(rng_seed, t, origin, n=60, spread=(-1.0, 1.0), speed=900, grav=1400, life=0.9, rate=60):
    """gold shavings: list of (x, y, size, alpha, angle)"""
    rng = np.random.default_rng(rng_seed); out = []
    for k in range(int(t * rate)):
        t0 = k / rate; age = t - t0
        if age < 0 or age > life: continue
        a = rng.uniform(*spread); sp = speed * rng.uniform(0.4, 1.0); vx, vy = math.cos(a) * sp, math.sin(a) * sp
        x = origin[0] + vx * age; y = origin[1] + vy * age + 0.5 * grav * age * age
        out.append((x, y, rng.uniform(3, 9), 1 - age / life, rng.uniform(0, 6.28) + age * 12))
    return out
def dust(seed, t, n=40, W=1080, H=1920):
    rng = np.random.default_rng(seed); out = []
    for k in range(n):
        x0, y0, vx, vy, r, ph = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(-25, 25), rng.uniform(-40, -10), rng.uniform(1.5, 4.5), rng.uniform(0, 6.28)
        out.append(((x0 + vx * t) % W, (y0 + vy * t) % H, r, 0.35 + 0.35 * math.sin(t * 2 + ph)))
    return out
