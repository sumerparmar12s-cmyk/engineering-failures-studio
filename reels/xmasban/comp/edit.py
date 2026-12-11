"""America Once Banned Christmas - picture edit (1080x1920, 30 fps). 3D shots from work/fr/<shot>/f_XXXX.jpg,
satellite map move (Sentinel-2 cloudless 2016 by EOX, CC BY 4.0), cards, counters, captions (2-3 words, yellow pills).
usage: python3 comp/edit.py video OUT.mp4 [f0 f1]   |   python3 comp/edit.py stills T1 T2 ...   (writes work/stills/t_<T>.jpg)"""
import json, math, os, subprocess, sys, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
DUR = float(os.environ.get("DUR", 55.6)); NF = int(DUR * FPS)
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
YEL = (255, 214, 0); RED = (226, 38, 32); GRN = (20, 140, 60)

# ------------------------------------------------------------------ timeline (seconds) - shared with comp/sound.py
SHOTS = [  # (shot, t0, t1, first source frame, source fps)
    ('hook', 0.00, 3.00, 0, 30), ('notice', 3.00, 7.50, 0, 30), ('wreath', 7.50, 12.25, 0, 15), ('map', 12.25, 15.75, 0, 30),
    ('puritans', 15.75, 21.90, 0, 15), ('bible', 21.90, 27.15, 0, 30), ('wassail', 27.15, 33.65, 0, 15), ('rule', 33.65, 39.00, 0, 30),
    ('counter', 39.00, 41.00, 0, 30), ('school', 41.00, 47.30, 0, 10.8), ('paper', 47.30, 51.40, 0, 30), ('end', 51.40, 55.60, 0, 15)]
CAP = [(0.30, 1.30, 'MERRY CHRISTMAS!'), (1.37, 1.98, "THAT'LL BE"), (1.98, 2.95, 'FIVE SHILLINGS'),
       (2.95, 4.15, 'A JOKE?'), (4.24, 5.40, 'IN 1659'), (5.46, 6.55, 'IN MASSACHUSETTS'), (6.60, 7.48, 'IT WAS THE LAW'),
       (7.58, 8.40, 'AMERICA ONCE'), (8.42, 9.55, 'BANNED CHRISTMAS'), (9.72, 10.90, 'THE PEOPLE WHO'), (10.94, 11.30, 'NOT WHO'), (11.30, 12.20, "YOU'D THINK"),
       (18.24, 19.42, 'THE PURITANS'), (19.48, 20.50, 'WHO CAME HERE'), (20.52, 21.85, 'FOR RELIGIOUS FREEDOM'),
       (22.30, 22.98, "CHRISTMAS WASN'T"), (23.00, 23.85, 'IN THE BIBLE'), (23.90, 24.60, 'NO DATE'), (24.64, 25.42, 'NO FEAST'),
       (25.46, 26.10, 'JUST AN EXCUSE'), (26.12, 27.10, 'TO PARTY'),
       (27.18, 27.75, 'BACK THEN?'), (27.78, 28.80, 'IT KIND OF WAS'), (28.86, 29.48, 'DRINKING'), (29.50, 29.76, 'GAMBLING'),
       (29.78, 30.62, 'ROWDY CROWDS'), (30.64, 31.92, 'DOOR TO DOOR'), (31.96, 32.62, 'DEMANDING FOOD'), (32.66, 33.60, 'AND DRINK'),
       (33.70, 34.80, 'THE RULE:'),
       (41.30, 42.36, 'EVEN AFTER IT ENDED'), (42.40, 43.36, 'BOSTON SCHOOLS'), (43.40, 44.22, 'HELD CLASS'), (44.26, 45.50, 'ON CHRISTMAS DAY'),
       (47.34, 48.34, 'THAT SAME YEAR'), (48.38, 49.05, 'CONGRESS FINALLY'), (49.08, 49.84, 'MADE CHRISTMAS'), (49.86, 51.30, 'A FEDERAL HOLIDAY'),
       (51.42, 52.15, 'SO THIS YEAR'), (52.18, 53.00, 'SAY MERRY CHRISTMAS'), (53.04, 53.84, 'AS LOUD AS YOU WANT'), (53.86, 55.40, "IT'S FREE NOW")]
