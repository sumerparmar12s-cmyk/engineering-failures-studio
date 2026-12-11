"""Great Molasses Flood - picture edit (1080x1920, 30 fps). 3D shots from work/fr/<shot>/f_XXXX.jpg (rendered at 40 %),
satellite map move (Sentinel-2 cloudless 2016 by EOX, CC BY 4.0), gallon counter, date card, X card, captions.
usage: python3 comp/edit.py video OUT.mp4 [f0 f1]   |   python3 comp/edit.py stills T1 T2 ...   (writes work/stills/t_<T>.jpg)"""
import json, math, os, subprocess, sys, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageEnhance
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
DUR = float(os.environ.get("DUR", 52.5)); NF = int(DUR * FPS)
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
SHOTS = [('front', 0.00, 1.45, 0), ('street', 1.45, 4.00, 10), ('front', 4.00, 5.65, 40), ('map', 5.65, 9.20, 0)]   # (shot, t0, t1, first source frame)
NFR = {'street': 85, 'front': 89}
CAP = [(0.00, 1.45, 'THAT BROWN WAVE?'), (1.45, 2.62, "IT'S NOT WATER"), (2.66, 3.58, "IT'S MOLASSES")]
CAP_Y = {'street': 1410, 'front': 1410}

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
CEN = merc(-71.0553, 42.3683)            # Commercial St, North End (tank site)
MA = None
def map_frame(t):
    """USA -> Massachusetts -> Boston (North End)"""
    global LAY, MA
    if LAY is None:
        LAY = [Layer('MCITY', 1.1), Layer('MBOS'), Layer('MNE'), Layer('MUS')]
        g = json.load(open(f'{R}/../nwangle/dl/states_all.geojson'))
        MA = [merc(*p) for f in g['features'] if f['properties']['STUSAB'] == 'MA' for p in f['geometry']['coordinates'][0]]
    u = clamp(t / 2.3); e = 0.5 - 0.5 * math.cos(math.pi * u)
    w0, w1 = 4.2e6, 1.15e4
    wv = math.exp(lerp(math.log(w0), math.log(w1), e)); mpp = wv / W
    c0 = merc(-96.0, 38.5); k = clamp((math.log(w0) - math.log(wv)) / (math.log(w0) - math.log(4e5)))
    cx = lerp(c0[0], CEN[0], ease(k)); cy = lerp(c0[1], CEN[1], ease(k))
    cov = [l for l in LAY if l.covers(cx, cy, mpp)] or [LAY[-1]]
    lay = min(cov, key=lambda l: l.res)
    img = lay.view(cx, cy, mpp).convert('RGBA')
    ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    sp = lambda p: ((p[0] - cx) / mpp + W / 2, (cy - p[1]) / mpp + H / 2)
    ma_a = clamp((t - 0.75) / 0.12) * (1 - clamp((t - 1.12) / 0.13))
    if ma_a > 0:
        pts = [sp(p) for p in MA]
        d.line(pts + [pts[0]], fill=(255, 255, 255, int(230 * ma_a)), width=5, joint='curve')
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
    for a, b, txt in CAP:
        if a <= t < b:
            scr.pill(W / 2, y, txt, 1.0 - ease((t - b + 0.08) / 0.08), back((t - a) / 0.12), 62); return


def count(t, a, b, n):
    u = clamp((t - a) / (b - a)); return int(round(n * (1 - (1 - u) ** 3)))


def compose(fi):
    t = fi / FPS
    shot, t0, t1, src = next((s for s in SHOTS if s[1] <= t < s[2]), SHOTS[-1])
    lt = t - t0; idx = src + int(round(lt * FPS))
    if shot == 'map':
        img, sp, ma_a = map_frame(lt); scr = Screen(img)
        px, py = sp(CEN); pin_a = clamp((lt - 2.2) / 0.25)
        scr.pin(px, py, pin_a, lt)
        if ma_a > 0.05: scr.pill(W / 2, 1180, 'MASSACHUSETTS', ma_a, 1.0, 58)
        scr.pill(W / 2, py + 150, 'BOSTON, 1919', pin_a, back((lt - 2.25) / 0.15), 58)
        dc = win(t, 6.15, 9.1, 0.15, 0.12)                          # "January 15th, 1919" 6.2-7.3, "lunchtime" 8.22
        scr.text(W / 2, 330, 'JAN 15, 1919', 120, dc, back((t - 6.15) / 0.18), fill=YEL, stroke=10)
        lc = win(t, 8.15, 9.1, 0.12, 0.12)
        scr.text(W / 2, 470, '12:30 PM', 70, lc, back((t - 8.15) / 0.15), font='Bold', stroke=7)
        img = scr.img
    else:
        img = frame(shot, min(idx, NFR[shot] - 1)).convert('RGBA'); scr = Screen(img)
        if shot in ('front', 'street'):
            ca = win(t, 3.55, 5.6, 0.15, 0.1)
            if ca > 0:
                scr.text(W / 2, 250, f'{count(t, 3.6, 4.75, 2300000):,}', 120, ca, back((t - 3.55) / 0.2), fill=YEL, stroke=10)
                scr.text(W / 2, 370, 'GALLONS OF MOLASSES', 50, ca * clamp((t - 4.0) / 0.2), 1.0, font='Bold', stroke=6)
    scr = Screen(img); caption(scr, t, shot); img = scr.img.convert('RGB')
    if shot == 'map' and lt < 0.15: img = Image.blend(frame('front', NFR['front'] - 1), img, ease(lt / 0.15))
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
