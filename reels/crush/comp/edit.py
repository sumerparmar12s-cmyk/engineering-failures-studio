"""Crash at Crush - picture edit (1080x1920, 30 fps). 3D shots from work/fr/<shot>/f_XXXX.jpg,
satellite map move (Sentinel-2 cloudless 2016 by EOX, CC BY 4.0), cards, counters, captions (2-3 words, yellow pills).
usage: python3 comp/edit.py video OUT.mp4 [f0 f1]   |   python3 comp/edit.py stills T1 T2 ...   (writes work/stills/t_<T>.jpg)"""
import json, math, os, subprocess, sys, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
DUR = float(os.environ.get("DUR", 62.0)); NF = int(DUR * FPS)
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x): x = clamp(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, u): return a + (b - a) * u
def win(t, a, b, fi=0.2, fo=0.2): return ease((t - a) / fi) * (1 - ease((t - b) / fo))
FONTS = {}
def F(name, size):
    k = (name, size)
    if k not in FONTS: FONTS[k] = ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{name}.otf', size)
    return FONTS[k]
YEL = (255, 214, 0); RED = (226, 38, 32); GRN = (30, 170, 70)

# ------------------------------------------------------------------ timeline (seconds) - shared with comp/sound.py
SHOTS = [  # (shot, t0, t1, first source frame, source fps)
    ('smash', 0.00, 3.80, 0, 30), ('crowd', 3.80, 8.68, 0, 15), ('map', 8.68, 11.00, 0, 30), ('crushman', 11.00, 14.44, 0, 15),
    ('plan', 14.44, 19.22, 0, 15), ('town', 19.22, 26.26, 0, 15), ('think', 26.26, 29.50, 0, 30), ('warn', 29.50, 32.62, 49, 15),
    ('wave', 32.62, 35.00, 0, 15), ('jump', 35.00, 37.60, 0, 15), ('charge', 37.60, 41.34, 0, 15), ('boom', 41.34, 43.18, 0, 30),
    ('rain', 43.18, 48.38, 0, 15), ('photo', 48.38, 52.72, 0, 15), ('end', 52.72, 62.00, 0, 15)]
CAP = [(0.00, 0.68, 'NOBODY CRASHED'), (0.70, 1.30, 'THESE TRAINS'), (1.32, 2.40, 'BY MISTAKE.'), (2.46, 3.70, 'THEY SOLD TICKETS.'),
       (3.80, 4.84, '40,000 PEOPLE'), (4.86, 5.80, 'CAME TO WATCH'), (5.84, 6.26, 'BUT THE CRASH'), (6.28, 7.18, "WASN'T"), (7.20, 8.40, 'THE DANGEROUS PART.'),
       (11.00, 11.80, 'RAILROAD AGENT'), (11.82, 12.44, 'WILLIAM CRUSH'), (12.46, 13.14, 'WANTED TO SELL'), (13.16, 14.30, 'MORE TICKETS'),
       (14.44, 14.74, 'HIS PLAN?'), (14.76, 15.66, 'SMASH'), (15.68, 16.66, 'TWO OLD ENGINES'), (16.68, 17.10, 'TOGETHER'), (17.12, 17.78, 'HEAD-ON'),
       (17.80, 18.24, 'IN FRONT'), (18.26, 19.10, 'OF A CROWD'),
       (19.22, 19.54, 'THEY BUILT'), (19.56, 20.04, 'A WHOLE TOWN'), (20.06, 21.40, 'JUST FOR ONE DAY'), (21.66, 22.22, 'WELLS'), (22.24, 22.82, 'LEMONADE STANDS'),
       (22.84, 23.80, 'EVEN A JAIL'), (23.82, 24.76, 'AND THEY NAMED IT'), (24.78, 26.10, 'CRUSH, TEXAS'),
       (29.58, 30.22, 'ONE ENGINEER'), (30.24, 31.30, 'WARNED THEM'), (31.34, 32.50, 'NOBODY LISTENED'),
       (32.62, 33.84, 'AT 5 P.M.'), (33.86, 34.32, 'CRUSH WAVED'), (34.34, 34.98, 'HIS HAT'), (35.00, 35.80, 'THE ENGINEERS'), (35.82, 36.56, 'OPENED THE THROTTLES'),
       (36.58, 37.50, 'AND JUMPED'),
       (37.60, 38.30, 'TWO TRAINS'), (38.32, 39.22, '45 MILES'), (39.24, 40.00, 'AN HOUR'), (40.02, 40.42, 'STRAIGHT AT'), (40.44, 41.24, 'EACH OTHER'),
       (41.34, 42.22, 'THEN BOTH BOILERS'), (42.24, 43.10, 'EXPLODED'),
       (43.18, 43.96, 'IRON RAINED DOWN'), (43.98, 44.96, 'ON THE CROWD'), (44.98, 45.76, 'PIECES THE SIZE'), (45.78, 46.70, 'OF A POSTAGE STAMP'), (46.72, 47.30, 'TO'),
       (47.32, 48.30, 'HALF A WHEEL'),
       (48.38, 48.86, 'TWO PEOPLE'), (48.88, 49.80, 'WERE KILLED'), (49.94, 50.80, 'A PHOTOGRAPHER'), (50.82, 51.46, 'LOST AN EYE'), (51.48, 52.60, 'TO A FLYING BOLT'),
       (52.72, 53.34, 'AND WILLIAM CRUSH?'), (53.36, 54.00, 'FIRED'), (54.02, 54.84, 'THAT SAME DAY'), (54.86, 55.70, 'HIRED BACK'), (55.72, 56.80, 'THE VERY NEXT DAY'),
       (57.30, 57.94, 'BECAUSE NOW'), (57.96, 58.70, 'THE WHOLE COUNTRY'), (58.72, 59.50, 'KNEW HIS RAILROAD'), (59.56, 60.80, 'A DISASTER'), (60.82, 61.80, 'THAT SOLD TICKETS.')]
