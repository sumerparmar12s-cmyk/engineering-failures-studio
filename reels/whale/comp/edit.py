"""The Exploding Whale - picture edit (1080x1920, 30 fps). 3D shots from work/fr/<shot>/f_XXXX.jpg,
satellite map move (Sentinel-2 cloudless 2016 by EOX, CC BY 4.0), cards, counters, captions (2-3 words, yellow pills).
usage: python3 comp/edit.py video OUT.mp4 [f0 f1]   |   python3 comp/edit.py stills T1 T2 ...   (writes work/stills/t_<T>.jpg)"""
import json, math, os, subprocess, sys, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
DUR = float(os.environ.get("DUR", 55.5)); NF = int(DUR * FPS)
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
    ('crush', 0.00, 3.50, 0, 30), ('lot', 3.50, 7.80, 0, 15), ('map', 7.80, 10.90, 0, 30), ('beach', 10.90, 16.25, 0, 15),
    ('truck', 16.25, 19.50, 0, 15), ('think', 19.50, 24.45, 0, 30), ('crates', 24.45, 27.20, 0, 15), ('warn', 27.20, 32.90, 0, 15),
    ('plunger', 32.90, 34.50, 0, 30), ('blast', 34.50, 38.60, 0, 15), ('rain', 38.60, 42.00, 0, 15), ('after', 42.00, 47.00, 0, 15),
    ('end', 47.00, 55.50, 0, 15)]
CAP = [(0.00, 0.62, "THIS MAN'S"), (0.64, 1.30, 'BRAND-NEW CAR'), (1.32, 2.00, 'JUST GOT CRUSHED'), (2.02, 3.30, 'BY A WHALE.'),
       (3.50, 4.30, 'NO OCEAN.'), (4.36, 5.05, 'NO STORM.'), (5.12, 6.15, 'JUST A PARKING LOT'), (6.22, 7.50, 'A REALLY BAD PLAN'),
       (10.92, 11.70, 'A DEAD SPERM WHALE'), (11.74, 12.95, 'WASHED UP'), (13.06, 14.30, '45 FEET LONG'), (14.62, 15.25, '8 TONS'),
       (15.32, 16.20, 'AND IT STANK'),
       (16.30, 16.95, 'THE JOB'), (16.96, 17.90, 'OF GETTING RID OF IT'), (18.28, 19.40, 'THE HIGHWAY DEPARTMENT'),
       (27.26, 27.90, 'ONE VETERAN'), (27.94, 28.80, 'EXPLOSIVES TRAINING'), (28.82, 29.95, 'WARNED THEM'),
       (32.92, 33.30, 'THEY LIT IT'), (33.34, 34.40, 'ANYWAY.'),
       (34.52, 35.18, 'THE BLAST'), (35.20, 36.60, 'THREW WHALE INTO THE SKY'), (36.80, 37.60, 'AND THEN'), (37.62, 38.50, 'IT ALL CAME DOWN'),
       (38.60, 39.12, 'ON THE CROWD'), (39.16, 40.20, 'ON THE CARS'), (40.26, 41.80, 'UP TO 800 FEET AWAY'),
       (42.02, 42.95, 'MOST OF THE WHALE?'), (43.08, 44.05, 'STILL LYING THERE'), (44.10, 45.05, 'ON THE BEACH'),
       (45.12, 45.98, 'EVEN THE SEAGULLS'), (46.04, 46.95, 'FLEW AWAY'),
       (47.08, 48.12, 'THAT CRUSHED CAR?'), (48.18, 48.90, 'IT BELONGED TO'), (48.96, 50.70, 'A LOCAL EXPLOSIVES EXPERT'),
       (50.86, 51.18, 'HE BOUGHT IT'), (51.20, 51.95, 'JUST DAYS BEFORE'), (52.00, 53.82, 'AT A SALE PROMISING'), (53.90, 55.20, 'A WHALE OF A DEAL')]
