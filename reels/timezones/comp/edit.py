"""The Day of Two Noons (1883 railroad time zones) — natural satellite map (tilted 3D camera, slow glides), Blender 3D sprites.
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
PEOPLE = (360, 480, 2.8, 1.15, 0, 40, 24)
META = {'man_noon': PEOPLE, 'man_argue': PEOPLE, 'traveler': PEOPLE, 'clock': (400, 640, 4.4, 2.0, 0, 8, 1), 'clockhead': (300, 300, 1.6, 0.7, 0, 8, 1),
        'depot': (1000, 720, 10.5, 1.6, 0, 22, 1), 'train': (1150, 620, 11.0, 1.5, 2.2, 28, 12), 'capitol': (900, 700, 8.5, 1.8, 0, 38, 1)}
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
# ---------------- places ----------------
CITY = {'Boston': (-71.06, 42.36), 'New York': (-74.0, 40.72), 'Philadelphia': (-75.16, 39.95), 'Washington': (-77.03, 38.9), 'Pittsburgh': (-80.0, 40.44),
        'Atlanta': (-84.39, 33.75), 'Cincinnati': (-84.51, 39.1), 'Chicago': (-87.63, 41.88), 'St. Louis': (-90.2, 38.63), 'New Orleans': (-90.07, 29.95),
        'Omaha': (-95.94, 41.26), 'Dallas': (-96.8, 32.78), 'Denver': (-104.99, 39.74), 'Salt Lake City': (-111.89, 40.76), 'San Francisco': (-122.42, 37.77)}
US48 = unary_union([g for n, g in STATES.items() if n not in ('Alaska', 'Hawaii')]).buffer(0)
ZONES = [('Eastern', -82.5, -60.0, (1.0, 0.55, 0.1), 0), ('Central', -97.5, -82.5, (0.25, 0.7, 1.0), 1), ('Mountain', -112.5, -97.5, (0.35, 0.85, 0.35), 2), ('Pacific', -130.0, -112.5, (0.8, 0.45, 1.0), 3)]
ZC = {'Eastern': (-77.5, 37.0), 'Central': (-90.0, 36.0), 'Mountain': (-106.0, 38.5), 'Pacific': (-120.0, 39.0)}
# ---------------- camera: slow glides between keys (smootherstep) ----------------
WIDE = Cm(-96.5, 38.5, 150, 28)
NY = Cm(-74.0, 40.72, 3.0, 40); DCC = Cm(-77.02, 38.89, 3.0, 40); PIT = Cm(-80.0, 40.44, 3.0, 40)
KEYS = [(0.0, Cm(-83.8, 41.0, 26, 34)), (T('right') + 0.2, Cm(-83.6, 40.9, 25, 34)), (T('every') - 0.2, Cm(-96, 38.5, 135, 28)), (T('west') + 0.6, Cm(-95.5, 38.5, 132, 28)),
        (T('Chicago') - 0.4, Cm(-88.6, 40.2, 60, 30)), (T('Omaha') + 0.6, Cm(-88.8, 40.2, 58, 30)), (T('railroad') - 0.2, Cm(-82.3, 40.3, 15, 34)),
        (T('stations') - 0.3, Cm(-82.0, 40.35, 14, 34)), (T('several') + 0.1, PIT), (T('whose') + 0.5, PIT), (T('zones') + 0.2, WIDE), (T('apart') + 0.6, WIDE),
        (T('1883', 2) + 0.4, NY), (T('Noons') + 0.6, NY), (T('law') + 0.1, DCC), (T('1918') + 1.2, DCC), (T('hour', 2) + 0.2, Cm(-98, 39.5, 62, 28)),
        (T('America') - 0.3, Cm(-98.5, 39.5, 60, 28)), (END, WIDE)]
def cam_at(t):
    for (t0, a), (t1, b) in zip(KEYS, KEYS[1:]):
        if t < t1: return a.lerp(b, ease((t - t0) / max(0.01, t1 - t0)))
    return KEYS[-1][1]
def P(cam, lon, lat): x, y, ok = cam.project(np.array([lon]), np.array([lat]), W, H); return float(np.clip(np.nan_to_num(x[0]), -20000, 20000)), float(np.clip(np.nan_to_num(y[0]), -20000, 20000))
def PJ(cam, lo, la):
    x, y, ok = cam.project(lo, la, W, H); return np.clip(np.nan_to_num(x), -20000, 20000), np.clip(np.nan_to_num(y), -20000, 20000), ok
def pxdeg(cam, lon, lat):
    a = P(cam, lon - 0.05, lat); b = P(cam, lon + 0.05, lat); return math.hypot(b[0] - a[0], b[1] - a[1]) / 0.1
def fade(t, t0, t1, d=0.35): return clamp((t - t0) / d) * clamp((t1 - t) / d)
def hm(minutes):   # minutes after midnight -> 'h:mm'
    m = int(round(minutes)) % 720; h = m // 60; return f'{12 if h == 0 else h}:{m % 60:02d}'
# ---------------- clock hands (2D, on top of the 3D clock faces) ----------------
HANDS = []
def hands(cx, cy, r, minutes, a=1.0):
    HANDS.append((cx, cy, r, minutes, a))
def draw_hands(c):
    for cx, cy, r, mins, a in HANDS:
        if a <= 0.02 or r < 4: continue
        ha = math.radians((mins / 60.0) * 30); ma = math.radians((mins % 60) * 6)
        for ang, L, w in ((ha, 0.52, 0.11), (ma, 0.8, 0.07)):
            ex, ey = cx + math.sin(ang) * r * L, cy - math.cos(ang) * r * L
            c.new_path(); c.move_to(cx - math.sin(ang) * r * 0.12, cy + math.cos(ang) * r * 0.12); c.line_to(ex, ey)
            c.set_source_rgba(0.05, 0.05, 0.07, a); c.set_line_width(max(2, w * r)); c.stroke()
        c.new_path(); c.arc(cx, cy, max(2, r * 0.08), 0, 6.3); c.set_source_rgba(0.85, 0.65, 0.25, a); c.fill()
def post_clock(x, y, S, minutes, rise=1.0, a=1.0, top=True):
    """3D street clock standing at screen (x, y), S = px per model unit"""
    put('clock', x, y, S * a, rise=rise, top=top)
    if rise > 0.9 and a > 0.05: hands(x, y - 3.15 * 0.99 * S * a, 0.5 * S * a, minutes)
    return x, y - 3.15 * 0.99 * S * a
def head_clock(x, y, S, minutes, a=1.0, top=True):
    put('clockhead', x, y, S * a, top=top)
    if a > 0.05: hands(x, y - 0.62 * 0.99 * S * a, 0.5 * S * a, minutes)
    return x, y - 0.62 * 0.99 * S * a
def sun_time(lon, sun_lon): return 720 + (lon - sun_lon) * 4.0      # local solar time (minutes) when the sun is over sun_lon
# ---------------- map graphics ----------------
def poly_path(c, cam, geom, tol=0.02):
    for p in (geom.geoms if hasattr(geom, 'geoms') else [geom]):
        if p.geom_type != 'Polygon' or p.area < 0.05: continue
        lo, la = np.array(p.simplify(tol).exterior.xy); x, y, ok = PJ(cam, lo, la)
        c.move_to(x[0], y[0]); [c.line_to(a, b) for a, b in zip(x[1:], y[1:])]; c.close_path()
def band(c, cam, lon0, lon1, col, a, clip=True):
    """vertical (meridian) strip lon0..lon1 filled on the map, clipped to the lower 48"""
    if a <= 0.01: return
    c.save()
    if clip: c.new_path(); poly_path(c, cam, US48); c.clip()
    la = np.linspace(22, 52, 24); xs1, ys1, _ = PJ(cam, np.full_like(la, lon0), la); xs2, ys2, _ = PJ(cam, np.full_like(la, lon1), la[::-1])
    c.new_path(); [c.line_to(x, y) for x, y in zip(np.r_[xs1, xs2], np.r_[ys1, ys2])]; c.close_path(); c.set_source_rgba(*col, a); c.fill(); c.restore()
def meridian(c, cam, lon, k, col=(1, 1, 1), a=1.0, dash=True):
    if k <= 0 or a <= 0.01: return
    la = np.linspace(24.5, 24.5 + 25 * k, 30); x, y, _ = PJ(cam, np.full_like(la, lon), la)
    for lw, cc, d in ((8, (0.05, 0.05, 0.08), False), (4, col, dash)):
        c.new_path(); [c.line_to(a_, b_) for a_, b_ in zip(x, y)]; c.set_source_rgba(*cc, a); c.set_line_width(lw); c.set_dash([18, 10] if d else []); c.stroke(); c.set_dash([])
def sunband(c, gl, cam, lon, a):
    """the line of noon: a warm glowing meridian strip with the sun above it"""
    if a <= 0.01: return
    for w, al in ((3.0, 0.10), (1.6, 0.14), (0.6, 0.2)): band(c, cam, lon - w, lon + w, (1, 0.85, 0.3), al * a)
    meridian(gl, cam, lon, 1.0, (1, 0.8, 0.2), 0.6 * a, dash=False)
def sun(c, gl, x, y, r, t, a):
    if a <= 0.01: return
    for i in range(12):
        ang = i / 12 * 2 * math.pi + t * 0.4; c.new_path(); c.move_to(x + math.cos(ang) * r * 1.25, y + math.sin(ang) * r * 1.25)
        c.line_to(x + math.cos(ang) * r * 1.65, y + math.sin(ang) * r * 1.65); c.set_source_rgba(1, 0.78, 0.1, a); c.set_line_width(r * 0.16); c.stroke()
    gl.new_path(); gl.arc(x, y, r * 1.6, 0, 6.3); gl.set_source_rgba(1, 0.8, 0.2, 0.55 * a); gl.fill()
    c.new_path(); c.arc(x, y, r, 0, 6.3); g = cairo.RadialGradient(x - r * 0.3, y - r * 0.3, r * 0.1, x, y, r); g.add_color_stop_rgba(0, 1, 0.98, 0.7, a); g.add_color_stop_rgba(1, 1, 0.7, 0.05, a)
    c.set_source(g); c.fill_preserve(); c.set_source_rgba(0.6, 0.35, 0.0, a); c.set_line_width(4); c.stroke()
def rails(c, cam, pts, a):
    if a <= 0.01: return
    xy = [P(cam, *p) for p in pts]
    for lw, col, d in ((11, (0.12, 0.1, 0.08, 0.9 * a), False), (5, (0.75, 0.72, 0.68, a), True)):
        c.new_path(); [c.line_to(*q) for q in xy]; c.set_source_rgba(*col); c.set_line_width(lw); c.set_dash([6, 9] if d else []); c.stroke(); c.set_dash([])
def along(pts, k):
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]; L = sum(seg) * clamp(k)
    for (a, b), s in zip(zip(pts, pts[1:]), seg):
        if L <= s: u = L / max(s, 1e-9); return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
        L -= s
    return pts[-1]
LINES = [[(-74.0, 40.72), (-75.16, 39.95), (-76.88, 40.27), (-78.4, 40.5), (-80.0, 40.44), (-81.7, 41.5), (-84.5, 41.6), (-87.63, 41.88)],
         [(-77.03, 38.9), (-78.9, 39.65), (-80.7, 39.9), (-82.99, 39.96), (-84.51, 39.1)],
         [(-80.0, 40.44), (-80.7, 41.1), (-81.69, 41.5), (-83.55, 41.65)]]
# ---------------- frame ----------------
def frame(t):
    SLOTS.clear(); OCC.clear(); DRAW.clear(); HANDS.clear(); cam = cam_at(t)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255)) if DRY[0] else NM.render(cam, W, H).convert('RGBA')
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    gs = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); gl = cairo.Context(gs); gl.set_line_cap(cairo.LINE_CAP_ROUND); gl.set_line_join(cairo.LINE_JOIN_ROUND)
    late = []
    ttl = lambda *q, **kw: late.append(lambda a=a: title(*q, **kw))
    a = 1.0
    # ======== HOOK: two men, two clocks, two different "noons" ========
    if t < T('every') + 0.3:
        a = clamp((T('every') + 0.3 - t) / 0.5)
        ch, pi = P(cam, *CITY['Chicago']), P(cam, *CITY['Pittsburgh']); S = 95
        sunband(c, gl, cam, CITY['Chicago'][0], a * 0.9)
        fc = post_clock(ch[0], ch[1], S, 720, a=a)
        put('man_noon', ch[0] + 120, ch[1] + 40, 120 * a, t, top=True)
        if t >= T('No') - 0.3:
            pa = a * eout((t - T('No') + 0.3) / 0.35); fp = post_clock(pi[0], pi[1], S, 751, rise=pa, a=1.0 if pa > 0.02 else 0)
            put('man_argue', pi[0] - 125, pi[1] + 40, 120 * a, t, top=True, rise=pa)
        late.append(lambda a=a: pill(img, (ch[0], ch[1] + 70), 'Chicago', accent=(40, 90, 200), size=36, sc=a))
        if t >= T('No') - 0.3: late.append(lambda a=a: pill(img, (pi[0], pi[1] + 70), 'Pittsburgh', accent=(40, 90, 200), size=36, sc=pop(t, T('No') - 0.3) * a))
        late.append(lambda a=a: say(img, 'noon', "It's exactly\nnoon.", (ch[0] + 140, ch[1] - 230), t, -0.5, T('No') - 0.05, tail='left', size=48))
        late.append(lambda a=a: say(img, '1231', "No! It's\n12:31!", (pi[0] - 140, pi[1] - 230), t, T('No') - 0.05, T('Both') + 0.1, tail='right', size=50))
        if T('Both') - 0.1 <= t < T('every'):
            late.append(lambda a=a: pill(img, (ch[0], ch[1] - 480), 'RIGHT', accent=(40, 170, 70), size=46, sc=pop(t, T('right') - 0.3) * a))
            late.append(lambda a=a: pill(img, (pi[0], pi[1] - 480), 'ALSO RIGHT', accent=(40, 170, 70), size=46, sc=pop(t, T('right') - 0.1) * a))
        ttl(img, 'Before 1883', t, T('Before') - 0.1, T('every') + 0.2, 110, y=250, col=(255, 214, 0))
    # ======== SUN TIME: every town reads noon from the sun ========
    if T('every') - 0.3 <= t < T('Chicago') - 0.2:
        a = fade(t, T('every') - 0.3, T('Chicago') - 0.2, 0.4)
        slon = -66 - 30 * ease((t - T('every')) / (T('west') + 0.6 - T('every')))
        sunband(c, gl, cam, slon, a)
        sx, sy = P(cam, slon, 49.5); sun(c, gl, sx, sy - 60, 46, t, a)
        towns = ['Boston', 'New York', 'Pittsburgh', 'Atlanta', 'Chicago', 'New Orleans', 'Omaha', 'Dallas', 'Denver', 'Salt Lake City', 'San Francisco']
        for i, nm in enumerate(towns):
            k = pop(t, T('town') - 0.2 + i * 0.12, 0.35); x_, y_ = P(cam, *CITY[nm])
            head_clock(x_, y_, 60 * k * a, sun_time(CITY[nm][0], slon), a=1.0 if k > 0.02 else 0)
            if abs(CITY[nm][0] - slon) < 1.2: pulse(c, x_, y_ + 8, t, (1, 0.8, 0.1))
        if T('highest') - 0.2 <= t: late.append(lambda a=a: pill(img, (sx, sy - 160), 'NOON = sun at its highest', accent=(240, 170, 0), size=38, sc=pop(t, T('highest') - 0.2) * a))
        if T('moves') - 0.2 <= t: late.append(lambda a=a: pill(img, (W / 2, 330), '<<  The sun moves west', accent=(240, 170, 0), size=42, sc=pop(t, T('moves') - 0.2) * a))
    # ======== CHICAGO 12:00 / PITTSBURGH 12:31 / OMAHA 11:27 ========
    if T('Chicago') - 0.6 <= t < T('railroad') + 0.2:
        a = fade(t, T('Chicago') - 0.6, T('railroad') + 0.2, 0.4)
        sunband(c, gl, cam, CITY['Chicago'][0], a)
        for nm, w, tm in (('Chicago', 'Chicago', 720), ('Pittsburgh', 'Pittsburgh', 751), ('Omaha', 'eleven', 687)):
            k = eout((t - T(w) + 0.5) / 0.4); x_, y_ = P(cam, *CITY[nm])
            post_clock(x_, y_, 58, tm, rise=k * a, a=1.0 if k > 0.02 else 0)
            if k > 0: late.append(lambda nm=nm, x_=x_, y_=y_, tm=tm, k=k, a=a: pill(img, (x_, y_ + 60), f'{nm}  {hm(tm)}', accent=(40, 90, 200), size=36, sc=k * a))
    # ======== RAILROADS: every line its own time ========
    if T('trains') - 0.4 <= t < T('My') + 0.2:
        a = fade(t, T('trains') - 0.4, T('several') + 0.3, 0.4)
        for li, ln in enumerate(LINES): rails(c, cam, ln, a * clamp((t - T('trains') + 0.3 - li * 0.25) / 0.5))
        for li, (ln, tm) in enumerate(zip(LINES, (751, 744, 739))):
            if t < T('railroad') - 0.3: continue
            k = ((t - T('railroad') + 0.3) * 0.07 + li * 0.25) % 1.0; x_, y_ = P(cam, *along(ln, k)); x2, y2 = P(cam, *along(ln, min(1, k + 0.02)))
            put('train', x_, y_, 40 * a, t, fps=20, flip=x2 > x_, top=True)
            if a > 0.05: head_clock(x_, y_ - 190, 60 * a, tm + li * 7)
        if T('own') - 0.2 <= t: late.append(lambda a=a: pill(img, (W / 2, 330), 'Every railroad, its own time', accent=(200, 60, 40), size=42, sc=pop(t, T('own') - 0.2) * a))
    # ======== STATION WITH SEVERAL CLOCKS + confused traveler ========
    if T('stations') - 0.2 <= t < T('So', 2) + 0.4:
        a = fade(t, T('stations') - 0.2, T('So', 2) + 0.4, 0.4); gx, gy = P(cam, *CITY['Pittsburgh']); S = 100 * clamp(pxdeg(cam, *CITY['Pittsburgh']) / 920, 0.05, 1.2)
        rise = eout((t - T('stations') + 0.2) / 0.7) * a; put('depot', gx, gy, S, rise=rise)
        el = math.radians(22)
        if t >= T('several') - 0.2:
            for i, (dx, tm, lab) in enumerate(((-2.6, 751, 'Pittsburgh'), (0.0, 770, 'Philadelphia'), (2.6, 739, 'Columbus'))):
                k = pop(t, T('several') - 0.2 + i * 0.25) * a
                hx, hy = gx + dx * S, gy - S * (1.53 * math.cos(el) - 1.4 * math.sin(el))
                cx_, cy_ = head_clock(hx, hy, S * 1.15 * k, tm + (t - T('several')) * 0.5, a=1.0 if k > 0.02 else 0)
                if k > 0 and t < T('My') - 0.3: late.append(lambda hx=hx, hy=hy, lab=lab, tm=tm, k=k: pill(img, (hx, hy + 45), f'{lab} {hm(tm)}', accent=(40, 90, 200), size=28, sc=k))
        if t >= T('My') - 0.6:
            put('traveler', gx - 0.8 * S, gy + 3.0 * S, 1.45 * S * eout((t - T('My') + 0.6) / 0.4) * a, t, top=True)
            late.append(lambda a=a: say(img, 'whose', 'My train leaves at two.\nBut whose two?', (gx - 0.5 * S, gy + 3.0 * S - 1.45 * S * 2.1), t, T('My') - 0.1, T('So', 2) + 0.2, tail='left', size=40))
    # ======== FOUR TIME ZONES ========
    if T('So', 2) - 0.2 <= t < T('November') + 0.4:
        a = fade(t, T('So', 2) - 0.2, T('November') + 0.4, 0.45)
        for nm, l0, l1, col, i in ZONES:
            fa = clamp((t - T(nm, 1 if nm != 'Eastern' else 1) + 0.15) / 0.4)
            band(c, cam, l0, l1, col, 0.42 * fa * a)
        for i, lon in enumerate((-82.5, -97.5, -112.5)): meridian(c, cam, lon, ease((t - T('Cut') + 0.1 - i * 0.25) / 0.9), (1, 1, 1), a)
        for nm, l0, l1, col, i in ZONES:
            if t >= T(nm) - 0.15:
                zx, zy = P(cam, *ZC[nm]); k = pop(t, T(nm) - 0.15)
                late.append(lambda zx=zx, zy=zy, nm=nm, col=col, k=k, a=a: pill(img, (zx, zy + 55), nm, accent=tuple(int(v * 255) for v in col), size=34, sc=k * a))
                if t >= T('Each') - 0.2:
                    kk = pop(t, T('Each') - 0.2 + i * 0.15) * a; head_clock(zx, zy - 10, 62 * kk, 720 - 60 * i, a=1.0 if kk > 0.02 else 0)
        if T('hour') - 0.2 <= t: late.append(lambda a=a: pill(img, (W / 2, 330), 'Each zone: 1 hour apart', accent=(220, 40, 50), size=44, sc=pop(t, T('hour') - 0.2) * a))
        if T('four') - 0.2 <= t < T('Each') - 0.3: late.append(lambda a=a: pill(img, (W / 2, 330), '4 time zones', accent=(220, 40, 50), size=46, sc=pop(t, T('four') - 0.2) * a))
    # ======== NOVEMBER 18, 1883: New York sets its clocks back ========
    if T('November') - 0.3 <= t < T('twist') + 0.3:
        ttl(img, 'November 18, 1883', t, T('November') - 0.2, T('noon', 4) - 0.2, 92, y=250, col=(255, 214, 0))
        a = fade(t, T('November') + 0.4, T('twist') + 0.3, 0.5); nx, ny = P(cam, *CITY['New York'])
        if a > 0.01:
            band(c, cam, -82.5, -60, (1.0, 0.55, 0.1), 0.18 * a, clip=False)
            # clock time: creeps to 12:00, at "back" spins back to 11:56, then runs forward to noon again
            t0, t1, t2, t3 = T('noon', 4) - 0.4, T('back') - 0.2, T('then') - 0.1, T('noon', 5)
            if t < t0: tm = 719.6
            elif t < t1: tm = 719.6 + 0.4 * ease((t - t0) / 0.6)
            elif t < t1 + 0.9: tm = 720 - 4 * ease((t - t1) / 0.9)
            elif t < t2: tm = 716
            elif t < t3: tm = 716 + 4 * ease((t - t2) / (t3 - t2))
            else: tm = 720
            S = 150; cx_, cy_ = post_clock(nx, ny + 260, S, tm, rise=eout((t - T('1883', 2) - 0.1) / 0.6) * a)
            pa = a * eout((t - T('1883', 2) - 0.1) / 0.6); put('man_noon', nx - 260, ny + 330, 160 * pa, t, top=True); put('man_argue', nx + 260, ny + 340, 160 * pa, t, top=True)
            late.append(lambda a=a: pill(img, (nx, ny + 330), 'New York', accent=(40, 90, 200), size=38, sc=a))
            if T('noon', 4) - 0.2 <= t < T('back') - 0.2: late.append(lambda a=a: pill(img, (cx_, cy_ - 170), 'NOON', accent=(240, 170, 0), size=52, sc=pop(t, T('noon', 4) - 0.2)))
            if T('back') - 0.2 <= t < T('then'): late.append(lambda a=a: pill(img, (cx_, cy_ - 170), 'Clocks set BACK', accent=(220, 40, 50), size=46, sc=pop(t, T('back') - 0.2)))
            if T('four', 2) - 0.2 <= t < T('then') + 0.2: late.append(lambda a=a: pill(img, (cx_ - 250, cy_ + 20), '-4 minutes', accent=(220, 40, 50), size=46, sc=pop(t, T('four', 2) - 0.2)))
            if T('noon', 5) - 0.1 <= t < T('Day') - 0.2: late.append(lambda a=a: pill(img, (cx_, cy_ - 170), 'NOON... AGAIN!', accent=(240, 170, 0), size=52, sc=pop(t, T('noon', 5) - 0.1)))
            ttl(img, 'The Day of Two Noons', t, T('Day') - 0.2, T('twist') + 0.2, 84, y=330, col=(255, 214, 0))
    # ======== TWIST: not law until 1918 ========
    if T('twist') - 0.3 <= t < T('next') + 0.3:
        a = fade(t, T('twist') - 0.3, T('next') + 0.3, 0.4); cx_, cy_ = P(cam, -77.009, 38.89)
        put('capitol', cx_, cy_, 75 * a, rise=eout((t - T('twist')) / 0.8) * a)
        if t >= T('law') - 0.4: late.append(lambda a=a: pill(img, (W / 2, 330), 'Not the law... yet', accent=(220, 40, 50), size=46, sc=pop(t, T('law') - 0.4) * a))
        if t >= T('Congress') - 0.2: late.append(lambda a=a: pill(img, (cx_, cy_ + 110), 'U.S. Congress', accent=(40, 90, 200), size=38, sc=pop(t, T('Congress') - 0.2) * a))
        if t >= T('1918') - 0.2:
            ttl(img, '1918', t, T('1918') - 0.2, T('next') + 0.2, 130, y=470, col=(255, 214, 0))
            late.append(lambda a=a: pill(img, (W / 2, 590), 'Standard Time Act', accent=(40, 90, 200), size=40, sc=pop(t, T('1918')) * a))
    # ======== ENDING: a train crosses a zone line and its clock jumps back an hour ========
    if t >= T('So', 3) - 0.3:
        a = clamp((t - T('So', 3) + 0.3) / 0.5)
        for nm, l0, l1, col, i in ZONES: band(c, cam, l0, l1, col, 0.35 * a)
        for lon in (-82.5, -97.5, -112.5): meridian(c, cam, lon, 1.0, (1, 1, 1), a)
        route_ = [(-91.5, 41.3), (-95.9, 41.26), (-100.8, 41.13), (-104.8, 41.14)]
        rails(c, cam, route_, a); k = clamp((t - T('So', 3)) / (T('is') + 1.2 - T('So', 3))); lon_, lat_ = along(route_, k); x_, y_ = P(cam, lon_, lat_)
        put('train', x_, y_, 36 * a, t, fps=20, top=True)
        mt = 12 * 60 + 5 + (t - T('So', 3)) * 3 - (60 if lon_ < -97.5 else 0)
        head_clock(x_, y_ - 150, 70 * a, mt)
        if lon_ < -97.5: late.append(lambda a=a: pill(img, (x_ + 150, y_ - 190), '-1 hour', accent=(220, 40, 50), size=42, sc=pop(t, T('So', 3) + (T('is') + 1.2 - T('So', 3)) * 0.47)))
        for nm, l0, l1, col, i in ZONES:
            zx, zy = P(cam, *ZC[nm])
            if -1000 < zx < 2000: late.append(lambda zx=zx, zy=zy, nm=nm, col=col: pill(img, (zx, zy + 40), nm, accent=tuple(int(v * 255) for v in col), size=34, sc=a))
    # ---- composite: map graphics, sprites back-to-front, clock hands, then labels / bubbles ----
    if not DRY[0]:
        g = TO._pil(gs).filter(ImageFilter.GaussianBlur(10)); img.alpha_composite(g); img.alpha_composite(TO._pil(s))
    for _, fn in sorted(DRAW, key=lambda z: z[0]):
        fn(Image.new('RGBA', (W, H)) if DRY[0] else img)
    if not DRY[0]:
        hs = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); hc = cairo.Context(hs); hc.set_line_cap(cairo.LINE_CAP_ROUND); draw_hands(hc); img.alpha_composite(TO._pil(hs))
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
