"""Kentucky Bend - full reel (95.5 s VO). 3D hook -> tilted real-satellite map story -> 3D ending.
World coords = Web-Mercator * cos(LAT0) metres, origin at the KY/TN line on the road (comp/geodata.py).
usage: python3 comp/edit.py OUT.mp4 [f0 f1] | stills T1 T2 ... (seconds)"""
import json, math, os, subprocess, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageEnhance, ImageChops
from shapely.geometry import Polygon
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 24
NF = 2304                                                   # 96.0 s
CW, CH = 1620, 2600                                         # flat map canvas (then tilted into the frame)
LON0, LAT0 = -89.49298, 36.49755; K = math.cos(math.radians(LAT0))
def merc(lon, lat): return math.radians(lon) * 6378137.0, math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) * 6378137.0
MX0, MY0 = merc(LON0, LAT0)
def wll(lon, lat): mx, my = merc(lon, lat); return ((mx - MX0) * K, (my - MY0) * K)
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eio(x): x = clamp(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def back(x): x = clamp(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, u): return a + (b - a) * u
def lerp2(a, b, u): return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
def win(t, a, b, fi=0.2, fo=0.2): return ease((t - a) / fi) * (1 - ease((t - b) / fo))
FONTS = {}
def F(name, size):
    k = (name, size)
    if k not in FONTS: FONTS[k] = ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{name}.otf', size)
    return FONTS[k]
YEL = (255, 214, 0)

# ------------------------------------------------------------------ data
G = json.load(open(f'{R}/work/geo2.json'))
ST = G['states']
def ringarea(r): return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(r, r[1:]))) / 2
BEND = min(ST['KY'], key=ringarea); KYMAIN = max(ST['KY'], key=ringarea); TNR = max(ST['TN'], key=ringarea)
BC = tuple(Polygon(BEND).centroid.coords[0])
ROUTE = G['route']; RKY = G['route_ky']; RIV = G['riverline']; CROSS = G['crossings']; PTS = G['pts']
RCUM = [0.0]
for a, b in zip(ROUTE, ROUTE[1:]): RCUM.append(RCUM[-1] + math.dist(a, b))
VCUM = [0.0]
for a, b in zip(RIV, RIV[1:]): VCUM.append(VCUM[-1] + math.dist(a, b))
TN_IN = RCUM[[i for i in range(1, len(RKY)) if RKY[i] != RKY[i - 1]][0]] / RCUM[-1]
TN_OUT = RCUM[[i for i in range(1, len(RKY)) if RKY[i] != RKY[i - 1]][1]] / RCUM[-1]
def along(pts, cum, d):
    d = clamp(d, 0, cum[-1]); i = max(1, min(len(cum) - 1, int(np.searchsorted(cum, d))))
    u = (d - cum[i - 1]) / max(1e-9, cum[i] - cum[i - 1]); a, b = pts[i - 1], pts[i]
    return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u), math.atan2(b[1] - a[1], b[0] - a[0])
# Bend river sides (W, N, E) = the Bend ring minus its straight southern edge (|Y| < 60 m)
def bend_sides():
    r = BEND[:-1]; i0 = max(range(len(r)), key=lambda i: (abs(r[i][1]) < 60) and (abs(r[(i + 1) % len(r)][1]) >= 60))
    seq = [r[(i0 + k) % len(r)] for k in range(len(r))]
    seq = [p for p in seq if not (abs(p[1]) < 30)]
    if seq[0][0] > seq[-1][0]: seq = seq[::-1]                 # start on the west side
    cum = [0.0]
    for a, b in zip(seq, seq[1:]): cum.append(cum[-1] + math.dist(a, b))
    L = cum[-1]; parts = [[], [], []]
    for p, c in zip(seq, cum): parts[min(2, int(3 * c / L))].append(p)
    return parts
SIDES = bend_sides()

