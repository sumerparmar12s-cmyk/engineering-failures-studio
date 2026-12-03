"""War of 1812 reel: crisp satellite map, flat bold territory fills, PERSONIFIED countries (eyes, mouths, gloved arms). usage: python3 edit.py OUT.mp4 [t0 t1] | frames PREFIX t..."""
import sys, os, json, math, subprocess, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cairo
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from shapely.geometry import shape, box
from shapely.ops import unary_union
import flat3d as FL, fx as X, toons as TO, chars as CH
Cm = FL.Camera
R = FL.R; W, H, FPS = 1080, 1920, 30
WORDS = json.load(open(f'{R}/vo/vo.mp3.words.json')); SEGS = json.load(open(f'{R}/work/segments.json')); END = round(WORDS[-1]['e'] + 1.6, 2)
FONTS = '/home/user/engineering-failures-studio/.toolchain/fonts'
def F(name, size):
    p = {'play': 'PlayfairDisplay.ttf', 'oswald': 'Oswald.ttf'}.get(name)
    f = ImageFont.truetype(f'{FONTS}/{p}', size) if p else ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{name}.otf', size)
    try:
        if name == 'play': f.set_variation_by_axes([800])
        if name == 'oswald': f.set_variation_by_axes([600])
    except Exception: pass
    return f
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
def T(word, n=1):
    k = 0
    for w in WORDS:
        if norm(w['w']) == norm(word):
            k += 1
            if k == n: return w['s']
    raise SystemExit(f'word not found: {word} #{n}')
clamp = lambda x, a=0, b=1: max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x): x = clamp(x); c1 = 1.7; return 1 + (c1 + 1) * (x - 1) ** 3 + c1 * (x - 1) ** 2
def pop(t, t0, d=0.35): return back((t - t0) / d) if t >= t0 else 0
ART = {}
def art(k, fn):
    if k not in ART: ART[k] = fn()
    return ART[k]
def paste(img, im, cx, cy, sc=1.0, rot=0, anchor='c'):
    if sc <= 0.01: return
    i = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC) if abs(sc - 1) > 0.01 else im
    if rot: i = i.rotate(rot, expand=True, resample=Image.BICUBIC)
    cx = min(max(cx, i.width / 2 + 16), W - i.width / 2 - 16)
    y = cy - i.height / 2 if anchor == 'c' else cy - i.height
    y = min(max(y, 110), H - 200 - i.height)
    OCC.append((cx, y + i.height / 2, i.width, i.height))
    img.alpha_composite(i, (int(cx - i.width / 2), int(y)))
