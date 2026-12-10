"""Northwest Angle - full reel (96.8 s VO). 3D hook -> tilted satellite map story (Sentinel-2 cloudless) -> 3D ending.
World coords = Web-Mercator * cos(LAT0) metres, origin at the Lake of the Woods NW point (comp/geodata.py).
usage: python3 comp/edit.py OUT.mp4 [f0 f1] | stills T1 T2 ... (seconds)"""
import json, math, os, subprocess, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageEnhance, ImageChops
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 24
NF = 2340                                                   # 97.5 s
CW, CH = 1620, 2600
LON0, LAT0 = -95.1532, 49.3843; K = math.cos(math.radians(LAT0))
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
LAYERS = [merc_layer('LA', g_lum(1.3, 1.12, 1.15)), merc_layer('LR', g_lum(1.3, 1.12, 1.15)),
          merc_layer('LM', g_lum(1.3, 1.1, 1.1)), merc_layer('LUS', g_lum(1.25, 1.05, 1.05))]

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
# ------------------------------------------------------------------ screen-space graphics (after the tilt)
class Screen:
    def __init__(s, img): s.img = img; s.rects = []
    def free(s, r):
        return all(r[2] < q[0] or r[0] > q[2] or r[3] < q[1] or r[1] > q[3] for q in s.rects)
    def pill(s, cx, cy, txt, a=1.0, sc=1.0, size=64, label=True, fill=YEL, fg=(10, 10, 12), lo=900):
        if a <= 0.02 or sc <= 0.02: return
        f = F('Black', size); tw = ImageDraw.Draw(s.img).textlength(txt, font=f); w, h = int(tw + size * 0.95), int(size * 1.5)
        cx = clamp(cx, w / 2 + 30, W - w / 2 - 30)
        if label:                                                   # labels: inside the safe zone, never over the captions or each other
            c0 = clamp(cy, lo + h / 2, 1290 - h / 2)
            for k in range(60):
                cy = clamp(c0 + (k + 1) // 2 * 16 * (-1 if k % 2 else 1), lo + h / 2, 1290 - h / 2)
                r = (cx - w / 2 - 18, cy - h / 2 - 18, cx + w / 2 + 18, cy + h / 2 + 18)
                if s.free(r): break
            s.rects.append(r)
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
# ------------------------------------------------------------------ data
G = json.load(open(f'{R}/work/geo.json'))
ST = {k: v for k, v in G['states'].items()}
def ringarea(r): return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(r, r[1:]))) / 2
MN = max(G['mn'], key=ringarea); ANGS = G['angle']; ANG = max(ANGS, key=ringarea); CAN = G['canada']; LAKE = G['lake']
PT = G['pts']; Y49 = G['y49']; MTOP = G['miss_top']
ROUTE = G['route']; RUS = G['route_us']                     # Warroad -> Manitoba -> the Angle
RCUM = [0.0]
for a, b in zip(ROUTE, ROUTE[1:]): RCUM.append(RCUM[-1] + math.dist(a, b))
def along(pts, cum, d):
    d = clamp(d, 0, cum[-1]); i = max(1, min(len(cum) - 1, int(np.searchsorted(cum, d))))
    u = (d - cum[i - 1]) / max(1e-9, cum[i] - cum[i - 1]); a, b = pts[i - 1], pts[i]
    return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u), math.atan2(b[1] - a[1], b[0] - a[0])
XI = [i for i in range(1, len(RUS)) if RUS[i] != RUS[i - 1]]
X1, X2 = RCUM[XI[0]] / RCUM[-1], RCUM[XI[1]] / RCUM[-1]      # fractions where the drive leaves / re-enters the USA
INL, WAR, BOOTH, NW = PT['inlet'], PT['warroad'], PT['booth'], PT['nwpt']
AC = (sum(x for x, _ in ANG) / len(ANG), sum(y for _, y in ANG) / len(ANG))
YEL = (255, 214, 0); GRN = (40, 230, 90); RED = (255, 50, 40); BLU = (90, 200, 255)

def route_runs(p0, p1):
    """route polyline between fractions p0..p1, split into (pts, in_USA) runs"""
    d0, d1 = p0 * RCUM[-1], p1 * RCUM[-1]; runs = []; cur = []; us = None
    for i in range(len(ROUTE)):
        if RCUM[i] < d0: continue
        if RCUM[i] > d1: break
        if us is None: cur = [along(ROUTE, RCUM, d0)[0]]; us = RUS[i]
        if RUS[i] != us: cur.append(ROUTE[i]); runs.append((cur, us)); cur = [ROUTE[i]]; us = RUS[i]
        else: cur.append(ROUTE[i])
    if us is not None: cur.append(along(ROUTE, RCUM, d1)[0]); runs.append((cur, us))
    return runs
def draw_route(ov, p0, p1, a, w=9, head=None):
    for pts, us in route_runs(p0, p1):
        ov.line(pts, (0, 0, 0), a * 0.6, w + 8); ov.line(pts, GRN if us else RED, a, w, glow=14)
    if head is not None:
        (x, y), _ = along(ROUTE, RCUM, head * RCUM[-1]); X, Y = ov.cam.P(x, y)
        ov.g.ellipse([X - 26, Y - 26, X + 26, Y + 26], fill=(255, 255, 255, int(220 * a))); ov.d.ellipse([X - 13, Y - 13, X + 13, Y + 13], fill=(255, 255, 255, int(255 * a)), outline=(0, 0, 0, int(255 * a)), width=4)
def lake_glow(ov, a):
    if a <= 0.01: return
    for r in LAKE: P = ov.cam.Ps(r); ov.g.polygon(P, fill=BLU + (int(120 * a),)); ov.d.polygon(P, fill=BLU + (int(60 * a),))
