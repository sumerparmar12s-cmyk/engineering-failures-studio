"""The secret code of U.S. Interstate numbers — natural satellite map (tilted 3D camera, slow glides), Blender 3D sprites.
usage: python3 edit.py OUT.mp4 [t0 t1] | frames PREFIX t..."""
import sys, os, json, math, subprocess, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cairo
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from shapely.geometry import shape
import natmap as NM, toons as TO
from flat3d import Camera as Cm
R = NM.R; W, H, FPS = 1080, 1920, 30
WORDS = json.load(open(f'{R}/vo/vo.mp3.words.json')); SEGS = json.load(open(f'{R}/work/segments.json')); END = round(WORDS[-1]['e'] + 1.6, 2)
FONTS = '/home/user/engineering-failures-studio/.toolchain/fonts'
def F(name, size):
    if name == 'play':
        f = ImageFont.truetype(f'{FONTS}/PlayfairDisplay.ttf', size)
        try: f.set_variation_by_axes([800])
        except Exception: pass
        return f
    return ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{name}.otf', size)
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
def T(word, n=1):
    k = 0
    for w in WORDS:
        if norm(w['w']) == norm(word):
            k += 1
            if k == n: return w['s']
    raise SystemExit(f'word not found: {word} #{n}')
clamp = lambda x, a=0, b=1: max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10)      # smootherstep: slow in / slow out glides
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x): x = clamp(x); c1 = 1.7; return 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2
def pop(t, t0, d=0.35): return back((t - t0) / d) if t >= t0 else 0
# ---------------- interstate geometry (U.S. routes, public data) ----------------
def _num(s):
    m = re.match(r'(\d+)', s or ''); return int(m.group(1)) if m else None
VX, VY, FS, FE, FN, FST = [], [], [], [], [], []
for _f in json.load(open(f'{R}/work/interstates.geojson'))['features']:
    _n = _num(_f['properties']['n'])
    if _n is None: continue
    _g = shape(_f['geometry']).simplify(0.004)
    for _l in (_g.geoms if hasattr(_g, 'geoms') else [_g]):
        _x, _y = _l.xy; FS.append(len(VX)); VX += list(_x); VY += list(_y); FE.append(len(VX)); FN.append(_n); FST.append(_f['properties']['state'])
VX, VY, FS, FE, FN = np.array(VX), np.array(VY), np.array(FS), np.array(FE), np.array(FN)
MAIN = FN < 100; ODD = MAIN & (FN % 2 == 1); EVEN = MAIN & (FN % 2 == 0)
def ROUTE(n): return FN == n
FX0 = np.array([VX[s:e].min() for s, e in zip(FS, FE)]); FX1 = np.array([VX[s:e].max() for s, e in zip(FS, FE)])
FY0 = np.array([VY[s:e].min() for s, e in zip(FS, FE)]); FY1 = np.array([VY[s:e].max() for s, e in zip(FS, FE)])
INDC = (FX0 > -77.45) & (FX1 < -76.6) & (FY0 > 38.6) & (FY1 < 39.15)
BELT = INDC & (FN == 495); SPUR = INDC & (FN == 395)
DCD = np.hypot(VX + 77.03, VY - 38.9)          # distance from Washington (the network "grows" out from D.C.)
DC = (-77.03, 38.9)
# ---------------- camera: slow glides between keys (smootherstep) ----------------
WIDE = Cm(-97.5, 38.5, 158, 28)
KEYS = [(0.0, Cm(-76.9, 39.25, 8.5, 38)), (T('random') - 0.6, Cm(-77.0, 39.0, 9.5, 38)), (T('code') + 0.2, Cm(-78.3, 36.0, 40, 28)),
        (T('Learn') - 0.1, Cm(-78.3, 36.0, 40, 28)), (T('America') + 0.2, WIDE), (T('exist') + 0.3, Cm(-95, 38.8, 140, 28)),
        (T('Army') - 0.2, Cm(-77.5, 39.2, 12, 34)), (T('trucks'), Cm(-78.0, 39.4, 14, 34)), (T('Mud') - 0.3, Cm(-92, 40.2, 95, 26)),
        (T('days') + 0.2, Cm(-102, 40.0, 95, 26)), (T('No') + 0.2, Cm(-112, 39.5, 92, 26)), (T('officer') + 0.2, Cm(-121.0, 38.0, 22, 34)),
        (T('Eisenhower') + 0.4, Cm(-121.1, 37.9, 20, 34)), (T('Interstate') - 0.1, WIDE), (T('1956') + 0.6, Cm(-95.5, 38.6, 142, 28)),
        (T('grow') - 0.2, WIDE), (T('I-5') - 0.2, Cm(-111, 40.0, 122, 26)), (T('I-95', 2) - 0.1, Cm(-85, 38.0, 122, 26)),
        (T('Even', 3) - 0.2, WIDE), (T('I-10') - 0.2, Cm(-97, 33.5, 116, 27)), (T('I-90') - 0.1, Cm(-97, 41.5, 116, 27)),
        (T('So', 1) - 0.1, WIDE), (T('I-35') - 0.1, Cm(-97, 38.0, 122, 26)), (T('Three') - 0.1, Cm(-97, 38.0, 122, 26)),
        (T('one', 2) + 0.1, Cm(-77.04, 38.89, 4.4, 38)), (T('Around', 2), Cm(-77.04, 38.88, 4.2, 38)), (T('Next') - 0.1, Cm(-77.04, 38.88, 4.3, 38)),
        (T('look') + 0.4, WIDE), (END, Cm(-96, 38.6, 140, 28))]
def cam_at(t):
    for (t0, a), (t1, b) in zip(KEYS, KEYS[1:]):
        if t < t1: return a.lerp(b, ease((t - t0) / max(0.01, t1 - t0)))
    return KEYS[-1][1]
