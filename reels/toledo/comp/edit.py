"""The Toledo War (1835): Ohio vs Michigan — natural satellite map (tilted 3D camera, slow glides), Blender 3D sprites.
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
# ---------------- 3D sprites (rendered in Blender by assets3d.py) ----------------
PEOPLE = (360, 480, 2.8, 1.15, 0, 40, 20)
META = {n: PEOPLE for n in ('mi_march', 'oh_march', 'brother')}
META.update({n: PEOPLE[:6] + (24,) for n in ('mi_fire', 'oh_fire', 'mason', 'lucas', 'jackson')})
META.update({'sheriff_ow': PEOPLE[:6] + (16,), 'mine': (700, 760, 7.0, 2.2, 0, 28, 16), 'football': (360, 400, 2.6, 1.2, 0, 20, 20)})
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
        lo, la = np.array(p.simplify(tol).exterior.xy); x, y, ok = PJ(cam, lo, la)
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
from shapely.ops import unary_union
STATES = {f["properties"]["name"]: shape(f["geometry"]) for f in json.load(open(f"{R}/work/states.geojson"))["features"] if f["properties"].get("admin") == "United States of America"}
from shapely.ops import unary_union
from shapely.geometry import Polygon
# ---------------- places & shapes ----------------
def P(cam, lon, lat): x, y, ok = cam.project(np.array([lon]), np.array([lat]), W, H); return float(np.clip(np.nan_to_num(x[0]), -20000, 20000)), float(np.clip(np.nan_to_num(y[0]), -20000, 20000))
def PJ(cam, lo, la):
    x, y, ok = cam.project(lo, la, W, H); return np.clip(np.nan_to_num(x), -20000, 20000), np.clip(np.nan_to_num(y), -20000, 20000), ok
def ring_path(c, cam, geom, tol=0.005):
    for p in (geom.geoms if hasattr(geom, 'geoms') else [geom]):
        if p.geom_type != 'Polygon' or p.area < 0.0005: continue
        lo, la = np.array(p.simplify(tol).exterior.xy); x, y, ok = PJ(cam, lo, la)
        c.move_to(x[0], y[0]); [c.line_to(a, b) for a, b in zip(x[1:], y[1:])]; c.close_path()
def pxdeg(cam, lon, lat):
    a = P(cam, lon - 0.05, lat); b = P(cam, lon + 0.05, lat); return math.hypot(b[0] - a[0], b[1] - a[1]) / 0.1
def fade(t, t0, t1, d=0.35): return clamp((t - t0) / d) * clamp((t1 - t) / d)
LAKES = unary_union([shape(f['geometry']) for f in json.load(open(f'{R}/work/lakes50.geojson'))['features'] if shape(f['geometry']).area > 0.2]).buffer(0)
OH, MI = STATES['Ohio'].difference(LAKES).buffer(0), STATES['Michigan'].difference(LAKES).buffer(0)
from shapely.geometry import box as _box
_upbox = unary_union([_box(-91, 45.82, -82, 49), _box(-91, 45.0, -86.2, 49)])
UP = MI.intersection(_upbox).buffer(0); LP = MI.difference(_upbox).buffer(0)          # Upper / Lower Peninsula
MI_LINE = [(-84.806, 41.62), (-83.40, 41.62)]                                       # 1787 line: due east from the southern tip of Lake Michigan
OH_LINE = [(-84.806, 41.696), (-83.454, 41.732)]                                    # Harris line (today's border)
STRIP = Polygon([(-84.806, 41.696), (-83.454, 41.732), (-83.42, 41.70), (-83.40, 41.62), (-84.806, 41.62)])
TOLEDO, DCP, COLUMBUS, ANNARBOR, CALUMET = (-83.555, 41.654), (-77.03, 38.9), (-83.0, 39.96), (-83.74, 42.28), (-88.45, 47.25)
BLUE, RED, GOLD = (0.2, 0.5, 1.0), (0.95, 0.25, 0.2), (1.0, 0.82, 0.1)
# ---------------- camera ----------------
CLOSE = Cm(-84.0, 41.64, 3.6, 42)
KEYS = [(0.0, Cm(-84.05, 41.66, 2.9, 42)), (T('other') + 0.3, Cm(-84.05, 41.66, 3.1, 42)), (T('North') + 0.4, Cm(-84.6, 42.6, 26, 30)), (T('Michigan') + 0.6, Cm(-84.6, 42.7, 25, 30)),
        (T('strip') - 0.1, CLOSE), (T('ours') + 0.4, Cm(-83.98, 41.64, 3.5, 42)), (T('1835') + 0.4, Cm(-84.0, 41.68, 4.0, 42)), (T('down') + 0.6, Cm(-84.0, 41.68, 3.9, 42)),
        (T('troops', 2) - 0.1, Cm(-84.0, 41.68, 3.5, 42)), (T('hit') + 0.5, Cm(-83.95, 41.66, 3.4, 42)), (T('sheriff') - 0.2, Cm(-83.6, 41.62, 2.6, 42)), (T('One') + 0.3, Cm(-83.6, 41.62, 2.5, 42)),
        (T('Jackson') + 0.2, Cm(-80.2, 40.7, 25, 32)), (T('not', 3) + 0.4, Cm(-80.3, 40.8, 24, 32)), (T('deal') + 0.1, Cm(-85.4, 44.4, 26, 30)), (T('north', 2) + 0.4, Cm(-85.6, 44.6, 25, 30)),
        (T('1837') + 1.0, Cm(-85.6, 44.4, 25, 30)), (T('But') - 0.1, Cm(-85.6, 44.6, 25, 30)), (T('copper') + 0.2, Cm(-88.3, 46.95, 6.5, 36)), (T('copper', 2) + 0.4, Cm(-88.3, 46.95, 6.2, 36)),
        (T('rivalry') + 0.1, Cm(-83.5, 41.0, 16, 32)), (END, Cm(-83.5, 40.95, 15.5, 32))]
def cam_at(t):
    for (t0, a), (t1, b) in zip(KEYS, KEYS[1:]):
        if t < t1: return a.lerp(b, ease((t - t0) / max(0.01, t1 - t0)))
    return KEYS[-1][1]
def line(c, gl, cam, pts, k, col, lw=8, dash=False):
    if k <= 0: return
    a, b = pts; e = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k); A, B = P(cam, *a), P(cam, *e)
    for ctx, w, cc, al, d in ((gl, lw * 3, col, 0.55, False), (c, lw + 5, (0.05, 0.05, 0.08), 0.9, False), (c, lw, col, 1.0, dash)):
        ctx.new_path(); ctx.move_to(*A); ctx.line_to(*B); ctx.set_source_rgba(*cc, al); ctx.set_line_width(w); ctx.set_dash([20, 12] if d else []); ctx.stroke(); ctx.set_dash([])
def fill(c, cam, geom, col, a):
    if a <= 0.01: return
    c.new_path(); ring_path(c, cam, geom); c.set_source_rgba(*col, a); c.fill()
def snow(c, cam, t, a):
    if a <= 0.01: return
    rng = np.random.RandomState(4); x0, y0, x1, y1 = UP.bounds
    for i in range(120):
        lon = x0 + rng.rand() * (x1 - x0); lat = y0 + ((rng.rand() - t * 0.06 * (0.6 + rng.rand())) % 1.0) * (y1 - y0) + 0.3
        x, y = P(cam, lon, lat); r = 3 + rng.rand() * 4; c.new_path(); c.arc(x, y, r, 0, 6.3); c.set_source_rgba(1, 1, 1, 0.85 * a); c.fill()
def arc_pt(a, b, u, h):
    return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u - h * 4 * u * (1 - u)
# ---------------- frame ----------------
def frame(t):
    SLOTS.clear(); OCC.clear(); DRAW.clear(); cam = cam_at(t)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255)) if DRY[0] else NM.render(cam, W, H).convert('RGBA')
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    gs = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); gl = cairo.Context(gs); gl.set_line_cap(cairo.LINE_CAP_ROUND); gl.set_line_join(cairo.LINE_JOIN_ROUND)
    late = []
    ttl = lambda *q, **kw: late.append(lambda: title(*q, **kw))
    a = 1.0; S = pxdeg(cam, -84.0, 41.7)          # screen px per degree at the strip
    man = lambda: clamp(S / 300 * 52, 20, 170)      # px per model unit for people at this zoom
    # ======== HOOK: two armies marching at each other... which states? ========
    if t < T('prize') - 0.2:
        a = clamp((T('North') + 0.2 - t) / 0.5)
        if a > 0:
            m = man() * 1.2; u = clamp(t / 4.0)
            for i in range(5):
                mx, my = P(cam, -84.42 + 0.05 * u + (i % 3) * 0.06, 41.9 - 0.1 * u - (i // 3) * 0.05)
                put('mi_march', mx, my, m * a, t, phase=i * 0.13)
                ox, oy = P(cam, -83.78 - 0.05 * u - (i % 3) * 0.06, 41.47 + 0.08 * u + (i // 3) * 0.05)
                put('oh_march', ox, oy, m * a, t, phase=i * 0.17, flip=True)
            late.append(lambda a=a: pill(img, (W / 2, 330), 'QUICK QUESTION', accent=(220, 40, 50), size=56, sc=a))
            if t < T('Not'): late.append(lambda a=a: pill(img, (W / 2, 450), 'Who are they?', accent=(40, 90, 200), size=42, sc=pop(t, T('troops') - 0.2) * a))
        if T('Not') - 0.2 <= t < T('Ohio') - 0.1:
            late.append(lambda: pill(img, (W / 2, 330), 'Not North vs. South', accent=(120, 120, 120), size=50, sc=pop(t, T('Not') - 0.2)))
        oa = clamp((t - T('Ohio') + 0.1) / 0.3) * clamp((T('prize') - 0.2 - t) / 0.4); ma = clamp((t - T('Michigan') + 0.1) / 0.3) * clamp((T('prize') - 0.2 - t) / 0.4)
        highlight(c, gl, cam, OH, RED, oa); highlight(c, gl, cam, LP, BLUE, ma); highlight(c, gl, cam, UP, BLUE, ma * 0.6)
        if oa > 0: o_ = P(cam, -82.7, 40.3); late.append(lambda o_=o_: pill(img, (o_[0], o_[1]), 'OHIO', accent=(220, 40, 50), size=60, sc=pop(t, T('Ohio') - 0.1) * clamp((T('prize') - 0.2 - t) / 0.3)))
        if ma > 0: m_ = P(cam, -84.6, 43.4); late.append(lambda m_=m_: pill(img, (m_[0], m_[1]), 'MICHIGAN', accent=(40, 90, 200), size=60, sc=pop(t, T('Michigan') - 0.1) * clamp((T('prize') - 0.2 - t) / 0.3)))
        if ma > 0: v_ = P(cam, -83.9, 41.75); late.append(lambda v_=v_: pill(img, (v_[0] + 170, v_[1]), 'VS', accent=(20, 20, 20), size=64, sc=pop(t, T('Michigan') + 0.3) * clamp((T('prize') - 0.2 - t) / 0.3)))
    # ======== THE PRIZE: the Toledo Strip ========
    if T('prize') - 0.3 <= t < T('Jackson') - 0.2:
        a = clamp((t - T('prize') + 0.3) / 0.5) * clamp((T('Jackson') - 0.2 - t) / 0.5)
        ga = 0.35 + 0.15 * math.sin(t * 5) if T('both') - 0.1 <= t < T('1835') else 0.32
        fill(c, cam, STRIP, GOLD, ga * a * clamp((t - T('strip') + 0.2) / 0.4))
        c.new_path(); ring_path(c, cam, STRIP); c.set_source_rgba(1, 1, 1, a * clamp((t - T('strip') + 0.2) / 0.4)); c.set_line_width(3); c.stroke()
        if t >= T('strip') - 0.2 and t < T('maps') - 0.2:
            sp = P(cam, -84.6, 41.66); late.append(lambda sp=sp, a=a: pill(img, (sp[0] + 40, sp[1] - 110), 'The Toledo Strip', accent=(240, 170, 0), size=40, sc=pop(t, T('strip') - 0.2) * a))
        tp = P(cam, *TOLEDO)
        if t >= T('Toledo') - 0.2:
            pin(c, *tp, pop(t, T('Toledo') - 0.2) * a); late.append(lambda tp=tp, a=a: pill(img, (tp[0] + 30, tp[1] + 70), 'Toledo', accent=(220, 40, 50), size=40, sc=pop(t, T('Toledo') - 0.2) * a))
        # two old maps, two lines
        if T('Two', 2) - 0.2 <= t < T('Jackson') - 0.2:
            line(c, gl, cam, MI_LINE, ease((t - T('maps') + 0.3) / 0.9), BLUE, dash=True); line(c, gl, cam, OH_LINE, ease((t - T('different') + 0.3) / 0.9), RED, dash=True)
            la_ = clamp((T('1835') + 0.3 - t) / 0.3)
            if t >= T('maps') - 0.2:
                q = P(cam, -84.55, 41.62); late.append(lambda q=q, la_=la_: pill(img, (q[0], q[1] + 70), "Michigan's map", accent=(40, 90, 200), size=36, sc=pop(t, T('maps') - 0.2) * la_))
            if t >= T('different') - 0.2:
                q2 = P(cam, -84.55, 41.71); late.append(lambda q2=q2, la_=la_: pill(img, (q2[0], q2[1] - 70), "Ohio's map", accent=(220, 40, 50), size=36, sc=pop(t, T('different') - 0.2) * la_))
            if T('both') - 0.1 <= t < T('1835') + 0.2:
                late.append(lambda: pill(img, (W / 2 - 220, 470), 'OURS!', accent=(40, 90, 200), size=56, sc=pop(t, T('ours') - 0.3)))
                late.append(lambda: pill(img, (W / 2 + 220, 470), 'OURS!', accent=(220, 40, 50), size=56, sc=pop(t, T('ours') - 0.1)))
    # ======== 1835: the two governors ========
    if T('1835') - 0.3 <= t < T('Both', 2) + 0.6:
        ttl(img, '1835', t, T('1835') - 0.2, T('Michigan\'s') + 0.6, 130, y=260, col=(255, 214, 0))
        ga = clamp((T('Both', 2) + 0.6 - t) / 0.4); m = man() * 1.35
        mp, lp = P(cam, -84.35, 42.02), P(cam, -83.75, 41.32)
        if t >= T('Michigan\'s') - 0.3:
            put('mason', mp[0], mp[1], m * eout((t - T('Michigan\'s') + 0.3) / 0.4) * ga, t, top=True)
            late.append(lambda mp=mp, ga=ga: pill(img, (mp[0], mp[1] + 55), 'Michigan: Gov. Stevens T. Mason', accent=(40, 90, 200), size=32, sc=pop(t, T('Michigan\'s') - 0.2) * ga))
            if t >= T('twenty-three') - 0.2: late.append(lambda mp=mp, ga=ga: pill(img, (mp[0] + 150, mp[1] - m * 2.3), 'Age 23', accent=(240, 170, 0), size=44, sc=pop(t, T('twenty-three') - 0.2) * ga))
        if t >= T('Ohio\'s') - 0.3:
            put('lucas', lp[0], lp[1], m * eout((t - T('Ohio\'s') + 0.3) / 0.4) * ga, t, top=True)
            late.append(lambda lp=lp, ga=ga: pill(img, (lp[0], lp[1] + 55), 'Ohio: Gov. Robert Lucas', accent=(220, 40, 50), size=32, sc=pop(t, T('Ohio\'s') - 0.2) * ga))
        late.append(lambda mp=mp, m=m: say(img, 'tmi', 'Toledo is\nMichigan!', (mp[0] + 40, mp[1] - m * 2.2), t, T('Toledo', 2) - 0.1, T('Toledo', 3) - 0.05, tail='left', size=50))
        late.append(lambda lp=lp, m=m: say(img, 'toh', 'Toledo is\nOhio!', (lp[0] - 30, lp[1] - m * 2.2), t, T('Toledo', 3) - 0.05, T('Both', 2) + 0.2, tail='right', size=50))
    # ======== TROOPS AT THE BORDER: shots over their heads ========
    if T('Both', 2) - 0.2 <= t < T('sheriff') + 0.2:
        a = clamp((t - T('Both', 2) + 0.2) / 0.4) * clamp((T('sheriff') + 0.2 - t) / 0.4); m = man(); u = ease((t - T('Both', 2)) / 2.2)
        fire = t >= T('Shots') - 0.15
        for i in range(7):
            mx, my = P(cam, -84.5 + 0.2 * u + (i % 4) * 0.07, 42.12 - 0.12 * u - (i // 4) * 0.06)
            put('mi_fire' if fire else 'mi_march', mx, my, m * a, (t - T('Shots') + 0.15 + i * 0.07) if fire else t, phase=0 if fire else i * 0.13, fps=24)
            ox, oy = P(cam, -83.65 - 0.2 * u - (i % 4) * 0.07, 41.28 + 0.12 * u + (i // 4) * 0.06)
            put('oh_march', ox, oy, m * a, t if not fire else 0.0, phase=i * 0.17, flip=True)
        if T('over') - 0.2 <= t: late.append(lambda a=a: pill(img, (W / 2, 330), 'Fired OVER their heads', accent=(220, 40, 50), size=46, sc=pop(t, T('over') - 0.2) * a))
        if T('Nobody') - 0.2 <= t: late.append(lambda a=a: pill(img, (W / 2, 450), 'Nobody hit', accent=(40, 170, 70), size=50, sc=pop(t, T('Nobody') - 0.2) * a))
        if T('troops', 2) - 0.2 <= t < T('Shots'):
            late.append(lambda a=a: pill(img, (W / 2, 330), 'Troops at the border', accent=(240, 170, 0), size=46, sc=pop(t, T('troops', 2) - 0.2) * a))
    # ======== THE ONLY INJURY: a sheriff, a pocketknife, and the Stickney brothers ========
    if T('only') - 0.3 <= t < T('President') + 0.2:
        a = clamp((t - T('only') + 0.3) / 0.4) * clamp((T('President') + 0.2 - t) / 0.4); m = man() * 1.25; tp = P(cam, *TOLEDO)
        late.append(lambda a=a: pill(img, (W / 2, 330), 'The ONLY injury of the war', accent=(220, 40, 50), size=44, sc=pop(t, T('only') - 0.2) * a))
        if t >= T('sheriff') - 0.3:
            sx, sy = tp[0] - 0.9 * m, tp[1] + 0.6 * m
            put('sheriff_ow', sx, sy, m * a * eout((t - T('sheriff') + 0.3) / 0.35), t, fps=20, top=True)
            late.append(lambda sx=sx, sy=sy, a=a: pill(img, (sx, sy + 55), 'Deputy sheriff', accent=(120, 80, 40), size=34, sc=pop(t, T('sheriff') - 0.2) * a))
            late.append(lambda sx=sx, sy=sy: say(img, 'ow', 'Ow!', (sx + 20, sy - m * 2.1), t, T('pocketknife') - 0.1, T('Two', 4) - 0.1, tail='left', size=60))
            if t >= T('pocketknife') - 0.2: late.append(lambda a=a: pill(img, (W / 2, 450), 'a small pocketknife cut', accent=(120, 80, 40), size=40, sc=pop(t, T('pocketknife') - 0.2) * a))
        if t >= T('Two', 4) - 0.3:
            bx, by = tp[0] + 0.9 * m, tp[1] + 0.6 * m
            put('brother', bx, by, m * a * eout((t - T('Two', 4) + 0.3) / 0.35), t, top=True)
            late.append(lambda bx=bx, by=by, a=a: pill(img, (bx, by + 55), 'Two Stickney', accent=(240, 170, 0), size=40, sc=pop(t, T('Two', 4) - 0.2) * a))
        if t >= T('One') - 0.4:
            bx2, by2 = tp[0] + 2.1 * m, tp[1] + 0.25 * m
            put('brother', bx2, by2, m * a * eout((t - T('One') + 0.4) / 0.35), t, phase=0.4, top=True)
            late.append(lambda bx2=bx2, by2=by2, a=a: pill(img, (bx2, by2 + 55), 'One Stickney', accent=(240, 170, 0), size=40, sc=pop(t, T('One') - 0.3) * a))
    # ======== PRESIDENT JACKSON sides with Ohio ========
    if T('President') - 0.3 <= t < T('Congress') + 0.3:
        a = clamp((t - T('President') + 0.3) / 0.5) * clamp((T('Congress') + 0.3 - t) / 0.4); dp = P(cam, *DCP)
        put('jackson', dp[0] - 60, dp[1], 175 * a * eout((t - T('Jackson') + 0.4) / 0.4), t, top=True)
        late.append(lambda dp=dp, a=a: pill(img, (dp[0], dp[1] + 60), 'President Andrew Jackson', accent=(40, 90, 200), size=38, sc=pop(t, T('Jackson') - 0.3) * a))
        oa = clamp((t - T('sided') + 0.1) / 0.4) * a
        highlight(c, gl, cam, OH, RED, oa); fill(c, cam, STRIP, RED, 0.45 * oa)
        if oa > 0:
            o_ = P(cam, -82.7, 40.3); tp = P(cam, *TOLEDO); route(c, gl, [(dp[0] - 40, dp[1] - 120), o_], ease((t - T('sided') + 0.1) / 0.8))
            late.append(lambda o_=o_, a=a: pill(img, (o_[0], o_[1] - 60), 'Sides with OHIO', accent=(220, 40, 50), size=44, sc=pop(t, T('sided') - 0.1) * a))
        if t >= T('vote') - 0.3:
            o_ = P(cam, -82.7, 40.3); late.append(lambda o_=o_, a=a: pill(img, (o_[0], o_[1] + 40), 'Ohio: a STATE, it votes', accent=(220, 40, 50), size=36, sc=pop(t, T('vote') - 0.3) * a))
        if t >= T('territory') - 0.3:
            mm = P(cam, -84.7, 43.2); highlight(c, gl, cam, LP, (0.6, 0.6, 0.65), a * 0.8)
            late.append(lambda mm=mm, a=a: pill(img, (mm[0], mm[1]), 'Michigan: a territory, no vote', accent=(110, 110, 120), size=34, sc=pop(t, T('territory') - 0.3) * a))
    # ======== THE DEAL ========
    if T('Congress') - 0.3 <= t < T('Everyone') + 0.3:
        a = clamp((t - T('Congress') + 0.3) / 0.5) * clamp((T('Everyone') + 0.3 - t) / 0.4)
        late.append(lambda a=a: pill(img, (W / 2, 330), "Congress's deal", accent=(40, 90, 200), size=48, sc=pop(t, T('Congress') - 0.2) * a * clamp((T('said', 2) - 0.2 - t) / 0.3)))
        ta = clamp((t - T('Give') + 0.2) / 0.4) * a
        highlight(c, gl, cam, OH, RED, ta * 0.7); fill(c, cam, STRIP, RED, 0.55 * ta)
        if ta > 0: tp = P(cam, *TOLEDO); late.append(lambda tp=tp, ta=ta: pill(img, (tp[0] + 120, tp[1] + 60), 'Toledo goes to Ohio', accent=(220, 40, 50), size=36, sc=pop(t, T('Give') - 0.2) * a))
        sa = clamp((t - T('become') + 0.2) / 0.4) * a
        highlight(c, gl, cam, LP, BLUE, sa)
        if sa > 0: lp_ = P(cam, -84.7, 43.4); late.append(lambda lp_=lp_: pill(img, (lp_[0], lp_[1]), 'Michigan becomes a state', accent=(40, 90, 200), size=36, sc=pop(t, T('become') - 0.2) * a))
        ua = clamp((t - T('take') + 0.2) / 0.5) * a
        highlight(c, gl, cam, UP, (0.85, 0.92, 1.0), ua); snow(c, cam, t, ua)
        if ua > 0: up_ = P(cam, -87.3, 46.4); late.append(lambda up_=up_: pill(img, (up_[0], up_[1] - 40), '+ the Upper Peninsula (cold, empty)', accent=(90, 160, 220), size=34, sc=pop(t, T('take') - 0.2) * a))
        mp = P(cam, -84.6, 42.7)
        if t >= T('said', 2) - 0.4:
            put('mason', mp[0], mp[1], 120 * eout((t - T('said', 2) + 0.4) / 0.4) * a, t, top=True)
            late.append(lambda mp=mp: say(img, 'no2', 'No!', (mp[0] + 30, mp[1] - 250), t, T('said', 2) - 0.1, T('Then', 2) - 0.1, tail='left', size=62))
            late.append(lambda mp=mp: say(img, 'fine', '...Fine.', (mp[0] + 30, mp[1] - 250), t, T('Then', 2) - 0.1, T('1837') + 0.3, tail='left', size=56))
        if t >= T('1837') - 0.3:
            ttl(img, '1837', t, T('1837') - 0.2, T('Everyone') + 0.1, 130, y=470, col=(255, 214, 0))
            late.append(lambda a=a: pill(img, (W / 2, 590), 'Michigan: 26th state', accent=(40, 90, 200), size=42, sc=pop(t, T('1837')) * a))
    # ======== THE TWIST: copper and iron ========
    if T('Everyone') - 0.3 <= t < T('rivalry') + 0.3:
        a = clamp((t - T('Everyone') + 0.3) / 0.4) * clamp((T('rivalry') + 0.3 - t) / 0.4)
        highlight(c, gl, cam, UP, (0.95, 0.55, 0.2), a * clamp((t - T('But') + 0.2) / 0.5))
        if t < T('But') + 0.2:
            late.append(lambda a=a: pill(img, (W / 2, 330), 'Michigan lost?', accent=(110, 110, 120), size=52, sc=pop(t, T('Everyone') - 0.2) * a))
        cp = P(cam, *CALUMET)
        if t >= T('packed') - 0.4:
            put('mine', cp[0], cp[1], 100 * clamp(pxdeg(cam, *CALUMET) / 450, 0.15, 1.2) * a, t, fps=16, rise=eout((t - T('packed') + 0.4) / 0.7) * a)
        if t >= T('copper') - 0.2: late.append(lambda a=a: pill(img, (W / 2 - 170, 330), 'COPPER', accent=(210, 110, 40), size=58, sc=pop(t, T('copper') - 0.2) * a))
        if t >= T('iron') - 0.2: late.append(lambda a=a: pill(img, (W / 2 + 200, 330), 'IRON', accent=(110, 70, 60), size=58, sc=pop(t, T('iron') - 0.2) * a))
        if t >= T('decades') - 0.2: late.append(lambda a=a: pill(img, (W / 2, 450), '#1 in U.S. copper for ~40 years', accent=(210, 110, 40), size=40, sc=pop(t, T('decades') - 0.2) * a))
    # ======== ENDING: the rivalry ========
    if t >= T('war', 2) - 0.3:
        a = clamp((t - T('war', 2) + 0.3) / 0.5)
        highlight(c, gl, cam, LP, BLUE, a * 0.8); highlight(c, gl, cam, OH, RED, a * 0.8)
        if t < T('rivalry'): late.append(lambda a=a: pill(img, (W / 2, 330), 'The war ended...', accent=(110, 110, 120), size=48, sc=pop(t, T('war', 2) - 0.2) * a))
        if t >= T('rivalry') - 0.2:
            A_, B_ = P(cam, *ANNARBOR), P(cam, *COLUMBUS); u = ((t - T('rivalry')) / 1.3) % 2.0; u = u if u < 1 else 2 - u
            fx, fy = arc_pt(A_, B_, ease(u), 260); put('football', fx, fy + 150, 120 * a, t, top=True)
            late.append(lambda A_=A_: pill(img, (A_[0] - 90, A_[1] + 40), 'Michigan', accent=(40, 90, 200), size=44, sc=pop(t, T('Michigan', 7) - 0.2) if t >= T('Michigan', 7) - 0.2 else 0))
            late.append(lambda B_=B_: pill(img, (B_[0] + 60, B_[1] + 40), 'Ohio State', accent=(220, 40, 50), size=44, sc=pop(t, T('Ohio', 5) - 0.2) if t >= T('Ohio', 5) - 0.2 else 0))
            late.append(lambda a=a: pill(img, (W / 2, 330), '...the rivalry? Never.', accent=(240, 170, 0), size=48, sc=pop(t, T('rivalry') - 0.2) * a))
    # ---- composite ----
    if not DRY[0]:
        g = TO._pil(gs).filter(ImageFilter.GaussianBlur(10)); img.alpha_composite(g); img.alpha_composite(TO._pil(s))
    for _, fn in sorted(DRAW, key=lambda z: z[0]):
        fn(Image.new('RGBA', (W, H)) if DRY[0] else img)
    for fn in late: fn()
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
