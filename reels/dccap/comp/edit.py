"""Why D.C. isn't in any state — natural satellite map (tilted 3D camera, slow glides), Blender 3D characters walking on it.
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
PL = {'DC': (-77.03, 38.9), 'Phil': (-75.15, 39.95), 'Princeton': (-74.66, 40.35), 'Annapolis': (-76.49, 38.98), 'Trenton': (-74.76, 40.22), 'NY': (-74.0, 40.71), 'Harris': (-76.88, 40.27)}
STATES = {f['properties']['name']: shape(f['geometry']) for f in json.load(open(f'{R}/work/states.geojson'))['features'] if f['properties'].get('admin') == 'United States of America'}
DIAMOND = [(-77.04, 38.79), (-76.909, 38.893), (-77.04, 38.996), (-77.172, 38.893)]   # original ten-mile-square federal district
# ---------------- camera: slow glides between keys (smootherstep) ----------------
WIDE = Cm(-95, 37.5, 96, 22)
KEYS = [(0.0, WIDE), (T('D.C.') + 0.1, Cm(-93, 37.8, 92, 22)), (T('state') + 0.2, Cm(-77.3, 38.7, 13, 30)), (T('Virginia') + 0.6, Cm(-77.6, 38.7, 12, 30)),
        (T('June') - 0.3, Cm(-77.0, 39.2, 15, 32)), (T('America') + 0.3, Cm(-75.25, 39.85, 6.5, 36)), (T('months') + 0.3, Cm(-75.25, 39.85, 6.0, 36)),
        (T('surround') + 0.3, Cm(-75.2, 39.88, 5.0, 38)), (T('Congress', 2) - 0.1, Cm(-75.2, 39.88, 5.0, 38)), (T('Pennsylvania') + 0.5, Cm(-76.6, 40.5, 15, 32)),
        (T('So', 2) - 0.1, Cm(-76.6, 40.5, 14.5, 32)), (T('packs') + 0.2, Cm(-75.1, 40.0, 6.0, 36)), (T('Princeton') + 0.4, Cm(-74.75, 40.3, 6.0, 36)),
        (T('building', 2) + 0.4, Cm(-74.75, 40.3, 6.0, 36)), (T('road') + 0.2, Cm(-75.3, 39.75, 13.5, 32)), (T('suitcase') + 0.4, Cm(-75.3, 39.8, 13, 32)),
        (T('founders') + 0.2, Cm(-76.0, 39.6, 17, 30)), (T('federal') - 0.2, Cm(-76.6, 39.2, 15, 30)), (T('itself') + 0.2, Cm(-77.04, 38.86, 3.3, 34)),
        (T('Potomac') + 0.5, Cm(-77.06, 38.85, 3.1, 36)), (T('government') + 0.2, Cm(-77.03, 38.87, 3.0, 36)), (T('own') + 0.3, Cm(-77.03, 38.87, 3.0, 36)),
        (T('whole') + 0.3, Cm(-86, 38.0, 80, 22)), (END, Cm(-87, 38.0, 84, 22))]
def cam_at(t):
    for (t0, a), (t1, b) in zip(KEYS, KEYS[1:]):
        if t < t1: return a.lerp(b, ease((t - t0) / max(0.01, t1 - t0)))
    return KEYS[-1][1]
def P(cam, lon, lat): x, y, ok = cam.project(np.array([lon]), np.array([lat]), W, H); return float(x[0]), float(y[0])
def pxdeg(cam, lon, lat):   # screen pixels per degree longitude at a point (for scaling sprites with zoom)
    a = P(cam, lon - 0.05, lat); b = P(cam, lon + 0.05, lat); return math.hypot(b[0] - a[0], b[1] - a[1]) / 0.1
# ---------------- 3D sprites (rendered in Blender by assets3d.py) ----------------
META = {'soldier_sign': (360, 480, 3.0, 1.15, 0, 40, 20), 'soldier_walk': (360, 480, 3.0, 1.15, 0, 40, 20), 'soldier_protest': (360, 480, 3.0, 1.15, 0, 40, 20),
        'congress_run': (360, 480, 3.0, 1.05, 0, 40, 14), 'official_no': (360, 480, 2.6, 1.1, 0, 40, 24), 'carriage': (900, 560, 7.2, 1.1, 1.2, 40, 12),
        'indep_hall': (900, 820, 9.5, 2.6, 0, 42, 1), 'nassau_hall': (900, 720, 9.5, 2.0, 0, 42, 1), 'capitol': (900, 700, 8.5, 1.8, 0, 38, 1), 'suitcase': (420, 400, 2.0, 0.5, 0, 35, 1)}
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
def put(name, x, y, meters_px, t=0.0, fps=24, flip=False, rise=1.0, phase=0.0, occ=True, top=False):
    """place sprite with its ground point at (x, y); meters_px = screen pixels per 3D metre; rise 0..1 grows it up from the ground."""
    if rise <= 0.01 or meters_px <= 0: return
    n = META[name][6]; fr = int((t + phase) * fps) % n if n > 1 else 0
    def draw(img):
        im = sprite(name, fr, flip); ax, ay, pu = anchor(name); sc = meters_px / pu
        if flip: ax = im.width - ax
        sx, sy = sc, sc * (0.35 + 0.65 * rise) if rise < 1 else sc
        i = im.resize((max(1, int(im.width * sx)), max(1, int(im.height * sy))), Image.BICUBIC)
        if rise < 1: i.putalpha(i.getchannel('A').point(lambda a: int(a * min(1, rise * 1.6))))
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
# ---------------- frame ----------------
def frame(t):
    SLOTS.clear(); OCC.clear(); DRAW.clear(); cam = cam_at(t)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255)) if DRY[0] else NM.render(cam, W, H).convert('RGBA')
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    gs = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); gl = cairo.Context(gs); gl.set_line_cap(cairo.LINE_CAP_ROUND)
    dc = P(cam, *PL['DC']); ph = P(cam, *PL['Phil']); mpx = lambda lon, lat, k=1.0: pxdeg(cam, lon, lat) * k
    # ---- S1/S2 hook: D.C. dot, then Maryland / Virginia "not" ----
    if t < T('June') - 0.2:
        a = clamp((T('June') - 0.2 - t) / 0.3)
        highlight(c, gl, cam, STATES['Maryland'], (0.95, 0.3, 0.2), clamp((t - T('Maryland') + 0.1) / 0.3) * a)
        highlight(c, gl, cam, STATES['Virginia'], (0.95, 0.3, 0.2), clamp((t - T('Virginia') + 0.1) / 0.3) * a)
        pulse(c, *dc, t); circle(c, gl, dc[0], dc[1], 70, ease((t - T('D.C.') - 0.2) / 1.0))
    # ---- 1783 Philadelphia ----
    zk = clamp(mpx(-75.15, 39.95) / 470, 0.25, 1.15)       # zoom factor relative to the Philadelphia close-up
    sc_hall = lambda: 70 * zk                                  # screen px per model unit (symbolic scale, grows with zoom)
    sc_man = lambda: 92 * zk
    if T('June') - 0.2 <= t < T('Princeton') - 0.6:
        rise = eout((t - T('America') + 0.2) / 0.7); hx, hy = ph
        put('indep_hall', hx, hy, sc_hall(), rise=rise)
        if t >= T('soldiers') - 0.2:           # soldiers walk in from the west, then surround the hall
            m = sc_man(); n_s = 4 if t < T('hundreds') else 12
            for i in range(n_s):
                row, col_ = i % 3, i // 3; start = T('soldiers') - 0.2 if i < 4 else T('hundreds') + i * 0.06
                tgt_ang = math.pi * (0.15 + 0.7 * (i / 11)) + math.pi; R_ = 290 * zk
                tx_, ty_ = hx + math.cos(tgt_ang) * R_ * 1.2, hy + 90 * zk + math.sin(tgt_ang) * R_ * -0.42
                sx_, sy_ = hx - 700 * zk - col_ * 95 * zk, hy + 70 * zk + row * 75 * zk
                walkdur = max(0.1, T('surround') + 0.4 - start); u = clamp((t - start) / walkdur)
                x_, y_ = sx_ + (tx_ - sx_) * u, sy_ + (ty_ - sy_) * u
                if t < start: continue
                nm = 'soldier_protest' if u >= 1 else ('soldier_sign' if i % 2 == 0 else 'soldier_walk')
                if t < T('packs') + 0.6 or True:
                    put(nm, x_, y_, m, t, phase=i * 0.21)
        if T('paid') - 0.1 <= t < T('Congress', 2): pill(img, (W / 2, 330), 'Not paid for months', sc=pop(t, T('paid') - 0.1))
    if T('June') - 0.3 <= t < T('soldiers') - 0.3: title(img, 'June 1783', t, T('June') - 0.2, T('soldiers') - 0.4, 110)
    # ---- Pennsylvania says no ----
    if T('Congress', 2) - 0.2 <= t < T('So', 2) + 0.4:
        highlight(c, gl, cam, STATES['Pennsylvania'], (0.25, 0.55, 1.0), clamp((t - T('Pennsylvania') + 0.1) / 0.4) * clamp((T('So', 2) + 0.4 - t) / 0.4))
    # ---- Congress runs to the carriage and leaves overnight ----
    if T('So', 2) + 0.2 <= t < T('Princeton') + 0.5:
        k = ease((t - T('leaves') + 0.2) / (T('Princeton') - T('leaves') + 0.2)); pr = P(cam, *PL['Princeton'])
        rx = ph[0] + 150 + (pr[0] - 60 - ph[0] - 150) * k; ry = ph[1] + 260 * zk + (pr[1] + 60 - ph[1] - 260 * zk) * k
        if t >= T('leaves') - 0.2: route(c, gl, [(ph[0] + 150, ph[1] + 260 * zk), (pr[0] - 60, pr[1] + 60)], k)
        if t < T('leaves') + 0.1:
            for i in range(4):
                u = clamp((t - T('packs') + 0.4 - i * 0.18) / 1.3); put('congress_run', ph[0] - 60 + 240 * u, ph[1] + 230 * zk + i * 30, sc_man(), t, phase=i * 0.3)
        put('carriage', rx + (0 if k > 0 else 260), ry + 20, sc_man() * 0.8, t if t >= T('leaves') - 0.2 else 0, fps=26, top=True)
    night = clamp((t - T('Overnight') + 0.2) / 0.4) * clamp((T('Princeton') + 0.3 - t) / 0.5)
    # ---- Princeton: college building ----
    if T('Princeton') - 0.6 <= t < T('road') + 0.2:
        pr = P(cam, *PL['Princeton']); put('nassau_hall', pr[0], pr[1], sc_hall(), rise=eout((t - T('Princeton') + 0.3) / 0.7))
        pill(img, (pr[0], pr[1] + 90), 'Princeton, New Jersey', accent=(40, 90, 200), sc=pop(t, T('Princeton')))
        if t >= T('college') - 0.1: pill(img, (W / 2, 330), 'Meeting in a college', sc=pop(t, T('college') - 0.1))
    # ---- road trip: Princeton -> Annapolis -> Trenton -> New York, suitcase hops ----
    if T('road') - 0.3 <= t < T('founders') + 0.2:
        a = clamp((T('founders') + 0.2 - t) / 0.4)
        stops = [('Princeton', T('Princeton', 2)), ('Annapolis', T('Annapolis')), ('Trenton', T('Trenton')), ('NY', T('York'))]
        pts = [P(cam, *PL[s]) for s, _ in stops]; names = {'Princeton': 'Princeton', 'Annapolis': 'Annapolis', 'Trenton': 'Trenton', 'NY': 'New York'}
        seg_i, u = 0, 0.0
        for i in range(1, len(stops)):
            if t >= stops[i][1] - 0.5: seg_i, u = i, ease((t - stops[i][1] + 0.5) / 0.6)
        drawn = pts[:seg_i] + ([(pts[seg_i - 1][0] + (pts[seg_i][0] - pts[seg_i - 1][0]) * u, pts[seg_i - 1][1] + (pts[seg_i][1] - pts[seg_i - 1][1]) * u)] if seg_i else [pts[0]])
        if a > 0:
            route(c, gl, drawn, 1.0)
            for i, (s_, tt) in enumerate(stops):
                if t >= tt - 0.15: pin(c, *pts[i], pop(t, tt - 0.15) * a)
            for i, (s_, tt) in enumerate(stops):
                if t >= tt - 0.15: pill(img, (pts[i][0] + (130 if s_ in ('NY', 'Trenton', 'Princeton') else -130), pts[i][1] - 70 + (60 if s_ == 'Trenton' else 0)), names[s_], accent=(40, 90, 200), size=36, sc=pop(t, tt - 0.15) * a)
            hx_, hy_ = drawn[-1]; hop = abs(math.sin(u * math.pi)) * 90 if seg_i else 0
            put('suitcase', hx_, hy_ - hop, 95 * (1.25 if t >= T('suitcase') - 0.1 else 1.0) * a, rise=1)
        if t >= T('suitcase') - 0.2: pill(img, (W / 2, 330), 'The capital keeps moving', sc=pop(t, T('suitcase') - 0.2) * a)
    # ---- lesson ----
    card(img, ['Lesson learned', 'Congress should never', 'depend on a state', 'to keep it safe'], t, T('lesson') - 0.3, T('Constitution') - 0.1, y=700)
    # ---- Constitution: federal district ----
    card(img, ['U.S. Constitution', 'Article I, Section 8', '"...such District (not exceeding', 'ten Miles square)..."'], t, T('Constitution') - 0.1, T('federal') + 0.2, y=700)
    if t >= T('federal') - 0.1:
        k = ease((t - T('federal') + 0.1) / 1.4); pts = [P(cam, *p) for p in DIAMOND + [DIAMOND[0]]]
        if t >= T('district') - 0.3:
            fa = clamp((t - T('district') - 0.6) / 0.5)
            if fa > 0:
                c.new_path(); [c.line_to(*p) for p in pts]; c.close_path(); c.set_source_rgba(1, 0.8, 0.1, 0.28 * fa); c.fill()
        route(c, gl, pts, k, dash=False)
        if T('district') - 0.1 <= t < T('They', 2): pill(img, (W / 2, 330), 'Federal District  ·  10 miles square', accent=(40, 90, 200), sc=pop(t, T('district') - 0.1))
        if t >= T('not', 4) - 0.1 and t < T('They', 2) - 0.1:
            md, va = P(cam, -76.86, 39.05), P(cam, -77.25, 38.75)
            pill(img, (md[0] + 160, md[1] - 110), 'not Maryland', accent=(220, 40, 50), size=34, sc=pop(t, T('not', 4) - 0.1))
            pill(img, (va[0] - 170, va[1] + 120), 'not Virginia', accent=(220, 40, 50), size=34, sc=pop(t, T('not', 4) + 0.1))
        if T('Potomac') - 0.2 <= t < T('1800') - 0.2:
            pp = P(cam, -77.09, 38.82); pill(img, (pp[0] - 120, pp[1] + 150), 'Potomac River', accent=(40, 130, 220), size=36, sc=pop(t, T('Potomac') - 0.1))
            if t >= T('farms') - 0.1: pill(img, (W / 2, 450), 'mostly farms and woods', accent=(60, 150, 60), size=38, sc=pop(t, T('farms') - 0.1))
        if t >= T('1800') - 0.3 and t < T('whole') + 0.2:
            cp = P(cam, -77.009, 38.89); a = clamp((T('whole') + 0.2 - t) / 0.4)
            put('capitol', cp[0], cp[1], 62 * clamp(mpx(-77.0, 38.89) / 900, 0.3, 1.1), rise=eout((t - T('1800') + 0.2) / 0.8) * a)
            if t >= T('government') - 0.3 and t < T('Finally', 2) + 0.2:
                for i in range(4):
                    u = clamp((t - T('government') + 0.3 - i * 0.2) / 1.6); put('congress_run', cp[0] - 420 + 300 * u, cp[1] + 90 + i * 30, 80 * clamp(mpx(-77.0, 38.89) / 900, 0.3, 1.1), t, phase=i * 0.3, rise=a)
    if T('1800') - 0.3 <= t < T('government'): title(img, '1800', t, T('1800') - 0.2, T('government') - 0.1, 120)
    # ---- ending: whole USA, D.C. glowing ----
    if t >= T('whole') - 0.2:
        a = clamp((t - T('whole') + 0.2) / 0.5); pulse(c, *dc, t); circle(c, gl, dc[0], dc[1], 54, ease((t - T('whole')) / 0.9))
        pill(img, (dc[0], dc[1] + 120), 'Washington, D.C.: in no state', accent=(220, 40, 50), size=38, sc=pop(t, T('whole') + 0.2))
    # ---- composite map graphics, then sprites back-to-front, then labels ----
    if not DRY[0]:
        g = TO._pil(gs).filter(ImageFilter.GaussianBlur(10)); img.alpha_composite(g); img.alpha_composite(TO._pil(s))
        if night > 0: img.alpha_composite(Image.new('RGBA', (W, H), (10, 18, 50, int(150 * night))))
    for _, fn in sorted(DRAW, key=lambda z: z[0]):
        if DRY[0]: fn(Image.new('RGBA', (W, H)))
        else: fn(img)
    if night > 0 and not DRY[0]: pill(img, (W / 2, 330), 'Overnight', accent=(40, 60, 140), sc=pop(t, T('Overnight') - 0.15))
    # speech bubbles (after sprites so they sit on top)
    if T('soldiers') <= t < T('Princeton'):
        say(img, 'pay', 'We want\nour pay!', (ph[0] - 250, ph[1] - 10), t, T('We') - 0.1, T('Congress', 2) + 0.1, tail='right', size=50)
        say(img, 'mil', 'Could you send your\nmilitia, please?', (ph[0] - 10, ph[1] - 120), t, T('Could') - 0.1, T('Hmm') - 0.05, tail='right', size=42)
        if T('Hmm') - 0.6 <= t < T('So', 2) + 0.5:
            ox, oy = P(cam, -77.6, 40.75); put('official_no', ox, oy, 120, t, rise=eout((t - T('Hmm') + 0.6) / 0.4)); [fn(img) for _, fn in DRAW[-1:]]
            pill(img, (ox, oy + 70), 'Pennsylvania', accent=(40, 90, 200), size=38, sc=pop(t, T('Hmm') - 0.5))
            say(img, 'no', 'Hmm... no.', (ox + 20, oy - 260), t, T('Hmm') - 0.1, T('So', 2) + 0.5, tail='left', size=54)
    if t < T('June') - 0.2:
        a = clamp((T('June') - 0.2 - t) / 0.3)
        pill(img, (dc[0], dc[1] + 120), 'Washington, D.C.', accent=(220, 40, 50), sc=pop(t, T('D.C.')) * a)
        if t >= T('Maryland') - 0.1: md = P(cam, -76.8, 39.35); pill(img, (md[0] + 60, md[1] - 120), 'Not Maryland', accent=(220, 40, 50), size=36, sc=pop(t, T('Maryland') - 0.1) * a)
        if t >= T('Virginia') - 0.1: va = P(cam, -78.4, 37.9); pill(img, (va[0], va[1] + 40), 'Not Virginia', accent=(220, 40, 50), size=36, sc=pop(t, T('Virginia') - 0.1) * a)
    if T('Finally', 2) - 0.1 <= t < T('That\'s') + 0.1:
        cp = P(cam, -77.009, 38.89); say(img, 'home', 'Finally.\nA home of our own.', (cp[0] + 20, cp[1] - 200), t, T('Finally', 2) - 0.1, T('That\'s') + 0.1)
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