def P(cam, lon, lat): x, y, ok = cam.project(np.array([lon]), np.array([lat]), W, H); return float(x[0]), float(y[0])
def pxdeg(cam, lon, lat):
    a = P(cam, lon - 0.05, lat); b = P(cam, lon + 0.05, lat); return math.hypot(b[0] - a[0], b[1] - a[1]) / 0.1
# ---------------- 3D sprites (rendered in Blender by assets3d.py) ----------------
SH = (480, 640, 3.4, 1.75, 0, 12, 1)
META = {'shield_95_spin': SH[:6] + (31,), 'truck1919': (800, 560, 5.6, 1.1, 0, 30, 12), 'truck_stuck': (800, 560, 5.6, 1.1, 0, 30, 12),
        'officer': (360, 480, 2.6, 1.1, 0, 40, 30), 'car': (560, 400, 3.6, 0.6, 0, 32, 10)}
for _n in ('5', '10', '35', '80', '90', '95', '495'): META['shield_' + _n] = SH
SPR = {}
def sprite(name, frame=0, flip=False):
    k = (name, frame, flip)
    if k not in SPR:
        im = Image.open(f'{R}/assets/{name}/{frame:04d}.png').convert('RGBA')
        a = np.asarray(im.getchannel('A')).astype(np.float32); h_, w_ = a.shape; e = 50.0   # feather sprite edges so cut-off shadows never show a hard line
        rx = np.clip(np.minimum(np.arange(w_), w_ - 1 - np.arange(w_)) / e, 0, 1); ry = np.clip(np.minimum(np.arange(h_), h_ - 1 - np.arange(h_)) / e, 0, 1)
        im.putalpha(Image.fromarray((a * ry[:, None] * rx[None, :]).astype(np.uint8)))
        SPR[k] = im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im
    return SPR[k]
def anchor(name):
    w, h, ortho, tz, tx, el, n = META[name]; pu = max(w, h) / ortho
    return w / 2 - tx * pu, h / 2 + tz * math.cos(math.radians(el)) * pu, pu
DRAW = []   # (sort_y, fn) — drawn back-to-front
def put(name, x, y, meters_px, t=0.0, fps=24, flip=False, rise=1.0, phase=0.0, occ=True, top=False, once=False, alpha=1.0):
    """place sprite with its ground point at (x, y); meters_px = screen pixels per 3D metre; rise 0..1 grows it up from the ground."""
    if rise <= 0.01 or meters_px <= 0: return
    n = META[name][6]; fr = (min(n - 1, max(0, int((t + phase) * fps))) if once else int((t + phase) * fps) % n) if n > 1 else 0
    def draw(img):
        im = sprite(name, fr, flip); ax, ay, pu = anchor(name); sc = meters_px / pu
        if flip: ax = im.width - ax
        sx, sy = sc, sc * (0.35 + 0.65 * rise) if rise < 1 else sc
        i = im.resize((max(1, int(im.width * sx)), max(1, int(im.height * sy))), Image.BICUBIC)
        if rise < 1 or alpha < 1: i.putalpha(i.getchannel('A').point(lambda a: int(a * min(1, rise * 1.6) * alpha)))
        X0, Y0 = int(x - ax * sx), int(y - ay * sy); img.alpha_composite(i, (X0, Y0)) if 0 <= 0 else None
        if occ: OCC.append((X0 + i.width / 2, Y0 + i.height * 0.55, i.width * 0.7, i.height * 0.7))
    DRAW.append((y + (5000 if top else 0), draw))
# ---------------- 2D overlays: labels, titles, bubbles, captions (no overlaps) ----------------
SLOTS, OCC, DRY = [], [], [False]
ART = {}
def art(k, fn):
    if k not in ART: ART[k] = fn()
    return ART[k]
def paste(img, im, cx, cy, sc=1.0, occ=True):
    if sc <= 0.01: return
    i = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC) if abs(sc - 1) > 0.01 else im
    cx = min(max(cx, i.width / 2 + 16), W - i.width / 2 - 16); y = min(max(cy - i.height / 2, 130), 1470 - i.height)
    if occ: OCC.append((cx, y + i.height / 2, i.width, i.height))
    img.alpha_composite(i, (int(cx - i.width / 2), int(y)))
def pill(img, xy, txt, accent=(220, 40, 50), size=40, sc=1.0):
    if sc <= 0.02: return
    def mk():
        f = F('Bold', size); tw = ImageDraw.Draw(Image.new('RGBA', (4, 4))).textlength(txt, font=f)
        im = Image.new('RGBA', (int(tw + 64), int(size * 1.62)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], 12, fill=(255, 214, 0, 255)); d.rounded_rectangle([0, 0, 14, im.height - 1], 6, fill=accent + (255,))
        d.text((im.width / 2 + 7, im.height / 2), txt, font=f, fill=(10, 10, 12), anchor='mm'); return TO.sticker(im, ow=4)
    im = art(('pill', txt, accent, size), mk); x = min(max(xy[0], im.width * sc / 2 + 24), W - im.width * sc / 2 - 24); y = min(max(xy[1], 170), 1420)
    for _ in range(8):
        hit = [r for r in SLOTS + OCC if abs(x - r[0]) < (r[2] + im.width * sc) / 2 and abs(y - r[1]) < (r[3] + im.height * sc) / 2 + 6]
        if not hit: break
        ax, ay, aw, ah = hit[0]; dn = ay + (ah + im.height * sc) / 2 + 12; y = dn if dn < 1420 else ay - (ah + im.height * sc) / 2 - 12
    SLOTS.append((x, y, im.width * sc, im.height * sc)); paste(img, im, x, y, sc, occ=False)