CAP_Y = {}                                                          # default 1385 (safe zone above the app UI), per-shot overrides after overlap QA
NOCAP = ('map', 'think')

# ------------------------------------------------------------------ 3D frames
CACHE = {}
def frame(name, idx):
    d = f'{R}/work/fr/{name}'; idx = max(0, int(idx))
    def load(i):
        p = f'{d}/f_{i:04d}.jpg'
        if not os.path.exists(p): return None
        if p not in CACHE:
            if len(CACHE) > 24: CACHE.clear()
            im = Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 60, 2)); CACHE[p] = im
        return CACHE[p]
    im = load(idx)
    if im is not None: return im
    have = sorted(int(q[2:6]) for q in os.listdir(d) if q.startswith('f_')) if os.path.isdir(d) else []
    if not have: return Image.new('RGB', (W, H), (200, 190, 175))
    lo = max([h for h in have if h <= idx], default=have[0]); hi = min([h for h in have if h >= idx], default=have[-1])
    if lo == hi or hi - lo > 3: return load(lo if abs(lo - idx) <= abs(hi - idx) else hi)
    return Image.blend(load(lo), load(hi), (idx - lo) / (hi - lo))


def frame_f(name, fi):
    d = f'{R}/work/fr/{name}'
    have = sorted(int(q[2:6]) for q in os.listdir(d) if q.startswith('f_')) if os.path.isdir(d) else []
    if not have: return Image.new('RGB', (W, H), (200, 190, 175))
    fi = min(max(fi, have[0]), have[-1]); a = int(math.floor(fi)); u = fi - a
    if u < 0.05 or a + 1 > have[-1]: return frame(name, a)
    return Image.blend(frame(name, a), frame(name, a + 1), u)


def zoom(img, z, ax=0.5, ay=0.5):
    if z <= 1.001: return img
    cw, ch = W / z, H / z; x0, y0 = (W - cw) * ax, (H - ch) * ay
    return img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BICUBIC)


