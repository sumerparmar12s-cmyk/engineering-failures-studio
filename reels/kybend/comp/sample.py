"""Kentucky Bend 5.5 s sample: 3D hook frames (work/fr, 540x960) -> 1080x1920, fly-up into the real USGS map with
Census state borders, captions (yellow pill, black bold, 2-3 words, safe zone), state-line overlay on the drone shot.
usage: python3 comp/sample.py OUT.mp4 | stills F1 F2 ..."""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from shapely.geometry import shape, box
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 24
N3D = 104; NF = 132; XF = (101, 104)                     # crossfade 3D -> map
LON0, LAT0 = -89.49298, 36.49755
KX = 111320 * math.cos(math.radians(LAT0)); KY = 110574
def ll2m(lon, lat): return (lon - LON0) * KX, (lat - LAT0) * KY
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def F(name, size): return ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{name}.otf', size)

# ---------------------------------------------------------------- map data
LAY = [(Image.open(f'{R}/work/aerial.jpg').convert('RGB'), 1500.0, 1.0), (Image.open(f'{R}/work/L1.jpg').convert('RGB'), 22000.0, 11.0)]
ST = json.load(open(f'{R}/dl/states_tiger.geojson'))
def rings(g):
    g = shape(g); gs = g.geoms if hasattr(g, 'geoms') else [g]
    return [[ll2m(x, y) for x, y in p.exterior.coords] for p in gs]
STATES = {f['properties']['STUSAB']: rings(f['geometry']) for f in ST['features'] if f['properties']['STUSAB'] in ('KY', 'TN', 'MO', 'AR', 'IL')}
BEND = min(STATES['KY'], key=lambda r: abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(r, r[1:]))))
BC = (-2194.5, 4613.2)
C3 = {int(k): v for k, v in json.load(open(f'{R}/work/c3.json'))['cams'].items()}

def view(f):
    """map camera (cx, cy, width_m, yaw) per frame: follows the Blender drone, then flies up to the whole Bend"""
    if f <= N3D:
        x, y, alt, yaw = C3[f]; return x, y, alt * 13.5 / 24.0, yaw
    x0, y0, alt0, _ = C3[N3D]; w0 = alt0 * 13.5 / 24.0; w1 = 15500.0
    x_ = clamp((f - N3D) / (128 - N3D)); u = 1 - (1 - x_) ** 2.4                 # races out first, settles at the end
    lw = math.log(w0) + (math.log(w1) - math.log(w0)) * u
    k = ease((f - N3D - 4) / (128 - N3D - 4))
    return x0 + (BC[0] - x0) * k, y0 + (BC[1] + 900 - y0) * k, math.exp(lw), 0.0

def sample_layer(L, half, mpp, cx, cy, s, yaw):
    c, si = math.cos(yaw), math.sin(yaw)
    # output (u,v) -> world: X = cx + c*du*s - si*(-dv)*s ...  (camera yaw rotates the view counter-clockwise)
    a = c * s / mpp; b = si * s / mpp; d = si * s / mpp; e = -c * s / mpp
    # px = (X + half)/mpp, py = (half - Y)/mpp ; X = cx + c*du*s + si*dv*s ; Y = cy + si*du*s - c*dv*s
    A = c * s / mpp; B = si * s / mpp; C = (cx + half) / mpp - A * W / 2 - B * H / 2
    D = -si * s / mpp; E = c * s / mpp; Fc = (half - cy) / mpp - D * W / 2 - E * H / 2
    return L.transform((W, H), Image.AFFINE, (A, B, C, D, E, Fc), resample=Image.BICUBIC)

def to_px(pts, cx, cy, s, yaw):
    c, si = math.cos(yaw), math.sin(yaw); out = []
    for X, Y in pts:
        dx, dy = X - cx, Y - cy
        du = (c * dx + si * dy) / s; dv = (si * dx - c * dy) / s
        out.append((W / 2 + du, H / 2 + dv))
    return out