def title(img, txt, t, t0, t1=None, size=100, y=250, col=(255, 255, 255)):
    a = eout((t - t0) / 0.3) * (1 if t1 is None else clamp((t1 - t) / 0.3))
    if a <= 0.01: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); fo = F('play', size); dy = (1 - a) * 30
    d.text((W // 2 + 3, y + 6 + dy), txt, font=fo, fill=(0, 0, 0, int(210 * a)), anchor='mm', stroke_width=5, stroke_fill=(0, 0, 0, int(170 * a))); lay = lay.filter(ImageFilter.GaussianBlur(7))
    ImageDraw.Draw(lay).text((W // 2, y + dy), txt, font=fo, fill=col + (int(255 * a),), anchor='mm'); img.alpha_composite(lay)
    OCC.append((W // 2, y, ImageDraw.Draw(lay).textlength(txt, font=fo) + 40, size * 1.3))
def say(img, key, text, tip, t, t0, t1, tail='left', size=46):
    """speech bubble whose tail points at `tip`"""
    if not (t0 <= t < t1): return
    im = art(('b', key), lambda: TO.bubble(text, size, tail=tail)); sc = pop(t, t0) * clamp((t1 - t) / 0.2 + 0.0, 0, 1) if t1 - t < 0.2 else pop(t, t0)
    tx = 80 if tail == 'left' else im.width - 80
    paste(img, im, tip[0] - tx + im.width / 2, tip[1] - im.height / 2 - 40, sc)
def card(img, lines, t, t0, t1, y=760):
    """clean parchment-free text card (big, readable)"""
    a = eout((t - t0) / 0.3) * clamp((t1 - t) / 0.3)
    if a <= 0.01: return
    def mk():
        fs = [F('play', 64)] + [F('Bold', 46)] * (len(lines) - 1); d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4)))
        w = int(max(d0.textlength(l, font=f) for l, f in zip(lines, fs)) + 110); h = int(90 + 70 * len(lines))
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w - 1, h - 1], 26, fill=(250, 246, 234, 250), outline=(30, 30, 34, 255), width=5)
        d.rounded_rectangle([0, 0, w - 1, 22], 12, fill=(200, 40, 50, 255))
        for i, (l, f) in enumerate(zip(lines, fs)): d.text((w / 2, 75 + i * 70 + (0 if i == 0 else 14)), l, font=f, fill=(20, 20, 24) if i == 0 else (60, 55, 50), anchor='mm')
        return TO.sticker(im, ow=3)
    im = art(('card',) + tuple(lines), mk); paste(img, im, W / 2, y + (1 - a) * 40, 0.85 + 0.15 * a)
# ---------------- map graphics: highlights, circles, routes ----------------
def ring_path(c, cam, geom, tol=0.01):
    for p in (geom.geoms if hasattr(geom, 'geoms') else [geom]):
        if p.geom_type != 'Polygon' or p.area < 0.01: continue
        lo, la = np.array(p.simplify(tol).exterior.xy); x, y, ok = cam.project(lo, la, W, H)
        c.move_to(x[0], y[0]); [c.line_to(a, b) for a, b in zip(x[1:], y[1:])]; c.close_path()
def highlight(c, gl, cam, geom, col, a):
    if a <= 0.01: return
    c.new_path(); ring_path(c, cam, geom); c.set_source_rgba(*col, 0.38 * a); c.fill_preserve(); c.set_source_rgba(1, 1, 1, 0.95 * a); c.set_line_width(4.5); c.stroke()
    gl.new_path(); ring_path(gl, cam, geom); gl.set_source_rgba(*col, 0.9 * a); gl.set_line_width(14); gl.stroke()
def circle(c, gl, x, y, r, k, col=(1, 0.85, 0.1)):
    """hand-drawn circle that draws itself (k 0..1)"""
    if k <= 0: return
    a0 = -math.pi * 0.6
    for ctx, lw, al in ((gl, 16, 0.8), (c, 7, 1.0)):
        ctx.new_path(); n = 60
        for i in range(int(n * k) + 1):
            u = i / n; ang = a0 + u * 2.15 * math.pi; rr = r * (1 + 0.06 * math.sin(u * 9)); ctx.line_to(x + math.cos(ang) * rr, y + math.sin(ang) * rr * 0.92)
        ctx.set_source_rgba(*col, al); ctx.set_line_width(lw); ctx.stroke()
def route(c, gl, pts, k, dash=True):
    """route line that draws itself along pts (screen coords)"""
    if k <= 0 or len(pts) < 2: return
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]; L = sum(seg) * k
    path = [pts[0]]
    for (a, b), s in zip(zip(pts, pts[1:]), seg):
        if L <= 0: break
        u = min(1, L / max(s, 1e-6)); path.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)); L -= s
    for ctx, lw, col, d in ((c, 13, (0.08, 0.08, 0.1, 0.9), False), (c, 7, (1, 1, 1, 1), dash), (gl, 18, (1, 0.85, 0.2, 0.55), False)):
        ctx.new_path(); [ctx.line_to(*p) for p in path]; ctx.set_source_rgba(*col); ctx.set_line_width(lw); ctx.set_dash([22, 14] if d else []); ctx.stroke(); ctx.set_dash([])
    return path[-1]
def pin(c, x, y, k, col=(0.9, 0.15, 0.2)):
    if k <= 0: return
    s = 22 * k; c.new_path(); c.arc(x, y - s * 1.6, s, math.pi, 0); c.line_to(x, y); c.close_path(); c.set_source_rgb(*col); c.fill_preserve(); c.set_source_rgb(1, 1, 1); c.set_line_width(4); c.stroke()
    c.arc(x, y - s * 1.6, s * 0.38, 0, 6.3); c.set_source_rgb(1, 1, 1); c.fill()
