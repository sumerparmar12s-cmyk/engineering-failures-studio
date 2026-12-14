"""The Lost State of Franklin (1784-1789) — natural satellite map (tilted 3D camera, slow glides), Blender 3D sprites.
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
PROP = (300, 300, 1.9, 0.55, 0, 32, 24)
META = {n: PEOPLE for n in ('settler_walk', 'sevier_wave', 'taxman_nc', 'taxman_fr')}
META.update({n: PEOPLE[:6] + (16,) for n in ('settler_cheer', 'friend_cheer')})
META.update({n: PEOPLE[:6] + (24,) for n in ('settler_shrug', 'sevier_letter', 'franklin_no')})
META.update({'sevier_run': PEOPLE[:6] + (14,), 'cabin': (560, 600, 5.2, 1.4, 0, 32, 1), 'jail': (560, 600, 5.2, 1.4, 0, 32, 24)})
META.update({n: PROP for n in ('corn', 'tobacco', 'jug', 'hides')})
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
    c.new_path(); ring_path(c, cam, geom); c.set_source_rgba(*col, 0.38 * a * clamp(cam.dist / 9, 0.35, 1)); c.fill_preserve(); c.set_source_rgba(1, 1, 1, 0.95 * a); c.set_line_width(4.5); c.stroke()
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