# ------------------------------------------------------------------ image layers (fine -> coarse)
class Layer:
    def __init__(s, img, col0, row0, mx, my, grade=None):
        im = Image.open(img).convert('RGB')
        if grade: im = grade(im)
        s.mips = [im]; s.col0, s.row0, s.mx, s.my = col0, row0, mx, my
        m = Image.new('L', im.size, 0); fe = max(8, int(min(im.size) * 0.04))
        ImageDraw.Draw(m).rectangle([fe, fe, im.width - fe, im.height - fe], fill=255); m = m.filter(ImageFilter.GaussianBlur(fe / 2))
        s.masks = [m]
        while min(s.mips[-1].size) > 300:
            a = s.mips[-1]; s.mips.append(a.resize((a.width // 2, a.height // 2), Image.BOX)); s.masks.append(s.masks[-1].resize((a.width // 2, a.height // 2), Image.BOX))
        s.x0 = -col0 * mx; s.x1 = (im.width - col0) * mx; s.y1 = row0 * my; s.y0 = (row0 - im.height) * my
    def sample(s, cx, cy, sc):
        lvl = int(clamp(math.floor(math.log2(max(1e-6, sc / s.mx))), 0, len(s.mips) - 1)); f = 2 ** lvl
        a = sc / (s.mx * f); c = (s.col0 + (cx - CW / 2 * sc) / s.mx) / f
        e = sc / (s.my * f); g = (s.row0 - (cy + CH / 2 * sc) / s.my) / f
        # rows grow downward: row = row0 - Y/my, Y = cy - (j - CH/2) sc  ->  row = row0 - cy/my + (j - CH/2) sc/my
        g = (s.row0 - (cy - CH / 2 * sc) / s.my) / f - 0 * e
        g = (s.row0 - cy / s.my - CH / 2 * sc / s.my) / f
        co = (a, 0, c, 0, e, g)
        rs = Image.BILINEAR if lvl > 0 or sc > s.mx else Image.BICUBIC
        return s.mips[lvl].transform((CW, CH), Image.AFFINE, co, resample=rs), s.masks[lvl].transform((CW, CH), Image.AFFINE, co, resample=Image.BILINEAR)
def g_auto(c=0.4, sat=1.1, br=1.0):
    def g(im):
        im = ImageOps.autocontrast(im, cutoff=c); im = ImageEnhance.Color(im).enhance(sat); return ImageEnhance.Brightness(im).enhance(br)
    return g
def g_lum(br=1.0, con=1.0, sat=1.0):
    def g(im):
        im = ImageEnhance.Brightness(im).enhance(br); im = ImageEnhance.Contrast(im).enhance(con); return ImageEnhance.Color(im).enhance(sat)
    return g
def merc_layer(name, grade=None):
    m = json.load(open(f'{R}/work/{name}.json'))
    return Layer(f'{R}/work/{m["img"]}', (MX0 - m['mx_left']) / m['res'], (m['my_top'] - MY0) / m['res'], K * m['res'], K * m['res'], grade)
YF = 111320.0 / 110574.0                                    # local grid (110574 m/deg lat) -> world metres
LAYERS = [Layer(f'{R}/work/aerial.jpg', 1500, 1500, 1.0, YF),
          Layer(f'{R}/work/L1.jpg', 2000, 2000, 11.0, 11.0 * YF, g_auto(0.3, 1.05)),
          merc_layer('LR', g_auto(0.3, 1.08)),
          merc_layer('LKY', g_lum(1.45, 1.1, 1.1)),
          merc_layer('LUS', g_lum(1.1, 1.05, 1.05))]

def tilt_quad(t):
    return [(CW / 2 - W / 2 * (1 + 0.42 * t), CH / 2 - H / 2 * (1 + 0.30 * t)), (CW / 2 + W / 2 * (1 + 0.42 * t), CH / 2 - H / 2 * (1 + 0.30 * t)),
            (CW / 2 + W / 2 * (1 - 0.10 * t), CH / 2 + H / 2 * (1 - 0.06 * t)), (CW / 2 - W / 2 * (1 - 0.10 * t), CH / 2 + H / 2 * (1 - 0.06 * t))]
def homog(src, dst):
    A = []; b = []
    for (x, y), (u, v) in zip(src, dst):
        A.append([x, y, 1, 0, 0, 0, -u * x, -u * y]); b.append(u)
        A.append([0, 0, 0, x, y, 1, -v * x, -v * y]); b.append(v)
    h = np.linalg.solve(np.array(A, float), np.array(b, float)); return np.append(h, 1).reshape(3, 3)
OUTC = [(0, 0), (W, 0), (W, H), (0, H)]
class Cam:
    """flat canvas view (cx, cy, sc m/px) + tilt homography; focus point F appears at screen anchor (540, ay)"""
    def __init__(s, Fp, w, tilt=0.0, ay=1080, shake=(0, 0)):
        s.tilt = tilt; s.sc = w / W; s.Hm = homog(OUTC, tilt_quad(tilt)); s.Hi = np.linalg.inv(s.Hm)
        p = s.Hm @ np.array([540 + shake[0], ay + shake[1], 1.0]); px, py = p[0] / p[2], p[1] / p[2]
        s.cx = Fp[0] - (px - CW / 2) * s.sc; s.cy = Fp[1] + (py - CH / 2) * s.sc
    def P(s, X, Y): return (CW / 2 + (X - s.cx) / s.sc, CH / 2 - (Y - s.cy) / s.sc)
    def Ps(s, pts): return [s.P(x, y) for x, y in pts]
    def S(s, X, Y):                                          # world -> screen
        x, y = s.P(X, Y); q = s.Hi @ np.array([x, y, 1.0]); return q[0] / q[2], q[1] / q[2]
    def need(s):
        q = [s.Hm @ np.array([x, y, 1.0]) for x, y in OUTC]; q = [(a[0] / a[2], a[1] / a[2]) for a in q]
        xs = [s.cx + (x - CW / 2) * s.sc for x, _ in q]; ys = [s.cy - (y - CH / 2) * s.sc for _, y in q]
        return min(xs), max(xs), min(ys), max(ys)

def base_map(cam):
    x0, x1, y0, y1 = cam.need(); sel = []
    for L in LAYERS:
        if cam.sc > 10 * L.mx: continue
        if L.x1 < x0 or L.x0 > x1 or L.y1 < y0 or L.y0 > y1: continue
        sel.append(L)
        mg = 0.05 * (x1 - x0)
        if L.x0 < x0 - mg and L.x1 > x1 + mg and L.y0 < y0 - mg and L.y1 > y1 + mg: break
    img = Image.new('RGB', (CW, CH), (18, 26, 38))
    for L in sel[::-1]:
        im, m = L.sample(cam.cx, cam.cy, cam.sc); img.paste(im, (0, 0), m)
    return img

# ------------------------------------------------------------------ overlay drawing helpers (on the flat canvas)
class Ov:
    def __init__(s, cam): s.cam = cam; s.glow = Image.new('RGBA', (CW, CH), (0, 0, 0, 0)); s.top = Image.new('RGBA', (CW, CH), (0, 0, 0, 0)); s.g = ImageDraw.Draw(s.glow); s.d = ImageDraw.Draw(s.top)
    def poly(s, ring, fill, a):
        if a > 0.01: s.d.polygon(s.cam.Ps(ring), fill=fill + (int(255 * a),))
    def line(s, pts, col, a, w=4, glow=0):
        if a <= 0.01 or len(pts) < 2: return
        P = s.cam.Ps(pts)
        if glow: s.g.line(P, fill=col + (int(255 * a),), width=int(w + glow), joint='curve')
        s.d.line(P, fill=col + (int(255 * a),), width=int(w), joint='curve')
    def borders(s, a, w=3, only=None):
        if a <= 0.01: return
        for k, rs in ST.items():
            if only and k not in only: continue
            for r in rs:
                P = s.cam.Ps(r)
                s.g.line(P, fill=(0, 0, 0, int(150 * a)), width=w + 6, joint='curve')
                s.d.line(P, fill=(255, 255, 255, int(235 * a)), width=w, joint='curve')
    def dashed(s, p0, p1, col, a, w=8, dash=26):
        if a <= 0.01: return
        A, B = s.cam.P(*p0), s.cam.P(*p1); L = math.dist(A, B); n = int(L / dash)
        for i in range(0, n, 2):
            u0, u1 = i / max(1, n), min(1, (i + 1) / max(1, n))
            q0 = (A[0] + (B[0] - A[0]) * u0, A[1] + (B[1] - A[1]) * u0); q1 = (A[0] + (B[0] - A[0]) * u1, A[1] + (B[1] - A[1]) * u1)
            s.g.line([q0, q1], fill=(0, 0, 0, int(160 * a)), width=w + 6); s.d.line([q0, q1], fill=col + (int(255 * a),), width=w)
    def circle(s, c, r_m, col, a, w=6):
        if a <= 0.01: return
        x, y = s.cam.P(*c); r = r_m / s.cam.sc
        if r > 6000: return
        s.g.ellipse([x - r, y - r, x + r, y + r], outline=col + (int(200 * a),), width=w + 10); s.d.ellipse([x - r, y - r, x + r, y + r], outline=col + (int(255 * a),), width=w)
    def arrow(s, p0, p1, col, a, w_m):
        if a <= 0.01: return
        A = np.array(s.cam.P(*p0)); B = np.array(s.cam.P(*p1)); d = B - A; L = np.linalg.norm(d)
        if L < 5: return
        d /= L; n = np.array([-d[1], d[0]]); w = w_m / s.cam.sc; hl = min(L * 0.45, w * 2.2)
        pts = [A + n * w / 2, B - d * hl + n * w / 2, B - d * hl + n * w * 1.25, B, B - d * hl - n * w * 1.25, B - d * hl - n * w / 2, A - n * w / 2]
        pts = [tuple(p) for p in pts]
        s.g.polygon(pts, fill=(0, 0, 0, int(170 * a))); s.d.polygon(pts, fill=col + (int(240 * a),), outline=(255, 255, 255, int(255 * a)), width=4)
    def chevrons(s, pts, cum, t, speed, spacing_px, col, a, size=22, d0=0.0, d1=None):
        if a <= 0.01: return
        sp = spacing_px * s.cam.sc; d1 = cum[-1] if d1 is None else d1; off = (t * speed) % sp
        d = d0 + off
        while d < d1:
            (x, y), ang = along(pts, cum, d)
            if speed < 0: ang += math.pi
            X, Y = s.cam.P(x, y); c, si = math.cos(ang), -math.sin(ang)
            tip = (X + c * size, Y + si * size); l = (X - c * size * 0.5 - si * size * 0.8, Y - si * size * 0.5 + c * size * 0.8); r = (X - c * size * 0.5 + si * size * 0.8, Y - si * size * 0.5 - c * size * 0.8)
            s.d.line([l, tip, r], fill=col + (int(255 * a),), width=7, joint='curve'); s.g.line([l, tip, r], fill=col + (int(200 * a),), width=16)
            d += sp
    def finish(s, img):
        gl = s.glow.filter(ImageFilter.GaussianBlur(7)); img = img.convert('RGBA'); img.alpha_composite(gl); img.alpha_composite(s.top); return img

def route_pts(p):
    """route polyline up to fraction p, split into (pts, in_KY) runs"""
    dmax = p * RCUM[-1]; runs = []; cur = [ROUTE[0]]; ky = RKY[0]
    for i in range(1, len(ROUTE)):
        if RCUM[i] > dmax:
            (x, y), _ = along(ROUTE, RCUM, dmax); cur.append((x, y)); break
        if RKY[i] != ky: cur.append(ROUTE[i]); runs.append((cur, ky)); cur = [ROUTE[i]]; ky = RKY[i]
        else: cur.append(ROUTE[i])
    runs.append((cur, ky)); return runs
def draw_route(ov, p, a, w=9, head=True):
    for pts, ky in route_pts(p):
        col = (40, 230, 90) if ky else (255, 50, 40)
        ov.line(pts, (0, 0, 0), a * 0.6, w + 8); ov.line(pts, col, a, w, glow=14)
    if head and 0 < p < 1:
        (x, y), _ = along(ROUTE, RCUM, p * RCUM[-1]); X, Y = ov.cam.P(x, y)
        ov.g.ellipse([X - 26, Y - 26, X + 26, Y + 26], fill=(255, 255, 255, int(220 * a))); ov.d.ellipse([X - 13, Y - 13, X + 13, Y + 13], fill=(255, 255, 255, int(255 * a)), outline=(0, 0, 0, int(255 * a)), width=4)
def river_glow(ov, a, col=(70, 190, 255)):
    if a <= 0.01: return
    for r in G['river']:
        P = ov.cam.Ps(r); ov.g.polygon(P, fill=col + (int(150 * a),)); ov.d.polygon(P, fill=col + (int(80 * a),))
def comet(ov, p0, p1, a, col=(120, 220, 255)):
    d0, d1 = p0 * VCUM[-1], p1 * VCUM[-1]
    pts = [RIV[i] for i in range(len(RIV)) if d0 <= VCUM[i] <= d1]
    if d1 > d0:
        pts = [along(RIV, VCUM, d0)[0]] + pts + [along(RIV, VCUM, d1)[0]]
        ov.line(pts, col, a, 9, glow=22)
        X, Y = ov.cam.P(*pts[-1]); ov.g.ellipse([X - 34, Y - 34, X + 34, Y + 34], fill=(255, 255, 255, int(230 * a))); ov.d.ellipse([X - 12, Y - 12, X + 12, Y + 12], fill=(255, 255, 255, int(255 * a)))

# ------------------------------------------------------------------ screen-space graphics (after the tilt)
class Screen:
    def __init__(s, img): s.img = img; s.rects = []
    def free(s, r):
        return all(r[2] < q[0] or r[0] > q[2] or r[3] < q[1] or r[1] > q[3] for q in s.rects)
    def pill(s, cx, cy, txt, a=1.0, sc=1.0, size=64, label=True, fill=YEL, fg=(10, 10, 12)):
        if a <= 0.02 or sc <= 0.02: return
        f = F('Black', size); tw = ImageDraw.Draw(s.img).textlength(txt, font=f); w, h = int(tw + size * 0.95), int(size * 1.5)
        cx = clamp(cx, w / 2 + 30, W - w / 2 - 30)
        if label:                                                   # labels: inside the safe zone, never over the captions or each other
            c0 = clamp(cy, 900 + h / 2, 1290 - h / 2)
            for k in range(60):
                cy = clamp(c0 + (k + 1) // 2 * 16 * (-1 if k % 2 else 1), 900 + h / 2, 1290 - h / 2)
                r = (cx - w / 2 - 8, cy - h / 2 - 8, cx + w / 2 + 8, cy + h / 2 + 8)
                if s.free(r): break
            s.rects.append((cx - w / 2 - 8, cy - h / 2 - 8, cx + w / 2 + 8, cy + h / 2 + 8))
        im = Image.new('RGBA', (w + 40, h + 40), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle([20, 27, 20 + w, 27 + h], 16, fill=(0, 0, 0, 120)); im = im.filter(ImageFilter.GaussianBlur(5))
        d = ImageDraw.Draw(im); d.rounded_rectangle([20, 20, 20 + w, 20 + h], 16, fill=fill + (255,), outline=(0, 0, 0, 255), width=3)
        d.text((20 + w / 2, 20 + h / 2 + 2), txt, font=f, fill=fg, anchor='mm')
        if sc != 1: im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
        if a < 1: im.putalpha(im.getchannel('A').point(lambda q: int(q * a)))
        s.img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    def big(s, cx, cy, txt, size, a=1.0, sc=1.0, fill=YEL, stroke=12, rot=0.0, box=False):
        if a <= 0.02 or sc <= 0.02: return
        f = F('Black', size); tw = ImageDraw.Draw(s.img).textlength(txt, font=f)
        im = Image.new('RGBA', (int(tw + size), int(size * 1.6)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        if box: d.rounded_rectangle([10, 10, im.width - 10, im.height - 10], 18, outline=fill + (255,), width=14)
        d.text((im.width / 2, im.height / 2), txt, font=f, fill=fill + (255,), anchor='mm', stroke_width=stroke if not box else 0, stroke_fill=(0, 0, 0))
        if rot: im = im.rotate(rot, Image.BICUBIC, expand=True)
        if sc != 1: im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
        if a < 1: im.putalpha(im.getchannel('A').point(lambda q: int(q * a)))
        s.img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    def dot(s, x, y, a, t, col=YEL):
        if a <= 0.02: return
        d = ImageDraw.Draw(s.img); ph = (t * 1.4) % 1.0; r = 18 + 60 * ph
        ov = Image.new('RGBA', s.img.size, (0, 0, 0, 0)); o = ImageDraw.Draw(ov)
        o.ellipse([x - r, y - r, x + r, y + r], outline=col + (int(255 * a * (1 - ph)),), width=6)
        o.ellipse([x - 16, y - 16, x + 16, y + 16], fill=col + (int(255 * a),), outline=(0, 0, 0, int(255 * a)), width=4)
        s.img.alpha_composite(ov)
    def num(s, x, y, n, a, sc=1.0):
        if a <= 0.02 or sc <= 0.05: return
        r = 34 * sc; ov = Image.new('RGBA', (int(2 * r + 20), int(2 * r + 20)), (0, 0, 0, 0)); o = ImageDraw.Draw(ov); c = r + 10
        o.ellipse([c - r, c - r, c + r, c + r], fill=YEL + (255,), outline=(0, 0, 0, 255), width=4)
        o.text((c, c + 2), str(n), font=F('Black', int(40 * sc)), fill=(10, 10, 12), anchor='mm')
        if a < 1: ov.putalpha(ov.getchannel('A').point(lambda q: int(q * a)))
        s.img.alpha_composite(ov, (int(x - c), int(y - c)))
    def person(s, x, y, sz, col, a):
        if a <= 0.02: return
        ov = Image.new('RGBA', (int(sz * 1.2), int(sz * 2.2)), (0, 0, 0, 0)); o = ImageDraw.Draw(ov); cx = ov.width / 2
        c4 = col + (int(255 * a),); k = (0, 0, 0, int(255 * a))
        o.ellipse([cx - sz * 0.28, 4, cx + sz * 0.28, 4 + sz * 0.56], fill=c4, outline=k, width=3)
        o.rounded_rectangle([cx - sz * 0.45, sz * 0.68, cx + sz * 0.45, sz * 2.1], int(sz * 0.3), fill=c4, outline=k, width=3)
        s.img.alpha_composite(ov, (int(x - cx), int(y - ov.height / 2)))

# ------------------------------------------------------------------ captions from the word timings
WJ = json.load(open(f'{R}/vo/vo.mp3.words.json')); WJ = WJ['words'] if isinstance(WJ, dict) else WJ
FIX = {'nine': '9', 'new': 'NEW', 'seem': 'SEEM'}
FUNC = {'the', 'a', 'an', 'of', 'to', 'in', 'on', 'and', 'but', 'it', 'into', 'their', 'that', 'by', 'as', 'so', 'from', 'this', 'its', "it's", 'had', 'were', 'was', 'are', 'there\'s', 'they', 'these', 'how', 'did', 'have', 'only'}
GROUPS = []; cur = []
for i, w in enumerate(WJ):
    txt = w['w'].strip(); cur.append((txt, w['s'], w['e']))
    nxt = WJ[i + 1]['s'] if i + 1 < len(WJ) else 99
    punct = txt[-1] in ',.?!' or nxt - w['e'] > 0.35
    full = len(cur) == 3 or len(' '.join(c[0] for c in cur)) > 15
    if punct: GROUPS.append(cur); cur = []
    elif full:
        if len(cur) >= 2 and cur[-1][0].lower() in FUNC: GROUPS.append(cur[:-1]); cur = cur[-1:]
        else: GROUPS.append(cur); cur = []
if cur: GROUPS.append(cur)
i = 0
while i < len(GROUPS):                                      # no lonely one-word captions
    g = GROUPS[i]
    if len(g) == 1 and i > 0 and GROUPS[i - 1][-1][0][-1] not in '.?!' and g[0][1] - GROUPS[i - 1][-1][2] < 0.5:
        pv = GROUPS[i - 1]
        if len(pv) <= 2: GROUPS[i - 1] = pv + g; GROUPS.pop(i); continue
        GROUPS[i - 1] = pv[:-1]; GROUPS[i] = pv[-1:] + g
    elif len(g) == 1 and i + 1 < len(GROUPS) and len(GROUPS[i + 1]) <= 2 and GROUPS[i + 1][0][1] - g[0][2] < 0.5:
        GROUPS[i] = g + GROUPS[i + 1]; GROUPS.pop(i + 1)
    i += 1
for i in range(len(GROUPS) - 1):                           # keep word pairs together
    a, b = GROUPS[i], GROUPS[i + 1]
    pair = (a[-1][0].lower().strip(',.'), b[0][0].lower().strip(',.'))
    if pair == ('new', 'madrid'): GROUPS[i] = a + b[:1]; GROUPS[i + 1] = b[1:]
    elif pair == ('cut', 'off') and len(a) >= 2: GROUPS[i] = a[:-1]; GROUPS[i + 1] = a[-1:] + b
GROUPS = [g for g in GROUPS if g]
CAP = []
for i, g in enumerate(GROUPS):
    a = g[0][1] - 0.05; b = min(g[-1][2] + 0.35, GROUPS[i + 1][0][1] - 0.06) if i + 1 < len(GROUPS) else g[-1][2] + 0.6
    txt = ' '.join(FIX.get(x.lower().strip(',.?!'), x) for x, _, _ in g).strip(',').upper().replace('2010,', '2010').replace('.', '').replace(',', '')
    if txt.endswith('?') is False: txt = txt.rstrip('!')
    CAP.append((a, b, txt))
def caption(scr, t, y=1385):
    for a, b, txt in CAP:
        if a <= t < b:
            scr.pill(W / 2, y, txt, 1.0, back((t - a) / 0.12), 64, label=False); return

# ------------------------------------------------------------------ 3D footage
def r3d(path):
    im = Image.open(path).convert('RGB').resize((W, H), Image.LANCZOS); return im.filter(ImageFilter.UnsharpMask(2, 60, 2)).convert('RGBA')
def hookf(n):
    p = f'{R}/work/fr/f_{n:04d}.png'
    if not (os.path.exists(p) and os.path.getsize(p) > 0): p = f'{R}/work/test/k_{n:04d}.png'
    return r3d(p)
def endf(n):
    p = f'{R}/work/fe/f_{n:04d}.png'
    if not (os.path.exists(p) and os.path.getsize(p) > 0):
        c = sorted(q for q in os.listdir(f'{R}/work/fe') if q.startswith('f_') and os.path.getsize(f'{R}/work/fe/{q}') > 0) if os.path.isdir(f'{R}/work/fe') else []
        if not c: return Image.new('RGBA', (W, H), (40, 30, 20, 255))
        p = f'{R}/work/fe/' + min(c, key=lambda q: abs(int(q[2:6]) - n))
    return r3d(p)

# hook: drone view -> flat map fly-up (from the 5 s sample)
C3 = {int(k): v for k, v in json.load(open(f'{R}/work/c3.json'))['cams'].items()}
N3D = 104; FLY1 = 128
BCL = BC
def fly_view(f):
    x0, y0, alt0, _ = C3[N3D]; w0 = alt0 * 13.5 / 24.0; w1 = 15500.0
    x_ = clamp((f - N3D) / (FLY1 - N3D)); u = 1 - (1 - x_) ** 2.4
    lw = math.log(w0) + (math.log(w1) - math.log(w0)) * u
    k = ease((f - N3D - 4) / (FLY1 - N3D - 4))
    return (x0 + (BC[0] - x0) * k, y0 * YF + (BC[1] + 900 - y0 * YF) * k), math.exp(lw)
def state_line(scr, f):
    if not (58 <= f <= 100): return
    x, y, alt, yaw = C3[f]; fpx = 1920.0
    a = ease((f - 58) / 5) * (1 - ease((f - 94) / 6)); c, si = math.cos(yaw), math.sin(yaw)
    def P(X, Y):
        dx, dy = X - x, Y - y; du = (c * dx + si * dy); dv = (si * dx - c * dy); return W / 2 + du * fpx / alt, H / 2 + dv * fpx / alt
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); xs = np.linspace(x - 400, x + 400, 801)
    for i in range(0, 800, 2): d.line([P(xs[i], 0), P(xs[i + 1], 0)], fill=YEL + (int(255 * a),), width=9)
    scr.img.alpha_composite(ov.filter(ImageFilter.GaussianBlur(7))); scr.img.alpha_composite(ov)
    yl = P(x, 0)[1]
    if 0 < yl < H: scr.pill(250, yl - 70, 'KENTUCKY', a, 1.0, 40, label=False); scr.pill(250, yl + 70, 'TENNESSEE', a, 1.0, 40, label=False)

# ------------------------------------------------------------------ old maps (Library of Congress, public domain)
OLD = {'arrow': Image.open(f'{R}/dl/loc/arrow1796_s.jpg').convert('RGB'), 'clark': Image.open(f'{R}/dl/loc/clark1803.jpg').convert('RGB')}
def kenburns(name, c0, h0, c1, h1, u):
    im = OLD[name]; u = eio(u); cx = lerp(c0[0], c1[0], u); cy = lerp(c0[1], c1[1], u); h = math.exp(lerp(math.log(h0), math.log(h1), u)); w = h * W / H
    box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    out = im.transform((W, H), Image.EXTENT, box, resample=Image.BICUBIC)
    return out.filter(ImageFilter.UnsharpMask(2, 50, 2)).convert('RGBA'), box
def old_to_screen(box, x, y): return (x - box[0]) / (box[2] - box[0]) * W, (y - box[1]) / (box[3] - box[1]) * H

# ------------------------------------------------------------------ grading
def sepia(img, a):
    if a <= 0.01: return img
    g = ImageOps.grayscale(img.convert('RGB')); s = ImageOps.colorize(g, black=(38, 26, 14), mid=(150, 118, 78), white=(246, 228, 190)).convert('RGBA')
    return Image.blend(img, s, a)
def darken(img, a):
    if a <= 0.01: return img
    return Image.blend(img, Image.new('RGBA', img.size, (0, 0, 0, 255)), a)
VIG = None
def vignette(img, a=0.45):
    global VIG
    if VIG is None:
        y, x = np.mgrid[0:H, 0:W]; r = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.62)) ** 2)
        VIG = Image.fromarray((np.clip((r - 0.55) / 0.6, 0, 1) ** 1.6 * 255).astype(np.uint8))
    blk = Image.new('RGBA', img.size, (0, 0, 0, 255)); m = VIG.point(lambda q: int(q * a)); img.paste(blk, (0, 0), m); return img
HAZE = None
def haze(img, tilt):
    global HAZE
    if tilt <= 0.01: return img
    if HAZE is None:
        g = np.clip(1 - np.arange(H) / (H * 0.30), 0, 1) ** 1.8; HAZE = Image.fromarray(np.repeat((g * 255).astype(np.uint8)[:, None], W, 1))
    col = Image.new('RGBA', img.size, (196, 212, 226, 255)); img.paste(col, (0, 0), HAZE.point(lambda q: int(q * min(0.85, 0.95 * tilt / 0.55)))); return img
def zoomblur(img, amt):
    amt = min(0.075, amt * 0.45)
    if amt < 0.012: return img
    acc = np.asarray(img, np.float32); n = 6
    for i in range(1, n):
        z = 1 + amt * 0.5 * i / n; cw, ch = int(W / z), int(H / z)
        acc += np.asarray(img.crop(((W - cw) // 2, (H - ch) // 2, (W - cw) // 2 + cw, (H - ch) // 2 + ch)).resize((W, H), Image.BILINEAR), np.float32)
    return Image.fromarray((acc / n).astype(np.uint8))
def punch(img, t, t0, amt=0.06, dur=0.22):
    u = (t - t0) / dur
    if not (0 <= u < 1): return img
    z = 1 + amt * (1 - ease(u)); cw, ch = int(W / z), int(H / z)
    return img.crop(((W - cw) // 2, (H - ch) // 2, (W - cw) // 2 + cw, (H - ch) // 2 + ch)).resize((W, H), Image.BICUBIC)

def render_map(cam, draw, look=None):
    """flat map + overlays -> tilted frame"""
    base = base_map(cam); ov = Ov(cam); draw(ov); img = ov.finish(base)
    if look: img = look(img)
    out = img.transform((W, H), Image.PERSPECTIVE, tuple(cam.Hm.flatten()[:8]), resample=Image.BICUBIC)
    return haze(out, cam.tilt)

# ------------------------------------------------------------------ the story
T = {k: v for k, v in [(l['id'], l) for l in json.load(open(f'{R}/vo/lines.json'))]} if False else None
P_ = PTS
NM = P_['newmadrid']; HK = P_['hickman']; TP = P_['tiptonville']
KYL = wll(-85.3, 37.55); TNL = wll(-86.6, 35.75); USC = wll(-94.0, 37.4)
EAST = wll(-81.68, 36.5)[0]
CUTS = [5.29, 9.0, 10.75, 15.66, 21.8, 28.22, 31.5, 34.08, 46.6, 51.5, 55.72, 57.42, 63.4, 67.84, 71.88, 75.9, 82.94, 85.2, 88.2, 91.52]
SHAKE = random.Random(3)

def frame(f):
    t = (f - 1) / FPS
    # ---------------- 3D hook + fly-up
    if f <= N3D:
        scr = Screen(hookf(f)); state_line(scr, f)
    elif f <= FLY1:
        Fp, w = fly_view(f); cam = Cam(Fp, w, 0.0, 960)
        bo = clamp((w - 1800) / 3000)
        def dr(ov):
            fill = ease((f - 116) / 8); ov.poly(BEND, YEL, 0.38 * fill); ov.borders(bo); ov.line(BEND, YEL, fill, 7)
        img = render_map(cam, dr)
        z = w / (C3[N3D][2] * 13.5 / 24.0); a = 1 - ease((f - N3D - 2) / 5)
        if a > 0:
            t3 = hookf(N3D); tw, th = int(W / z), int(H / z)
            if tw > 8:
                t3 = t3.resize((tw, th), Image.LANCZOS); m = Image.new('L', (tw, th), 0)
                ImageDraw.Draw(m).rectangle([tw * 0.08, th * 0.08, tw * 0.92, th * 0.92], fill=int(255 * a)); m = m.filter(ImageFilter.GaussianBlur(max(1, tw * 0.06)))
                t3.putalpha(m); img.alpha_composite(t3, ((W - tw) // 2, (H - th) // 2))
        sp = abs(math.log(fly_view(f)[1]) - math.log(fly_view(f - 1)[1]))
        img = zoomblur(img.convert('RGB'), sp).convert('RGBA'); scr = Screen(img)
    elif t < 9.0:                                         # L2: out to the whole USA, the Bend a pulsing dot
        u = eio((t - 5.29) / 1.9); lw = lerp(math.log(15500), math.log(5.0e6), u); w = math.exp(lw) * (1 + 0.05 * clamp((t - 7.2) / 1.8))
        Fp = lerp2((BC[0], BC[1] + 900), USC, clamp(u * 1.4) ** 2); tilt = 0.55 * eio((t - 5.4) / 1.6)
        cam = Cam(Fp, w, tilt, lerp(960, 1080, u))
        def dr(ov):
            ov.poly(BEND, YEL, 0.4); ov.borders(0.85)
            ka = ease((t - 6.9) / 0.4); ov.poly(KYMAIN, (255, 214, 0), 0.30 * ka)
        img = render_map(cam, dr); sp = abs(lw - lerp(math.log(15500), math.log(5.0e6), eio((t - 1 / 24 - 5.29) / 1.9)))
        img = zoomblur(img.convert('RGB'), sp).convert('RGBA'); scr = Screen(img)
        x, y = cam.S(*BC); scr.dot(x, y, ease((t - 5.9) / 0.3), t)
        x, y = cam.S(*KYL); scr.pill(x, y - 40, 'KENTUCKY', 1.0, back((t - 7.0) / 0.15), 44)
        x, y = cam.S(*USC); scr.pill(x, y - 120, 'USA', 1.0, back((t - 6.75) / 0.15), 50)
    elif t < 10.75:                                       # L3: dive back into the Bend
        u = eio((t - 9.0) / 0.95); lw = lerp(math.log(5.2e6), math.log(15000), u); w = math.exp(lw) * (1 - 0.04 * clamp((t - 9.95) / 0.8))
        Fp = lerp2(USC, BC, clamp(u * 1.3) ** 0.6); tilt = 0.55 - 0.05 * u
        cam = Cam(Fp, w, tilt)
        fill = ease((t - 9.65) / 0.25)
        def dr(ov):
            ov.borders(0.85 * (1 - 0.6 * fill)); ov.poly(BEND, YEL, 0.25 + 0.25 * fill); ov.line(BEND, YEL, fill, 8, glow=12)
        img = render_map(cam, dr); sp = abs(lw - lerp(math.log(5.2e6), math.log(15000), eio((t - 1 / 24 - 9.0) / 0.95)))
        img = zoomblur(img.convert('RGB'), sp).convert('RGBA'); scr = Screen(img)
        
    elif t < 15.66:                                       # L4: tiny piece of KY, giant loop of the river
        u = (t - 10.75) / 4.9; w = 36000 * (1 - 0.18 * eio(u)); cam = Cam((BC[0] + 9500, BC[1] - 1500), w, 0.52)
        def dr(ov):
            ka = ease((t - 11.6) / 0.3); ov.poly(KYMAIN, (90, 200, 255), 0.22 * ka); ov.borders(0.9)
            pu = 0.5 + 0.5 * math.sin((t - 10.9) * 8) if t < 11.8 else 1
            ov.poly(BEND, YEL, 0.35 + 0.2 * pu); ov.line(BEND, YEL, 1, 8, glow=12)
            ra = ease((t - 13.5) / 0.4); river_glow(ov, ra); ov.chevrons(RIV, VCUM, t, 2600, 110, (255, 255, 255), ra, 20)
        img = render_map(cam, dr); scr = Screen(img)
        x, y = cam.S(BC[0], BC[1] + 1500); scr.pill(x, y, 'TINY PIECE', 1.0, back((t - 10.95) / 0.15), 46) if t < 13.4 else None
        x, y = cam.S(HK[0] - 4000, HK[1] - 2000); scr.pill(x + 30, y, 'KENTUCKY', 1.0, back((t - 11.7) / 0.15), 44)
        x, y = cam.S(*NM); scr.pill(x, y - 30, 'MISSISSIPPI RIVER', 1.0, back((t - 14.55) / 0.15), 44)
    elif t < 21.8:                                        # L5: 18 people -> 9
        u = (t - 15.66) / 6.1; cam = Cam((BC[0], BC[1] - 300), 7600 * (1 - 0.12 * u), 0.6, 700)
        def dr(ov): ov.poly(BEND, YEL, 0.12); ov.line(BEND, YEL, 1, 8, glow=12)
        img = render_map(cam, dr, lambda im: darken(im, 0.42)); scr = Screen(img)
        yr = '2010' if t < 18.85 else '2020 CENSUS'; t0 = 15.85 if t < 18.85 else 18.9
        scr.pill(W / 2, 935, yr, 1.0, back((t - t0) / 0.15), 56, label=False)
        if t < 20.2: n = int(round(18 * ease((t - 16.35) / 0.6)))
        else: n = 18 - int(round(9 * ease((t - 20.25) / 0.7)))
        if t >= 16.35:
            col = YEL if t < 20.2 else ((255, 90, 70) if t < 21.0 else YEL)
            scr.big(W / 2, 1050, f'{n} PEOPLE', 96, 1.0, back((t - 16.35) / 0.2), fill=col, stroke=8)
        for i in range(18):
            r_, c_ = divmod(i, 9); x = W / 2 + (c_ - 4) * 92; y = 1170 + r_ * 110
            ap = ease((t - 16.4 - i * 0.03) / 0.12)
            gone = i >= 9 and t > 20.25 + (17 - i) * 0.07
            scr.person(x, y, 40, (120, 120, 120) if gone else (255, 255, 255), ap * (0.35 if gone else 1))
    elif t < 28.22:                                       # L6: three sides of water, the only road runs through TN
        if t < 24.3:
            cam = Cam((BC[0], BC[1] + 200), 15500 * (1 - 0.06 * (t - 21.8) / 2.5), 0.5)
            def dr(ov):
                river_glow(ov, 0.8); ov.poly(BEND, YEL, 0.35); ov.line(BEND, YEL, 0.7, 6)
                for k, tt in enumerate((22.25, 22.65, 23.05)):
                    ov.line(SIDES[k], (120, 230, 255), ease((t - tt) / 0.2), 14, glow=24)
            img = render_map(cam, dr); scr = Screen(img)
            for k, tt in enumerate((22.25, 22.65, 23.05)):
                p = SIDES[k][len(SIDES[k]) // 2]; x, y = cam.S(*p); scr.num(x, clamp(y, 900, 1290), k + 1, 1.0, back((t - tt) / 0.15))
        else:
            u = eio((t - 24.3) / 0.7); Fp = lerp2((BC[0], BC[1] + 200), (11500, -2500), u); w = math.exp(lerp(math.log(14700), math.log(50000), u))
            cam = Cam(Fp, w, lerp(0.5, 0.55, u))
            p = clamp((t - 24.75) / 3.1)
            p = (TN_IN * ease(p / 0.25) if p < 0.25 else TN_IN + (TN_OUT - TN_IN) * clamp((p - 0.25) / 0.55) if p < 0.8 else TN_OUT + (1 - TN_OUT) * clamp((p - 0.8) / 0.2))
            def dr(ov):
                ta = ease((t - 26.5) / 0.35); ov.poly(TNR, (255, 60, 40), 0.18 * ta); ov.poly(BEND, YEL, 0.35); ov.borders(0.9); river_glow(ov, 0.45)
                draw_route(ov, p, 1.0)
            img = render_map(cam, dr); scr = Screen(img)
            x, y = cam.S(*TP); scr.pill(x, y, 'TENNESSEE', 1.0, back((t - 26.85) / 0.15), 46)
            x, y = cam.S(HK[0], HK[1] - 1500); scr.pill(x, y, 'KENTUCKY', 1.0, back((t - 27.75) / 0.15), 44)
    elif t < 31.5:                                        # L7: why?
        u = (t - 28.22) / 3.3; cam = Cam(BC, 11500 * (1 - 0.22 * eio(u)), 0.62, 1080)
        def dr(ov): ov.poly(BEND, YEL, 0.3); ov.line(BEND, YEL, 1, 8, glow=14); river_glow(ov, 0.4)
        img = render_map(cam, dr, lambda im: darken(im, 0.2)); scr = Screen(img)
        q = back((t - 28.9) / 0.25); wob = 4 * math.sin(t * 5)
        scr.big(W / 2, 1090, '?', 300, 1.0, q, stroke=14, rot=wob)
    elif t < 34.08:                                       # L8: old borders (Arrowsmith 1796)
        u = (t - 31.5) / 2.6; img, box = kenburns('arrow', (805, 1150), 1900, (640, 1180), 1050, u); img = vignette(img, 0.5); scr = Screen(img)
        scr.pill(W / 2, 930, '1796 MAP', 1.0, back((t - 31.7) / 0.15), 48)
    elif t < 46.6:                                        # L9-L10: the straight 36 deg 30 min line runs west into the river
        if t < 42.1:
            u = (t - 34.08) / 8.0; w = 1.05e6 * (1 - 0.1 * u); Fp = lerp2(wll(-86.6, 36.6), wll(-86.9, 36.6), u); tilt = 0.5; sep = 0.55
        else:
            u = eio((t - 42.1) / 2.75); w = math.exp(lerp(math.log(0.945e6), math.log(30000), u)); Fp = lerp2(wll(-86.9, 36.6), (BC[0] + 2000, BC[1] - 2500), clamp(u * 1.2) ** 0.7)
            tilt = 0.5; sep = 0.55 * (1 - u)
        cam = Cam(Fp, w, tilt, 1050)
        if t < 36.8: head = EAST
        elif t < 41.6: head = lerp(EAST, wll(-88.1, 36.5)[0], eio((t - 36.8) / 3.6))
        else: head = lerp(wll(-88.1, 36.5)[0], CROSS[0][0], eio((t - 41.7) / 3.2)) if t < 44.95 else lerp(CROSS[0][0], CROSS[2][0], ease((t - 44.95) / 0.4))
        def dr(ov):
            ov.poly(KYMAIN, (255, 214, 0), 0.32 * ease((t - 34.2) / 0.3)); ov.poly(BEND, (255, 214, 0), 0.32 * ease((t - 34.2) / 0.3))
            ov.poly(TNR, (80, 170, 255), 0.30 * ease((t - 34.9) / 0.3)); ov.borders(0.8)
            if t >= 36.8: ov.dashed((EAST, 0), (head, 0), (255, 60, 40), 1.0, 10, 30)
            if t > 44.9:
                river_glow(ov, ease((t - 44.9) / 0.3))
                ov.circle(CROSS[0], 300 + 4000 * clamp((t - 44.95) / 0.8), (255, 255, 255), 1 - clamp((t - 44.95) / 0.8))
        img = render_map(cam, dr, lambda im: sepia(im, sep))
        if t >= 42.1: img = zoomblur(img.convert('RGB'), abs(math.log(30000 / 0.945e6)) / (2.75 * 24) * 2.4 * math.sin(math.pi * clamp((t - 42.1) / 2.75))).convert('RGBA')
        scr = Screen(img)
        if t < 42.3:
            x, y = cam.S(*KYL); scr.pill(x, y, 'KENTUCKY', 1.0, back((t - 34.25) / 0.15), 46)
            x, y = cam.S(*TNL); scr.pill(x, y, 'TENNESSEE', 1.0, back((t - 34.95) / 0.15), 46)
            x, y = cam.S(wll(-83.2, 36.5)[0], 0); scr.pill(x, y - 70, '36°30′ N', 1.0, back((t - 38.9) / 0.15), 52)
        if t > 44.95:
            x, y = cam.S(*CROSS[0]); scr.pill(x + 80, y - 120, 'MISSISSIPPI', 1.0, back((t - 45.75) / 0.15), 46)
    elif t < 51.5:                                        # L11: the river's loop traced, crossings 1-2-3
        u = (t - 46.6) / 4.9; cam = Cam((BC[0] + 1500, BC[1] - 2400), 23000 * (1 - 0.1 * u), 0.52)
        pc = eio((t - 46.7) / 4.3)
        def dr(ov):
            ov.poly(BEND, YEL, 0.3); ov.borders(0.6); river_glow(ov, 0.35)
            ov.dashed((CROSS[0][0] + 9000, 0), (CROSS[2][0] - 2500, 0), (255, 60, 40), 1.0, 9, 28)
            comet(ov, 0.0, pc, 1.0)
        img = render_map(cam, dr); scr = Screen(img)
        for k, c in enumerate(CROSS):
            i = int(np.argmin([math.dist(c, p) for p in RIV])); tk = 46.7 + 4.3 * (VCUM[i] / VCUM[-1])
            x, y = cam.S(*c); scr.num(x, clamp(y, 900, 1290), k + 1, 1.0, back((t - tk) / 0.15))
    elif t < 55.72:                                       # L12: cut off from the rest of the state
        u = (t - 51.5) / 4.2; cam = Cam((11000, 2500), 44000 * (1 + 0.06 * u), 0.55)
        def dr(ov):
            ov.poly(KYMAIN, (90, 200, 255), 0.28); ov.borders(0.85); river_glow(ov, 0.7)
            pu = 1 + 0.6 * math.sin(clamp((t - 53.5) / 0.6) * math.pi)
            ov.poly(BEND, YEL, 0.45); ov.line(BEND, YEL, 1, 8 * pu, glow=16 * pu)
        img = render_map(cam, dr); scr = Screen(img)
        x, y = cam.S(BC[0], BC[1] + 1200); scr.pill(x, y, 'CUT OFF', 1.0, back((t - 53.55) / 0.15), 56)
        x, y = cam.S(HK[0] + 2000, HK[1] + 4000); scr.pill(x, y, 'REST OF KENTUCKY', 1.0, back((t - 54.45) / 0.15), 42)
    elif t < 57.42:                                       # L13: another mystery
        u = (t - 55.72) / 1.7; cam = Cam(NM, 14000 * (1 - 0.15 * eio(u)), 0.6)
        img = render_map(cam, lambda ov: ov.borders(0.6), lambda im: darken(im, 0.35)); img = vignette(img, 0.7); scr = Screen(img)
        scr.big(W / 2, 1060, '?', 260, 1.0, back((t - 56.2) / 0.25), stroke=14)
    elif t < 63.4:                                        # L14: New Madrid earthquakes
        u = (t - 57.42) / 6.0; amp = 22 * ease((t - 59.4) / 0.15) * math.exp(-max(0, t - 59.5) * 0.45) if t > 59.4 else 0
        sh = (amp * SHAKE.uniform(-1, 1), amp * SHAKE.uniform(-1, 1))
        cam = Cam((NM[0] + 3000, NM[1] - 3000), 70000 * (1 - 0.1 * u), 0.55, 1080, sh)
        def dr(ov):
            ov.borders(0.85); ov.poly(BEND, YEL, 0.3)
            if t > 59.4:
                for k in range(6):
                    ph = ((t - 59.4) / 0.9 - k * 0.33)
                    if 0 < ph < 2.2: ov.circle(NM, 1500 + ph * 18000, (255, 70, 40), (1 - ph / 2.2), 8)
        look = (lambda im: Image.blend(im, Image.new('RGBA', im.size, (120, 20, 10, 255)), 0.18 * math.exp(-max(0, t - 59.4) * 0.8))) if t > 59.4 else None
        img = render_map(cam, dr, look); scr = Screen(img)
        scr.pill(W / 2, 930, '1811–1812', 1.0, back((t - 57.55) / 0.15), 56)
        x, y = cam.S(*NM); scr.dot(x, y, ease((t - 61.7) / 0.2), t, (255, 90, 60)); scr.pill(x, y + 80, 'NEW MADRID', 1.0, back((t - 61.75) / 0.15), 48)
    elif t < 67.84:                                       # L15: river ran backwards
        u = (t - 63.4) / 4.4; amp = 10 * ease((t - 66.0) / 0.1) * math.exp(-max(0, t - 66.1) * 1.2) if t > 66.0 else 0
        cam = Cam((BC[0] + 4000, BC[1] + 3000), 19000 * (1 - 0.12 * u), 0.55, 1080, (amp * SHAKE.uniform(-1, 1), amp * SHAKE.uniform(-1, 1)))
        rev = t > 66.0
        def dr(ov):
            river_glow(ov, 0.6, (255, 80, 60) if rev else (70, 190, 255)); ov.poly(BEND, YEL, 0.25); ov.borders(0.5)
            ov.chevrons(RIV, VCUM, t, -3200 if rev else 2200, 95, (255, 70, 50) if rev else (255, 255, 255), 1.0, 26 if rev else 22)
        img = render_map(cam, dr); scr = Screen(img)
        x, y = cam.S(*NM); scr.pill(x, y + 60, 'BACKWARDS?!', 1.0, back((t - 66.75) / 0.15), 50) if rev else None
    elif t < 71.88:                                       # L16: the theory
        u = (t - 67.84) / 4.0; cam = Cam(BC, 16000 * (1 - 0.15 * eio(u)), 0.55)
        def dr(ov):
            ov.borders(0.6); river_glow(ov, 0.4)
            for k in range(3):
                ph = ((t - 69.5) / 0.8 - k * 0.4)
                if 0 < ph < 2: ov.circle(NM, 800 + ph * 6000, (255, 70, 40), 1 - ph / 2, 7)
            ov.poly(BEND, YEL, 0.35 + 0.25 * ease((t - 70.7) / 0.2)); ov.line(BEND, YEL, 1, 8, glow=14)
        img = render_map(cam, dr); scr = Screen(img)
        x, y = cam.S(BC[0], BC[1] + 1500); scr.pill(x, y, 'MADE BY QUAKES?', 1.0, back((t - 69.6) / 0.15), 48)
    elif t < 75.9:                                        # L17: the 1803 sketch (Library of Congress) -> MYTH
        u = (t - 71.88) / 4.0; img, box = kenburns('clark', (990, 1280), 2380, (520, 1820), 1250, u); img = vignette(img, 0.5); scr = Screen(img)
        scr.pill(W / 2, 930, '1803 MAP', 1.0, back((t - 72.1) / 0.15), 52)
        scr.pill(W / 2, 1040, '8 YEARS BEFORE', 1.0, back((t - 74.6) / 0.15), 44)
        scr.big(W / 2, 1200, 'MYTH', 120, 1.0, back((t - 75.15) / 0.18), fill=(230, 40, 30), rot=-12, box=True)
    elif t < 82.94:                                       # L18: Tennessee's claim pushed back
        u = (t - 75.9) / 7.0; cam = Cam((BC[0], BC[1] - 2600), 26000 * (1 - 0.1 * u), 0.55)
        g = ease((t - 76.5) / 0.9) * (1 - 0.65 * ease((t - 78.6) / 0.7))
        def dr(ov):
            ov.poly(TNR, (255, 60, 40), 0.2 * ease((t - 76.3) / 0.3)); ov.borders(0.85); river_glow(ov, 0.35)
            ka = ease((t - 78.4) / 0.3); ov.poly(BEND, YEL, 0.3 + 0.3 * ka); ov.line(BEND, YEL, 1, 8 + 6 * ka, glow=14 + 10 * ka)
            for x in (-5200, -2200, 800):
                ov.arrow((x, -5200), (x, -5200 + (5200 + 2800) * g), (230, 40, 30), (1 - ease((t - 79.4) / 0.4)), 900)
        img = render_map(cam, dr); scr = Screen(img)
        x, y = cam.S(TP[0], TP[1] + 2500); scr.pill(x, y, 'TENNESSEE', 1.0, back((t - 76.35) / 0.15), 46) if t < 81.0 else None
        scr.big(W / 2, 1060, 'STILL KENTUCKY', 82, 1.0, back((t - 81.15) / 0.18), fill=(40, 200, 80), rot=-8, box=True)
    elif t < 85.2:                                        # L19a: 3D road shots from the hook
        n = 1 + int((t - 82.94) * FPS); n = min(54, n); scr = Screen(hookf(n))
    elif t < 88.2:                                        # L19b: golden-hour drive home past the KENTUCKY sign
        n = 1 + int((t - 85.2) * FPS); scr = Screen(endf(min(72, n)))
    elif t < 91.52:                                       # L19c: the drive again on the map
        u = (t - 88.2) / 3.3; cam = Cam((11500, -2500), 50000 * (1 - 0.06 * u), 0.55)
        p = clamp((t - 88.35) / 2.9)
        p = (TN_IN * ease(p / 0.3) if p < 0.3 else TN_IN + (TN_OUT - TN_IN) * clamp((p - 0.3) / 0.5) if p < 0.8 else TN_OUT + (1 - TN_OUT) * clamp((p - 0.8) / 0.2))
        def dr(ov):
            ov.poly(TNR, (255, 60, 40), 0.18); ov.poly(KYMAIN, (90, 200, 255), 0.2); ov.poly(BEND, YEL, 0.4); ov.borders(0.9); river_glow(ov, 0.4); draw_route(ov, p, 1.0)
        img = render_map(cam, dr); scr = Screen(img)
        x, y = cam.S(*TP); scr.pill(x, y, 'TENNESSEE', 1.0, back((t - 89.9) / 0.15), 46)
        x, y = cam.S(BC[0], BC[1] + 2500); scr.pill(x, y, 'HOME', 1.0, back((t - 88.4) / 0.15), 46)
    else:                                                 # L20: on the map it's Kentucky... the road home goes through another state
        u = (t - 91.52) / 4.5; cam = Cam((9000, -1500), 46000 * (1 + 0.05 * u), 0.55)
        def dr(ov):
            ov.poly(TNR, (255, 60, 40), 0.22 * ease((t - 93.4) / 0.3)); ov.poly(KYMAIN, (90, 200, 255), 0.22)
            ov.poly(BEND, YEL, 0.45); ov.line(BEND, YEL, 1, 9, glow=16); ov.borders(0.9); river_glow(ov, 0.35)
            draw_route(ov, 1.0, 0.6 + 0.4 * ease((t - 93.3) / 0.3), head=False)
        img = render_map(cam, dr); scr = Screen(img)
        x, y = cam.S(BC[0], BC[1] + 2500); scr.pill(x, y, 'KENTUCKY', 1.0, back((t - 92.15) / 0.15), 52)
        x, y = cam.S(*TP); scr.pill(x, y, 'TENNESSEE', 1.0, back((t - 94.4) / 0.15), 46)
    img = scr.img
    for c in CUTS:
        if c <= t < c + 0.25: img = punch(img.convert('RGB'), t, c).convert('RGBA'); scr.img = img
    caption(scr, t)
    return scr.img.convert('RGB')

if __name__ == '__main__':
    if sys.argv[1] == 'stills':
        os.makedirs(f'{R}/work/st', exist_ok=True)
        for a in sys.argv[2:]:
            f = int(round(float(a) * FPS)) + 1; frame(f).save(f'{R}/work/st/s_{f:04d}.jpg', quality=88); print('still', a, f)
        sys.exit()
    out = sys.argv[1]; f0, f1 = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (1, NF)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'fast', '-crf', '14', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for f in range(f0, f1 + 1):
        enc.stdin.write(np.asarray(frame(f)).tobytes())
        if f % 100 == 0: print(f, flush=True)
    enc.stdin.close(); enc.wait(); print('OK', out)
