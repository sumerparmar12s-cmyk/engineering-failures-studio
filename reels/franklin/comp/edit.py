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
from shapely.geometry import box as _box
# ---------------- places & shapes ----------------
S_ = lambda *ns: unary_union([STATES[n] for n in ns]).buffer(0)
ORIG13 = [('New Hampshire',), ('Massachusetts', 'Maine'), ('Rhode Island',), ('Connecticut',), ('New York',), ('New Jersey',), ('Pennsylvania',), ('Delaware',),
          ('Maryland',), ('Virginia', 'West Virginia', 'Kentucky'), ('North Carolina', 'Tennessee'), ('South Carolina',), ('Georgia',)]   # 1784 shapes (Maine in MA, KY/WV in VA, TN in NC)
ORIG = [S_(*g) for g in ORIG13]
TN = STATES['Tennessee'].buffer(0); NC = STATES['North Carolina'].buffer(0)
FRANK = TN.intersection(_box(-84.25, 34.9, -81.6, 36.75)).buffer(0)
NC84 = unary_union([NC, TN]).buffer(0)
_seam = FRANK.boundary.intersection(NC.buffer(0.03))
SEAM = max((g for g in (_seam.geoms if hasattr(_seam, 'geoms') else [_seam]) if g.geom_type == 'LineString'), key=lambda g: g.length)
SEAM = list(zip(*SEAM.simplify(0.01).xy))
JONES, GREENE, MORG, PHILA, NYC, KNOX = (-82.47, 36.29), (-82.83, 36.16), (-81.68, 35.75), (-75.16, 39.95), (-74.0, 40.71), (-83.92, 35.96)
BLUE, RED, GOLD, GREEN, GREY = (0.25, 0.55, 1.0), (0.95, 0.25, 0.2), (1.0, 0.8, 0.1), (0.25, 0.8, 0.35), (0.6, 0.6, 0.65)
ACC_R, ACC_B, ACC_G, ACC_Y, ACC_K = (220, 40, 50), (40, 90, 200), (40, 160, 70), (240, 170, 0), (110, 110, 120)
# ---------------- camera ----------------
CLOSE_J = Cm(-82.47, 36.24, 3.2, 42)
KEYS = [(0.0, Cm(-78.6, 36.9, 40, 30)), (T('fourteenth') - 0.4, Cm(-78.9, 36.7, 38, 30)), (T('governor') + 0.1, Cm(-82.95, 36.05, 9, 34)), (T('vanished') + 0.2, Cm(-82.95, 36.05, 8.6, 34)),
        (T('State') - 0.2, Cm(-82.4, 36.0, 8, 36)), (T('Settlers') + 0.4, Cm(-82.47, 36.22, 3.4, 42)), (T('broke') - 0.1, Cm(-82.47, 36.2, 3.6, 42)),
        (T('made', 2) + 0.2, Cm(-82.4, 35.95, 9, 34)), (T('named') + 0.1, Cm(-82.4, 35.95, 9.5, 34)), (T('alive') + 0.1, Cm(-78.8, 37.7, 25, 34)), (T('No') + 0.6, Cm(-78.8, 37.7, 24.5, 34)),
        (T('coins') + 0.3, Cm(-82.47, 36.24, 3.3, 42)), (T('Then', 2) - 0.2, CLOSE_J), (T('in', 3) + 0.4, Cm(-77.7, 37.9, 25, 34)), (T('close') + 0.4, Cm(-77.7, 37.9, 24.5, 34)),
        (T('let', 2) + 0.2, Cm(-82.0, 35.9, 11, 34)), (T('land') + 0.3, Cm(-82.47, 36.33, 3.0, 42)), (T('collectors') + 0.6, Cm(-82.47, 36.33, 2.9, 42)),
        (T('North', 3) + 0.3, Cm(-82.05, 35.98, 5.6, 40)), (T('jail') + 0.4, Cm(-82.0, 35.95, 5.3, 40)), (T('1789') + 0.3, Cm(-82.95, 36.0, 10, 34)), (T('map') + 0.4, Cm(-82.95, 36.0, 10.5, 34)),
        (T('Tennessee') + 0.2, Cm(-86.0, 35.75, 23, 32)), (T('governor', 3) + 0.4, Cm(-84.6, 35.85, 15, 33)), (END, Cm(-84.6, 35.85, 14.5, 33))]