CAP_Y = {'wreath': 1500}                                            # default 1385 (safe zone above the app UI), per-shot overrides after overlap QA
NOCAP = ('map', 'rule', 'counter')

# ------------------------------------------------------------------ 3D frames
CACHE = {}
def frame(name, idx):
    d = f'{R}/work/fr/{name}'; idx = max(0, idx)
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


# ------------------------------------------------------------------ map: USA -> Massachusetts -> Boston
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
LAY = None; MA = None
CEN = merc(-71.0589, 42.3601)            # Boston
def map_frame(t):
    global LAY, MA
    if LAY is None:
        LAY = [Layer('MBOS', 1.2), Layer('MNE', 1.2), Layer('MUS', 1.2)]
        g = json.load(open(f'{R}/../nwangle/dl/states_all.geojson'))
        MA = [merc(*p) for f in g['features'] if f['properties']['STUSAB'] == 'MA' for p in f['geometry']['coordinates'][0]]
    u = clamp(t / 2.4); e = 0.5 - 0.5 * math.cos(math.pi * u)
    w0, w1 = 4.2e6, 6.0e4
    wv = math.exp(lerp(math.log(w0), math.log(w1), e)); mpp = wv / W
    c0 = merc(-96.0, 38.5); k = clamp((math.log(w0) - math.log(wv)) / (math.log(w0) - math.log(4e5)))
    cx = lerp(c0[0], CEN[0], ease(k)); cy = lerp(c0[1], CEN[1], ease(k))
    cov = [l for l in LAY if l.covers(cx, cy, mpp)] or [LAY[-1]]
    lay = min(cov, key=lambda l: l.res)
    img = lay.view(cx, cy, mpp).convert('RGBA')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    sp = lambda p: ((p[0] - cx) / mpp + W / 2, (cy - p[1]) / mpp + H / 2)
    ma_a = clamp((t - 0.7) / 0.15) * (1 - clamp((t - 1.6) / 0.2))
    if ma_a > 0:
        pts = [sp(p) for p in MA]
        d.line(pts + [pts[0]], fill=(255, 255, 255, int(235 * ma_a)), width=6, joint='curve')
        g = ov.filter(ImageFilter.GaussianBlur(6)); ov = Image.alpha_composite(g, ov)
    img = Image.alpha_composite(img, ov)
    return img, sp, ma_a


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
    def stamp(s, cx, cy, txt, size, a, sc, rot=-12, col=RED):
        """rubber-stamp: outlined box + text, slightly rough, rotated"""
        if a <= 0.02 or sc <= 0.02: return
        f = F('Black', size); tw = ImageDraw.Draw(s.img).textlength(txt, font=f); pad = size * 0.35
        im = Image.new('RGBA', (int(tw + 2 * pad + 40), int(size * 1.5 + 40)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([20, 20, im.width - 20, im.height - 20], 14, outline=col + (255,), width=int(size * 0.12))
        d.text((im.width / 2, im.height / 2 + 2), txt, font=f, fill=col + (255,), anchor='mm')
        random.seed(4); px = im.load()
        for _ in range(int(im.width * im.height * 0.04)):
            x, y = random.randrange(im.width), random.randrange(im.height); r_, g_, b_, al = px[x, y]; px[x, y] = (r_, g_, b_, int(al * 0.25))
        im = im.rotate(rot, Image.BICUBIC, expand=True)
        im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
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


COIN = None
def coin(r):
    im = Image.new('RGBA', (2 * r + 8, 2 * r + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([4, 4, 4 + 2 * r, 4 + 2 * r], fill=(205, 205, 210, 255), outline=(90, 90, 95, 255), width=5)
    d.ellipse([16, 16, 2 * r - 8, 2 * r - 8], outline=(150, 150, 155, 255), width=3)
    d.text((4 + r, 4 + r), '1s', font=F('Black', int(r * 0.8)), fill=(110, 110, 115, 255), anchor='mm')
    return im


def icon(kind, r=110):
    """simple flat icons for the rule card"""
    im = Image.new('RGBA', (2 * r, 2 * r), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, 2 * r - 1, 2 * r - 1], fill=(255, 250, 238, 255), outline=(20, 20, 20, 255), width=6)
    if kind == 'cal':
        d.rounded_rectangle([r * 0.5, r * 0.55, r * 1.5, r * 1.5], 10, fill=(255, 255, 255, 255), outline=(20, 20, 20, 255), width=5)
        d.rectangle([r * 0.5, r * 0.55, r * 1.5, r * 0.82], fill=RED + (255,))
        d.text((r, r * 1.17), '25', font=F('Black', int(r * 0.45)), fill=(20, 20, 20, 255), anchor='mm')
    elif kind == 'feast':
        d.ellipse([r * 0.45, r * 0.95, r * 1.55, r * 1.45], fill=(240, 240, 240, 255), outline=(20, 20, 20, 255), width=4)
        d.ellipse([r * 0.62, r * 0.62, r * 1.38, r * 1.25], fill=(200, 120, 40, 255), outline=(20, 20, 20, 255), width=4)
        d.line([r * 1.3, r * 0.75, r * 1.55, r * 0.5], fill=(240, 230, 210, 255), width=12)
    else:   # party: tankards clinking
        for dx, rot in ((-0.28, 12), (0.28, -12)):
            mug = Image.new('RGBA', (int(r * 0.6), int(r * 0.8)), (0, 0, 0, 0)); md = ImageDraw.Draw(mug)
            md.rectangle([0, int(r * 0.12), int(r * 0.46), int(r * 0.8) - 1], fill=(150, 90, 40, 255), outline=(20, 20, 20, 255), width=4)
            md.ellipse([0, 0, int(r * 0.46), int(r * 0.24)], fill=(255, 255, 255, 255), outline=(20, 20, 20, 255), width=3)
            mug = mug.rotate(rot, Image.BICUBIC, expand=True); im.alpha_composite(mug, (int(r + dx * r - mug.width / 2), int(r - mug.height / 2)))
    return im


def count(t, a, b, n0, n1):
    u = clamp((t - a) / (b - a)); return int(round(n0 + (n1 - n0) * (1 - (1 - u) ** 3)))


def compose(fi):
    t = fi / FPS
    shot, t0, t1, src, sfps = next((s for s in SHOTS if s[1] <= t < s[2]), SHOTS[-1])
    lt = t - t0; fidx = src + lt * sfps
    if shot == 'map':
        img, sp, ma_a = map_frame(lt); scr = Screen(img)
        px, py = sp(CEN); pin_a = clamp((lt - 2.3) / 0.25)
        scr.pin(px, py, pin_a, lt)
        if ma_a > 0.05: scr.pill(W / 2, 1180, 'MASSACHUSETTS', ma_a, 1.0, 58)
        scr.pill(W / 2, py + 150, 'BOSTON', pin_a, back((lt - 2.35) / 0.15), 58)
        scr.pill(W / 2, 300, 'MASSACHUSETTS BAY COLONY', win(t, 12.3, 15.7, 0.15, 0.12), back((t - 12.3) / 0.18), 50, fill=(255, 255, 255))
        scr.text(W / 2, 470, 'MAY 1659', 130, win(t, 14.02, 15.7, 0.12, 0.12), back((t - 14.02) / 0.18), fill=YEL, stroke=10)
        img = scr.img
    elif shot == 'bible':                                                # "Christmas wasn't in the Bible. No date. No feast."
        img = soft_bg('end', 30, 0.3).convert('RGBA'); scr = Screen(img)
        z = 0.62 + 0.06 * ease(lt / 5.2)
        paste_rot(img, art('bible'), W / 2, 900, z, 3 - 2 * ease(lt / 5.2))
        scr.text(W / 2, 420, 'DEC 25 ?', 150, win(t, 22.3, 27.1, 0.15, 0.15), back((t - 22.3) / 0.2), fill=YEL, stroke=11)
        scr.stamp(W / 2 - 230, 1080, 'NO DATE', 70, win(t, 23.9, 27.1, 0.08, 0.15), lerp(1.6, 1.0, ease((t - 23.9) / 0.12)), rot=10)
        scr.stamp(W / 2 + 220, 760, 'NO FEAST', 70, win(t, 24.64, 27.1, 0.08, 0.15), lerp(1.6, 1.0, ease((t - 24.64) / 0.12)), rot=-9)
        img = scr.img
    elif shot == 'rule':                                                 # "No day off. No feasting. No celebrating. Or pay five shillings."
        img = soft_bg('wassail', 60, 0.45).convert('RGBA'); scr = Screen(img)
        scr.text(W / 2, 250, 'THE RULE', 110, win(t, 33.7, 38.95, 0.15, 0.12), back((t - 33.7) / 0.18), fill=YEL, stroke=10)
        rows = [(34.86, 'cal', 'NO DAY OFF'), (35.82, 'feast', 'NO FEASTING'), (36.56, 'party', 'NO CELEBRATING')]
        for i, (ta, ic, lab) in enumerate(rows):
            y = 520 + i * 270; a = win(t, ta - 0.05, 38.95, 0.12, 0.12)
            if a <= 0.02: continue
            im = icon(ic); sc = back((t - ta + 0.05) / 0.15)
            im2 = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
            if a < 1: im2.putalpha(im2.getchannel('A').point(lambda q: int(q * a)))
            img.alpha_composite(im2, (int(250 - im2.width / 2), int(y - im2.height / 2)))
            scr.cross(170, y - 80, 330, y + 80, ease((t - ta - 0.12) / 0.15), a, 18)
            scr.text(700, y, lab, 60, a, 1.0, fill=(255, 255, 255), stroke=7)
        pa = win(t, 37.4, 38.95, 0.12, 0.12)
        scr.pill(W / 2, 1330, 'OR PAY 5 SHILLINGS', pa, back((t - 37.4) / 0.15), 66, fill=RED, fg=(255, 255, 255))
        for k in range(5):                                               # five coins drop and bounce
            tk = 37.6 + k * 0.1
            if t < tk: continue
            u = t - tk; yb = 1560 - max(0.0, 520 - 2600 * u * u) if u < 0.447 else 1560 - 40 * abs(math.sin((u - 0.447) * 9)) * math.exp(-(u - 0.447) * 6)
            c = coin(58); img.alpha_composite(c, (int(W / 2 - 300 + k * 150 - c.width / 2), int(yb - c.height / 2)))
    elif shot == 'counter':                                              # "That ban lasted twenty-two years."
        img = soft_bg('wreath', 70, 0.42).convert('RGBA'); scr = Screen(img)
        yr = count(t, 39.06, 40.0, 1659, 1681)
        scr.text(W / 2, 760, str(yr), 230, 1.0, back((t - 39.0) / 0.18), fill=(255, 255, 255), stroke=12)
        scr.text(W / 2, 520, 'BANNED', 90, 1.0, back((t - 39.0) / 0.18), fill=RED, stroke=9)
        scr.pill(W / 2, 1060, '22 YEARS', clamp((t - 39.98) / 0.1), back((t - 39.98) / 0.15), 96, fill=YEL)
        scr.text(W / 2, 1300, 'REPEALED IN 1681', 52, clamp((t - 40.2) / 0.15), 1.0, font='Bold', stroke=6)
        img = scr.img
    elif shot == 'paper':                                                # newspaper, 1870
        img = soft_bg('end', 10, 0.35).convert('RGBA'); scr = Screen(img)
        u = ease(lt / 4.1)
        paste_rot(img, art('newspaper'), W / 2, 980 - 80 * u, lerp(0.62, 0.74, u) * back(lt / 0.35), lerp(-14, -4, ease(lt / 0.5)))
        scr.pill(W / 2, 150, 'JUNE 28, 1870', clamp((lt - 0.3) / 0.15), back((lt - 0.3) / 0.15), 58, fill=(255, 255, 255))
        img = scr.img
    else:
        img = frame_f(shot, fidx)
        if shot == 'notice':                                             # after the slam: hold the last frame and push in on the paper
            if lt > 1.4: img = zoom(frame('notice', 42), 1.0 + 0.45 * ease((lt - 1.4) / 3.0), 0.66, 0.58)
        if shot == 'end': img = zoom(img, 1.18 + 0.06 * ease(lt / 4.2), 0.52, 0.66)   # crop the empty ceiling, slow push
        img = img.convert('RGBA'); scr = Screen(img)
        if shot == 'notice':
            scr.stamp(W / 2 + 20, 600, 'BANNED', 150, win(t, 3.32, 7.45, 0.06, 0.15), lerp(2.2, 1.0, ease((t - 3.32) / 0.1)), rot=-14)
            scr.text(W / 2, 330, '1659', 190, win(t, 4.22, 7.45, 0.12, 0.15), back((t - 4.22) / 0.18), fill=YEL, stroke=12)
        if shot == 'puritans':                                           # "You'd think it was some cruel king. Nope."
            a = win(t, 15.82, 18.2, 0.15, 0.15)
            scr.text(W / 2, 300, "YOU'D THINK", 70, a, back((t - 15.82) / 0.18), font='Bold', stroke=7)
            scr.text(W / 2, 410, 'A CRUEL KING', 100, a, back((t - 15.95) / 0.18), stroke=9)
            if t >= 17.6:
                scr.cross(150, 230, 930, 480, ease((t - 17.6) / 0.16), a, 26)
                scr.pill(W / 2, 620, 'NOPE.', a, back((t - 17.64) / 0.14), 96, fill=RED, fg=(255, 255, 255))
        if shot == 'wreath':
            scr.pill(W / 2, 250, 'BOSTON, 1659', win(t, 7.6, 12.2, 0.2, 0.2), 1.0, 44, fill=(240, 240, 235))
        if shot == 'school':
            scr.pill(W / 2, 250, 'BOSTON SCHOOL', win(t, 41.1, 45.4, 0.2, 0.2), 1.0, 44, fill=(240, 240, 235))
            a = win(t, 45.54, 47.25, 0.12, 0.12)
            scr.text(W / 2, 330, 'AS LATE AS', 80, a, back((t - 45.54) / 0.15), font='Bold', stroke=8)
            scr.text(W / 2, 470, '1870', 190, a, back((t - 45.88) / 0.18), fill=YEL, stroke=12)
        if shot == 'wassail':
            scr.pill(W / 2, 250, '1600s "WASSAILING"', win(t, 27.3, 33.5, 0.2, 0.2), 1.0, 44, fill=(240, 240, 235))
    scr = Screen(img); caption(scr, t, shot); img = scr.img.convert('RGB')
    for (ta, tb) in ((3.0, 0.1), (12.25, 0.12), (21.9, 0.12), (27.15, 0.1), (33.65, 0.12), (41.0, 0.12), (47.3, 0.12), (51.4, 0.15)):
        if ta <= t < ta + tb:                                            # quick flash-dissolve at section changes
            img = Image.blend(img, Image.new('RGB', (W, H), (255, 255, 255)), 0.35 * (1 - (t - ta) / tb))
    if t > 55.1: img = Image.blend(img, Image.new('RGB', (W, H), (0, 0, 0)), ease((t - 55.1) / 0.5))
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