def pulse(c, x, y, t, col=(1, 0.25, 0.2)):
    for k in range(2):
        u = ((t * 0.8 + k * 0.5) % 1.0); c.new_path(); c.arc(x, y, 14 + 60 * u, 0, 6.3); c.set_source_rgba(*col, 0.8 * (1 - u)); c.set_line_width(5); c.stroke()
    c.new_path(); c.arc(x, y, 13, 0, 6.3); c.set_source_rgb(*col); c.fill_preserve(); c.set_source_rgb(1, 1, 1); c.set_line_width(4); c.stroke()
# ---------------- captions (safe zone, fixed spot per line, never over anything) ----------------
GROUPS, cur = [], []
for w in WORDS:
    cur.append(w)
    if len(cur) == 3 or w['w'][-1] in '.?:!,': GROUPS.append(cur); cur = []
if cur: GROUPS.append(cur)
CAPF = lambda: F('ExtraBold', 66)
CANDS = [1330, 1220, 1110, 1420, 1000, 890]
def place_captions():
    path = f'{R}/work/capy.json'
    if os.path.exists(path): return {int(k): v for k, v in json.load(open(path)).items()}
    DRY[0] = True; out = {}
    for gi, g in enumerate(GROUPS):
        a, b = g[0]['s'] - 0.05, g[-1]['e'] + 0.15; occ = []
        for tt in np.linspace(a, b - 0.01, 5): occ += frame(float(tt))
        w = ImageDraw.Draw(Image.new('RGBA', (4, 4))).textlength(' '.join(x['w'] for x in g), font=CAPF()) + 40; h = 100; best = None
        for y in CANDS:
            ov = sum(max(0, min(W / 2 + w / 2, ax + aw / 2) - max(W / 2 - w / 2, ax - aw / 2)) * max(0, min(y + h / 2, ay + ah / 2) - max(y - h / 2, ay - ah / 2)) for ax, ay, aw, ah in occ)
            if best is None or ov < best[0] - 1: best = (ov, y)
            if ov == 0: break
        out[gi] = best[1]
    DRY[0] = False; json.dump(out, open(path, 'w')); return out
CAPY = None
def subtitle(img, t):
    global CAPY
    if CAPY is None: CAPY = place_captions()
    for gi, g in enumerate(GROUPS):
        if g[0]['s'] - 0.05 <= t < g[-1]['e'] + 0.15:
            f = CAPF(); ws = [x['w'] for x in g]; d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4))); sp = d0.textlength(' ', font=f)
            wl = [d0.textlength(w, font=f) for w in ws]; x = W / 2 - (sum(wl) + sp * (len(ws) - 1)) / 2; y = CAPY[gi]; d = ImageDraw.Draw(img)
            for w, wd, wo in zip(ws, wl, g):
                on = wo['s'] - 0.02 <= t < wo['e'] + 0.05
                d.text((x, y), w, font=f, fill=(255, 214, 0, 255) if on else (255, 255, 255, 255), anchor='lm', stroke_width=8, stroke_fill=(0, 0, 0, 255)); x += wd + sp
            break
# ---------------- interstate drawing ----------------
PRJ = {}
def net(c, gl, cam, sel, col, lw, a, glow=0.0, vis=None, dark=True):
    """draw selected interstate lines; vis = per-vertex bool mask (self-drawing)"""
    if a <= 0.01: return
    key = (cam.lon, cam.lat, cam.dist, cam.pitch, cam.heading, cam.fov)
    if key not in PRJ: PRJ.clear(); PRJ[key] = cam.project(VX, VY, W, H)[:2]
    X, Y = PRJ[key]
    def path(ctx):
        ctx.new_path()
        for fi in np.nonzero(sel)[0]:
            s, e = FS[fi], FE[fi]; on = False
            for k in range(s, e):
                if vis is not None and not vis[k]: on = False; continue
                (ctx.line_to if on else ctx.move_to)(X[k], Y[k]); on = True
    if dark: path(c); c.set_source_rgba(0.05, 0.05, 0.08, 0.75 * a); c.set_line_width(lw + 4); c.stroke()
    path(c); c.set_source_rgba(*col, a); c.set_line_width(lw); c.stroke()
    if glow > 0: path(gl); gl.set_source_rgba(*col, glow * a); gl.set_line_width(lw * 3.5); gl.stroke()
ORANGE, BLUE, YEL, WHITE = (1.0, 0.55, 0.08), (0.25, 0.78, 1.0), (1.0, 0.86, 0.1), (1, 1, 1)
def fade(t, t0, t1, d=0.35): return clamp((t - t0) / d) * clamp((t1 - t) / d)
# 1919 convoy route (Lincoln Highway, Washington -> San Francisco)
CONVOY = [(-77.03, 38.9), (-77.23, 39.83), (-80.0, 40.44), (-81.9, 40.8), (-85.14, 41.08), (-87.9, 41.5), (-91.67, 41.98), (-95.93, 41.26), (-100.77, 41.12),
          (-104.82, 41.14), (-107.24, 41.79), (-111.89, 40.76), (-114.89, 39.25), (-119.77, 39.16), (-121.49, 38.58), (-122.27, 37.80)]
_cl = np.r_[0, np.cumsum([math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(CONVOY, CONVOY[1:])])]; _cl /= _cl[-1]
ROUTE_LEN = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(CONVOY, CONVOY[1:]))
def along(k):
    if k < 0:
        return CONVOY[0][0] + (-k) * ROUTE_LEN, CONVOY[0][1]
    k = min(1.0, k); i = min(len(CONVOY) - 2, int(np.searchsorted(_cl, k, 'right') - 1)); u = (k - _cl[i]) / max(1e-9, _cl[i + 1] - _cl[i])
    a, b = CONVOY[i], CONVOY[i + 1]; return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