CAP_Y = {}                                                          # default 1385 (safe zone above the app UI), per-shot overrides after overlap QA
NOCAP = ('map', 'think', 'crates')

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
CEN = merc(-124.10, 44.02)            # Florence, Oregon
def map_frame(t):
    global LAY, ORS
    if LAY is None:
        LAY = [Layer('MFL', 1.2), Layer('MOR', 1.2), Layer('MUS', 1.2)]
        g = json.load(open(f'{R}/../nwangle/dl/states_all.geojson'))
        ORS = [merc(*p) for f in g['features'] if f['properties']['STUSAB'] == 'OR' for p in f['geometry']['coordinates'][0]]
    u = clamp(t / 2.3); e = 0.5 - 0.5 * math.cos(math.pi * u)
    w0, w1 = 4.2e6, 9.0e4
    wv = math.exp(lerp(math.log(w0), math.log(w1), e)); mpp = wv / W
    c0 = merc(-104.0, 41.0); k = clamp((math.log(w0) - math.log(wv)) / (math.log(w0) - math.log(5e5)))
    cx = lerp(c0[0], CEN[0], ease(k)); cy = lerp(c0[1], CEN[1], ease(k))
    cov = [l for l in LAY if l.covers(cx, cy, mpp)] or [LAY[-1]]
    lay = min(cov, key=lambda l: l.res)
    img = lay.view(cx, cy, mpp).convert('RGBA')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    sp = lambda p: ((p[0] - cx) / mpp + W / 2, (cy - p[1]) / mpp + H / 2)
    or_a = clamp((t - 0.35) / 0.15) * (1 - clamp((t - 1.1) / 0.2))
    if or_a > 0:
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
    if shot == 'warn' and t > 30.0: return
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