def miss(ov, a, w=7):
    if a <= 0.01: return
    for r in G['miss_polys']: ov.line(r, (110, 210, 255), a, w, glow=16)
    for l in G['miss_lines']: ov.line(l, (110, 210, 255), a, w, glow=16)
def canada(ov, a, col=RED):
    for r in CAN: ov.poly(r, col, a * 0.6)
def angle(ov, a, edge=1.0, w=7):
    for r in ANGS: ov.poly(r, YEL, a)
    for r in ANGS: ov.line(r + [r[0]], YEL, edge, w, glow=12)
def hline(ov, y, x0, x1, col, a, w=8, dash=True):
    if dash: ov.dashed((x0, y), (x1, y), col, a, w, 30)
    else: ov.line([(x0, y), (x1, y)], (0, 0, 0), a * 0.6, w + 8); ov.line([(x0, y), (x1, y)], col, a, w, glow=14)

# ------------------------------------------------------------------ captions from the word timings
WJ = json.load(open(f'{R}/vo/vo.mp3.words.json')); WJ = WJ['words'] if isinstance(WJ, dict) else WJ
# hand-split caption groups (word counts must match the VO words exactly)
SPLIT = """Want to visit|this town|in Minnesota?|Easy.|First, leave|the United States,|drive through Canada|on a lonely|gravel road,|then pull over|at a little booth|in the woods,|and video call|the US|border officers.|Welcome to|the Northwest Angle,|the northernmost point|of the lower|48 states.|It's part|of Minnesota,|but it's cut off|from the rest|of the country|by a giant lake.|And by Canada,|about 150 people|live here.|The 2020 census|counted 149.|To drive|to the rest|of Minnesota,|they cross|into Canada,|and then|cross back.|In winter,|some just drive|across the|frozen lake instead.|So why does|America have|this strange|little piece|sticking up|into Canada?|Blame an old map|in 1783.|After the|Revolutionary War,|America and Britain|drew the|new border|using a map|from 1755.|The treaty said,|start at the most|northwestern point|of the lake|of the woods,|and go|do west|to the Mississippi River.|One problem,|the Mississippi|doesn't reach|that far north.|A line|do west|from that lake|never touches|the river,|so the border|had a hole in it|for 35 years.|In 1818,|they patched it.|From the lake's|northwest point,|go straight south|to the 49th parallel,|then west.|But when surveyors|found that|northwest point,|it was|way up here,|deep inside|the lake,|and that short|line south|sliced off|this piece|of land,|and left it|on the American side.|So today,|a map mistake|from the 1700s|decides how|these people|get home.|Their home|is in America,|but the road|to it starts|in Canada."""
GROUPS = []; k = 0
for part in SPLIT.split('|'):
    n = len(part.split()); GROUPS.append([(w['w'].strip(), w['s'], w['e']) for w in WJ[k:k + n]]); k += n
assert k == len(WJ), (k, len(WJ))
CAP = []
for i, g in enumerate(GROUPS):
    a = g[0][1] - 0.05; b = min(g[-1][2] + 0.35, GROUPS[i + 1][0][1] - 0.06) if i + 1 < len(GROUPS) else g[-1][2] + 0.8
    FIX = {'do': 'DUE', 'us': 'U.S.', '1700s': '1700S'}
    txt = ' '.join(FIX.get(x.lower().strip(',.?!'), x) for x, _, _ in g).strip(',').upper()
    txt = txt.replace('U.S.', 'U§S§').replace('.', '').replace(',', '').replace('§', '.')
    if not txt.endswith('?'): txt = txt.rstrip('!')
    CAP.append((a, b, txt))
def caption(scr, t, y=1385):
    if 14.45 <= t < 15.7: return                               # the big title says it already
    if 9.6 <= t < 12.1: y = 1560                               # 3D booth fills the middle: caption on the ground below it
    elif 12.1 <= t < 13.75: y = 1450                           # under the video-call card
    elif 91.65 <= t < 93.0: y = 1470                           # zoom-out: keep clear of the route
    for a, b, txt in CAP:
        if a <= t < b:
            scr.pill(W / 2, y, txt, 1.0, back((t - a) / 0.12), 64, label=False); return

# ------------------------------------------------------------------ 3D footage
def r3d(path):
    im = Image.open(path).convert('RGB').resize((W, H), Image.LANCZOS); return im.filter(ImageFilter.UnsharpMask(2, 60, 2)).convert('RGBA')
def shot(name, n, nmax):
    d = f'{R}/work/fr'; n = int(clamp(n, 1, nmax)); p = f'{d}/{name}_{n:04d}.png'
    if not os.path.exists(p):
        c = sorted(q for q in os.listdir(d) if q.startswith(name + '_') and q.endswith('.png')) if os.path.isdir(d) else []
        if not c: return Image.new('RGBA', (W, H), (40, 30, 20, 255))
        p = f'{d}/' + min(c, key=lambda q: abs(int(q[-8:-4]) - n))
    return r3d(p)