def convoy_k(t):
    ks = [(T('from') - 0.2, 0.0), (T('Mud') - 0.1, 0.40), (T('days') + 0.2, 0.47), (T('Are', 2) - 0.2, 0.8), (T('No') + 0.4, 0.84), (T('officer') + 0.1, 1.0)]
    if t <= ks[0][0]: return 0.0
    for (t0, k0), (t1, k1) in zip(ks, ks[1:]):
        if t < t1: return k0 + (k1 - k0) * ((t - t0) / (t1 - t0) if k1 - k0 < 0.1 else ease((t - t0) / (t1 - t0)))
    return 1.0
# beltway loop (for the car)
_bi = np.concatenate([np.arange(FS[f], FE[f]) for f in np.nonzero(BELT)[0]]) if BELT.any() else np.array([], int)
_ang = np.arctan2(VY[_bi] - 38.89, (VX[_bi] + 77.03) * 0.78); _o = np.argsort(_ang); BX, BY, BA = VX[_bi][_o], VY[_bi][_o], _ang[_o]
def belt_at(u):
    a = -math.pi + (u % 1.0) * 2 * math.pi; i = int(np.searchsorted(BA, a)) % len(BA); return BX[i], BY[i]
SPOT = {5: (-123.05, 44.05), 95: (-77.45, 37.55), 10: (-99.77, 30.49), 90: (-108.5, 45.78), 80: (-100.77, 41.12), 35: (-97.5, 35.47)}
def arrow(c, gl, a, b, k, col):
    """self-drawing arrow from screen point a to b"""
    if k <= 0: return
    e = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k); ang = math.atan2(b[1] - a[1], b[0] - a[0])
    for ctx, lw, cc, al in ((gl, 30, col, 0.5), (c, 20, (0.05, 0.05, 0.08), 0.85), (c, 12, col, 1.0)):
        ctx.new_path(); ctx.move_to(*a); ctx.line_to(*e); ctx.set_source_rgba(*cc, al); ctx.set_line_width(lw); ctx.stroke()
        s = 34 + lw * 0.5; ctx.new_path(); ctx.move_to(e[0] + math.cos(ang) * s * 0.6, e[1] + math.sin(ang) * s * 0.6)
        ctx.line_to(e[0] + math.cos(ang + 2.5) * s, e[1] + math.sin(ang + 2.5) * s); ctx.line_to(e[0] + math.cos(ang - 2.5) * s, e[1] + math.sin(ang - 2.5) * s); ctx.close_path(); ctx.fill()