BLUR = {}
def soft_bg(name, idx, light=0.38):
    """bright, blurred backdrop from a 3D frame for graphic cards (never dark)"""
    k = (name, idx)
    if k not in BLUR:
        im = frame(name, idx).filter(ImageFilter.GaussianBlur(18))
        BLUR[k] = Image.blend(im, Image.new('RGB', (W, H), (255, 248, 232)), light)
    return BLUR[k].copy()


# ------------------------------------------------------------------ map: USA -> Oregon -> Florence
def merc(lon, lat): return math.radians(lon) * 6378137.0, math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) * 6378137.0
class Layer:
    def __init__(s, name, br=1.15, con=1.08, sat=1.15):
        m = json.load(open(f'{R}/work/{name}.json')); im = Image.open(f'{R}/work/{m["img"]}').convert('RGB')
        im = ImageEnhance.Color(ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(br)).enhance(con)).enhance(sat)
        s.im = im; s.x0 = m['mx_left']; s.y0 = m['my_top']; s.res = m['res']
        s.x1 = s.x0 + im.width * s.res; s.y1 = s.y0 - im.height * s.res
    def covers(s, cx, cy, mpp): return s.x0 <= cx - W / 2 * mpp and cx + W / 2 * mpp <= s.x1 and s.y1 <= cy - H / 2 * mpp and cy + H / 2 * mpp <= s.y0
    def view(s, cx, cy, mpp):
        a = mpp / s.res; c = (cx - W / 2 * mpp - s.x0) / s.res; f = (s.y0 - (cy + H / 2 * mpp)) / s.res
        return s.im.transform((W, H), Image.AFFINE, (a, 0, c, 0, a, f), resample=Image.BICUBIC)
LAY = None; ORS = None
CEN = merc(-97.10, 31.76)             # Crush site, 3 mi south of West, McLennan County, Texas
def map_frame(t):
    global LAY, ORS
    if LAY is None:
        LAY = [Layer('MWA', 1.15), Layer('MTX', 1.15), Layer('MUS', 1.2)]
        g = json.load(open(f'{R}/../nwangle/dl/states_all.geojson'))
        ORS = []
        for f_ in g['features']:
            if f_['properties']['STUSAB'] != 'TX': continue
            geo = f_['geometry']; polys = geo['coordinates'] if geo['type'] == 'Polygon' else [p[0] for p in geo['coordinates']]
            ring = max(polys, key=len); ORS = [merc(*p) for p in ring]
    u = clamp(t / 2.0); e = 0.5 - 0.5 * math.cos(math.pi * u)
    w0, w1 = 4.2e6, 1.6e5
    wv = math.exp(lerp(math.log(w0), math.log(w1), e)); mpp = wv / W
    c0 = merc(-98.0, 37.5); k = clamp((math.log(w0) - math.log(wv)) / (math.log(w0) - math.log(6e5)))
    cx = lerp(c0[0], CEN[0], ease(k)); cy = lerp(c0[1], CEN[1], ease(k))
    cov = [l for l in LAY if l.covers(cx, cy, mpp)] or [LAY[-1]]
    lay = min(cov, key=lambda l: l.res)
    img = lay.view(cx, cy, mpp).convert('RGB').point(lambda v: min(255, int(255 * (v / 255) ** 0.72))).convert('RGBA')   # lift the dark satellite tones
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    sp = lambda p: ((p[0] - cx) / mpp + W / 2, (cy - p[1]) / mpp + H / 2)
    or_a = clamp((t - 0.25) / 0.15) * (1 - clamp((t - 1.25) / 0.2))
    if or_a > 0 and ORS:
        pts = [sp(p) for p in ORS]
        d.line(pts + [pts[0]], fill=(255, 255, 255, int(235 * or_a)), width=6, joint='curve')
        g = ov.filter(ImageFilter.GaussianBlur(6)); ov = Image.alpha_composite(g, ov)
    img = Image.alpha_composite(img, ov)
    return img, sp, or_a