# ------------------------------------------------------------------ the 1755 Mitchell map (Library of Congress, public domain)
OLD = Image.open(f'{R}/dl/loc/mitchell25.jpg').convert('RGB')
LOTW_OLD = (1051, 540)                                      # 'Lake of the Woods' on the 25 % scan
def kenburns(c0, h0, c1, h1, u):
    u = eio(u); cx = lerp(c0[0], c1[0], u); cy = lerp(c0[1], c1[1], u); h = math.exp(lerp(math.log(h0), math.log(h1), u)); w = h * W / H
    box = (cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
    out = OLD.transform((W, H), Image.EXTENT, box, resample=Image.BICUBIC)
    return out.filter(ImageFilter.UnsharpMask(2, 50, 2)).convert('RGBA'), box
def old_to_screen(box, x, y): return (x - box[0]) / (box[2] - box[0]) * W, (y - box[1]) / (box[3] - box[1]) * H

def winter(img, a):
    if a <= 0.01: return img
    g = ImageOps.grayscale(img.convert('RGB')); g = ImageEnhance.Brightness(g).enhance(1.35)
    s = ImageOps.colorize(g, black=(30, 44, 66), mid=(170, 192, 214), white=(246, 250, 255)).convert('RGBA')
    return Image.blend(img, s, a)
SNOW = [(random.Random(7 + i).uniform(0, W), random.Random(99 + i).uniform(0, H), random.Random(5 + i).uniform(2, 6)) for i in range(140)]
def snow(scr, t, a):
    if a <= 0.01: return
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for x, y, r in SNOW:
        yy = (y + t * 90 * r) % H; xx = (x + 30 * math.sin(t * 1.3 + y)) % W
        d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=(255, 255, 255, int(200 * a)))
    scr.img.alpha_composite(ov)
