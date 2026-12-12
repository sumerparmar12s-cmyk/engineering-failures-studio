"""Camel soda reel - picture edit (1080x1920, 30 fps). 3D frames work/fr/<shot>/NNNN.jpg, white outlined captions (yellow key words),
bucket counter + stopwatch, x-ray labels, BURRP pop.  usage: python3 comp/edit.py video OUT.mp4 | python3 comp/edit.py stills T1 T2 ..."""
import os, subprocess, sys, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
DUR = float(os.environ.get('DUR', 18.0)); NF = int(round(DUR * FPS))
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x): x = clamp(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, u): return a + (b - a) * u
def win(t, a, b, fi=0.15, fo=0.15): return ease((t - a) / fi) * (1 - ease((t - b) / fo))
FONTS = {}
def F(name, size):
    k = (name, size)
    if k not in FONTS:
        p = f'/usr/share/fonts/opentype/inter/Inter-{name}.otf'
        if name == 'Bebas': p = f'{R}/../../3D_DOCUMENTARY_STUDIO/GRAPHICS_TEMPLATES/fonts/BebasNeue-Regular.ttf'
        if name == 'Mono': p = f'{R}/../../3D_DOCUMENTARY_STUDIO/GRAPHICS_TEMPLATES/fonts/CourierPrime-Bold.ttf'
        FONTS[k] = ImageFont.truetype(p, size)
    return FONTS[k]
YEL = (255, 214, 0); RED = (226, 38, 32); GRN = (40, 200, 90); CYAN = (70, 220, 255)


# ------------------------------------------------------------------ timeline (s) - shared with comp/sound.py
SHOTS = [('drink', 0.00, 2.50, lambda t: t * 30),
         ('hump', 2.50, 4.00, lambda t: (t - 2.5) * 30),
         ('trough', 4.00, 7.75, lambda t: (t - 4.0) * 30),
         ('xray', 7.75, 12.00, lambda t: (t - 7.75) * 30),
         ('vend', 12.00, 14.60, lambda t: (t - 12.0) * 30),
         ('fire', 14.60, 18.00, lambda t: (t - 14.6) * 30)]
# '*' marks a yellow key word
CAP = [(0.00, 0.76, 'IF A CAMEL'), (0.78, 1.70, 'DRANK *30 *GALLONS'), (1.72, 2.48, 'OF *SODA...'),
       (2.50, 3.00, 'WOULD ITS HUMP'), (3.02, 3.90, 'START TO *FIZZ?'),
       (3.98, 4.50, 'YOU SEE,'), (4.52, 5.40, 'A THIRSTY CAMEL'), (5.42, 6.18, 'DRINKS *30 *GALLONS'), (6.20, 7.60, 'IN JUST *13 *MINUTES.'),
       (7.80, 8.60, 'BUT THE HUMP'), (8.62, 9.22, "ISN'T *WATER."), (9.24, 10.02, "IT'S *FAT."), (10.04, 10.80, 'UP TO *80 *LB'),
       (10.82, 11.95, 'SAVED FOR LATER.'),
       (12.12, 12.88, 'SO IF A CAMEL'), (12.90, 14.05, 'DRINKS ONLY *SODA...'), (14.12, 14.86, "IT'S BASICALLY A"),
       (14.88, 15.70, '*VENDING *MACHINE'), (15.72, 16.70, 'WITH *LEGS.')]
CAP_Y = {'drink': 1060, 'hump': 1300, 'trough': 1380, 'xray': 1480, 'vend': 1480, 'fire': 1420}


