"""Centralia - final picture edit (1080x1920, 30 fps, 37.0 s). 3D shots from work/fr/<shot>/f_XXXX.jpg (rendered at 50 %),
satellite map move (Sentinel-2 cloudless 2016 by EOX, CC BY 4.0), X card, $663M counter (1983 estimate), captions, grades.
usage: python3 comp/edit.py video OUT.mp4 [f0 f1]   |   python3 comp/edit.py stills T1 T2 ...   (writes work/stills/t_<T>.jpg)"""
import json, math, os, subprocess, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageEnhance
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
DUR = 37.0; NF = int(DUR * FPS)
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
YEL = (255, 214, 0); RED = (226, 38, 32)

# ------------------------------------------------------------------ timeline (seconds) - shared with comp/sound.py
SHOTS = [  # name, t0, t1, source frames available (rendered at FPS/step)
    ('fall', 0.00, 3.10), ('hang', 3.10, 5.70), ('pull', 5.70, 8.80), ('dive', 8.80, 13.76), ('map', 13.76, 16.18),
    ('xcard', 16.18, 18.26), ('pit', 18.26, 21.04), ('wide', 21.04, 28.20), ('after', 28.20, DUR)]
CAP = [(0.00, 1.06, 'ONE STEP...'), (1.06, 2.95, 'THE GROUND VANISHED'), (3.16, 5.62, '150 FEET DEEP'), (5.70, 7.10, 'A TREE ROOT'),
       (7.10, 8.70, 'PULLED OUT'), (8.80, 10.85, 'THE REAL DANGER'), (10.94, 12.10, 'RIGHT UNDER HIM'), (12.10, 13.70, 'A COAL FIRE'),
       (18.26, 21.0, 'BURNING TRASH'), (21.04, 22.95, 'EVERY ATTEMPT FAILED'), (26.36, 28.15, 'THEY MOVED THE TOWN'),
       (28.20, 30.80, 'STILL BURNING'), (30.86, 32.40, 'HE ESCAPED'), (32.44, 34.60, 'CENTRALIA NEVER DID')]
CAP_Y = {'wide': 900, 'dive': 1505}          # per-shot caption y overrides (set after the overlap QA), default 1385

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
    if not have: return Image.new('RGB', (W, H), (25, 20, 18))
    lo = max([h for h in have if h <= idx], default=have[0]); hi = min([h for h in have if h >= idx], default=have[-1])
    if lo == hi or hi - lo > 3: return load(lo if abs(lo - idx) <= abs(hi - idx) else hi)
    return Image.blend(load(lo), load(hi), (idx - lo) / (hi - lo))        # 15 fps renders: in-between frame

# ------------------------------------------------------------------ satellite map
def merc(lon, lat): return math.radians(lon) * 6378137.0, math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)) * 6378137.0
class Layer:
    def __init__(s, name, br=1.15, con=1.08, sat=1.1):
        m = json.load(open(f'{R}/work/{name}.json')); im = Image.open(f'{R}/work/{m["img"]}').convert('RGB')
        im = ImageEnhance.Color(ImageEnhance.Contrast(ImageEnhance.Brightness(im).enhance(br)).enhance(con)).enhance(sat)
        s.im = im; s.x0 = m['mx_left']; s.y0 = m['my_top']; s.res = m['res']
        s.x1 = s.x0 + im.width * s.res; s.y1 = s.y0 - im.height * s.res
    def covers(s, cx, cy, mpp): return s.x0 <= cx - W / 2 * mpp and cx + W / 2 * mpp <= s.x1 and s.y1 <= cy - H / 2 * mpp and cy + H / 2 * mpp <= s.y0
    def view(s, cx, cy, mpp):
        a = mpp / s.res; c = (cx - W / 2 * mpp - s.x0) / s.res; f = (s.y0 - (cy + H / 2 * mpp)) / s.res
        return s.im.transform((W, H), Image.AFFINE, (a, 0, c, 0, a, f), resample=Image.BICUBIC)