def cam_at(t):
    for (t0, a), (t1, b) in zip(KEYS, KEYS[1:]):
        if t < t1: return a.lerp(b, ease((t - t0) / max(0.01, t1 - t0)))
    return KEYS[-1][1]
def fill(c, cam, geom, col, a):
    if a <= 0.01: return
    c.new_path(); ring_path(c, cam, geom); c.set_source_rgba(*col, a * clamp(cam.dist / 9, 0.35, 1)); c.fill()
def outline(c, cam, geom, col, a, lw=4, dash=None):
    if a <= 0.01: return
    c.new_path(); ring_path(c, cam, geom); c.set_source_rgba(*col, a); c.set_line_width(lw); c.set_dash(dash or []); c.stroke(); c.set_dash([])
def geo_route(c, gl, cam, pts, k, dash=True):
    return route(c, gl, [P(cam, *p) for p in pts], k, dash)
def arcpts(a, b, h=0.25, n=24):
    out = []
    for i in range(n + 1):
        u = i / n; out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u + h * 4 * u * (1 - u) * math.hypot(b[0] - a[0], b[1] - a[1])))
    return out
def letter(c, x, y, s=1.0, rot=0.0):
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(s, s)
    c.rectangle(-34, -23, 68, 46); c.set_source_rgb(0.97, 0.94, 0.84); c.fill_preserve(); c.set_source_rgb(0.15, 0.12, 0.1); c.set_line_width(3); c.stroke()
    c.move_to(-34, -23); c.line_to(0, 4); c.line_to(34, -23); c.stroke(); c.arc(0, 4, 7, 0, 6.3); c.set_source_rgb(0.75, 0.1, 0.1); c.fill(); c.restore()