# ------------------------------------------------------------------ graphics
class Screen:
    def __init__(s, img): s.img = img
    def pill(s, cx, cy, txt, a=1.0, sc=1.0, size=64, fill=YEL, fg=(10, 10, 12)):
        if a <= 0.02 or sc <= 0.02: return
        f = F('Black', size); tw = ImageDraw.Draw(s.img).textlength(txt, font=f); w, h = int(tw + size * 0.95), int(size * 1.5)
        cx = clamp(cx, w / 2 + 30, W - w / 2 - 30)
        im = Image.new('RGBA', (w + 40, h + 40), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle([20, 27, 20 + w, 27 + h], 16, fill=(0, 0, 0, 120)); im = im.filter(ImageFilter.GaussianBlur(5))
        d = ImageDraw.Draw(im); d.rounded_rectangle([20, 20, 20 + w, 20 + h], 16, fill=fill + (255,), outline=(0, 0, 0, 255), width=3)
        d.text((20 + w / 2, 20 + h / 2 + 2), txt, font=f, fill=fg, anchor='mm')
        if sc != 1: im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
        if a < 1: im.putalpha(im.getchannel('A').point(lambda q: int(q * a)))
        s.img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    def text(s, cx, cy, txt, size, a=1.0, sc=1.0, fill=(255, 255, 255), font='Black', stroke=8, rot=0):
        if a <= 0.02 or sc <= 0.02: return
        f = F(font, size); tw = ImageDraw.Draw(s.img).textlength(txt, font=f)
        im = Image.new('RGBA', (int(tw + size + 2 * stroke), int(size * 1.6 + 2 * stroke)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.text((im.width / 2, im.height / 2), txt, font=f, fill=fill + (255,), anchor='mm', stroke_width=stroke, stroke_fill=(0, 0, 0))
        if rot: im = im.rotate(rot, Image.BICUBIC, expand=True)
        if sc != 1: im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
        if a < 1: im.putalpha(im.getchannel('A').point(lambda q: int(q * a)))
        s.img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    def pin(s, x, y, a, t):
        if a <= 0.02: return
        ov = Image.new('RGBA', s.img.size, (0, 0, 0, 0)); o = ImageDraw.Draw(ov); ph = (t * 1.3) % 1.0; r = 20 + 70 * ph
        o.ellipse([x - r, y - r, x + r, y + r], outline=RED + (int(255 * a * (1 - ph)),), width=6)
        o.ellipse([x - 22, y - 22, x + 22, y + 22], fill=RED + (int(255 * a),), outline=(255, 255, 255, int(255 * a)), width=5)
        s.img.alpha_composite(ov)
    def cross(s, x0, y0, x1, y1, u, a=1.0, w=24):
        if u <= 0 or a <= 0.02: return
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); o = ImageDraw.Draw(ov)
        o.line([x0, y0, lerp(x0, x1, u), lerp(y0, y1, u)], fill=RED + (int(255 * a),), width=w)
        if u > 0.5: v = (u - 0.5) * 2; o.line([x1, y0, lerp(x1, x0, v), lerp(y0, y1, v)], fill=RED + (int(255 * a),), width=w)
        s.img.alpha_composite(ov)
    def paste(s, im, cx, cy, a=1.0, sc=1.0, rot=0):
        if a <= 0.02 or sc <= 0.02: return
        im = im.rotate(rot, Image.BICUBIC, expand=True) if rot else im
        im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
        if a < 1: im = im.copy(); im.putalpha(im.getchannel('A').point(lambda q: int(q * a)))
        s.img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def caption(scr, t, shot):
    if shot in NOCAP: return
    y = CAP_Y.get(shot, 1385)
    for a, b, txt in CAP:
        if a <= t < b:
            scr.pill(W / 2, y, txt, 1.0 - ease((t - b + 0.08) / 0.08), back((t - a) / 0.12), 62); return


ART = {}
def art(name):
    if name not in ART: ART[name] = Image.open(f'{R}/work/{name}.png').convert('RGBA')
    return ART[name]


def paste_rot(img, im, cx, cy, sc, rot, shadow=True):
    im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC).rotate(rot, Image.BICUBIC, expand=True)
    if shadow:
        sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); sh.putalpha(im.getchannel('A').point(lambda q: int(q * 0.45)))
        sh = sh.filter(ImageFilter.GaussianBlur(18)); img.alpha_composite(sh, (int(cx - im.width / 2 + 14), int(cy - im.height / 2 + 22)))
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def mark(ok, r=70):
    im = Image.new('RGBA', (2 * r, 2 * r), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=(GRN if ok else RED) + (255,), outline=(255, 255, 255, 255), width=6)
    if ok: d.line([(r * 0.5, r), (r * 0.88, r * 1.38), (r * 1.5, r * 0.62)], fill=(255, 255, 255, 255), width=int(r * 0.22), joint='curve')
    else:
        d.line([(r * 0.6, r * 0.6), (r * 1.4, r * 1.4)], fill=(255, 255, 255, 255), width=int(r * 0.22))
        d.line([(r * 1.4, r * 0.6), (r * 0.6, r * 1.4)], fill=(255, 255, 255, 255), width=int(r * 0.22))
    return im