# ---------- flat icons (original drawings)
ICONS = {}
def icon(kind):
    if kind in ICONS: return ICONS[kind]
    if kind == 'whale':
        im = Image.new('RGBA', (460, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(im)      # sperm whale: big square head, tapering body, flukes
        body = [(20, 70), (40, 50), (200, 48), (300, 80), (370, 120), (395, 130), (370, 150), (290, 185), (200, 205), (60, 205), (25, 190)]
        d.polygon(body, fill=(70, 80, 95, 255), outline=(15, 15, 20, 255), width=7)
        d.polygon([(385, 130), (450, 70), (430, 130), (450, 195)], fill=(70, 80, 95, 255), outline=(15, 15, 20, 255), width=6)
        d.ellipse([150, 105, 172, 127], fill=(15, 15, 20, 255)); d.line([35, 185, 170, 190], fill=(15, 15, 20, 255), width=6)
    elif kind == 'boulder':
        im = Image.new('RGBA', (360, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.polygon([(30, 230), (50, 120), (120, 50), (230, 40), (320, 110), (340, 230)], fill=(150, 145, 138, 255), outline=(15, 15, 20, 255))
        d.line([(120, 50), (150, 140), (240, 170)], fill=(95, 90, 85, 255), width=6); d.line([(30, 232), (340, 232)], fill=(15, 15, 20, 255), width=8)
    elif kind == 'dynamite':
        im = Image.new('RGBA', (380, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for i, x in enumerate((95, 165, 235)):
            d.rounded_rectangle([x, 150, x + 62, 400], 24, fill=(210, 40, 30, 255), outline=(15, 15, 20, 255), width=7)
        d.rectangle([85, 250, 307, 285], fill=(40, 30, 25, 255))
        d.line([(196, 150), (205, 95), (240, 60), (265, 40)], fill=(60, 50, 40, 255), width=8)
        for a in range(0, 360, 45):
            r = math.radians(a); d.line([(270, 35), (270 + 32 * math.cos(r), 35 + 32 * math.sin(r))], fill=(255, 200, 0, 255), width=6)
        d.ellipse([256, 21, 284, 49], fill=(255, 240, 150, 255))
    elif kind == 'sticks':
        im = Image.new('RGBA', (300, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for i in range(4):
            x = 40 + i * 58; d.rounded_rectangle([x, 70, x + 46, 280], 18, fill=(210, 40, 30, 255), outline=(15, 15, 20, 255), width=6)
    elif kind == 'crates':
        im = Image.new('RGBA', (360, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for (x, y) in ((20, 160), (180, 160), (100, 30)):
            d.rectangle([x, y, x + 160, y + 128], fill=(190, 140, 80, 255), outline=(15, 15, 20, 255), width=6)
            d.rectangle([x + 14, y + 40, x + 146, y + 88], fill=(200, 30, 25, 255))
            d.text((x + 80, y + 64), 'TNT', font=F('Black', 36), fill=(255, 245, 230, 255), anchor='mm')
    ICONS[kind] = im; return im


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


def stink(scr, t, x, y, a):
    if a <= 0.02: return
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for k in range(3):
        cx = x + (k - 1) * 110; pts = []
        for i in range(30):
            v = i / 29; pts.append((cx + 26 * math.sin(v * 9 + t * 8 + k), y - v * 300 - 40 * ((t * 1.5 + k * 0.3) % 1)))
        d.line(pts, fill=(110, 200, 60, int(230 * a)), width=14, joint='curve')
    g = ov.filter(ImageFilter.GaussianBlur(3)); scr.img.alpha_composite(g); scr.img.alpha_composite(ov)


def compose(fi):
    t = fi / FPS
    shot, t0, t1, src, sfps = next((s for s in SHOTS if s[1] <= t < s[2]), SHOTS[-1])
    lt = t - t0; fidx = src + lt * sfps
    if shot == 'map':
        img, sp, or_a = map_frame(lt); scr = Screen(img)
        px, py = sp(CEN); pin_a = clamp((lt - 0.8) / 0.25)
        scr.pin(px, py, pin_a, lt)
        if or_a > 0.05: scr.pill(W / 2, 1250, 'OREGON', or_a, 1.0, 58)
        scr.pill(W / 2, py + 150, 'FLORENCE', pin_a, back((lt - 0.85) / 0.15), 58)
        scr.text(W / 2, 430, 'NOVEMBER 1970', 110, win(t, 9.14, 10.85, 0.12, 0.12), back((t - 9.14) / 0.18), fill=YEL, stroke=10)
        img = scr.img
    elif shot == 'think':                                                # "You'd think they'd bury it. Nope. Like a boulder. Dynamite."
        img = soft_bg('beach', 79, 0.3).convert('RGBA'); scr = Screen(img)
        a1 = win(t, 19.56, 21.45, 0.15, 0.15)
        scr.text(W / 2, 330, "YOU'D THINK", 90, a1, back((t - 19.56) / 0.18), font='Bold', stroke=8)
        scr.text(W / 2, 470, "THEY'D BURY IT", 124, a1, back((t - 19.7) / 0.18), stroke=10)
        if t >= 20.96:
            scr.cross(80, 260, 1000, 540, ease((t - 20.96) / 0.14), a1, 26)
            scr.pill(W / 2, 700, 'NOPE.', a1, back((t - 20.98) / 0.14), 120, fill=RED, fg=(255, 255, 255))
        a2 = win(t, 21.52, 22.9, 0.15, 0.15)
        scr.paste(icon('whale'), 280, 900, a2, back((t - 21.52) / 0.18) * 1.0)
        scr.text(W / 2 + 30, 900, '=', 150, a2, back((t - 21.75) / 0.15), fill=(255, 255, 255), stroke=8)
        scr.paste(icon('boulder'), 820, 900, a2, back((t - 21.95) / 0.18) * 1.0)
        scr.pill(W / 2, 1140, 'TREAT IT LIKE A BOULDER', a2, back((t - 22.0) / 0.15), 66, fill=(255, 255, 255))
        a3 = win(t, 22.96, 24.4, 0.12, 0.1)
        wob = 4 * math.sin(t * 30) * clamp(1 - (t - 23.3) / 0.5)
        scr.paste(icon('dynamite'), W / 2, 880, a3, back((t - 23.3) / 0.2) * 1.15, rot=wob)
        scr.text(W / 2, 330, 'THEIR PLAN?', 80, a3, back((t - 22.96) / 0.15), font='Bold', stroke=7)
        scr.text(W / 2, 1260, 'DYNAMITE!', 150, clamp((t - 23.34) / 0.08) * a3, back((t - 23.34) / 0.2), fill=RED, stroke=11)
        img = scr.img
    else:
        img = frame_f(shot, fidx)
        if shot == 'warn' and t > 30.0:                                  # card over the frozen, blurred last frame
            img = soft_bg('warn', 45, 0.34)
        if shot == 'end' and t > 51.5:
            img = soft_bg('end', 67, 0.3)
        if shot == 'lot' and t > 7.05: img = rewind(img, ease((t - 7.05) / 0.5))
        img = img.convert('RGBA'); scr = Screen(img)
        if shot == 'lot':
            scr.text(W / 2, 330, '3 DAYS EARLIER', 84, win(t, 7.15, 7.8, 0.1, 0.05), back((t - 7.15) / 0.15), fill=(255, 255, 255), stroke=8)
        if shot == 'beach':
            scr.pill(W / 2, 260, f'{count(t, 13.06, 13.9, 0, 45)} FEET', win(t, 13.06, 16.2, 0.1, 0.15), back((t - 13.06) / 0.15), 72)
            scr.pill(W / 2, 410, f'{count(t, 14.62, 15.2, 0, 8)} TONS', win(t, 14.62, 16.2, 0.1, 0.15), back((t - 14.62) / 0.15), 72)
            stink(scr, t, W / 2, 1150, win(t, 15.4, 16.2, 0.15, 0.1))
        if shot == 'truck':
            scr.pill(W / 2, 260, 'OREGON HIGHWAY DIVISION', win(t, 18.28, 19.45, 0.12, 0.1), back((t - 18.28) / 0.15), 54, fill=(255, 140, 20))
        if shot == 'crates':
            n = count(t, 24.48, 25.3, 0, 20)
            scr.text(W / 2, 330, f'{n} CASES', 150, win(t, 24.48, 27.15, 0.08, 0.1), back((t - 24.48) / 0.18), fill=YEL, stroke=11)
            scr.pill(W / 2, 520, '= HALF A TON (1,000 LB)', win(t, 25.62, 27.15, 0.1, 0.1), back((t - 25.62) / 0.15), 56, fill=RED, fg=(255, 255, 255))
        if shot == 'warn' and t > 30.0:
            scr.text(W / 2, 300, 'HIS WARNING', 90, win(t, 30.0, 32.85, 0.12, 0.1), back((t - 30.0) / 0.18), fill=(255, 255, 255), stroke=9)
            a = win(t, 30.0, 32.85, 0.12, 0.1)
            scr.paste(icon('sticks'), 300, 640, a, back((t - 30.0) / 0.18) * 0.95)
            scr.text(640, 640, '20 STICKS', 84, a, back((t - 30.05) / 0.18), fill=(255, 255, 255), stroke=8)
            scr.paste(mark(True), 990, 640, a, back((t - 30.6) / 0.15))
            b = win(t, 31.32, 32.85, 0.1, 0.1)
            scr.paste(icon('crates'), 300, 1060, b, back((t - 31.32) / 0.18) * 0.9)
            scr.text(640, 1060, '20 CASES', 84, b, back((t - 31.35) / 0.18), fill=(255, 255, 255), stroke=8)
            scr.paste(mark(False), 990, 1060, b, back((t - 31.88) / 0.15))
        if shot == 'rain':
            scr.pill(W / 2, 260, 'UP TO 800 FT AWAY', win(t, 40.26, 41.95, 0.1, 0.1), back((t - 40.26) / 0.15), 64, fill=RED, fg=(255, 255, 255))
        if shot == 'end':
            scr.pill(W / 2, 250, 'OWNER: LOCAL EXPLOSIVES EXPERT', win(t, 48.96, 51.4, 0.12, 0.15), back((t - 48.96) / 0.15), 44, fill=(255, 255, 255))
            if t > 51.5:
                u = ease((t - 51.55) / 0.35)
                paste_rot(scr.img, art('ad'), W / 2, lerp(-500, 820, back((t - 51.55) / 0.45)), 0.86 + 0.06 * ease((t - 51.6) / 3.5), lerp(-18, -3, u))
                if t > 53.9:                                             # red marker circle around WHALE
                    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); v = ease((t - 53.9) / 0.35)
                    d.arc([110, 300, 970, 650], -200, -200 + 360 * v, fill=RED + (255,), width=16)
                    scr.img.alpha_composite(ov)
    scr = Screen(img); caption(scr, t, shot); img = scr.img.convert('RGB')
    for (ta, tb) in ((7.8, 0.12), (10.9, 0.12), (19.5, 0.1), (24.45, 0.1), (32.9, 0.08), (38.6, 0.1), (47.0, 0.12)):
        if ta <= t < ta + tb:                                            # quick flash-dissolve at section changes
            img = Image.blend(img, Image.new('RGB', (W, H), (255, 255, 255)), 0.35 * (1 - (t - ta) / tb))
    if 34.62 <= t < 34.85:                                               # the blast: white flash
        img = Image.blend(img, Image.new('RGB', (W, H), (255, 250, 235)), 0.75 * (1 - (t - 34.62) / 0.23))
    if t > 55.0: img = Image.blend(img, Image.new('RGB', (W, H), (0, 0, 0)), ease((t - 55.0) / 0.5))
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