# ---------------- frame ----------------
def frame(t):
    SLOTS.clear(); OCC.clear(); DRAW.clear(); cam = cam_at(t)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255)) if DRY[0] else NM.render(cam, W, H).convert('RGBA')
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    gs = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); gl = cairo.Context(gs); gl.set_line_cap(cairo.LINE_CAP_ROUND); gl.set_line_join(cairo.LINE_JOIN_ROUND)
    late = []    # 2D things drawn after the sprites
    ttl = lambda *q, **kw: late.append(lambda: title(*q, **kw))
    a = 1.0
    shield = lambda n, k, sc=64, a=1.0: put('shield_%d' % n, *P(cam, *SPOT[n]), sc * pop(t, k, 0.4) if t >= k else 0, top=True, alpha=a) if t >= k else None
    # ======== HOOK (0 - 9.3): I-95 sign spins in, I-95 lights up, then the whole code flashes across America ========
    if t < T('1919') - 0.2:
        a = clamp((T('1919') - 0.2 - t) / 0.4)
        net(c, gl, cam, MAIN, WHITE, 2.2, 0.55 * a * clamp((t - T('Learn') + 0.3) / 0.8), dark=False)
        rr = 0.6 + 14 * ease((t - T('I-95') + 0.1) / 3.0)
        net(c, gl, cam, ROUTE(95), YEL, 7, a * clamp((t - T('I-95') + 0.2) / 0.3), glow=0.9, vis=np.abs(VY - 39.0) <= rr)
        if t >= T('Learn'):
            for i, n in enumerate((5, 10, 90, 80, 35)): shield(n, T('Learn') + 0.2 + i * 0.32, a=a)
            for i, n in enumerate((5, 80, 35)):
                net(c, gl, cam, ROUTE(n), ORANGE if n % 2 else BLUE, 5, a * clamp((t - T('Learn') - 0.2 - (0, 3, 4)[i] * 0.32) / 0.4), glow=0.6)
            for n in (10, 90): net(c, gl, cam, ROUTE(n), BLUE, 5, a * clamp((t - T('Learn') - 0.2 - (1 if n == 10 else 2) * 0.32) / 0.4), glow=0.6)
        # big 3D sign: spins in, then flies down onto its place on the map
        u = ease((t - T('random') + 0.1) / 1.2); bx, by = P(cam, *SPOT[95]); gx, gy = 540 + (bx - 540) * u, 1210 + (by - 1210) * u
        put('shield_95_spin', gx, gy, (300 + (64 - 300) * u), t, fps=30, once=True, top=True, alpha=a)
        if t < T('random') + 0.2:
            pc = 540, 1210 - 2.0 * 300 * 0.978
            late.append(lambda: circle(c2, gl2, pc[0] + 4, pc[1] - 15, 150, ease((t - T('number') + 0.1) / 0.6)))
        if T('random') - 0.1 <= t < T('Learn') + 0.3: late.append(lambda a=a: pill(img, (gx + 230, gy - 120), 'Not random', accent=(220, 40, 50), sc=pop(t, T('random') - 0.1) * clamp((T('Learn') + 0.3 - t) / 0.25)))
        if t < T('random') + 0.2: late.append(lambda a=a: pill(img, (W / 2, 330), 'Interstate 95', accent=(0, 60, 150), size=44, sc=pop(t, T('I-95') - 0.05) * clamp((T('random') + 0.2 - t) / 0.25)))
        if T('secret') - 0.2 <= t: ttl(img, 'The Secret Code', t, T('secret') - 0.15, T('1919') - 0.4, 104, y=250, col=(255, 214, 0))
    # ======== 1919 CONVOY ========
    if T('1919') - 0.4 <= t < T('Interstate'):
        ttl(img, '1919', t, T('1919') - 0.3, T('Army') + 0.2, 130, y=260)
        k = convoy_k(t); a = clamp((T('Interstate') - t) / 0.5)
        pts = [P(cam, *along(kk)) for kk in np.linspace(0, k, max(2, int(k * 120)))]
        sep = fade(t, T('1919') - 0.3, T('officer') + 0.3, 0.5)
        if sep > 0 and not DRY[0]: img.alpha_composite(Image.new('RGBA', (W, H), (120, 90, 40, int(70 * sep))))
        if t >= T('Army') - 0.3:
            route(c, gl, pts, 1.0) if k > 0.002 else None
            dcp, sfp = P(cam, *CONVOY[0]), P(cam, *CONVOY[-1])
            pin(c, *dcp, pop(t, T('Washington') - 0.1) * a, (0.2, 0.4, 0.9)); late.append(lambda a=a: pill(img, (dcp[0], dcp[1] + 80), 'Washington, D.C.', accent=(0, 60, 150), size=36, sc=pop(t, T('Washington') - 0.1) * a * clamp((T('Mud') - t) / 0.3)))
            if t >= T('San') - 0.1:
                pin(c, *sfp, pop(t, T('San') - 0.1) * a, (0.9, 0.2, 0.2)); late.append(lambda a=a: pill(img, (sfp[0] + 40, sfp[1] + 80), 'San Francisco', accent=(220, 40, 50), size=36, sc=pop(t, T('San') - 0.1) * a))
            # three army trucks driving the route (3D, wheels turning)
            ts = 34 + 40 * clamp((70 - cam.dist) / 56); stuck = T('Mud') - 0.1 <= t < T('days') + 0.1
            if t < T('officer') + 0.6 or True:
                for i in range(3):
                    dk = ts * 3.9 / max(1.0, pxdeg(cam, *along(k))) / ROUTE_LEN; kk = k - i * dk; x_, y_ = P(cam, *along(kk))
                    put('truck_stuck' if stuck else 'truck1919', x_ - i * 0 , y_, ts * a, t, fps=20, phase=i * 0.17, top=True)
            if t >= T('trip') - 0.3 and t < T('officer') + 0.2:
                day = int(round(1 + 61 * clamp(k / 1.0)))
                late.append(lambda a=a: pill(img, (W / 2, 420), f'Day {day}', accent=(120, 90, 40), size=48, sc=pop(t, T('trip') - 0.3)))
            hx, hy = P(cam, *along(k))
            if T('Mud') - 0.1 <= t < T('days') + 0.2: late.append(lambda a=a: pill(img, (hx - 150, hy + 120), 'Mud', accent=(120, 80, 40), size=40, sc=pop(t, T('Mud') - 0.1)))
            if T('Broken') - 0.1 <= t < T('days') + 0.4: late.append(lambda a=a: pill(img, (hx + 120, hy + 200), 'Broken bridges', accent=(120, 80, 40), size=40, sc=pop(t, T('Broken') - 0.1)))
            if T('sixty-two') - 0.1 <= t < T('Are', 2) - 0.1: late.append(lambda a=a: pill(img, (W / 2, 520), '62 days', accent=(220, 40, 50), size=52, sc=pop(t, T('sixty-two') - 0.1)))
            p2 = P(cam, *along(k - ts * 3.9 / max(1.0, pxdeg(cam, *along(k))) / ROUTE_LEN))
            late.append(lambda a=a: say(img, 'yet', 'Are we\nthere yet?', (p2[0] + 10, p2[1] - 120), t, T('Are', 2) - 0.1, T('No') - 0.05, tail='left', size=46))
            late.append(lambda a=a: say(img, 'no', 'No.', (hx - 10, hy - 120), t, T('No') - 0.05, T('One') + 0.3, tail='right', size=60))
        # the young officer
        if t >= T('One') - 0.2:
            ox, oy = P(cam, -119.6, 36.7); ao = clamp((T('Interstate') - 0.3 - t) / 0.4)
            put('officer', ox, oy, 175 * eout((t - T('One') + 0.2) / 0.5) * ao, t - T('One'), fps=14, once=True, top=True)
            late.append(lambda a=a: pill(img, (ox, oy + 90), 'Young officer, age 28', accent=(90, 100, 50), size=36, sc=pop(t, T('officer') - 0.1) * clamp((T('Dwight') - 0.1 - t) / 0.2)))
            late.append(lambda a=a: pill(img, (ox, oy + 90), 'Lt. Col. Dwight D. Eisenhower', accent=(90, 100, 50), size=38, sc=pop(t, T('Dwight') - 0.1) * clamp((T('President') + 0.1 - t) / 0.2) if t >= T('Dwight') - 0.1 else 0))
            late.append(lambda a=a: pill(img, (ox, oy + 90), 'Later: President Eisenhower', accent=(0, 60, 150), size=38, sc=pop(t, T('President')) * ao if t >= T('President') else 0))
    # ======== 1956: the network grows out of Washington ========
    if T('Interstate') - 0.3 <= t < T('code', 2) + 0.4:
        r = 52 * ease((t - T('Interstate') + 0.2) / 2.8); a = clamp((T('code', 2) + 0.4 - t) / 0.4)
        net(c, gl, cam, MAIN, YEL, 3.2, a, glow=0.5, vis=DCD <= r)
        net(c, gl, cam, ~MAIN, WHITE, 1.6, 0.7 * a, dark=False, vis=DCD <= r * 0.95)
        pulse(c, *P(cam, *DC), t, (1, 0.8, 0.1)) if a > 0.3 else None
        ttl(img, '1956', t, T('1956') - 0.2, T('code', 2) + 0.2, 130, y=260)
        late.append(lambda a=a: pill(img, (W / 2, 400), 'Interstate Highway System', accent=(0, 60, 150), size=42, sc=pop(t, T('Interstate') - 0.1) * a))
    # ======== THE CODE: odd = north-south, even = east-west ========
    if T('code', 2) - 0.2 <= t < T('Three') - 0.1:
        a = clamp((T('Three') - 0.1 - t) / 0.4); base = 0.35 * a
        oa, ea = clamp((t - T('Odd') + 0.1) / 0.4), clamp((t - T('Even', 2) + 0.1) / 0.4)
        sec1 = t < T('grow') - 0.2
        net(c, gl, cam, MAIN, WHITE, 2.4, base * (0.5 if sec1 else 1), dark=False)
        if sec1:
            net(c, gl, cam, ODD, ORANGE, 5, oa * a, glow=0.6); net(c, gl, cam, EVEN, BLUE, 5, ea * a, glow=0.6)
            late.append(lambda a=a: pill(img, (W / 2, 330), 'ODD numbers  =  North-South', accent=(240, 120, 20), size=40, sc=pop(t, T('Odd') - 0.1)))
            if t >= T('Even', 2) - 0.1: late.append(lambda a=a: pill(img, (W / 2, 440), 'EVEN numbers  =  East-West', accent=(40, 150, 230), size=40, sc=pop(t, T('Even', 2) - 0.1)))
        else:
            hl = lambda n, k0, col: net(c, gl, cam, ROUTE(n), col, 6.5, clamp((t - k0) / 0.35) * a, glow=0.8)
            if t < T('Even', 3) - 0.2:
                hl(5, T('I-5') - 0.1, ORANGE); hl(95, T('I-95', 2) - 0.1, ORANGE); shield(5, T('I-5') - 0.1); shield(95, T('I-95', 2) - 0.1)
                p5, p95 = P(cam, *SPOT[5]), P(cam, *SPOT[95])
                arrow(c, gl, (p5[0] + 40, p5[1] + 60), (p95[0] - 40, p95[1] + 60), ease((t - T('I-5') - 0.3) / (T('I-95', 2) - T('I-5') - 0.2)), ORANGE)
                late.append(lambda a=a: pill(img, (W / 2, 330), 'ODD: small in the West, big in the East', accent=(240, 120, 20), size=36, sc=pop(t, T('Odd', 2) - 0.1)))
            elif t < T('So', 1) - 0.2:
                hl(10, T('I-10') - 0.1, BLUE); hl(90, T('I-90') - 0.1, BLUE); shield(10, T('I-10') - 0.1); shield(90, T('I-90') - 0.1)
                p10, p90 = P(cam, *SPOT[10]), P(cam, *SPOT[90])
                arrow(c, gl, (p10[0] + 150, p10[1] - 20), (p90[0] + 150, p90[1] + 60), ease((t - T('I-10') - 0.3) / (T('I-90') - T('I-10') - 0.2)), BLUE)
                late.append(lambda a=a: pill(img, (W / 2, 330), 'EVEN: small in the South, big in the North', accent=(40, 150, 230), size=36, sc=pop(t, T('Even', 3) - 0.1)))
            else:
                hl(80, T('I-80') - 0.1, BLUE); shield(80, T('I-80') - 0.1, a=a)
                if t >= T('I-35') - 0.1: hl(35, T('I-35') - 0.1, ORANGE); shield(35, T('I-35') - 0.1, a=a)
                if t >= T('north', 2) - 0.1: late.append(lambda a=a: pill(img, (P(cam, *SPOT[80])[0] - 60, P(cam, *SPOT[80])[1] - 260), 'North', accent=(40, 150, 230), size=38, sc=pop(t, T('north', 2) - 0.1) * a))
                if t >= T('middle') - 0.1: late.append(lambda a=a: pill(img, (P(cam, *SPOT[35])[0] + 170, P(cam, *SPOT[35])[1] + 60), 'Middle', accent=(240, 120, 20), size=38, sc=pop(t, T('middle') - 0.1) * a))
        if T('grow') - 0.2 <= t < T('Odd', 2) - 0.1: ttl(img, 'The numbers grow', t, T('grow') - 0.2, T('Odd', 2) - 0.1, 92, y=260, col=(255, 214, 0))
    # ======== THREE DIGITS: zoom to Washington's beltway ========
    if T('Three') - 0.3 <= t < T('Next') + 0.4:
        a = clamp((T('Next') + 0.4 - t) / 0.5)
        net(c, gl, cam, INDC & ~BELT & ~SPUR, WHITE, 3, 0.7 * a * clamp((t - T('first', 2) + 0.3) / 0.6), dark=True)
        if t >= T('usually') - 0.2:
            lk = ease((t - T('usually') + 0.2) / 1.4); hot = t >= T('Around', 2) - 0.1
            net(c, gl, cam, BELT, YEL, 9 if hot else 7, a, glow=0.9 if hot else 0.6, vis=None if lk >= 1 else (np.arctan2(VY - 38.89, (VX + 77.03) * 0.78) <= -math.pi + lk * 2 * math.pi))
        if t >= T('Odd', 3) - 0.1: net(c, gl, cam, SPUR, ORANGE, 8, clamp((t - T('Odd', 3) + 0.1) / 0.3) * a, glow=0.7)
        dcp = P(cam, *DC)
        if t >= T('Odd', 3) - 0.1: pulse(c, *dcp, t, (1, 0.3, 0.2))
        # big 495 sign, with the first digit circled
        sa = clamp((t - T('Three') + 0.3) / 0.4) * clamp((T('So', 2) - 0.1 - t) / 0.35)
        if sa > 0:
            put('shield_495', 540, 690, 135 * (0.6 + 0.4 * eout((t - T('Three') + 0.3) / 0.4)), top=True, alpha=sa)
            if t >= T('first', 2) - 0.1:
                late.append(lambda a=a: circle(c2, gl2, 540 - 0.30 * 1.15 * 135, 690 - 1.96 * 0.978 * 135, 62, ease((t - T('first', 2) + 0.1) / 0.6)))
        if T('usually') - 0.2 <= t < T('Next'):
            bp = P(cam, -77.2, 39.02); late.append(lambda a=a: pill(img, (bp[0] - 40, bp[1] - 90), '4 is even: loops AROUND', accent=(240, 190, 0), size=36, sc=pop(t, T('usually') - 0.1) * a))
        if T('Odd', 3) - 0.1 <= t < T('Next'):
            sp_ = P(cam, -77.08, 38.84); late.append(lambda a=a: pill(img, (sp_[0] + 60, sp_[1] + 120), '3 is odd: goes INTO the city', accent=(240, 120, 20), size=36, sc=pop(t, T('Odd', 3) - 0.1) * a))
        if t >= T('So', 2) - 0.4 and len(BX):
            uu = 0.12 + 0.45 * ease((t - T('So', 2) + 0.4) / (T('Next') - T('So', 2) + 0.4)); cx_, cy_ = P(cam, *belt_at(uu))
            put('car', cx_, cy_, 62 * clamp((t - T('So', 2) + 0.4) / 0.3) * a, t, fps=24, top=True)
            late.append(lambda a=a: say(img, 'goes', 'So I-495\ngoes...', (cx_ + 10, cy_ - 90), t, T('So', 2) - 0.1, T('Around', 2) - 0.05, tail='left', size=46))
        if T('Around', 2) - 0.1 <= t < T('Next'): late.append(lambda a=a: pill(img, (W / 2, 330), 'AROUND!', accent=(220, 40, 50), size=60, sc=pop(t, T('Around', 2) - 0.1)))
        if T('Capital') - 0.1 <= t < T('Next') + 0.3: late.append(lambda a=a: pill(img, (W / 2, 450), 'Capital Beltway (I-495)', accent=(0, 60, 150), size=40, sc=pop(t, T('Capital') - 0.1) * a))
        if T('D.C.', 2) - 0.1 <= t < T('Next') + 0.3: late.append(lambda a=a: pill(img, (dcp[0], dcp[1] + 90), 'Washington, D.C.', accent=(220, 40, 50), size=34, sc=pop(t, T('D.C.', 2) - 0.1) * a))
    # ======== ENDING: the whole code across America ========
    if t >= T('Next') - 0.1:
        a = clamp((t - T('Next')) / 0.6)
        net(c, gl, cam, ~MAIN, WHITE, 1.4, 0.45 * a, dark=False)
        net(c, gl, cam, ODD, ORANGE, 4, a, glow=0.5); net(c, gl, cam, EVEN, BLUE, 4, a, glow=0.5)
        for i, n in enumerate((5, 95, 10, 90, 80, 35)): shield(n, T('look') - 0.2 + i * 0.14, sc=56)
        if t >= T('number', 2) - 0.2:
            late.append(lambda a=a: pill(img, (W / 2, 330), 'ODD = North-South', accent=(240, 120, 20), size=42, sc=pop(t, T('number', 2) - 0.2)))
            late.append(lambda a=a: pill(img, (W / 2, 440), 'EVEN = East-West', accent=(40, 150, 230), size=42, sc=pop(t, T('number', 2))))
    # ---- composite map graphics, sprites back-to-front, then labels / bubbles ----
    global c2, gl2
    s2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c2 = cairo.Context(s2); c2.set_line_cap(cairo.LINE_CAP_ROUND)
    gs2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); gl2 = cairo.Context(gs2); gl2.set_line_cap(cairo.LINE_CAP_ROUND)
    if not DRY[0]:
        g = TO._pil(gs).filter(ImageFilter.GaussianBlur(10)); img.alpha_composite(g); img.alpha_composite(TO._pil(s))
    for _, fn in sorted(DRAW, key=lambda z: z[0]):
        fn(Image.new('RGBA', (W, H)) if DRY[0] else img)
    for fn in late: fn()
    if not DRY[0]:
        img.alpha_composite(TO._pil(gs2).filter(ImageFilter.GaussianBlur(8))); img.alpha_composite(TO._pil(s2))
    if DRY[0]: return list(SLOTS + OCC)
    subtitle(img, t)
    ImageDraw.Draw(img).rectangle([0, H - 8, int(W * t / END), H], fill=(255, 214, 0, 255))
    return img.convert('RGB')
if __name__ == '__main__':
    if sys.argv[1] == 'frames':
        for tt in map(float, sys.argv[3:]): frame(tt).save(f'{sys.argv[2]}_{tt:05.1f}.png')
    else:
        a, b = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (0, END)
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', sys.argv[1]], stdin=subprocess.PIPE)
        for fi in range(int(round(a * FPS)), int(round(min(b, END) * FPS))):
            enc.stdin.write(np.asarray(frame(fi / FPS)).tobytes())
        enc.stdin.close(); enc.wait()