def count(t, a, b, n0, n1):
    u = clamp((t - a) / (b - a)); return int(round(n0 + (n1 - n0) * (1 - (1 - u) ** 3)))


def rewind(img, u):
    """VHS rewind look: horizontal tear lines, desaturation, white noise streaks"""
    if u <= 0: return img
    img = ImageEnhance.Color(img).enhance(1 - 0.6 * u); random.seed(int(u * 40))
    out = img.copy()
    for _ in range(int(14 * u)):
        y = random.randrange(H); h = random.randint(8, 50); dx = random.randint(-80, 80)
        band = img.crop((0, y, W, min(H, y + h))); out.paste(band, (dx, y))
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for _ in range(int(30 * u)):
        y = random.randrange(H); d.line([(0, y), (W, y)], fill=(255, 255, 255, random.randint(40, 120)), width=random.randint(1, 3))
    return Image.alpha_composite(out.convert('RGBA'), ov).convert('RGB')


def arrow(scr, x0, y, x1, a, col=RED):
    if a <= 0.02: return
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); sg = 1 if x1 > x0 else -1
    d.line([(x0, y), (x1 - sg * 40, y)], fill=col + (int(255 * a),), width=26)
    d.polygon([(x1, y), (x1 - sg * 60, y - 42), (x1 - sg * 60, y + 42)], fill=col + (int(255 * a),))
    scr.img.alpha_composite(ov)