SLOTS = []; OCC = []; DRY = [False]
def pill(img, xy, txt, bg, fg=(255, 255, 255), size=42, sc=1.0):
    if sc <= 0.02: return
    def mk():
        f = F('Bold', size); tw = ImageDraw.Draw(Image.new('RGBA', (4, 4))).textlength(txt, font=f)
        im = Image.new('RGBA', (int(tw + 46), int(size * 1.6)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        im = Image.new('RGBA', (int(tw + 64), int(size * 1.6)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], 12, fill=(255, 214, 0, 255)); d.rounded_rectangle([0, 0, 14, im.height - 1], 6, fill=bg + (255,))
        d.text((im.width / 2 + 7, im.height / 2), txt, font=f, fill=(10, 10, 12), anchor='mm'); return TO.sticker(im, ow=4)
    im = art(('pill', txt, bg, fg, size), mk); x = min(max(xy[0], im.width * sc / 2 + 24), W - im.width * sc / 2 - 24); y = min(max(xy[1], 150), 1690)
    y = min(y, 1420)
    for _ in range(6):
        hit = [(ax, ay, aw, ah) for (ax, ay, aw, ah) in SLOTS + OCC if abs(x - ax) < (aw + im.width * sc) / 2 and abs(y - ay) < (ah + im.height * sc) / 2 + 6]
        if not hit: break
        ax, ay, aw, ah = hit[0]; y = ay + (ah + im.height * sc) / 2 + 12 if ay + (ah + im.height * sc) / 2 + 12 < 1420 else ay - (ah + im.height * sc) / 2 - 12
    SLOTS.append((x, y, im.width * sc, im.height * sc)); paste(img, im, x, y, sc); OCC.pop()
def title(img, txt, t, t0, t1=None, size=92, y=240, col=(255, 255, 255)):
    a = eout((t - t0) / 0.25) * (1 if t1 is None else clamp((t1 - t) / 0.25))
    if a <= 0.01: return
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); fo = F('play', size)
    d.text((W // 2 + 3, y + 5), txt, font=fo, fill=(0, 0, 0, int(200 * a)), anchor='mm', stroke_width=4, stroke_fill=(0, 0, 0, int(150 * a))); lay = lay.filter(ImageFilter.GaussianBlur(6))
    ImageDraw.Draw(lay).text((W // 2, y), txt, font=fo, fill=col + (int(255 * a),), anchor='mm'); img.alpha_composite(lay); OCC.append((W // 2, y, ImageDraw.Draw(lay).textlength(txt, font=fo) + 40, size * 1.3))
def stamp(img, txt, t, t0, col=(205, 30, 40), y=900, size=110, rot=-7):
    if t < t0: return
    p = eout((t - t0) / 0.14); sc = 1.8 - 0.8 * p; f = F('oswald', int(size * sc)); tw = ImageDraw.Draw(Image.new('RGBA', (4, 4))).textlength(txt, font=f)
    st = Image.new('RGBA', (int(tw + 80), int(size * sc * 1.45)), (0, 0, 0, 0)); d = ImageDraw.Draw(st)
    d.rounded_rectangle([6, 6, st.width - 6, st.height - 6], 14, fill=(255, 255, 255, 220), outline=col + (255,), width=12); d.text((st.width / 2, st.height / 2 + 2), txt, font=f, fill=col + (255,), anchor='mm')
    paste(img, st.rotate(rot, expand=True, resample=Image.BICUBIC), W // 2, y)
# ---------------- territories ----------------
ST = {f['properties']['name']: shape(f['geometry']) for f in json.load(open(f'{R}/work/states.geojson'))['features'] if f['properties'].get('admin') == 'United States of America'}
C50 = {f['properties']['ADMIN']: shape(f['geometry']) for f in json.load(open(f'{R}/work/c50.geojson'))['features']}
EAST = ['Maine', 'New Hampshire', 'Vermont', 'Massachusetts', 'Rhode Island', 'Connecticut', 'New York', 'New Jersey', 'Pennsylvania', 'Delaware', 'Maryland', 'Virginia', 'West Virginia', 'North Carolina', 'South Carolina', 'Georgia', 'Kentucky', 'Tennessee', 'Ohio', 'Indiana', 'Illinois', 'Michigan', 'Wisconsin', 'Alabama', 'Mississippi', 'Louisiana', 'District of Columbia']
WEST = ['Missouri', 'Arkansas', 'Iowa', 'Minnesota', 'Oklahoma', 'Kansas', 'Nebraska', 'South Dakota', 'North Dakota', 'Montana', 'Wyoming', 'Colorado']
USA = unary_union([ST[n] for n in EAST if n in ST]).buffer(0); USW = unary_union([ST[n] for n in WEST if n in ST]).buffer(0)
LAKES = unary_union([shape(f['geometry']) for f in json.load(open(f'{R}/work/lakes50.geojson'))['features'] if shape(f['geometry']).area > 0.3]).buffer(0)
USA = USA.difference(LAKES); USW = USW.difference(LAKES)
CAN = C50['Canada'].intersection(box(-141, 41, -52, 72)).difference(LAKES); UK = C50['United Kingdom']
US_ALL = unary_union([USA, USW]).buffer(0)
TEX = f'{R}/work/flat_tex.npy'
FL.build([(US_ALL, FL.flag_us15, (-98, 25, -67, 49.5)), (CAN, FL.flag_union, (-100, 41, -52, 64))], TEX, LAKES.intersection(box(-130, 4, -44, 72)))
BLUE, LBLUE, RED = (0.22, 0.44, 0.92), (0.55, 0.7, 0.98), (0.86, 0.16, 0.2)
PL = {'Washington': (-77.04, 38.9), 'York': (-79.38, 43.65), 'Detroit': (-83.05, 42.33), 'Baltimore': (-76.58, 39.26), 'New Orleans': (-90.07, 29.95)}
def poly(c, cam, g, fill, alpha=0.82, lw=3.0, tol=0.02):
    if cam.dist < 3500: k_ = cam.dist / 1000; g = g.intersection(box(cam.lon - 7 * k_, cam.lat - 9 * k_, cam.lon + 7 * k_, cam.lat + 9 * k_))
    gs = list(g.geoms) if hasattr(g, 'geoms') else [g]; c.new_path()
    for p in gs:
        if p.geom_type != 'Polygon' or p.area < 0.05: continue
        q = p.simplify(tol)
        for ring in [q.exterior]:
            lo, la = np.array(ring.xy); x, y, ok = cam.project(lo, la, W, H)
            if ok.mean() < 0.9: continue
            [(c.move_to if i == 0 else c.line_to)(a, b) for i, (a, b) in enumerate(zip(x, y))]; c.close_path()
    c.set_source_rgba(*fill, alpha); c.fill_preserve(); c.set_source_rgba(0.08, 0.08, 0.12, 0.9); c.set_line_width(lw); c.stroke()
def P(cam, lon, lat): x, y, ok = cam.project(np.array([lon]), np.array([lat]), W, H); return float(x[0]), float(y[0])
def uk_sticker(expr, look, bl, sc=300):
    g = UK.simplify(0.03); gs = [p for p in (g.geoms if hasattr(g, 'geoms') else [g]) if p.area > 0.1]
    k = sc / 11.0; Wd, Hd = int(sc * 0.75), int(sc * 1.15); su, cc = CH._surf(Wd, Hd)
    for pg in gs:
        lo, la = np.array(pg.exterior.xy); xs = (lo + 8.6) * k * 0.6 + 20; ys = (61 - la) * k + 20
        cc.new_path(); [(cc.move_to if i == 0 else cc.line_to)(a, b) for i, (a, b) in enumerate(zip(xs, ys))]; cc.close_path()
        cc.set_source_rgb(*RED); cc.fill_preserve(); cc.set_source_rgb(0.08, 0.08, 0.12); cc.set_line_width(4); cc.stroke()
    CH.face(cc, (-1.8 + 8.6) * k * 0.6 + 20, (61 - 53.2) * k + 20, sc * 0.085, expr, look, bl)
    return TO.sticker(TO._pil(su), ow=6)
# ---------------- camera ----------------
WIDE, WIDE2 = Cm(-80, 41.5, 118, 32), Cm(-80, 42, 112, 30)
DC0, DC1 = Cm(-77.2, 38.4, 30, 40), Cm(-77.2, 38.5, 34, 36)
KEYS = [(0, DC0), (T('fire') + 0.3, DC1), (T('rewind') + 0.6, WIDE),
        (T('Britain') + 0.6, WIDE2), (T('ships') + 0.3, WIDE), (T('taking') - 0.2, Cm(-79, 44, 100, 40)), (T('here') + 0.3, Cm(-79, 44.5, 96, 40)),
        (T('Thomas') - 0.1, Cm(-80, 43, 105, 38)), (T('first') - 0.2, Cm(-81.8, 41.8, 36, 42)), (T('Detroit') + 0.4, Cm(-81.2, 42, 38, 40)), (T('Then', 2) - 0.1, Cm(-79.4, 42.6, 32, 42)),
        (T('Toronto') + 0.4, Cm(-79.4, 42.7, 34, 40)), (T('You') - 0.2, WIDE), (T('yours') + 0.3, WIDE2),
        (T('August') - 0.1, Cm(-77.2, 38.4, 34, 40)), (T('torch') + 0.6, DC0), (T('Weeks') - 0.2, Cm(-76.7, 38.6, 30, 40)),
        (T('Francis') - 0.1, Cm(-76.7, 38.7, 32, 38)), (T('Then', 3) - 0.2, WIDE), (T('But') - 0.2, Cm(-89.8, 30.0, 36, 40)),
        (T('anyway') + 0.6, Cm(-89.8, 30.3, 40, 38)), (T('So') - 0.2, WIDE), (END, WIDE2)]
def cam_at(t):
    for (t0, a), (t1, b) in zip(KEYS, KEYS[1:]):
        if t < t1: return a.lerp(b, ease((t - t0) / max(0.01, t1 - t0)))
    return KEYS[-1][1]
# ---------------- talking ----------------
ACTED = []
for sg in SEGS:
    if sg['kind'] == 'acted':
        ws = [w for w in WORDS if sg['start'] - 0.3 <= w['s'] <= sg['start'] + 4]; n = len(sg['text'].split())
        ACTED.append((sg['start'], ws[min(n, len(ws)) - 1]['e'] if ws else sg['start'] + 2, sg['voice']))
def talking(t, voice):
    return any(v == voice and a <= t <= b for a, b, v in ACTED)
GROUPS, cur = [], []
for w in WORDS:
    cur.append(w)
    if len(cur) == 3 or w['w'][-1] in '.?:!,': GROUPS.append(cur); cur = []
if cur: GROUPS.append(cur)
CAPF = lambda: F('ExtraBold', 66)
def cap_words(g): return [x['w'] for x in g]
def cap_size(g):
    f = CAPF(); d = ImageDraw.Draw(Image.new('RGBA', (4, 4))); return d.textlength(' '.join(cap_words(g)), font=f) + 40, 100
CANDS = [1330, 1220, 1110, 1420, 1000, 890]
def place_captions():
    """one fixed y per caption line, chosen so it never covers characters, bubbles, labels or titles at any moment it is on screen"""
    path = f'{R}/work/capy.json'
    if os.path.exists(path): return {int(k): v for k, v in json.load(open(path)).items()}
    DRY[0] = True; out = {}
    for gi, g in enumerate(GROUPS):
        a, b = g[0]['s'] - 0.05, g[-1]['e'] + 0.15; occ = []
        for tt in np.linspace(a, b - 0.01, 5): occ += frame(float(tt))
        w, h = cap_size(g); best = None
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
            f = CAPF(); ws = cap_words(g); d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4))); sp = d0.textlength(' ', font=f)
            wl = [d0.textlength(w, font=f) for w in ws]; tot = sum(wl) + sp * (len(ws) - 1); x = W / 2 - tot / 2; y = CAPY[gi]
            pin = eout((t - g[0]['s'] + 0.05) / 0.12); lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            for w, wd, wo in zip(ws, wl, g):
                on = wo['s'] - 0.02 <= t < wo['e'] + 0.05
                d.text((x, y), w, font=f, fill=(255, 214, 0, 255) if on else (255, 255, 255, 255), anchor='lm', stroke_width=8, stroke_fill=(0, 0, 0, 255)); x += wd + sp
            img.alpha_composite(lay); break
def blink(t, seed): return 1.0 if ((t * 0.7 + seed * 0.37) % 3.1) < 0.12 else 0.0
# ---------------- frame ----------------
def frame(t):
    SLOTS.clear(); OCC.clear(); cam = cam_at(t)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255)) if DRY[0] else FL.render(cam, TEX, W, H).convert('RGBA')
    night = 0.0
    if T('bombard') - 0.4 <= t < T('dawn') + 0.6: night = clamp((t - T('bombard') + 0.4) / 0.4) * clamp((T('dawn') + 0.6 - t) / 0.8)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    gs = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); gl = cairo.Context(gs)
    far = cam.dist > 70
    # ---- personified faces (wide shots) ----
    def char(geom_anchor, sz, expr, look, seed, col, arms=()):
        x, y = P(cam, *geom_anchor); CH.face(c, x, y, sz, expr, look, blink(t, seed)); OCC.append((x, y + sz * 0.3, sz * 5.2, sz * 3.6))
        for (dx0, dy0, dx1, dy1, kind) in arms: CH.arm(c, x + dx0, y + dy0, x + dx1, y + dy1, sz * 0.9, col, kind); OCC.append((x + (dx0 + dx1) / 2, y + (dy0 + dy1) / 2, abs(dx1 - dx0) + sz * 2.5, abs(dy1 - dy0) + sz * 2.5))
        return x, y
    UKS = []
    if far and t >= T('1812') - 0.2:
        us_expr = 'furious' if T('furious') - 0.2 <= t < T('Thomas') else ('worried' if T('first') <= t < T('You') else ('shout' if talking(t, 'am_adam') else ('happy' if t >= T('So') else 'neutral')))
        us_arms = [(60, 40, 200, -170, 'point')] if T('That\'s') - 0.1 <= t < T('Thomas') else ([(60, 40, 170, -60, 'open')] if t >= T('So') else [])
        if t >= T('So') and talking(t, 'am_adam'): us_expr = 'shout'
        char((-81, 38.5), 34 * pop(t, T('1812') - 0.2) if t < T('1812') + 0.4 else 34, us_expr, (0.5, -0.3) if t < T('So') else (0.6, -0.5), 1, BLUE, us_arms)
        if t >= T('Canada') - 0.3:
            ca_expr = 'worried' if T('Canada') <= t < T('Thomas') else ('smug' if t >= T('So') + 1.5 else 'neutral')
            char((-71, 51.5), 32, ca_expr, (0.3, 0.6) if t < T('Thomas') else (0.5, 0.5), 2, RED, [(-60, 40, -140, -40, 'open')] if T('Excuse') - 0.1 <= t < T('Thomas') else [])
        if t >= T('Britain') - 0.3 and (t < T('Thomas') or T('You') - 0.3 <= t < T('August') or t >= T('Sorry') - 0.6):
            br_expr = 'furious' if T('You') - 0.3 <= t < T('August') else ('smug' if t < T('Thomas') else 'confused')
            UKS.append((br_expr,))
    X.apply_glow(img, gs, 12); img.alpha_composite(TO._pil(s))
    if UKS:
        segs = [(T('Britain') - 0.3, T('Thomas')), (T('You') - 0.3, T('August')), (T('Sorry') - 0.6, END + 1)]
        t0, t1 = next((a, b) for a, b in segs if a <= t < b); k = eout((t - t0) / 0.45) * clamp((t1 - t) / 0.4)
        ux, uy = W + 150 - 380 * k, (1330 if t >= T('So') else 1080); paste(img, uk_sticker(UKS[0][0], (-0.8, 0.2), blink(t, 3)), ux, uy)
        if T('You') - 0.3 <= t < T('August'):
            fs = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); fc = cairo.Context(fs); CH.arm(fc, ux - 50, uy + 10, ux - 190, uy - 40, 20, RED, 'fist'); CH.flame(fc, ux - 200, uy - 60, 32, t, 5); img.alpha_composite(TO._pil(fs))
        pill(img, (ux, uy + 200), 'Britain', (170, 30, 35), size=36, sc=k)
    if night > 0: img.alpha_composite(Image.new('RGBA', (W, H), (8, 15, 45, int(150 * night))))
    # ---- scene stickers ----
    if t < T('How') - 0.2:   # cold open: Washington 1814
        title(img, '1814', t, 0.0, T('How') - 0.3, 120)
        x, y = P(cam, *PL['Washington']); burn = clamp((t - T('fire') + 0.3) / 1.2)
        paste(img, CH.whitehouse(380, burn), x, y, pop(t, 0.2))
        if t >= T('ate') - 0.4: paste(img, art('table', lambda: CH.table(220)), x + 260, y + 220, pop(t, T('ate') - 0.4))
        for i in range(3):
            if t >= T('British') - 0.1 + i * 0.15:
                ph = int(t * 8 + i) % 6; eat = t >= T('ate') - 0.3 and i < 2
                paste(img, art(f'rc{ph}{eat}', lambda: CH.redcoat(ph * math.pi / 3, 120, eat)), x - 300 + i * 120 + (0 if eat else (t - T('British')) * 40), y + 260 + (i % 2) * 30, 1.0)
        if t >= T('fire') - 0.3:
            fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); fs = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); fc = cairo.Context(fs)
            for i, dx in enumerate((-130, -45, 45, 130)): CH.flame(fc, x + dx, y + 40, 95 * eout((t - T('fire') + 0.3 - i * 0.08) / 0.5), t, i)
            g = TO._pil(fs); img.alpha_composite(g.filter(ImageFilter.GaussianBlur(25))); img.alpha_composite(g)
    if T('How') - 0.2 <= t < T('1812') - 0.2:   # rewind
        a = clamp(1 - abs(t - (T('rewind') + 0.2)) / 0.8); d = ImageDraw.Draw(img)
        for i in range(12): yy = (i * 167 + int(t * 2200)) % H; d.rectangle([0, yy, W, yy + 5], fill=(255, 255, 255, int(100 * a)))
        title(img, 'REWIND', t, T('rewind') - 0.2, T('1812') - 0.3, 100, 960)
    if T('1812') - 0.2 <= t < T('That\'s') - 0.1:
        title(img, '1812', t, T('1812') - 0.2, T('The', 2) - 0.1 if False else T('furious') + 0.2, 120)
        if t >= T('36') - 0.1: x, y = P(cam, -84, 35); pill(img, (x, y + 90), 'USA: 36 years old', (40, 80, 180), size=40, sc=pop(t, T('36') - 0.1))
        if t >= T('navy') - 0.2:
            k = eout((t - T('navy') + 0.2) / 2.2); x0, y0 = W + 120, 1500; x1, y1 = P(cam, -69, 40); xs, ys = x0 + (x1 - x0) * k, y0 + (y1 - y0) * k
            paste(img, art('shipBR', lambda: CH.ship(200)), xs, ys)
            if t >= T('seizing') - 0.1: pill(img, (W // 2, 420), 'British navy seizes U.S. sailors', (170, 30, 35), size=38, sc=pop(t, T('seizing') - 0.1))
    if T('That\'s') - 0.2 <= t < T('Thomas') - 0.1:
        x, y = P(cam, -84, 37.5)
        if talking(t, 'am_adam') or t < T('Excuse') - 0.1: paste(img, art('b_us', lambda: CH.bubble("That's it.\nWe're taking Canada.", 46)), x + 80, y - 220, pop(t, T('That\'s') - 0.1))
        if t >= T('Excuse') - 0.1: x, y = P(cam, -98, 56.5); paste(img, art('b_ca', lambda: CH.bubble("Excuse me?\nI'm right here.", 46, tail='right')), x - 40, y - 200, pop(t, T('Excuse') - 0.1))
    if T('Thomas') - 0.1 <= t < T('first') - 0.2:
        paste(img, art('jeff', lambda: CH.parchment('Thomas\nJefferson', ['"a mere matter', 'of marching"', '', '1812'], 420)), W // 2, 850, pop(t, T('Thomas') - 0.1))
        stamp(img, 'IT WAS NOT.', t, T('not') - 0.1, y=1250, size=100)
    if T('first') - 0.2 <= t < T('Then', 2) - 0.1:
        x, y = P(cam, *PL['Detroit']); pill(img, (x, y + 70), 'Detroit', (40, 80, 180), size=40, sc=pop(t, T('first')))
        k = eout((t - T('invasion')) / 1.2); xs, ys = P(cam, -83.05 + 3.6 * k * (1 if t < T('surrendering') else 0.35), 42.33 + 0.5 * k)
        s2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c2 = cairo.Context(s2); c2.set_line_cap(cairo.LINE_CAP_ROUND)
        c2.move_to(x, y); c2.line_to(xs, ys); c2.set_source_rgb(1, 1, 1); c2.set_line_width(34); c2.stroke(); c2.move_to(x, y); c2.line_to(xs, ys); c2.set_source_rgb(0.25, 0.5, 1); c2.set_line_width(22); c2.stroke(); img.alpha_composite(TO._pil(s2))
        if t >= T('surrendering') - 0.1:
            d = ImageDraw.Draw(img); d.line([(x + 30, y - 20), (x + 30, y - 200)], fill=(90, 60, 30, 255), width=9); d.polygon([(x + 30, y - 200), (x + 170, y - 175), (x + 30, y - 140)], fill=(255, 255, 255, 255), outline=(30, 30, 30, 255))
            pill(img, (W // 2, 420), 'U.S. general surrenders Detroit', (40, 80, 180), size=38, sc=pop(t, T('surrendering')))
    if T('Then', 2) - 0.1 <= t < T('You') - 0.2:
        x, y = P(cam, *PL['York']); pill(img, (x, y + 90), 'York  (today: Toronto)', (170, 30, 35), size=40, sc=pop(t, T('York') - 0.1))
        if t >= T('burn') - 0.1:
            fs = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); fc = cairo.Context(fs)
            for i, dx in enumerate((-50, 0, 50)): CH.flame(fc, x + dx, y, 45 * eout((t - T('burn') + 0.1 - i * 0.08) / 0.4), t, i)
            g = TO._pil(fs); img.alpha_composite(g.filter(ImageFilter.GaussianBlur(22))); img.alpha_composite(g)
        if t >= T('capital') - 0.1: pill(img, (W // 2, 420), 'capital of Upper Canada', (170, 30, 35), size=40, sc=pop(t, T('capital') - 0.1))
    if T('You') - 0.2 <= t < T('August') - 0.1:
        x, y = W - 230, 1080; paste(img, art('b_br', lambda: CH.bubble("You burned our capital?\nFine. We'll burn yours.", 42, tail='right')), x - 120, y - 330, pop(t, T('You') - 0.1))
    if T('August') - 0.1 <= t < T('Weeks') - 0.2:
        title(img, 'August 1814', t, T('August'), T('British', 4) + 0.4, 96)
        x, y = P(cam, *PL['Washington']); burn = clamp((t - T('torch') + 0.2) / 1.0)
        paste(img, CH.whitehouse(340, burn), x, y)
        cx_, cy_ = P(cam, -77.009, 38.89); paste(img, art('cap', lambda: CH.capitol(220)), cx_ + 120, cy_ - 30)
        if t >= T('troops') - 0.1:
            for i in range(5):
                k = eout((t - T('troops') - i * 0.08) / 2.0); ph = int(t * 8 + i) % 6
                paste(img, art(f'rcw{ph}', lambda: CH.redcoat(ph * math.pi / 3, 110)), x + 380 - 330 * k + i * 50, y + 300 - 120 * k + (i % 2) * 30)
        if T('Dolley') - 0.1 <= t < T('British', 5) - 0.1:
            k = eout((t - T('portrait') + 0.2) / 1.6); paste(img, art('port', lambda: CH.portrait(170)), x - 160 - 360 * k, y - 60 + 200 * k, pop(t, T('Dolley') - 0.1), rot=8 * math.sin(t * 6))
            pill(img, (W // 2, 420), 'Dolley Madison saves the portrait', (40, 80, 180), size=38, sc=pop(t, T('Dolley')))
        if t >= T('dinner', 2) - 0.2: paste(img, art('table2', lambda: CH.table(200)), x + 250, y + 210, pop(t, T('dinner', 2) - 0.2))
        if t >= T('torch') - 0.1:
            fs = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); fc = cairo.Context(fs)
            for i, dx in enumerate((-110, -35, 35, 110)): CH.flame(fc, x + dx, y + 10, 55 * eout((t - T('torch') + 0.1 - i * 0.07) / 0.5), t, i)
            for i, dx in enumerate((-40, 40)): CH.flame(fc, cx_ + 120 + dx, cy_ - 30, 40 * eout((t - T('torch') - 0.2 - i * 0.07) / 0.5), t, i + 4)
            g = TO._pil(fs); img.alpha_composite(g.filter(ImageFilter.GaussianBlur(25))); img.alpha_composite(g)
    if T('Weeks') - 0.2 <= t < T('Then', 3) - 0.2:
        x, y = P(cam, *PL['Baltimore']); pill(img, (x, y + 150), 'Fort McHenry, Baltimore', (40, 80, 180), size=38, sc=pop(t, T('Fort') - 0.1))
        for i in range(3): paste(img, art('shipBR2', lambda: CH.ship(170)), x + 260 + i * 110, y + 380 + (i % 2) * 40)
        if T('bombard') - 0.2 <= t < T('dawn') + 0.3:
            d = ImageDraw.Draw(img)
            for i in range(4):
                u = ((t * 0.9 + i * 0.27) % 1.0); sx, sy = x + 280 + i * 60, y + 360; px_ = sx + (x - sx) * u; py_ = sy + (y - sy) * u - 420 * math.sin(math.pi * u)
                d.ellipse([px_ - 9, py_ - 9, px_ + 9, py_ + 9], fill=(255, 200, 90, 255))
                if u > 0.92: d.ellipse([x - 40 + i * 10, y - 60, x + 40 + i * 10, y + 20], fill=(255, 170, 60, 180))
        if t >= T('dawn'): paste(img, CH.us_flag15(300, t), x - 20, y - 150, pop(t, T('flag') - 0.1))
        if t >= T('Francis') - 0.1: paste(img, art('poem', lambda: CH.parchment('Defence of\nFort M\'Henry', ['O say can you see,', 'by the dawn\'s early light...', '', '- F. S. Key, 1814'], 400)), W // 2, 1150, pop(t, T('Francis') - 0.1))
        if t >= T('anthem') - 0.1: pill(img, (W // 2, 420), 'becomes the national anthem', (40, 80, 180), size=40, sc=pop(t, T('anthem') - 0.1))
    if T('Then', 3) - 0.2 <= t < T('But') - 0.2:
        paste(img, art('treaty', lambda: CH.parchment('Treaty of\nGhent', ['December 24, 1814', '', 'Borders: same as before'], 440)), W // 2, 1150, pop(t, T('peace') - 0.1))
        stamp(img, 'NOTHING CHANGES', t, T('nothing') - 0.1, y=1450, size=88)
    if T('But') - 0.2 <= t < T('So') - 0.2:
        x, y = P(cam, *PL['New Orleans']); pill(img, (x, y + 90), 'New Orleans', (40, 80, 180), size=40, sc=pop(t, T('Orleans') - 0.4))
        if t >= T('news') - 0.1: pill(img, (W // 2, 330), 'news travels slowly...', (30, 30, 34), size=40, sc=pop(t, T('news') - 0.1))
        if t >= T('Two') - 0.1: pill(img, (W // 2, 430), '2 weeks AFTER the treaty', (170, 30, 35), size=42, sc=pop(t, T('Two') - 0.1))
        if t >= T('crushes') - 0.2:
            for i in range(4):
                u = (t - T('crushes') - i * 0.15) / 0.6
                if 0 <= u < 1:
                    es = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); ec = cairo.Context(es); ex, ey = x - 100 + i * 70, y - 30 - (i % 2) * 40; r = 25 + 95 * eout(u)
                    gr = cairo.RadialGradient(ex, ey, 0, ex, ey, r); gr.add_color_stop_rgba(0, 1, 1, 0.8, 1 - u); gr.add_color_stop_rgba(0.45, 1, 0.7, 0.1, 0.95 * (1 - u)); gr.add_color_stop_rgba(1, 0.8, 0.2, 0.05, 0)
                    ec.arc(ex, ey, r, 0, 6.3); ec.set_source(gr); ec.fill(); ec.arc(ex, ey, r * 1.25, 0, 6.3); ec.set_source_rgba(1, 1, 1, 0.8 * (1 - u)); ec.set_line_width(6); ec.stroke(); img.alpha_composite(TO._pil(es))
            pill(img, (x, y - 140), 'Andrew Jackson wins', (40, 80, 180), size=40, sc=pop(t, T('Jackson')))
    if t >= T('So') - 0.2:
        title(img, 'So who won?', t, T('So') - 0.2, T('America', 2) - 0.1, 96)
        x, y = P(cam, -84, 37.5)
        if t >= T('America', 2) - 0.1: paste(img, art('b_us2', lambda: CH.bubble('We won!', 54)), x + 60, y - 200, pop(t, T('America', 2) - 0.1))
        if t >= T('Canada', 3) - 0.1: x2, y2 = P(cam, -98, 56.5); paste(img, art('b_ca2', lambda: CH.bubble('No, WE won!', 54, tail='right')), x2 + 20, y2 - 190, pop(t, T('Canada', 3) - 0.1))
        if t >= T('Sorry') - 0.1: x3, y3 = W - 230, 1330; paste(img, art('b_br2', lambda: CH.bubble('Sorry,\nwhat war?', 50, tail='right')), x3 - 60, y3 - 300, pop(t, T('Sorry') - 0.1))
    if DRY[0]: return list(SLOTS + OCC)
    subtitle(img, t)
    d = ImageDraw.Draw(img); d.rectangle([0, H - 9, int(W * t / END), H], fill=(220, 40, 50, 255))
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