LAY = None
CEN = merc(-76.3402, 40.8043)
PA = None
def map_frame(t):
    """13.76-16.18: USA -> Pennsylvania -> Centralia"""
    global LAY, PA
    if LAY is None:
        LAY = [Layer('MTOWN', 1.1), Layer('MREG'), Layer('MPA'), Layer('MUS')]
        g = json.load(open(f'{R}/../nwangle/dl/states_all.geojson'))
        PA = [merc(*p) for f in g['features'] if f['properties']['STUSAB'] == 'PA' for p in f['geometry']['coordinates'][0]]
    u = clamp(t / 2.0); e = 0.5 - 0.5 * math.cos(math.pi * u)
    w0, w1 = 4.2e6, 7.0e3                     # view width in metres
    wv = math.exp(lerp(math.log(w0), math.log(w1), e)); mpp = wv / W
    c0 = merc(-96.0, 38.5); k = clamp((math.log(w0) - math.log(wv)) / (math.log(w0) - math.log(4e5)))
    cx = lerp(c0[0], CEN[0], ease(k)); cy = lerp(c0[1], CEN[1], ease(k))
    cov = [l for l in LAY if l.covers(cx, cy, mpp)] or [LAY[-1]]
    lay = min(cov, key=lambda l: l.res)                  # finest layer that fills the whole frame
    img = lay.view(cx, cy, mpp).convert('RGBA')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    sp = lambda p: ((p[0] - cx) / mpp + W / 2, (cy - p[1]) / mpp + H / 2)
    pa_a = clamp((t - 0.62) / 0.1) * (1 - clamp((t - 0.88) / 0.1))      # only while PA fills the frame; gone before the date card
    if pa_a > 0:
        pts = [sp(p) for p in PA]
        d.line(pts + [pts[0]], fill=(255, 255, 255, int(230 * pa_a)), width=5, joint='curve')
        g = ov.filter(ImageFilter.GaussianBlur(6)); ov = Image.alpha_composite(g, ov); d = ImageDraw.Draw(ov)
    img = Image.alpha_composite(img, ov)
    return img, sp, pa_a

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
    def text(s, cx, cy, txt, size, a=1.0, sc=1.0, fill=(255, 255, 255), font='Black', stroke=8):
        if a <= 0.02 or sc <= 0.02: return
        f = F(font, size); tw = ImageDraw.Draw(s.img).textlength(txt, font=f)
        im = Image.new('RGBA', (int(tw + size + 2 * stroke), int(size * 1.6 + 2 * stroke)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.text((im.width / 2, im.height / 2), txt, font=f, fill=fill + (255,), anchor='mm', stroke_width=stroke, stroke_fill=(0, 0, 0))
        if sc != 1: im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
        if a < 1: im.putalpha(im.getchannel('A').point(lambda q: int(q * a)))
        s.img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    def pin(s, x, y, a, t):
        if a <= 0.02: return
        ov = Image.new('RGBA', s.img.size, (0, 0, 0, 0)); o = ImageDraw.Draw(ov); ph = (t * 1.3) % 1.0; r = 20 + 70 * ph
        o.ellipse([x - r, y - r, x + r, y + r], outline=RED + (int(255 * a * (1 - ph)),), width=6)
        o.ellipse([x - 22, y - 22, x + 22, y + 22], fill=RED + (int(255 * a),), outline=(255, 255, 255, int(255 * a)), width=5)
        s.img.alpha_composite(ov)

def caption(scr, t, shot):
    if shot in ('map', 'xcard'): return
    y = CAP_Y.get(shot, 1385)
    if callable(y): y = y(t)
    for a, b, txt in CAP:
        if a <= t < b:
            scr.pill(W / 2, y, txt, 1.0 - ease((t - b + 0.08) / 0.08), back((t - a) / 0.12), 62); return

def grade_1960s(im, t):
    im = ImageEnhance.Color(im).enhance(0.45); im = ImageEnhance.Contrast(im).enhance(0.92)
    a = np.asarray(im).astype(np.float32); a = a * np.array([1.06, 1.0, 0.86]) + np.array([10, 7, 2])
    rng = np.random.default_rng(int(t * 1000)); a += rng.normal(0, 7, a.shape[:2])[..., None]
    yy, xx = np.mgrid[0:H, 0:W]; v = 1 - 0.38 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2); a *= v[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def money(t):
    u = clamp((t - 23.2) / 1.6); return int(round(663 * (1 - (1 - u) ** 3)))

# ------------------------------------------------------------------ compose one frame
def compose(fi):
    t = fi / FPS
    shot, t0, t1 = next((s for s in SHOTS if s[1] <= t < s[2]), SHOTS[-1])
    lt = t - t0; idx = int(round(lt * FPS))
    if shot == 'map':
        img, sp, pa_a = map_frame(lt); scr = Screen(img)
        px, py = sp(CEN); pin_a = clamp((lt - 1.05) / 0.25)
        scr.pin(px, py, pin_a, lt)
        if pa_a > 0.05: scr.pill(W / 2, 830, 'PENNSYLVANIA', pa_a, 1.0, 58)
        scr.pill(W / 2, py + 150, 'CENTRALIA, PA', pin_a, back((lt - 1.1) / 0.15), 58)
        # date card (VO "since 1962" at 14.34-14.66)
        dc = win(t, 14.75, 16.1, 0.15, 0.15)
        scr.text(W / 2, 520, 'SINCE', 64, dc, back((t - 14.75) / 0.15), font='Bold', stroke=6)
        scr.text(W / 2, 640, '1962', 190, dc, back((t - 14.8) / 0.18), fill=YEL, stroke=12)
        img = scr.img
    elif shot == 'xcard':
        bg = frame('dive', 20).filter(ImageFilter.GaussianBlur(10)); bg = ImageEnhance.Brightness(bg).enhance(0.42)
        z = 1 + 0.04 * lt / (t1 - t0); bg = bg.resize((int(W * z), int(H * z)), Image.BICUBIC).crop((int((W * z - W) / 2), int((H * z - H) / 2), int((W * z - W) / 2) + W, int((H * z - H) / 2) + H))
        scr = Screen(bg.convert('RGBA'))
        scr.text(W / 2, 860, 'MINE', 150, ease((t - 16.5) / 0.15), back((t - 16.5) / 0.18), stroke=10)
        scr.text(W / 2, 1030, 'EXPLOSION?', 132, ease((t - 16.7) / 0.15), back((t - 16.7) / 0.18), stroke=10)
        xa = clamp((t - 17.95) / 0.12)                               # red X slams on ("No," at 18.26: X lands just before)
        if xa > 0:
            ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov); s_ = lerp(1.5, 1.0, back(xa)); c = (W / 2, 950); r = 330 * s_
            for p, q in (((c[0] - r, c[1] - r), (c[0] + r, c[1] + r)), ((c[0] - r, c[1] + r), (c[0] + r, c[1] - r))):
                d.line([p, q], fill=(0, 0, 0, int(200 * xa)), width=78); d.line([p, q], fill=RED + (int(255 * xa),), width=58)
            scr.img.alpha_composite(ov)
        img = scr.img
    else:
        n = {'fall': 93, 'hang': 78, 'pull': 93, 'dive': 147, 'pit': 84, 'wide': 216, 'after': 264}[shot]
        img = frame(shot, min(idx, n - 1))
        if shot == 'pit': img = grade_1960s(img, t)
        img = img.convert('RGBA'); scr = Screen(img)
        if shot == 'pit':
            scr.pill(W / 2, 330, '1962 · LEADING THEORY', win(t, 18.45, 20.95), back((t - 18.45) / 0.15), 46, fill=(240, 240, 235))
        if shot == 'wide':
            ca = win(t, 22.98, 26.3, 0.2, 0.25)
            if ca > 0:
                scr.text(W / 2, 205, f'${money(t)} MILLION', 110, ca, back((t - 22.98) / 0.2), fill=YEL, stroke=10)
                scr.text(W / 2, 305, '1983 ESTIMATE TO PUT IT OUT', 44, ca * clamp((t - 23.4) / 0.25), 1.0, font='Bold', stroke=6)
    scr = Screen(img); caption(scr, t, shot); img = scr.img.convert('RGB')
    # transitions: short dissolves into the map and into the ending, fade to black at the end
    if shot == 'map' and lt < 0.2: img = Image.blend(frame('dive', 146), img, ease(lt / 0.2))
    if shot == 'after' and lt < 0.3: img = Image.blend(frame('wide', 215), img, ease(lt / 0.3))
    if t > 35.4: img = Image.blend(img, Image.new('RGB', (W, H), 0), ease((t - 35.4) / 1.4))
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