def compose(fi):
    t = fi / FPS
    shot, t0, t1, src, sfps = next((s for s in SHOTS if s[1] <= t < s[2]), SHOTS[-1])
    lt = t - t0; fidx = src + lt * sfps
    if shot == 'map':
        img, sp, or_a = map_frame(lt); scr = Screen(img)
        px, py = sp(CEN); pin_a = clamp((lt - 1.0) / 0.25)
        scr.pin(px, py, pin_a, lt)
        if or_a > 0.05: scr.pill(W / 2, 1250, 'TEXAS', or_a, 1.0, 62)
        scr.pill(W / 2, py + 150, 'CRUSH, TEXAS', pin_a, back((lt - 1.05) / 0.15), 58)
        scr.text(W / 2, 430, 'SEPT. 15, 1896', 110, win(t, 9.14, 10.9, 0.12, 0.12), back((t - 9.14) / 0.18), fill=YEL, stroke=10)
        img = scr.img
    elif shot == 'think':                                                # "You'd think somebody checked if the boilers could explode. Nope."
        img = soft_bg('warn', 0, 0.3).convert('RGBA'); scr = Screen(img)
        a1 = win(t, 26.3, 29.45, 0.15, 0.08)
        scr.text(W / 2, 360, "YOU'D THINK", 90, a1, back((t - 26.3) / 0.18), font='Bold', stroke=8)
        scr.text(W / 2, 490, 'SOMEBODY', 104, a1, back((t - 26.6) / 0.18), stroke=9)
        scr.text(W / 2, 610, 'CHECKED', 104, a1, back((t - 26.8) / 0.18), stroke=9)
        scr.text(W / 2, 745, 'THE BOILERS', 100, a1, back((t - 27.5) / 0.18), fill=YEL, stroke=10)
        if t >= 28.98:
            scr.cross(110, 430, 970, 810, ease((t - 28.98) / 0.14), a1, 26)
            scr.pill(W / 2, 980, 'NOPE.', a1, back((t - 29.0) / 0.14), 120, fill=RED, fg=(255, 255, 255))
        img = scr.img
    else:
        img = frame_f(shot, fidx)
        if shot == 'end' and t > 53.3: img = soft_bg('end', min(138, int((t - 52.72) * 15)), 0.25)
        if shot == 'crowd' and t > 7.95: img = rewind(img, ease((t - 7.95) / 0.45))
        img = img.convert('RGBA'); scr = Screen(img)
        if shot == 'smash' and t > 2.4:
            paste_rot(scr.img, art('ticket'), W / 2, lerp(-300, 420, back((t - 2.46) / 0.35)), 0.95, lerp(-14, -4, ease((t - 2.46) / 0.4)))
        if shot == 'crowd':
            scr.text(W / 2, 330, f'{count(t, 3.8, 4.9, 0, 40000):,}', 160, win(t, 3.8, 7.9, 0.08, 0.15), back((t - 3.8) / 0.18), fill=YEL, stroke=12)
            scr.pill(W / 2, 480, 'SPECTATORS', win(t, 3.95, 7.9, 0.1, 0.15), back((t - 3.95) / 0.15), 56, fill=(255, 255, 255))
            scr.text(W / 2, 330, 'THAT MORNING', 84, win(t, 8.05, 8.68, 0.1, 0.05), back((t - 8.05) / 0.15), fill=(255, 255, 255), stroke=8)
        if shot == 'crushman':
            scr.pill(W / 2, 250, 'WILLIAM G. CRUSH', win(t, 11.82, 14.4, 0.12, 0.12), back((t - 11.82) / 0.15), 62)
            scr.pill(W / 2, 370, 'KATY RAILROAD PASSENGER AGENT', win(t, 12.0, 14.4, 0.12, 0.12), back((t - 12.0) / 0.15), 40, fill=(255, 255, 255))
        if shot == 'plan':
            a = win(t, 15.68, 19.15, 0.12, 0.12)
            scr.pill(250, 330, 'No. 999', a, back((t - 15.68) / 0.15), 56, fill=(40, 160, 70), fg=(255, 255, 255))
            scr.pill(830, 330, 'No. 1001', a, back((t - 15.9) / 0.15), 56, fill=RED, fg=(255, 255, 255))
            b = win(t, 17.12, 19.15, 0.1, 0.12)
            arrow(scr, 120, 480, 500, b, (40, 160, 70)); arrow(scr, 960, 480, 580, b, RED)
        if shot == 'town':
            for (ta, tb, txt, x, y) in ((21.66, 22.6, 'WELLS', W / 2, 300), (22.24, 23.4, 'LEMONADE', W / 2, 300), (23.56, 24.6, 'JAIL', W / 2, 300)):
                pass
            scr.text(W / 2, 330, 'POP. 40,000', 110, win(t, 25.0, 26.2, 0.12, 0.08), back((t - 25.0) / 0.18), fill=YEL, stroke=10)
            scr.pill(W / 2, 470, 'FOR ONE DAY', win(t, 25.2, 26.2, 0.12, 0.08), back((t - 25.2) / 0.15), 52, fill=(255, 255, 255))
        if shot == 'warn':
            scr.pill(W / 2, 260, 'WARNING IGNORED', win(t, 31.34, 32.55, 0.1, 0.1), back((t - 31.34) / 0.15), 62, fill=RED, fg=(255, 255, 255))
        if shot == 'wave':
            scr.text(W / 2, 330, '5:00 P.M.', 140, win(t, 32.68, 34.95, 0.1, 0.12), back((t - 32.68) / 0.18), fill=YEL, stroke=11)
        if shot == 'charge':
            scr.text(W / 2, 320, f'{count(t, 37.8, 39.2, 0, 45)} MPH', 150, win(t, 37.8, 41.3, 0.08, 0.06), back((t - 37.8) / 0.18), fill=YEL, stroke=12)
        if shot == 'rain':
            scr.paste(art('i_stamp'), 260, 330, win(t, 45.9, 48.3, 0.1, 0.12), back((t - 45.9) / 0.18) * 0.85)
            scr.text(530, 330, '→', 120, win(t, 46.7, 48.3, 0.1, 0.12), back((t - 46.7) / 0.15), fill=(255, 255, 255), stroke=8)
            scr.paste(art('i_halfwheel'), 820, 330, win(t, 47.3, 48.3, 0.1, 0.12), back((t - 47.3) / 0.18) * 0.6)
        if shot == 'photo':
            scr.pill(W / 2, 260, '2 KILLED  ·  6+ HURT', win(t, 48.45, 52.6, 0.15, 0.15), 1.0, 50, fill=(255, 255, 255))
        if shot == 'end':
            if t > 53.3:
                paste_rot(scr.img, art('tele_fired'), W / 2, lerp(-400, 600, back((t - 53.36) / 0.4)), 0.95, lerp(-12, -4, ease((t - 53.36) / 0.4)))
            if t > 54.8:
                paste_rot(scr.img, art('tele_hired'), W / 2 + 20, lerp(2300, 1000, back((t - 54.86) / 0.4)), 0.95, lerp(10, 3, ease((t - 54.86) / 0.4)))
                scr.pill(W / 2, 1480 if t < 57.2 else -999, 'THE NEXT DAY', win(t, 55.7, 57.2, 0.12, 0.1), back((t - 55.7) / 0.15), 56, fill=GRN, fg=(255, 255, 255))
            if t > 57.2:
                img2 = soft_bg('end', 138, 0.2).convert('RGBA'); scr = Screen(img2)
                for k, (dx, rot, t0_) in enumerate(((-80, -9, 57.3), (60, 6, 57.75), (0, -2, 58.2))):
                    paste_rot(scr.img, art('news'), W / 2 + dx, lerp(2400, 800 + k * 10, back((t - t0_) / 0.4)), 0.82, rot)
            if t > 59.5:
                paste_rot(scr.img, art('ticket'), W / 2, lerp(-300, 1420, back((t - 59.56) / 0.4)), 0.9, -6)
                if t > 60.82:
                    scr.text(W / 2 + 60, 1430, 'SOLD OUT', 120, 1.0, back((t - 60.82) / 0.2), fill=RED, stroke=10, rot=12)
    scr = Screen(img); caption(scr, t, shot); img = scr.img.convert('RGB')
    for (ta, tb) in ((8.68, 0.12), (11.0, 0.12), (19.22, 0.1), (26.26, 0.1), (32.62, 0.08), (37.6, 0.1), (43.18, 0.1), (52.72, 0.12)):
        if ta <= t < ta + tb:
            img = Image.blend(img, Image.new('RGB', (W, H), (255, 255, 255)), 0.35 * (1 - (t - ta) / tb))
    for tb_ in (0.10, 41.67):                                             # the impacts: white flash
        if tb_ <= t < tb_ + 0.2:
            img = Image.blend(img, Image.new('RGB', (W, H), (255, 250, 235)), 0.6 * (1 - (t - tb_) / 0.2))
    if t > 61.4: img = Image.blend(img, Image.new('RGB', (W, H), (0, 0, 0)), ease((t - 61.4) / 0.55))
    return img


if __name__ == '__main__':
    if sys.argv[1] == 'stills':
        os.makedirs(f'{R}/work/stills', exist_ok=True)
        for a in sys.argv[2:]: compose(int(round(float(a) * FPS))).save(f'{R}/work/stills/t_{float(a):05.2f}.jpg', quality=90)
    else:
        out = sys.argv[2]; f0 = int(sys.argv[3]) if len(sys.argv) > 3 else 0; f1 = int(sys.argv[4]) if len(sys.argv) > 4 else NF
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for fi in range(f0, f1):
            p.stdin.write(compose(fi).tobytes())
            if fi % 60 == 0: print('frame', fi, flush=True)
        p.stdin.close(); p.wait()