def caption(scr, t, shot):
    y = CAP_Y.get(shot, 1340)
    for a, b, txt in CAP:
        if a <= t < b:
            words = txt.split(); sc = back((t - a) / 0.12); al = 1.0 - ease((t - b + 0.05) / 0.05)
            if sc <= 0.02 or al <= 0.02: return
            f = F('Black', 92); d = ImageDraw.Draw(scr.img); sp = d.textlength(' ', font=f)
            ws = [(w.lstrip('*'), YEL if w.startswith('*') else (255, 255, 255)) for w in words]
            tw = sum(d.textlength(w, font=f) for w, _ in ws) + sp * (len(ws) - 1)
            size = 92 if tw < W - 120 else int(92 * (W - 120) / tw)
            f = F('Black', size); tw = sum(d.textlength(w, font=f) for w, _ in ws) + sp * size / 92 * (len(ws) - 1)
            im = Image.new('RGBA', (int(tw + 60), int(size * 1.7)), (0, 0, 0, 0)); g = ImageDraw.Draw(im); x = 30
            for w, col in ws:
                g.text((x + 6, im.height / 2 + 8), w, font=f, fill=(0, 0, 0, 140), anchor='lm', stroke_width=11, stroke_fill=(0, 0, 0, 140))
                x += g.textlength(w, font=f) + g.textlength(' ', font=f)
            im = im.filter(ImageFilter.GaussianBlur(4)); g = ImageDraw.Draw(im); x = 30
            for w, col in ws:
                g.text((x, im.height / 2), w, font=f, fill=col + (255,), anchor='lm', stroke_width=11, stroke_fill=(0, 0, 0, 255))
                x += g.textlength(w, font=f) + g.textlength(' ', font=f)
            if sc != 1: im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
            if al < 1: im.putalpha(im.getchannel('A').point(lambda q: int(q * al)))
            scr.img.alpha_composite(im, (int(W / 2 - im.width / 2), int(y - im.height / 2))); return


def counter(scr, t):
    """top HUD: gallons counter + stopwatch 0 -> 13 min"""
    a = win(t, 4.1, 7.7, 0.15, 0.1); sc = back((t - 4.1) / 0.2)
    if a <= 0.02: return
    u = ease((t - 4.2) / 3.0); gal = max(1, int(round(1 + 29 * u))); mins = 13 * u
    im = Image.new('RGBA', (900, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 26, 880, 246], 40, fill=(0, 0, 0, 90)); im = im.filter(ImageFilter.GaussianBlur(7)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([14, 14, 874, 234], 40, fill=(255, 255, 255, 245), outline=(0, 0, 0, 255), width=6)
    # bucket icon
    d.polygon([(60, 80), (170, 80), (155, 200), (75, 200)], fill=(40, 120, 230, 255), outline=(0, 0, 0, 255)); d.arc([62, 30, 168, 130], 180, 360, fill=(0, 0, 0, 255), width=6)
    d.text((300, 124), f'{gal}', font=F('Black', 120), fill=(30, 110, 230, 255), anchor='mm', stroke_width=4, stroke_fill=(0, 0, 0, 255))
    d.text((300, 200), 'GALLONS', font=F('Black', 32), fill=(20, 20, 20, 255), anchor='mm')
    # stopwatch
    cx, cy, r = 600, 124, 82
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 250, 235, 255), outline=(0, 0, 0, 255), width=7)
    d.rectangle([cx - 14, cy - r - 24, cx + 14, cy - r + 2], fill=(0, 0, 0, 255))
    d.pieslice([cx - r + 10, cy - r + 10, cx + r - 10, cy + r - 10], -90, -90 + 360 * mins / 15, fill=(255, 120, 90, 200))
    ang = math.radians(-90 + 360 * (mins % 1)); d.line([cx, cy, cx + 62 * math.cos(ang), cy + 62 * math.sin(ang)], fill=(0, 0, 0, 255), width=7)
    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=(0, 0, 0, 255))
    d.text((790, 110), f'{int(mins)}', font=F('Black', 96), fill=(235, 70, 40, 255), anchor='mm', stroke_width=4, stroke_fill=(0, 0, 0, 255))
    d.text((790, 190), 'MIN', font=F('Black', 34), fill=(20, 20, 20, 255), anchor='mm')
    if sc != 1: im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
    if a < 1: im.putalpha(im.getchannel('A').point(lambda q: int(q * a)))
    scr.img.alpha_composite(im, (int(W / 2 - im.width / 2), int(250 - im.height / 2)))


def tag(scr, cx, cy, txt, t0, t1, fill=YEL, size=60, cross=False, t=0.0):
    a = win(t, t0, t1, 0.1, 0.12)
    if a <= 0.02: return
    scr.pill(cx, cy, txt, a, back((t - t0) / 0.18), size, fill, (10, 10, 12) if fill != RED else (255, 255, 255))
    if cross and t > t0 + 0.25:
        u = ease((t - t0 - 0.25) / 0.12); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); o = ImageDraw.Draw(ov); s = 70
        o.line([cx - s, cy - s, lerp(cx - s, cx + s, u), lerp(cy - s, cy + s, u)], fill=RED + (int(255 * a),), width=22)
        if u > 0.5: v = (u - 0.5) * 2; o.line([cx + s, cy - s, lerp(cx + s, cx - s, v), lerp(cy - s, cy + s, v)], fill=RED + (int(255 * a),), width=22)
        scr.img.alpha_composite(ov)