def call_card(scr, t, t0):
    a = ease((t - t0) / 0.2); sc = back((t - t0) / 0.25)
    if a <= 0.01: return
    w, h = 760, 430; im = Image.new('RGBA', (w + 60, h + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([30, 40, 30 + w, 40 + h], 36, fill=(0, 0, 0, 140)); im = im.filter(ImageFilter.GaussianBlur(10)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([30, 30, 30 + w, 30 + h], 36, fill=(18, 24, 34, 240), outline=(255, 255, 255, 255), width=4)
    d.text((30 + w / 2, 105), 'VIDEO CALL', font=F('Black', 70), fill=(255, 255, 255), anchor='mm')
    d.text((30 + w / 2, 180), 'U.S. BORDER OFFICER', font=F('Bold', 40), fill=YEL, anchor='mm')
    dots = '.' * (1 + int(t * 3) % 3); d.text((30 + w / 2, 245), 'Connecting' + dots, font=F('Medium', 38), fill=(200, 210, 220), anchor='mm')
    ph = (t * 1.6) % 1.0; cx, cy = 30 + w / 2, 360; r = 42 + 30 * ph
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(60, 220, 100, int(255 * (1 - ph))), width=6)
    d.ellipse([cx - 42, cy - 42, cx + 42, cy + 42], fill=(40, 200, 90, 255))
    d.rounded_rectangle([cx - 20, cy - 8, cx + 20, cy + 8], 6, fill=(255, 255, 255, 255)); d.rectangle([cx - 20, cy - 2, cx - 10, cy + 16], fill=(255, 255, 255)); d.rectangle([cx + 10, cy - 2, cx + 20, cy + 16], fill=(255, 255, 255))
    if sc != 1: im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
    if a < 1: im.putalpha(im.getchannel('A').point(lambda q: int(q * a)))
    scr.img.alpha_composite(im, (int(W / 2 - im.width / 2), int(1060 - im.height / 2)))
def bracket(scr, x, y0, y1, a, col=(255, 90, 70)):
    if a <= 0.01: return
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); c = col + (int(255 * a),)
    for yy in (y0, y1): d.line([(x - 26, yy), (x + 26, yy)], fill=c, width=8)
    d.line([(x, y0), (x, y1)], fill=c, width=8); scr.img.alpha_composite(ov)

# ------------------------------------------------------------------ the story (times in seconds, from the VO word timings)
USC = wll(-98.0, 39.5); MNC = wll(-94.3, 46.3); LC = PT['lake_c']
CUTS = [2.0, 3.25, 5.0, 8.05, 9.6, 12.1, 13.75, 15.7, 18.7, 24.5, 30.4, 35.1, 38.9, 43.4, 48.5, 52.9, 57.4, 59.6, 66.5, 69.8, 77.0, 82.0, 87.4, 90.4, 91.65, 93.0]
SHAKE = random.Random(3)

def frame(f):
    t = (f - 1) / FPS
    if t < 2.0:                                           # L1: wheel close-up on the gravel
        scr = Screen(shot('h1', f, 48))
    elif t < 3.25:                                        # L1: the CANADA sign passes
        scr = Screen(shot('h2', f - 48, 30))
    elif t < 5.0:                                         # L1: leave the United States (map, the border)
        u = (t - 3.25) / 1.75; uu = eio(clamp(u / 0.5)); lw = lerp(math.log(9000), math.log(150000), uu)
        cam = Cam(lerp2(INL, (-30000, -25000), uu), math.exp(lw), lerp(0.2, 0.55, uu))
        def dr(ov):
            canada(ov, 0.22 * ease((t - 3.7) / 0.3)); ov.borders(0.9, 4); angle(ov, 0.25, 0.8)
            ov.arrow((WAR[0], WAR[1] - 2000), (WAR[0] - 3000, Y49 + 9000), RED, ease((t - 3.9) / 0.25), 2600)
        img = render_map(cam, dr); sp = abs(lw - lerp(math.log(9000), math.log(150000), eio(clamp(((t - 1 / 24) - 3.25) / 1.75 / 0.5))))
        img = zoomblur(img.convert('RGB'), sp).convert('RGBA'); scr = Screen(img)
        x, y = cam.S(*WAR); scr.pill(x, y + 60, 'USA', 1.0, back((t - 3.95) / 0.15), 48)
        x, y = cam.S(*PT['mb']); scr.pill(x, y, 'CANADA', 1.0, back((t - 4.2) / 0.15), 48, fill=(230, 40, 30), fg=(255, 255, 255))
    elif t < 8.05:                                        # L2: drive through Canada
        u = (t - 5.0) / 3.05; cam = Cam(lerp2((-26000, -30000), (-14000, -18000), u), 105000 * (1 - 0.12 * u), 0.55)
        p = lerp(0.0, X2, eio(clamp((t - 5.05) / 2.9)))
        def dr(ov):
            canada(ov, 0.2); ov.borders(0.85, 4); angle(ov, 0.3, 0.9); draw_route(ov, 0, p, 1.0, head=p)
        img = render_map(cam, dr); scr = Screen(img)
        x, y = cam.S(*PT['mb']); scr.pill(x, y, 'CANADA', 1.0, back((t - 5.6) / 0.15), 46, fill=(230, 40, 30), fg=(255, 255, 255))
        (x, y), _ = along(ROUTE, RCUM, 0.5 * (X1 + X2) * RCUM[-1]); X, Y = cam.S(x, y)
    elif t < 9.6:                                         # L3: a little booth in the woods
        u = eio((t - 8.05) / 1.5); cam = Cam(lerp2((-14000, -18000), BOOTH, u), math.exp(lerp(math.log(92000), math.log(9000), u)), 0.55)
        def dr(ov):
            canada(ov, 0.2 * (1 - u)); ov.borders(0.85, 4); angle(ov, 0.25 * (1 - u), 0.8); draw_route(ov, 0, X2 + 0.004, 1.0)
        img = render_map(cam, dr); sp = 0.9 * math.sin(math.pi * clamp((t - 8.05) / 1.5)) * abs(math.log(9000 / 92000)) / 36
        img = zoomblur(img.convert('RGB'), sp).convert('RGBA'); scr = Screen(img)
        x, y = cam.S(*BOOTH); scr.dot(x, y, ease((t - 9.0) / 0.2), t); scr.pill(x, y - 110, 'BORDER BOOTH', 1.0, back((t - 9.1) / 0.15), 48)
    elif t < 12.1:                                        # L3: the booth (3D)
        scr = Screen(shot('b1', 1 + int((t - 9.6) * FPS), 60))
    elif t < 13.75:                                       # L3: video-call the officers
        z = 1 + 0.05 * (t - 12.1); im = shot('b1', 60, 60).convert('RGB'); cw, ch = int(W / z), int(H / z)
        im = im.crop(((W - cw) // 2, (H - ch) // 2, (W - cw) // 2 + cw, (H - ch) // 2 + ch)).resize((W, H), Image.BICUBIC)
        scr = Screen(darken(im.convert('RGBA'), 0.35)); call_card(scr, t, 12.15)
    elif t < 15.7:                                        # L4: welcome to the Northwest Angle
        u = (t - 13.75) / 1.95; uu = eio(clamp(u / 0.4)); AC2 = (AC[0], AC[1] - 21000); cam = Cam(lerp2(INL, AC2, uu), math.exp(lerp(math.log(7000), math.log(70000), uu)), lerp(0.35, 0.55, uu))
        def dr(ov): angle(ov, 0.35 * ease((t - 14.4) / 0.3), ease((t - 14.4) / 0.3), 8)
        img = render_map(cam, dr); scr = Screen(img)
        scr.big(W / 2, 1200, 'NORTHWEST', 112, 1.0, back((t - 14.45) / 0.2)); scr.big(W / 2, 1325, 'ANGLE', 150, 1.0, back((t - 14.7) / 0.2))
    elif t < 18.7:                                        # L5: northernmost point of the lower 48
        u = eio((t - 15.7) / 1.3); lw = lerp(math.log(70000), math.log(4.8e6), u)
        AC2 = (AC[0], AC[1] - 21000); cam = Cam(lerp2(AC2, USC, clamp(u * 1.2) ** 1.5), math.exp(lw) * (1 + 0.04 * clamp((t - 17.0) / 1.7)), lerp(0.55, 0.45, u), lerp(1080, 1120, u))
        def dr(ov): ov.borders(0.9, 3); angle(ov, 0.5, 1.0, 8)
        img = render_map(cam, dr); sp = abs(lw - lerp(math.log(70000), math.log(4.8e6), eio((t - 1 / 24 - 15.7) / 1.3)))
        img = zoomblur(img.convert('RGB'), sp).convert('RGBA'); scr = Screen(img)
        x, y = cam.S(*AC); scr.dot(x, y, ease((t - 16.0) / 0.2), t)
        if t > 16.3:
            ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); a = ease((t - 16.3) / 0.2); ty = max(y + 150, 960)
            d.line([(x, y + 30), (x, ty - 40)], fill=YEL + (int(255 * a),), width=7); scr.img.alpha_composite(ov)
            scr.pill(x, ty, 'NORTHERNMOST', 1.0, back((t - 16.3) / 0.15), 50)
        x, y = cam.S(*USC); scr.pill(x, y + 40, 'LOWER 48', 1.0, back((t - 17.1) / 0.15), 52)
    elif t < 24.5:                                        # L6: part of Minnesota, cut off by a lake and by Canada
        if t < 20.3:
            u = eio((t - 18.7) / 1.6); cam = Cam(lerp2(USC, MNC, u), math.exp(lerp(math.log(4.6e6), math.log(1.05e6), u)), 0.5)
            def dr(ov): ov.borders(0.9, 3); ov.poly(MN, BLU, 0.3 * ease((t - 19.2) / 0.3)); ov.line(MN, BLU, ease((t - 19.2) / 0.3), 6, glow=10); angle(ov, 0.6, 1, 8)
            img = render_map(cam, dr); sp = 0.6 * math.sin(math.pi * clamp((t - 18.7) / 1.6)) * abs(math.log(4.6e6 / 1.05e6)) / 38
            img = zoomblur(img.convert('RGB'), sp).convert('RGBA'); scr = Screen(img)
            x, y = cam.S(*MNC); scr.pill(x, y, 'MINNESOTA', 1.0, back((t - 19.25) / 0.15), 52)
        else:
            u = eio((t - 20.3) / 1.2); cam = Cam(lerp2(MNC, (0, -24000), u), math.exp(lerp(math.log(1.0e6), math.log(125000), u)) * (1 - 0.06 * clamp((t - 21.5) / 3)), 0.55)
            def dr(ov):
                ov.borders(0.9, 4); lake_glow(ov, ease((t - 22.3) / 0.3)); canada(ov, 0.3 * ease((t - 23.6) / 0.3))
                pu = 1 + 0.5 * math.sin(clamp((t - 20.3) / 0.6) * math.pi); angle(ov, 0.45, 1, 8 * pu)
            img = render_map(cam, dr); sp = 0.6 * math.sin(math.pi * clamp((t - 20.3) / 1.2)) * abs(math.log(1e6 / 125000)) / 29
            img = zoomblur(img.convert('RGB'), sp).convert('RGBA'); scr = Screen(img)
            x, y = cam.S(*AC); scr.pill(x - 250, y - 40, 'CUT OFF', 1.0, back((t - 20.4) / 0.15), 50)
            x, y = cam.S(*LC); scr.pill(x, y, 'GIANT LAKE', 1.0, back((t - 22.3) / 0.15), 46)
            x, y = cam.S(*PT['mb']); scr.pill(x, y, 'CANADA', 1.0, back((t - 23.75) / 0.15), 48, fill=(230, 40, 30), fg=(255, 255, 255))
    elif t < 30.4:                                        # L7: about 150 people; the 2020 census counted 149
        u = (t - 24.5) / 5.9; cam = Cam((INL[0] + 2500, INL[1] - 800), 15000 * (1 - 0.12 * u), 0.6, 760)
        img = render_map(cam, lambda ov: angle(ov, 0.12, 0.8, 6), lambda im: darken(im, 0.45)); scr = Screen(img)
        if t < 27.3:
            n = int(round(150 * ease((t - 24.8) / 0.9))); scr.big(W / 2, 1040, f'~{n}', 200, 1.0, back((t - 24.8) / 0.2), stroke=10)
            scr.pill(W / 2, 1210, 'PEOPLE', 1.0, back((t - 25.06) / 0.15), 60, label=False)
        else:
            scr.pill(W / 2, 930, '2020 CENSUS', 1.0, back((t - 27.34) / 0.15), 56, label=False)
            n = 150 - int(round(ease((t - 28.76) / 0.2))); col = YEL if t < 28.76 else (255, 255, 255)
            scr.big(W / 2, 1110, f'{n}' if t >= 28.5 else '150', 210, 1.0, back((t - 28.76) / 0.2) if t >= 28.76 else 1.0, fill=col, stroke=10)
    elif t < 35.1:                                        # L8: to reach the rest of Minnesota: into Canada... and back
        u = (t - 30.4) / 4.7; cam = Cam((-15000, -26000), 108000 * (1 + 0.06 * u), 0.55)
        p = 1 - eio(clamp((t - 30.5) / 4.0))                 # drive from the Angle back to Warroad
        def dr(ov):
            canada(ov, 0.2); ov.borders(0.85, 4); angle(ov, 0.3, 0.9); draw_route(ov, p, 1.0, 1.0, head=p)
            for xp, tt in ((X2, 32.92), (X1, 34.46)):
                ph = (t - tt) / 0.8
                if 0 < ph < 1: ov.circle(ROUTE[XI[0] if xp == X1 else XI[1]], 1500 + 9000 * ph, (255, 255, 255), 1 - ph)
        img = render_map(cam, dr); scr = Screen(img)
        x, y = cam.S(*ROUTE[XI[1]]); scr.pill(x - 250, y - 60, 'INTO CANADA', 1.0, back((t - 32.92) / 0.15), 44, fill=(230, 40, 30), fg=(255, 255, 255))
        x, y = cam.S(*ROUTE[XI[0]]); scr.pill(x + 250, y + 30, 'BACK TO USA', 1.0, back((t - 34.4) / 0.15), 44, fill=(40, 200, 80))
    elif t < 38.9:                                        # L9: in winter, across the frozen lake
        u = (t - 35.1) / 3.8; cam = Cam((-2000, -27000), 80000 * (1 - 0.1 * u), 0.55)
        ice = [WAR, (WAR[0] + 9000, WAR[1] + 12000), (LC[0] - 2000, LC[1] - 6000), (INL[0] + 5000, INL[1] - 14000), INL]
        icum = [0.0]
        for a_, b_ in zip(ice, ice[1:]): icum.append(icum[-1] + math.dist(a_, b_))
        pi = eio(clamp((t - 36.4) / 1.6))
        def dr(ov):
            ov.borders(0.7, 4); angle(ov, 0.25, 0.8)
            if pi > 0:
                d1 = pi * icum[-1]; pts = [ice[k] for k in range(len(ice)) if icum[k] <= d1] + [along(ice, icum, d1)[0]]
                for (p0_, p1_) in zip(pts, pts[1:]): ov.dashed(p0_, p1_, (255, 255, 255), 1.0, 10, 26)
        img = render_map(cam, dr, lambda im: winter(im, ease((t - 35.2) / 0.4) * 0.8)); scr = Screen(img); snow(scr, t, ease((t - 35.3) / 0.4))
        scr.pill(W / 2, 930, 'WINTER', 1.0, back((t - 35.3) / 0.15), 56, label=False, fill=(230, 245, 255))
        x, y = cam.S(*LC); scr.pill(x, y, 'ICE ROAD', 1.0, back((t - 37.3) / 0.15), 50, fill=(230, 245, 255))
    elif t < 43.4:                                        # L10: why does America have this strange little piece?
        u = (t - 38.9) / 4.5; cam = Cam((0, -60000), 420000 * (1 - 0.25 * eio(u)), 0.55)
        def dr(ov):
            canada(ov, 0.25 * ease((t - 42.5) / 0.3)); ov.borders(0.9, 4)
            pu = 0.5 + 0.5 * math.sin((t - 40.4) * 9) if 40.4 < t < 41.9 else 1.0; angle(ov, 0.4 + 0.3 * pu, 1, 9)
        img = render_map(cam, dr); scr = Screen(img)
        x, y = cam.S(*AC); scr.pill(x, y - 110, 'STRANGE PIECE', 1.0, back((t - 40.5) / 0.15), 46)
        scr.big(860, 1035, '?', 220, 1.0, back((t - 42.2) / 0.25), stroke=14, rot=4 * math.sin(t * 5))
    elif t < 48.5:                                        # L11-12: blame an old map / 1783
        u = (t - 43.4) / 5.1; img, box = kenburns((2936, 2015), 4031, (1500, 1300), 2400, u); img = vignette(img, 0.5); scr = Screen(img)
        scr.pill(W / 2, 930, 'OLD MAP', 1.0, back((t - 43.8) / 0.15), 52, label=False) if t < 44.8 else None
        scr.big(W / 2, 1080, '1783', 170, 1.0, back((t - 44.86) / 0.2), stroke=12) if t >= 44.86 else None
        scr.pill(W / 2, 1230, 'AFTER THE WAR', 1.0, back((t - 46.5) / 0.15), 46, label=False) if t >= 46.4 else None
    elif t < 52.9:                                        # L12: America + Britain use a map from 1755
        u = (t - 48.5) / 4.4; img, box = kenburns((1250, 820), 1500, (LOTW_OLD[0], LOTW_OLD[1] + 170), 900, u); img = vignette(img, 0.5); scr = Screen(img)
        scr.pill(W / 2 - 200, 940, 'AMERICA', 1.0, back((t - 48.56) / 0.15), 48, label=False); scr.pill(W / 2 + 200, 940, 'BRITAIN', 1.0, back((t - 49.2) / 0.15), 48, label=False, fill=(230, 40, 30), fg=(255, 255, 255))
        scr.big(W / 2, 1160, '1755 MAP', 120, 1.0, back((t - 51.44) / 0.2), stroke=10) if t >= 51.44 else None
    elif t < 57.4:                                        # L13: start at the most northwestern point of the Lake of the Woods
        if t < 54.6:
            u = (t - 52.9) / 1.7; img, box = kenburns((LOTW_OLD[0], LOTW_OLD[1] + 170), 900, (LOTW_OLD[0], LOTW_OLD[1] + 117), 620, u); img = vignette(img, 0.5); scr = Screen(img)
            x, y = old_to_screen(box, *LOTW_OLD); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); r = 260 * (1 - 0.1 * u)
            d.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.7], outline=YEL + (int(255 * ease((t - 53.1) / 0.25)),), width=10); scr.img.alpha_composite(ov)
            scr.pill(W / 2, 960, 'THE TREATY', 1.0, back((t - 53.06) / 0.15), 50, label=False)
        else:
            u = (t - 54.6) / 2.8; cam = Cam((5000, -20000), 95000 * (1 - 0.2 * eio(u)), 0.55)
            def dr(ov): lake_glow(ov, 0.6); ov.borders(0.4, 3)
            img = render_map(cam, dr, lambda im: sepia(im, 0.35)); scr = Screen(img)
            x, y = cam.S(*NW); scr.dot(x, y, ease((t - 54.74) / 0.2), t); scr.pill(x, y - 120, 'NORTHWEST POINT', 1.0, back((t - 54.8) / 0.15), 46)
            x, y = cam.S(*LC); scr.pill(x, y + 60, 'LAKE OF THE WOODS', 1.0, back((t - 56.0) / 0.15), 42)
    elif t < 59.6:                                        # L13: ...go due west to the Mississippi
        u = eio((t - 57.4) / 1.6); cam = Cam(lerp2((0, -10000), (-60000, -110000), u), math.exp(lerp(math.log(90000), math.log(700000), u)), 0.55)
        head = -900000 * eio(clamp((t - 57.7) / 1.8))
        def dr(ov):
            ov.borders(0.6, 3); lake_glow(ov, 0.5); hline(ov, 0, 0, head, YEL, 1.0, 10); miss(ov, ease((t - 58.6) / 0.3))
        img = render_map(cam, dr, lambda im: sepia(im, 0.35)); sp = 0.5 * math.sin(math.pi * clamp((t - 57.4) / 1.6)) * abs(math.log(700000 / 90000)) / 38
        img = zoomblur(img.convert('RGB'), sp).convert('RGBA'); scr = Screen(img)
        x, y = cam.S(*NW); scr.dot(x, y, 1.0, t); x, y = cam.S(-150000, 0); scr.pill(x, y - 70, 'DUE WEST', 1.0, back((t - 57.8) / 0.15), 48)
        x, y = cam.S(*MTOP); scr.pill(x, y + 80, 'MISSISSIPPI', 1.0, back((t - 58.6) / 0.15), 46, fill=(110, 210, 255))
    elif t < 66.5:                                        # L14: the river doesn't reach that far north; the line never touches it
        u = (t - 59.6) / 6.9; cam = Cam((-160000, -120000), 640000 * (1 - 0.1 * u), 0.5)
        def dr(ov):
            ov.borders(0.6, 3); lake_glow(ov, 0.5); hline(ov, 0, 0, -1.2e6, YEL, 1.0, 10); miss(ov, 1.0, 8)
            ph = (t - 61.82) / 0.9
            if 0 < ph < 1: ov.circle(MTOP, 4000 + 40000 * ph, (110, 210, 255), 1 - ph)
        img = render_map(cam, dr, lambda im: sepia(im, 0.35)); scr = Screen(img)
        x, y = cam.S(*MTOP); scr.dot(x, y, ease((t - 61.82) / 0.2), t, (110, 210, 255)); scr.pill(x - 240, y + 40, 'RIVER ENDS', 1.0, back((t - 61.9) / 0.15), 46, fill=(110, 210, 255))
        x0, y0 = cam.S(MTOP[0], 0); bracket(scr, x0, y0 + 14, y - 22, ease((t - 63.5) / 0.4))
        scr.big(390, 1090, 'NEVER TOUCHES', 76, 1.0, back((t - 65.06) / 0.18), fill=(255, 90, 70), stroke=10, rot=-4) if t >= 65.0 else None
    elif t < 69.8:                                        # L15: a hole in the border for 35 years
        u = (t - 66.5) / 3.3; cam = Cam((-40000, -100000), 520000 * (1 - 0.08 * u), 0.5)
        bl = 0.5 + 0.5 * math.sin(t * 12)
        def dr(ov):
            ov.borders(0.5, 3); lake_glow(ov, 0.4); hline(ov, 0, 0, -60000, (255, 60, 40), 0.5 + 0.5 * bl, 10)
            ov.circle(NW, 50000 + 12000 * bl, (255, 60, 40), 0.9, 8)
        img = render_map(cam, dr, lambda im: darken(sepia(im, 0.5), 0.2)); scr = Screen(img)
        x, y = cam.S(*NW); scr.pill(x, y + 180, 'HOLE IN THE BORDER', 1.0, back((t - 67.26) / 0.15), 44, fill=(230, 40, 30), fg=(255, 255, 255))
        scr.big(W / 2, 1200, '35 YEARS', 86, 1.0, back((t - 68.16) / 0.2), fill=(255, 90, 70), rot=-8, box=True) if t >= 68.1 else None
    elif t < 77.0:                                        # L16: 1818 patch - due south to the 49th parallel, then west
        if t < 75.0:
            u = (t - 69.8) / 5.2; cam = Cam((-6000, -22000), 110000 * (1 - 0.12 * eio(u)), 0.55)
            ys = Y49 * eio(clamp((t - 73.4) / 0.9))
            def dr(ov):
                ov.borders(0.35, 3); lake_glow(ov, 0.45)
                if ys < 0: ov.line([(0, 0), (0, ys)], (0, 0, 0), 0.6, 18); ov.line([(0, 0), (0, ys)], GRN, 1.0, 10, glow=16)
            img = render_map(cam, dr); scr = Screen(img)
            scr.pill(230, 930, '1818', 1.0, back((t - 69.92) / 0.15), 60, label=False)
            x, y = cam.S(*NW); scr.dot(x, y, ease((t - 72.3) / 0.2), t)
            if t > 73.4: x, y = cam.S(0, Y49 / 2); scr.pill(x + 130, y, 'SOUTH', 1.0, back((t - 73.76) / 0.15), 46, fill=(40, 200, 80))
            if t > 74.4: x, y = cam.S(-25000, Y49); scr.pill(x, y + 70, '49TH PARALLEL', 1.0, back((t - 74.48) / 0.15), 46)
        else:
            u = eio((t - 75.0) / 1.4); cam = Cam(lerp2((-6000, -22000), (-250000, -60000), u), math.exp(lerp(math.log(97000), math.log(800000), u)), 0.55)
            xw = -1.3e6 * eio(clamp((t - 75.9) / 1.0))
            def dr(ov):
                ov.borders(0.35, 3); lake_glow(ov, 0.45); ov.line([(0, 0), (0, Y49)], GRN, 1.0, 10, glow=16)
                if xw < 0: ov.line([(0, Y49), (xw, Y49)], (0, 0, 0), 0.6, 18); ov.line([(0, Y49), (xw, Y49)], GRN, 1.0, 10, glow=16)
            img = render_map(cam, dr); sp = 0.5 * math.sin(math.pi * clamp((t - 75.0) / 1.4)) * abs(math.log(800000 / 97000)) / 34
            img = zoomblur(img.convert('RGB'), sp).convert('RGBA'); scr = Screen(img)
            x, y = cam.S(-300000, Y49); scr.pill(x, y - 70, 'THEN WEST', 1.0, back((t - 76.06) / 0.15), 48, fill=(40, 200, 80))
    elif t < 82.0:                                        # L17: the NW point turned out to be way up here, deep in the lake
        u = (t - 77.0) / 5.0; zi = eio(clamp((t - 79.6) / 0.6)); cam = Cam(lerp2((10000, -30000), (0, -6000), zi), math.exp(lerp(math.log(95000), math.log(38000), zi)), 0.55)
        def dr(ov):
            ov.borders(0.3, 3); lake_glow(ov, 0.5 * (1 - zi) + 0.3)
            for k in range(3):
                ph = ((t - 79.7) / 0.7 - k * 0.35)
                if 0 < ph < 1.0: ov.circle(NW, 500 + ph * 4500, YEL, 1 - ph, 7)
        img = render_map(cam, dr); sp = 0.6 * math.sin(math.pi * clamp((t - 79.6) / 0.6)) * abs(math.log(95000 / 38000)) / 14
        img = zoomblur(img.convert('RGB'), sp).convert('RGBA'); scr = Screen(img)
        scr.pill(W / 2, 930, 'SURVEYORS', 1.0, back((t - 77.24) / 0.15), 52, label=False) if t < 79.6 else None
        x, y = cam.S(*NW)
        if t > 79.66:
            dy = -260 * (1 - ease((t - 79.66) / 0.25)); scr.dot(x, y, 1.0, t); scr.pill(x - 345 + dy, y, 'WAY UP HERE', 1.0, back((t - 79.66) / 0.15), 50)
            scr.pill(x - 345, y + 120, 'DEEP IN THE LAKE', 1.0, back((t - 80.7) / 0.15), 42, fill=(110, 210, 255))
    elif t < 87.4:                                        # L18: the short line south sliced off this piece of land
        u = (t - 82.0) / 5.4; cam = Cam((2000, -33000), 62000 * (1 - 0.1 * u), 0.55)
        ys = Y49 * eio(clamp((t - 82.56) / 0.9))
        def dr(ov):
            ov.borders(0.35, 3); canada(ov, 0.25 * ease((t - 85.0) / 0.3))
            fa = ease((t - 83.96) / 0.3); angle(ov, 0.45 * fa, fa, 9)
            ov.line([(0, 0), (0, ys)], (0, 0, 0), 0.6, 18); ov.line([(0, 0), (0, ys)], (255, 60, 40), 1.0, 10, glow=18)
            ov.line([(0, Y49), (-200000, Y49)], GRN, 0.8, 8)
        img = render_map(cam, dr); scr = Screen(img)
        if t > 83.2: x, y = cam.S(0, Y49 * 0.55); scr.pill(x - 150, y, 'SLICED', 1.0, back((t - 83.2) / 0.15), 50, fill=(230, 40, 30), fg=(255, 255, 255))
        x, y = cam.S(*AC); scr.pill(x + 30, y, 'THIS PIECE', 1.0, back((t - 84.0) / 0.15), 46, lo=600) if t < 85.9 else None
        if t > 85.9: x, y = cam.S(*AC); scr.pill(x + 30, y, 'USA', 1.0, back((t - 86.08) / 0.15), 60, fill=(40, 200, 80), lo=600)
    elif t < 90.4:                                        # L19: golden hour drive home (3D)
        scr = Screen(shot('e1', 1 + int((t - 87.4) * FPS), 72))
    elif t < 91.65:                                       # L19: the CANADA sign again
        scr = Screen(shot('h2', 1 + int((t - 90.4) * FPS), 30))
    elif t < 93.0:                                        # L19: back on the map, the way home
        u = eio((t - 91.65) / 1.35); cam = Cam(lerp2(INL, (-14000, -30000), u), math.exp(lerp(math.log(12000), math.log(100000), u)), 0.55)
        def dr(ov): canada(ov, 0.2 * u); ov.borders(0.85, 4); angle(ov, 0.35 * u, u * u); draw_route(ov, 1 - u, 1.0, 1.0)
        img = render_map(cam, dr); sp = 0.5 * math.sin(math.pi * clamp((t - 91.65) / 1.35)) * abs(math.log(100000 / 12000)) / 32
        img = zoomblur(img.convert('RGB'), sp).convert('RGBA'); scr = Screen(img)
    else:                                                 # L20: home is in America, but the road starts in Canada
        u = (t - 93.0) / 4.5; cam = Cam((-14000, -30000), 100000 * (1 + 0.05 * u), 0.55)
        rp = 0.5 + 0.5 * math.sin((t - 95.9) * 9) if t > 95.9 else 1.0
        def dr(ov):
            canada(ov, 0.2 + 0.15 * ease((t - 95.9) / 0.3)); ov.borders(0.85, 4); angle(ov, 0.45, 1, 9); draw_route(ov, 0, 1.0, 1.0)
            if t > 95.9: ov.line([p for p, us in zip(ROUTE, RUS) if not us], RED, 0.6 + 0.4 * rp, 16, glow=26)
        img = render_map(cam, dr); scr = Screen(img)
        x, y = cam.S(*AC); scr.pill(x, y - 30, 'HOME', 1.0, back((t - 93.08) / 0.15), 52)
        x, y = cam.S(*WAR); scr.pill(x, y + 60, 'AMERICA', 1.0, back((t - 93.76) / 0.15), 46, fill=(40, 200, 80))
        (x, y), _ = along(ROUTE, RCUM, 0.5 * (X1 + X2) * RCUM[-1]); X, Y = cam.S(x, y); scr.pill(X, Y, 'CANADA', 1.0, back((t - 95.96) / 0.15), 52, fill=(230, 40, 30), fg=(255, 255, 255))
    img = scr.img
    for c in CUTS:
        if c <= t < c + 0.25: img = punch(img.convert('RGB'), t, c).convert('RGBA'); scr.img = img
    caption(scr, t)
    out = scr.img.convert('RGB')
    if t > 97.0: out = Image.blend(out, Image.new('RGB', out.size, (0, 0, 0)), ease((t - 97.0) / 0.45))
    return out

if __name__ == '__main__':
    if sys.argv[1] == 'stills':
        os.makedirs(f'{R}/work/st', exist_ok=True)
        for a in sys.argv[2:]:
            f = int(round(float(a) * FPS)) + 1; frame(f).save(f'{R}/work/st/s_{f:04d}.jpg', quality=88); print('still', a, f, flush=True)
        sys.exit()
    out = sys.argv[1]; f0, f1 = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (1, NF)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-c:v', 'libx264', '-preset', 'fast', '-crf', '14', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for f in range(f0, f1 + 1):
        enc.stdin.write(np.asarray(frame(f)).tobytes())
        if f % 100 == 0: print(f, flush=True)
    enc.stdin.close(); enc.wait(); print('OK', out)