def coin_no(img, x, y, sc):
    if sc <= 0.02: return
    def mk():
        im = Image.new('RGBA', (220, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.ellipse([20, 20, 200, 200], fill=(240, 190, 40), outline=(20, 20, 20), width=8); d.ellipse([45, 45, 175, 175], outline=(170, 120, 20), width=5)
        d.text((110, 112), '$', font=F('ExtraBold', 90), fill=(150, 100, 10), anchor='mm')
        d.ellipse([8, 8, 212, 212], outline=(220, 30, 40), width=16); d.line([40, 180, 180, 40], fill=(220, 30, 40), width=16)
        return TO.sticker(im, ow=3)
    paste(img, art('coin', mk), x, y, sc)
def board(img, t, cx, cy, sc):
    """Congress vote board: 13 states, 7 light up YES, 2 more needed"""
    if sc <= 0.02: return
    k = int(clamp((t - T('Seven') + 0.1) / 0.7) * 7 + 0.001); need = t >= T('needed') - 0.2
    def mk():
        im = Image.new('RGBA', (900, 330), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, 899, 329], 26, fill=(250, 246, 234, 250), outline=(30, 30, 34, 255), width=5); d.rounded_rectangle([0, 0, 899, 22], 12, fill=(40, 90, 200, 255))
        d.text((450, 70), 'Admit Franklin?', font=F('play', 52), fill=(20, 20, 24), anchor='mm')
        for i in range(13):
            x = 60 + i * 61; y = 140; col = (60, 170, 80) if i < k else (210, 205, 195)
            d.rounded_rectangle([x, y, x + 50, y + 70], 9, fill=col, outline=(40, 40, 40), width=3)
            if i < k: d.text((x + 25, y + 36), '✓' if False else 'Y', font=F('ExtraBold', 36), fill=(255, 255, 255), anchor='mm')
            if need and 7 <= i < 9: d.rounded_rectangle([x - 6, y - 6, x + 56, y + 76], 12, outline=(230, 40, 40), width=6)
        d.text((450, 270), f'YES: {k} of 13' + ('      NEEDED: 9' if need else ''), font=F('ExtraBold', 44), fill=(20, 20, 24), anchor='mm')
        return TO.sticker(im, ow=3)
    paste(img, art(('board', k, need), mk), cx, cy, sc)
def strike(img, x, y, w, k):
    if k <= 0: return
    d = ImageDraw.Draw(img); d.line([x - w / 2, y + 8, x - w / 2 + w * k, y - 8], fill=(225, 30, 40, 255), width=12)
def dust(c, cam, t, t0, a):
    """Franklin dissolving into floating gold specks"""
    if t < t0 or a <= 0: return
    rng = np.random.RandomState(7); x0, y0, x1, y1 = FRANK.bounds; u = t - t0
    for i in range(160):
        lon = x0 + rng.rand() * (x1 - x0); lat = y0 + rng.rand() * (y1 - y0)
        x, y = P(cam, lon, lat); sp = 60 + 140 * rng.rand(); dl = rng.rand() * 1.2
        v = max(0, u - dl); al = clamp(1 - v / 1.8) * clamp(v / 0.15) * a
        if al <= 0: continue
        c.new_path(); c.arc(x + 25 * math.sin(v * 3 + i), y - sp * v, 3 + 3 * rng.rand(), 0, 6.3); c.set_source_rgba(1, 0.85, 0.2, al); c.fill()
# ---------------- frame ----------------
def frame(t):
    SLOTS.clear(); OCC.clear(); DRAW.clear(); cam = cam_at(t)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255)) if DRY[0] else NM.render(cam, W, H).convert('RGBA')
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    gs = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); gl = cairo.Context(gs); gl.set_line_cap(cairo.LINE_CAP_ROUND); gl.set_line_join(cairo.LINE_JOIN_ROUND)
    late = []
    ttl = lambda *q, **kw: late.append(lambda: title(*q, **kw))
    S = pxdeg(cam, *JONES); man = lambda: clamp(S / 300 * 52, 14, 190)
    # ======== HOOK: count to 13... then a 14th ========
    if t < T('This') + 0.3:
        fa = clamp((T('fourteenth') - t) / 0.4) * 0.6 + 0.4 if t < T('vanished') else 0.4 * clamp((T('This') - t) / 0.4)
        for i, g in enumerate(ORIG):
            t0 = 0.12 + i * 0.13; k = clamp((t - t0) / 0.2)
            if k > 0: highlight(c, gl, cam, g, BLUE, k * fa * (0.75 if i == 10 else 1.0))
        cnt = min(13, int(clamp((t - 0.12) / (13 * 0.13)) * 13 + (1 if t >= 0.12 else 0)))
        if cnt and t < T('fourteenth') - 0.1:
            late.append(lambda cnt=cnt: pill(img, (W / 2, 330), f'{cnt} STATE' + ('S' if cnt > 1 else ''), accent=ACC_B, size=64, sc=pop(t, 0.1)))
        if t >= T('1784') - 0.2 and t < T('fourteenth') - 0.1:
            late.append(lambda: pill(img, (W / 2, 460), '1784', accent=ACC_Y, size=50, sc=pop(t, T('1784') - 0.2)))
        if T('fourteenth') - 0.3 <= t:
            va = 1 - clamp((t - T('vanished') - 0.1) / 0.35); k = clamp((t - T('fourteenth') + 0.3) / 0.35) * va
            g_ = 0.32 + 0.14 * math.sin(t * 7); fill(c, cam, FRANK, GOLD, g_ * k); highlight(c, gl, cam, FRANK, GOLD, k)
            if t >= T('vanished') - 0.05:
                fl = clamp(1 - abs(t - T('vanished') - 0.15) / 0.2); fill(c, cam, FRANK, (1, 1, 1), 0.8 * fl)
            dust(c, cam, t, T('vanished') + 0.05, 1.0)
            fp = P(cam, -83.0, 36.55)
            late.append(lambda fp=fp, va=va: pill(img, (W / 2, 330), '#14 ?', accent=ACC_Y, size=80, sc=pop(t, T('fourteenth') - 0.2) * va))
            if t >= T('governor') - 0.3:
                gp = P(cam, -82.35, 36.1); put('sevier_wave', gp[0], gp[1], 150 * va * eout((t - T('governor') + 0.3) / 0.35), t, top=True)
                late.append(lambda gp=gp, va=va: pill(img, (gp[0] - 250, gp[1] - 200), 'a governor', accent=ACC_B, size=42, sc=pop(t, T('governor') - 0.2) * va))
            if t >= T('laws') - 0.3:
                late.append(lambda va=va: pill(img, (W / 2 - 220, 470), 'its own laws', accent=ACC_K, size=42, sc=pop(t, T('laws') - 0.2) * va))
            if t >= T('money') - 0.2:
                hp = P(cam, -83.2, 35.75); put('hides', hp[0], hp[1], 150 * va * eout((t - T('money') + 0.2) / 0.35), t, top=True)
                late.append(lambda hp=hp, va=va: pill(img, (hp[0], hp[1] + 60), 'money = animal skins', accent=(150, 95, 45), size=40, sc=pop(t, T('skins') - 0.25) * va))
            if t >= T('vanished') - 0.1:
                late.append(lambda: pill(img, (W / 2, 470), '...GONE', accent=ACC_K, size=64, sc=pop(t, T('vanished')) * clamp((T('This') - t) / 0.3)))
    # ======== THE STATE OF FRANKLIN ========
    if T('This') - 0.2 <= t < T('named') + 0.6:
        a = clamp((t - T('This') + 0.2) / 0.5) * clamp((T('named') + 0.6 - t) / 0.5)
        na = a * clamp((t - T('This') - 0.3) / 0.6) * clamp((T('Settlers') + 0.3 - t) / 0.4) + a * clamp((t - T('North') + 0.2) / 0.4) * clamp((T('So') - t) / 0.4)
        fill(c, cam, NC84, RED, 0.22 * na); outline(c, cam, NC84, (1, 0.5, 0.45), na * 0.9, 3)
        fill(c, cam, FRANK, GOLD, (0.3 + 0.06 * math.sin(t * 5)) * a); highlight(c, gl, cam, FRANK, GOLD, a)
        if t < T('Settlers') + 0.2:
            fp = P(cam, -82.9, 36.3); late.append(lambda fp=fp, a=a: pill(img, (fp[0], fp[1] - 90), 'State of Franklin', accent=ACC_Y, size=50, sc=pop(t, T('Franklin') - 0.3) * a * clamp((T('Settlers') + 0.2 - t) / 0.3)))
            np_ = P(cam, -79.6, 35.6); late.append(lambda np_=np_: pill(img, (np_[0], np_[1]), 'North Carolina', accent=ACC_R, size=40, sc=pop(t, T('This') + 0.3) * na))
        if T('Settlers') - 0.4 <= t < T('broke') + 0.3:
            sa = clamp((t - T('Settlers') + 0.4) / 0.4) * clamp((T('broke') + 0.3 - t) / 0.4); m = man() * 1.15; u = (t - T('Settlers')) * 0.03
            jp = P(cam, *JONES); pin(c, jp[0], jp[1], pop(t, T('Settlers') - 0.2) * sa)
            late.append(lambda jp=jp, sa=sa: pill(img, (jp[0] + 150, jp[1] + 50), 'Jonesborough', accent=ACC_R, size=36, sc=pop(t, T('Settlers') - 0.1) * sa))
            for i in range(4):
                p_ = P(cam, -82.78 + u + (i % 2) * 0.09 + (i // 2) * 0.05, 36.42 - u * 0.6 - (i // 2) * 0.07 + (i % 2) * 0.02)
                put('settler_walk', p_[0], p_[1], m * sa, t, phase=i * 0.21)
            if t >= T('forgotten') - 0.3:
                late.append(lambda sa=sa: pill(img, (W / 2, 330), '"North Carolina forgot us!"', accent=ACC_R, size=44, sc=pop(t, T('forgotten') - 0.3) * sa))
        if t >= T('broke') - 0.2:
            k = ease((t - T('broke') + 0.2) / 0.9); geo_route(c, gl, cam, SEAM, k)
            if t >= T('away') - 0.1: late.append(lambda a=a: pill(img, (W / 2, 330), 'BROKE AWAY', accent=ACC_R, size=58, sc=pop(t, T('away') - 0.1) * a))
        if t >= T('made', 2) - 0.3:
            ca = a * eout((t - T('made', 2) + 0.3) / 0.35); cp = P(cam, -82.9, 36.25)
            put('settler_cheer', cp[0] - 70, cp[1], 135 * ca, t, top=True); put('friend_cheer', cp[0] + 70, cp[1] + 20, 135 * ca, t, phase=0.3, top=True)
            late.append(lambda a=a: pill(img, (W / 2, 450), 'A NEW STATE!', accent=ACC_Y, size=58, sc=pop(t, T('state', 2) - 0.2) * a))
    # ======== BENJAMIN FRANKLIN: "too little acquainted" ========
    if T('named') - 0.2 <= t < T('There') + 0.4:
        a = clamp((t - T('named') + 0.2) / 0.5) * clamp((T('There') + 0.4 - t) / 0.4)
        fill(c, cam, FRANK, GOLD, 0.35 * a); highlight(c, gl, cam, FRANK, GOLD, a * 0.7)
        pp, jp = P(cam, *PHILA), P(cam, *JONES)
        if t >= T('famous') - 0.4:
            put('franklin_no', pp[0], pp[1], 190 * a * eout((t - T('famous') + 0.4) / 0.4), t, top=True)
            late.append(lambda pp=pp, a=a: pill(img, (pp[0] - 40, pp[1] + 60), 'Benjamin Franklin', accent=ACC_Y, size=40, sc=pop(t, T('Benjamin') - 0.3) * a))
            if t < T('Benjamin') + 0.3: late.append(lambda a=a: pill(img, (W / 2, 330), 'the most famous American alive', accent=ACC_K, size=40, sc=pop(t, T('famous') - 0.2) * a))
            late.append(lambda pp=pp: pill(img, (pp[0] + 10, pp[1] + 130), 'Philadelphia', accent=ACC_K, size=32, sc=pop(t, T('Benjamin')) * a))
        if t >= T('asked') - 0.4:
            put('sevier_letter', jp[0], jp[1], 170 * a * eout((t - T('asked') + 0.4) / 0.4), t, top=True)
            late.append(lambda jp=jp, a=a: pill(img, (jp[0], jp[1] + 60), 'Gov. John Sevier', accent=ACC_B, size=36, sc=pop(t, T('asked') - 0.3) * a))
            pts = [P(cam, *q) for q in arcpts((JONES[0] + 0.5, JONES[1] + 0.6), (PHILA[0] - 0.7, PHILA[1] - 0.2), 0.18)]
            k = ease((t - T('asked') - 0.1) / 1.4); e = route(c, gl, pts, k)
            if e and k < 1: letter(c, e[0], e[1], 1.1, -0.2)
        late.append(lambda jp=jp: say(img, 'dear', 'Dear Mr. Franklin,\nwill you support us?', (jp[0] + 30, jp[1] - 330), t, T('Dear') - 0.1, T('I') - 0.05, tail='left', size=42))
        late.append(lambda pp=pp: say(img, 'acq', 'I am too little\nacquainted with\nthe circumstances.', (pp[0] - 40, pp[1] - 360), t, T('I') - 0.05, T('Translation') - 0.05, tail='right', size=42))
        if t >= T('Translation') - 0.2:
            late.append(lambda a=a: pill(img, (W / 2, 330), 'Translation:', accent=ACC_K, size=48, sc=pop(t, T('Translation') - 0.2) * a))
            if t >= T('No') - 0.15: late.append(lambda a=a: pill(img, (W / 2, 460), 'NO THANKS.', accent=ACC_R, size=80, sc=pop(t, T('No') - 0.15) * a))
    # ======== NO COINS: corn, tobacco, brandy, skins ========
    if T('There') - 0.3 <= t < T('Then', 2) + 0.4:
        a = clamp((t - T('There') + 0.3) / 0.4) * clamp((T('Then', 2) + 0.4 - t) / 0.4); m = man()
        if t < T('So', 2) + 0.4:
            late.append(lambda a=a: coin_no(img, W / 2, 560, pop(t, T('no', 2) - 0.2) * a * clamp((T('So', 2) + 0.4 - t) / 0.3)))
            late.append(lambda a=a: pill(img, (W / 2, 330), 'Almost no coins', accent=ACC_R, size=50, sc=pop(t, T('almost') - 0.2) * a * clamp((T('So', 2) + 0.4 - t) / 0.3)))
        ga = a * clamp((T('governor', 2) + 0.3 - t) / 0.4)
        GOODS = [('corn', T('corn'), 'Corn', -0.36, -0.02), ('tobacco', T('tobacco'), 'Tobacco', -0.12, -0.02), ('jug', T('apple'), 'Apple brandy', 0.12, -0.02), ('hides', T('skins', 2), 'Animal skins', 0.36, -0.02)]
        for nm, t0, lab, dx, dy in GOODS:
            if t >= t0 - 0.25:
                q = P(cam, JONES[0] + dx, JONES[1] + dy); k = eout((t - t0 + 0.25) / 0.35) * (ga if nm != 'hides' else a)
                if nm == 'hides' and t > T('governor', 2): q = (q[0] + (P(cam, JONES[0] + 0.1, JONES[1] - 0.06)[0] - q[0]) * ease((t - T('deer') + 0.3) / 0.5), q[1] + (P(cam, JONES[0] + 0.1, JONES[1] - 0.06)[1] - q[1]) * ease((t - T('deer') + 0.3) / 0.5))
                put(nm, q[0], q[1], m * 1.25 * k, t)
                if nm != 'hides' or t < T('governor', 2): late.append(lambda q=q, lab=lab, t0=t0, ga=ga: pill(img, (q[0], q[1] + 50), lab, accent=(150, 95, 45), size=36, sc=pop(t, t0 - 0.2) * ga))
        if t >= T('counted') - 0.2 and t < T('governor', 2) + 0.3:
            late.append(lambda ga=ga: pill(img, (W / 2, 330), '= MONEY', accent=ACC_G, size=64, sc=pop(t, T('counted') - 0.2) * ga))
        if t >= T('governor', 2) - 0.3:
            sp = P(cam, JONES[0] - 0.1, JONES[1] - 0.02); put('sevier_wave', sp[0], sp[1], m * 1.25 * a * eout((t - T('governor', 2) + 0.3) / 0.35), t, top=True)
            late.append(lambda sp=sp, a=a: pill(img, (sp[0], sp[1] + 55), 'Gov. John Sevier', accent=ACC_B, size=38, sc=pop(t, T('John') - 0.2) * a))
            if t >= T('paid') - 0.3: late.append(lambda a=a: pill(img, (W / 2, 330), 'Paid in DEER HIDES', accent=(150, 95, 45), size=52, sc=pop(t, T('deer') - 0.3) * a))
    # ======== CONGRESS: 7 yes, 9 needed ========
    if T('Then', 2) - 0.3 <= t < T('And', 5) + 0.4:
        a = clamp((t - T('Then', 2) + 0.3) / 0.4) * clamp((T('And', 5) + 0.4 - t) / 0.4)
        fill(c, cam, FRANK, GOLD, 0.35 * a); highlight(c, gl, cam, FRANK, GOLD, a * 0.7)
        yp = P(cam, *NYC); pts = [P(cam, *q) for q in arcpts((JONES[0] + 0.4, JONES[1] + 0.5), NYC, 0.15)]
        if t >= T('Congress') - 0.2:
            route(c, gl, pts, ease((t - T('Congress') + 0.2) / 1.0)); pulse(c, yp[0], yp[1], t)
            late.append(lambda yp=yp, a=a: pill(img, (yp[0] - 60, yp[1] + 60), 'Congress (New York)', accent=ACC_B, size=36, sc=pop(t, T('Congress')) * a))
        if t >= T('Seven') - 0.4:
            late.append(lambda a=a: board(img, t, W / 2, 520, pop(t, T('Seven') - 0.4) * a))
        if t >= T('close') - 0.2: late.append(lambda a=a: pill(img, (W / 2, 330), 'SO CLOSE', accent=ACC_R, size=64, sc=pop(t, T('close') - 0.2) * a))
    # ======== NORTH CAROLINA NEVER LET GO: two of everything ========
    if T('And', 5) - 0.3 <= t < T('In', 4) + 0.3:
        a = clamp((t - T('And', 5) + 0.3) / 0.4) * clamp((T('In', 4) + 0.3 - t) / 0.4)
        fa = a * clamp((T('land') + 0.5 - t) / 0.4); grab = ease((t - T('North', 2)) / 1.2)
        fill(c, cam, FRANK, GOLD, 0.35 * fa); highlight(c, gl, cam, FRANK, GOLD, fa * 0.7 * (1 - 0.5 * grab))
        fill(c, cam, NC84, RED, 0.3 * grab * fa); outline(c, cam, NC84, (1, 0.45, 0.4), grab * fa, 5)
        if t < T('land') + 0.3: late.append(lambda fa=fa: pill(img, (W / 2, 330), 'North Carolina: "Still OURS."', accent=ACC_R, size=44, sc=pop(t, T('never') - 0.2) * fa))
        if t >= T('Soon') - 0.2:
            ba = a * clamp((t - T('Soon') + 0.2) / 0.4); m = man() * 1.1; jp = P(cam, *JONES)
            cb = P(cam, JONES[0], JONES[1] + 0.07); put('cabin', cb[0], cb[1], m * 0.7 * ba, t)
            sp_ = P(cam, JONES[0], JONES[1] - 0.06); put('settler_shrug', sp_[0], sp_[1], m * ba, t, top=True)
            u = ease((t - T('Soon')) / 3.2)
            l_ = P(cam, JONES[0] - 0.5 + 0.28 * u, JONES[1] - 0.08); r_ = P(cam, JONES[0] + 0.5 - 0.28 * u, JONES[1] - 0.1)
            if t >= T('two') - 0.3:
                put('taxman_nc', l_[0], l_[1], m * ba * eout((t - T('two') + 0.3) / 0.3), t)
                put('taxman_fr', r_[0], r_[1], m * ba * eout((t - T('two') + 0.3) / 0.3), t, flip=True, phase=0.4)
                late.append(lambda l_=l_, ba=ba: pill(img, (l_[0], l_[1] + 50), 'N. Carolina', accent=ACC_R, size=34, sc=pop(t, T('two') - 0.1) * ba))
                late.append(lambda r_=r_, ba=ba: pill(img, (r_[0], r_[1] + 50), 'Franklin', accent=ACC_Y, size=34, sc=pop(t, T('two') - 0.1) * ba))
            for k_, (w_, lab) in enumerate((('two', '2 governments'), (('two', 2), '2 sets of courts'), (('two', 3), '2 tax collectors'))):
                t0 = T(*w_) if isinstance(w_, tuple) else T(w_)
                if t >= t0 - 0.2: late.append(lambda k_=k_, lab=lab, t0=t0, ba=ba: pill(img, (W / 2, 330 + 115 * k_), lab, accent=ACC_R if k_ != 1 else ACC_K, size=46, sc=pop(t, t0 - 0.2) * ba))
            late.append(lambda sp_=sp_, m=m: say(img, 'pay', 'Pay WHO?!', (sp_[0] + 30, sp_[1] - 1.7 * m), t, T('collectors') + 0.1, T('In', 4) + 0.1, tail='left', size=50))
    # ======== 1788: ARRESTED... AND BROKEN OUT ========
    if T('In', 4) - 0.3 <= t < T('But', 3) + 0.4:
        a = clamp((t - T('In', 4) + 0.3) / 0.4) * clamp((T('But', 3) + 0.4 - t) / 0.4); m = man() * 1.1
        ttl(img, '1788', t, T('1788') - 0.2, T('arrested') + 0.2, 140, y=300, col=(255, 214, 0))
        jp, mp = P(cam, *JONES), P(cam, *MORG)
        fill(c, cam, NC, RED, 0.18 * a); fill(c, cam, FRANK, GOLD, 0.25 * a)
        if t >= T('North', 3) - 0.2:
            pts = [P(cam, *q) for q in arcpts(JONES, MORG, -0.12)]; route(c, gl, pts, ease((t - T('North', 3) + 0.2) / 0.9))
            pin(c, *jp, a)
        if t >= T('arrested') - 0.4:
            put('jail', mp[0], mp[1], m * a, (t - T('broke', 2) + 0.1) if t >= T('broke', 2) - 0.1 else 0.0, once=True, rise=eout((t - T('arrested') + 0.4) / 0.5) * a)
            late.append(lambda mp=mp, a=a: pill(img, (mp[0] + 40, mp[1] + 70), 'Morganton, NC', accent=ACC_R, size=36, sc=pop(t, T('arrested') - 0.2) * a))
            if t < T('His') + 0.2: late.append(lambda a=a: pill(img, (W / 2, 450), 'ARRESTED', accent=ACC_R, size=60, sc=pop(t, T('arrested') - 0.1) * a))
        if t >= T('friends') - 0.3:
            fa = a * eout((t - T('friends') + 0.3) / 0.35)
            put('friend_cheer', mp[0] - 1.9 * m, mp[1] + 0.9 * m, m * fa, t); put('settler_cheer', mp[0] - 2.8 * m, mp[1] + 0.4 * m, m * fa, t, phase=0.4)
        if t >= T('broke', 2) + 0.35:
            u = (t - T('broke', 2) - 0.35); rp = (mp[0] - 1.2 * m + 1.7 * m * u, mp[1] + 0.3 * m + 0.9 * m * u)
            put('sevier_run', rp[0], rp[1], m * a, t, top=True)
            late.append(lambda a=a: pill(img, (W / 2, 450), 'BROKE HIM OUT!', accent=ACC_G, size=58, sc=pop(t, T('broke', 2) + 0.3) * a))
    # ======== 1789: WIPED OFF THE MAP ========
    if T('But', 3) - 0.3 <= t < T('twist') + 0.6:
        a = clamp((t - T('But', 3) + 0.3) / 0.4) * clamp((T('twist') + 0.6 - t) / 0.4)
        ttl(img, '1789', t, T('1789') - 0.2, T('Wiped') + 0.1, 140, y=300, col=(255, 214, 0))
        va = 1 - clamp((t - T('gone') + 0.1) / 0.6)
        fill(c, cam, FRANK, GOLD, (0.35 + 0.08 * math.sin(t * 8)) * a * va); highlight(c, gl, cam, FRANK, GOLD, a * va)
        dust(c, cam, t, T('gone') - 0.1, a)
        outline(c, cam, FRANK, (1, 0.85, 0.3), a * (1 - va) * 0.8, 3, [12, 10])
        fp = P(cam, -82.9, 36.25)
        if t >= T('Franklin', 4) - 0.3:
            late.append(lambda fp=fp, a=a: pill(img, (fp[0], fp[1] - 60), 'State of Franklin', accent=ACC_Y, size=46, sc=pop(t, T('Franklin', 4) - 0.3) * a))
            if t >= T('Wiped') - 0.1:
                late.append(lambda fp=fp, a=a: strike(img, SLOTS[-1][0] if SLOTS else fp[0], SLOTS[-1][1] if SLOTS else fp[1] - 60, SLOTS[-1][2] + 20 if SLOTS else 400, ease((t - T('Wiped') + 0.1) / 0.4) * a))
        if t >= T('gone') - 0.2 and t < T('Here\'s') + 0.1: late.append(lambda a=a: pill(img, (W / 2, 470), 'GONE.', accent=ACC_K, size=64, sc=pop(t, T('gone') - 0.2) * a))
        if t >= T('Here\'s') - 0.2: late.append(lambda: pill(img, (W / 2, 330), 'THE TWIST', accent=ACC_Y, size=72, sc=pop(t, T('Here\'s') - 0.2)))
    # ======== TWIST: Tennessee, and its first governor ========
    if t >= T('A', 3) - 0.3:
        a = clamp((t - T('A', 3) + 0.3) / 0.5)
        ka = clamp((t - T('became') + 0.2) / 0.5)
        fill(c, cam, TN, GREEN, (0.3 + 0.05 * math.sin(t * 4)) * ka); highlight(c, gl, cam, TN, GREEN, ka)
        outline(c, cam, FRANK, (1, 0.85, 0.3), a * 0.9, 3, [12, 10])
        if t < T('became') + 0.2:
            fp = P(cam, -82.9, 36.3); late.append(lambda fp=fp: pill(img, (fp[0], fp[1] - 50), 'old Franklin', accent=ACC_Y, size=34, sc=pop(t, T('A', 3) - 0.2) * clamp((T('became') + 0.2 - t) / 0.3)))
        if t >= T('became') - 0.2:
            ttl(img, '1796', t, T('became') - 0.2, T('governor', 3) - 0.1, 120, y=280, col=(255, 214, 0))
            tp = P(cam, -86.6, 35.8); late.append(lambda tp=tp: pill(img, (tp[0], tp[1]), 'TENNESSEE', accent=ACC_G, size=56, sc=pop(t, T('Tennessee') - 0.2)))
            if t < T('governor', 3) - 0.1: late.append(lambda: pill(img, (W / 2, 450), 'the 16th state', accent=ACC_G, size=44, sc=pop(t, T('Tennessee') + 0.2) * clamp((T('governor', 3) - 0.1 - t) / 0.3)))
        if t >= T('first') - 0.3:
            kp = P(cam, *KNOX); put('sevier_wave', kp[0], kp[1], 160 * eout((t - T('first') + 0.3) / 0.4), t, top=True)
            pulse(c, kp[0], kp[1], t, col=(0.2, 0.75, 0.3))
            if t < T('lost') - 0.2: late.append(lambda: pill(img, (W / 2, 330), '1st Governor of Tennessee', accent=ACC_G, size=48, sc=pop(t, T('first') - 0.2)))
            if t >= T('John', 2) - 0.2: late.append(lambda kp=kp: pill(img, (kp[0], kp[1] + 60), 'JOHN SEVIER', accent=ACC_B, size=46, sc=pop(t, T('John', 2) - 0.2)))
        if t >= T('lost') - 0.2:
            late.append(lambda: pill(img, (W / 2, 330), 'Lost a state...', accent=ACC_K, size=46, sc=pop(t, T('lost') - 0.2)))
            if t >= T('brand') - 0.3: late.append(lambda: pill(img, (W / 2, 450), '...got a NEW one!', accent=ACC_Y, size=52, sc=pop(t, T('brand') - 0.3)))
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