def map_frame(f):
    cx, cy, wm, yaw = view(f); s = wm / W
    k = clamp((s - 0.9) / 0.9)
    if abs(cx) + wm * 0.5 > 1450 or abs(cy) + wm * 0.9 > 1450: k = 1.0          # view leaves the 3 km aerial
    img = sample_layer(*LAY[0], cx, cy, s, yaw) if k < 1 else None
    if k > 0:
        im1 = sample_layer(*LAY[1], cx, cy, s, yaw); img = im1 if img is None else Image.blend(img, im1, k)
    if f > N3D:                                               # zoom blur while it races out
        sp = abs(math.log(view(f)[2]) - math.log(view(f - 1)[2]))
        if sp > 0.05:
            acc = np.asarray(img, np.float32); n = 6
            for i in range(1, n):
                z = 1 + sp * 0.5 * i / n; cw, ch = int(W / z), int(H / z)
                crop = img.crop(((W - cw) // 2, (H - ch) // 2, (W - cw) // 2 + cw, (H - ch) // 2 + ch)).resize((W, H), Image.BILINEAR)
                acc += np.asarray(crop, np.float32)
            img = Image.fromarray((acc / n).astype(np.uint8))
    img = img.convert('RGBA')
    # state borders fade in once the view is wider than ~2 km; the Bend fills yellow at the end
    a = clamp((wm - 1800) / 3000)
    if a > 0:
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        fill = ease((f - 116) / 8)
        if fill > 0: d.polygon(to_px(BEND, cx, cy, s, yaw), fill=(255, 214, 0, int(95 * fill)))
        for st, rs in STATES.items():
            for r in rs:
                d.line(to_px(r, cx, cy, s, yaw), fill=(0, 0, 0, int(110 * a)), width=9, joint='curve')
        sh = ov.filter(ImageFilter.GaussianBlur(4)); img.alpha_composite(sh)
        ov2 = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d2 = ImageDraw.Draw(ov2)
        for st, rs in STATES.items():
            for r in rs: d2.line(to_px(r, cx, cy, s, yaw), fill=(255, 255, 255, int(235 * a)), width=4, joint='curve')
        if fill > 0: d2.line(to_px(BEND, cx, cy, s, yaw), fill=(255, 214, 0, int(255 * fill)), width=7, joint='curve')
        img.alpha_composite(ov2)
    return img

# ---------------------------------------------------------------- captions
VO = [(0.15, "What if... to get home, in your own state,", 2.368), (2.6, "you first had to drive into another one?", 2.347)]
GROUPS = []
for t0, txt, dur in VO:
    words = txt.split(); chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) == 3 or w[-1] in ',.?' or (len(cur) == 2 and len(''.join(cur)) > 12): chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    tot = sum(len(' '.join(c)) + 4 for c in chunks); t = t0 + 0.05
    for c in chunks:
        d_ = (len(' '.join(c)) + 4) / tot * (dur - 0.15); GROUPS.append((t, t + d_, ' '.join(c).strip(',').upper())); t += d_

def pill(img, cx, cy, txt, a=1.0, sc=1.0, size=64):
    if a <= 0.02 or sc <= 0.02: return
    f = F('Black', size); tw = ImageDraw.Draw(img).textlength(txt, font=f); w, h = int(tw + 60), int(size * 1.5)
    im = Image.new('RGBA', (w + 40, h + 40), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([20, 26, 20 + w, 26 + h], 16, fill=(0, 0, 0, 120))
    im = sh.filter(ImageFilter.GaussianBlur(6)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 20, 20 + w, 20 + h], 16, fill=(255, 214, 0, 255), outline=(0, 0, 0, 255), width=3)
    d.text((20 + w / 2, 20 + h / 2 + 2), txt, font=f, fill=(10, 10, 12), anchor='mm')
    if sc != 1: im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
    if a < 1: im.putalpha(im.getchannel('A').point(lambda q: int(q * a)))
    cx = clamp(cx, im.width / 2 + 20, W - im.width / 2 - 20)
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def back(x): x = clamp(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def caption(img, t):
    for a, b, txt in GROUPS:
        if a <= t < b + 0.04:
            pill(img, W / 2, 1360, txt, 1.0, back((t - a) / 0.12), 66); return

LABELS = [(119, 'KENTUCKY BEND', (540, 1000), 58), (121, 'MISSOURI', (190, 1160), 44), (122, 'TENNESSEE', (560, 1410), 44)]
def labels(img, f):
    if f <= N3D: return
    for f0, txt, (u, v), size in LABELS:
        if f >= f0: pill(img, u, v, txt, 1.0, back((f - f0) / 3.0), size)

def state_line(img, f):
    """dashed KY|TN line on the top-down drone shot (Census boundary is y = 0 in scene metres)"""
    if not (58 <= f <= 100): return
    x, y, alt, yaw = C3[f]; fpx = 1920.0 * 24.0 / 24.0 / 2 * 2       # lens 24 mm on a 24 mm sensor height -> 1920 px focal
    a = ease((f - 58) / 5) * (1 - ease((f - 94) / 6))
    c, si = math.cos(yaw), math.sin(yaw)
    def P(X, Y):
        dx, dy = X - x, Y - y; du = (c * dx + si * dy); dv = (si * dx - c * dy)
        return W / 2 + du * fpx / alt, H / 2 + dv * fpx / alt
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    xs = np.linspace(x - 400, x + 400, 801)
    for i in range(0, 800, 2):
        p0, p1 = P(xs[i], 0), P(xs[i + 1], 0); d.line([p0, p1], fill=(255, 214, 0, int(255 * a)), width=9)
    glow = ov.filter(ImageFilter.GaussianBlur(7)); img.alpha_composite(glow); img.alpha_composite(ov)
    yl = P(x, 0)[1]
    if 0 < yl < H:
        pill(img, 250, yl - 70, 'KENTUCKY', a, 1.0, 40); pill(img, 250, yl + 70, 'TENNESSEE', a, 1.0, 40)

def frame(f):
    t = (f - 1) / FPS
    def r3d(n):
        im = Image.open(f'{R}/work/fr/f_{n:04d}.png' if os.path.getsize(f'{R}/work/fr/f_{n:04d}.png' if os.path.exists(f'{R}/work/fr/f_{n:04d}.png') else f'{R}/work/test/k_{n:04d}.png') > 0 and os.path.exists(f'{R}/work/fr/f_{n:04d}.png') else f'{R}/work/test/k_{n:04d}.png').convert('RGB').resize((W, H), Image.LANCZOS)
        return im.filter(ImageFilter.UnsharpMask(2, 60, 2)).convert('RGBA')
    if f <= N3D: im = r3d(f)
    else:
        # the last 3D frame keeps shrinking as a tile inside the map (same scale), feathered, then dissolves
        im = map_frame(f); z = view(f)[2] / view(N3D)[2]; a = 1 - ease((f - N3D - 2) / 5)
        if a > 0:
            t3 = r3d(N3D); tw, th = int(W / z), int(H / z)
            if tw > 8:
                t3 = t3.resize((tw, th), Image.LANCZOS); m = Image.new('L', (tw, th), 0)
                ImageDraw.Draw(m).rectangle([tw * 0.08, th * 0.08, tw * 0.92, th * 0.92], fill=int(255 * a)); m = m.filter(ImageFilter.GaussianBlur(max(1, tw * 0.06)))
                t3.putalpha(m); im.alpha_composite(t3, ((W - tw) // 2, (H - th) // 2))
    state_line(im, f); labels(im, f); caption(im, t)
    return im.convert('RGB')

if __name__ == '__main__':
    if sys.argv[1] == 'stills':
        for a in sys.argv[2:]: frame(int(a)).save(f'{R}/work/st_{int(a):04d}.jpg', quality=90)
        sys.exit()
    out = sys.argv[1]
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-i', f'{R}/audio/mix.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-profile:v', 'main', '-level', '4.1',
                            '-preset', 'slow', '-crf', '19', '-maxrate', '6M', '-bufsize', '12M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k',
                            '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for f in range(1, NF + 1): enc.stdin.write(np.asarray(frame(f)).tobytes())
    enc.stdin.close(); enc.wait(); print('OK', out)