TAGPOS = {'water': (W / 2, 420), 'fat': (W / 2, 420), 'lb': (W / 2, 540)}



# ------------------------------------------------------------------ 3D frames
CACHE = {}
def frame(name, idx):
    d = f'{R}/work/rfr/{name}'; have = sorted(int(q[:4]) for q in os.listdir(d) if q.endswith('.jpg')) if os.path.isdir(d) else []
    if not have: return Image.new('RGB', (W, H), (150, 190, 230))
    idx = min(max(int(idx), have[0]), have[-1])
    if idx not in have: idx = min(have, key=lambda h: abs(h - idx))
    p = f'{d}/{idx:04d}.jpg'
    if p not in CACHE:
        if len(CACHE) > 30: CACHE.clear()
        CACHE[p] = Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 70, 2))
    return CACHE[p]


def frame_f(name, fi):
    a = int(math.floor(fi)); u = fi - a
    if u < 0.08: return frame(name, a)
    if u > 0.92: return frame(name, a + 1)
    return Image.blend(frame(name, a), frame(name, a + 1), u)


def zoom(img, z, ax=0.5, ay=0.5):
    if z <= 1.001: return img
    cw, ch = W / z, H / z; x0, y0 = (W - cw) * ax, (H - ch) * ay
    return img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).resize((W, H), Image.BICUBIC)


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
    def label(s, cx, cy, txt, size=44, a=1.0, sc=1.0, fill=YEL, fg=(10, 10, 12)):
        s.pill(cx, cy, txt, a, sc, size, fill, fg)


def gauge(): pass


def compose(fi):
    t = fi / FPS
    shot = next((s for s in SHOTS if s[1] <= t < s[2]), SHOTS[-1]); name, t0, t1, src = shot
    img = frame_f(name, src(t))
    img = ImageEnhance.Color(img).enhance(1.08)
    if name == 'drink': img = zoom(img, 1.0 + 0.05 * ease(t / 2.5), 0.5, 0.45)
    img = img.convert('RGBA'); scr = Screen(img)
    if name == 'trough': counter(scr, t)
    if name == 'xray':
        tag(scr, *TAGPOS['water'], 'WATER', 8.62, 9.2, fill=(90, 190, 255), size=70, cross=True, t=t)
        tag(scr, *TAGPOS['fat'], 'FAT', 9.36, 11.95, fill=YEL, size=84, t=t)
        tag(scr, *TAGPOS['lb'], 'UP TO 80 LB', 10.28, 11.95, fill=(255, 255, 255), size=54, t=t)
    if name == 'vend' and t >= 13.75:
        scr.text(W / 2 + 230, 520, 'CLINK!', 84, win(t, 13.8, 14.4, 0.05, 0.1), back((t - 13.8) / 0.15), fill=YEL, stroke=9, rot=-10)
    if name == 'fire':
        tb = 14.6 + 78 / 30
        if t >= tb: scr.text(W / 2, 640, 'BURRRP!', 150, win(t, tb, 18.2, 0.05, 0.1), back((t - tb) / 0.2) * (1 + 0.03 * math.sin(t * 40)), fill=(140, 230, 70), stroke=12, rot=6)
    caption(scr, t, name); img = scr.img.convert('RGB')
    for ta in (2.5, 4.0, 7.75, 12.0, 14.6):
        if ta <= t < ta + 0.07: img = Image.blend(img, Image.new('RGB', (W, H), (255, 255, 255)), 0.3 * (1 - (t - ta) / 0.07))
    return img


if __name__ == '__main__':
    if sys.argv[1] == 'stills':
        os.makedirs(f'{R}/work/stills', exist_ok=True)
        for a in sys.argv[2:]: compose(int(round(float(a) * FPS))).save(f'{R}/work/stills/t_{float(a):05.2f}.jpg', quality=90)
    else:
        out = sys.argv[2]
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '14', '-preset', 'medium', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for fi in range(NF):
            p.stdin.write(compose(fi).tobytes())
            if fi % 60 == 0: print('frame', fi, flush=True)
        p.stdin.close(); p.wait()
