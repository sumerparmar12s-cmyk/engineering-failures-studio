"""Ariane 5 reel - picture edit (1080x1920, 30 fps). 3D frames from work/fr/<shot>/NNNN.jpg, overflow gauge, NOPE card,
captions (2-3 words, yellow pills).  usage: python3 comp/edit.py video OUT.mp4 | python3 comp/edit.py stills T1 T2 ..."""
import os, subprocess, sys, math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
DUR = float(os.environ.get('DUR', 17.5)); NF = int(round(DUR * FPS))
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
# (name, t0, t1, src(t) -> source frame float)
SHOTS = [('boom', 0.00, 4.85, lambda t: t * 30),
         ('rewind', 4.85, 5.35, lambda t: 145 * (1 - (t - 4.85) / 0.5)),
         ('launch', 5.35, 6.35, lambda t: (t - 5.35) * 30),
         ('climb', 6.35, 10.00, lambda t: (t - 6.35) * 15),
         ('card', 10.00, 12.90, lambda t: 55),
         ('swerve', 12.90, 14.50, lambda t: (t - 12.9) * 30),
         ('twist', 14.50, 16.95, lambda t: 48 + (t - 14.5) * 30 * 0.75),
         ('loop', 16.95, 17.50, lambda t: (t - 16.95) * 30)]
SRC = {'rewind': 'boom', 'card': 'climb', 'twist': 'swerve', 'loop': 'boom'}
CAP = [(-0.3, 0.90, '37 SECONDS'), (0.92, 2.10, 'ENGINES LIT'), (2.12, 2.42, 'THIS ROCKET'), (2.44, 3.30, 'BLEW UP.'),
       (3.36, 3.90, 'THE KILLER?'), (3.92, 4.80, 'ONE NUMBER.'),
       (4.90, 5.12, 'REWIND.'), (5.14, 6.30, 'ITS FIRST FLIGHT'),
       (6.38, 6.70, 'ITS COMPUTER'), (6.72, 7.44, 'STORED A SPEED'), (7.46, 7.92, 'IN A BOX'), (7.94, 8.95, 'TOO SMALL.'),
       (9.00, 9.26, 'THE NUMBER'), (9.28, 9.98, "DIDN'T FIT."),
       (12.96, 13.36, 'IT SWERVED'), (13.38, 14.45, 'AND TORE APART.'),
       (14.56, 15.26, 'AND THAT NUMBER?'), (15.28, 16.06, "WASN'T EVEN NEEDED"), (16.08, 16.92, 'AFTER LIFTOFF.')]
CAP_Y = {'climb': 1480, 'launch': 1480, 'boom': 1420}
CAP_X = {'boom': 760, 'climb': 740}
NOCAP = ('card', 'loop', 'rewind')

# ------------------------------------------------------------------ 3D frames
CACHE = {}
def frame(name, idx):
    d = f'{R}/work/fr/{name}'; have = sorted(int(q[:4]) for q in os.listdir(d) if q.endswith('.jpg')) if os.path.isdir(d) else []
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


def gauge(scr, t, cy, value_txt, state, a=1.0, sc=1.0, stamp=None, stamp_u=0.0):
    """digital readout: 'SIDEWAYS SPEED' + a box that fits only 5 digits; state: ok / over / err"""
    if a <= 0.02: return
    bw, bh = 640, 300
    im = Image.new('RGBA', (bw + 60, bh + 60), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([34, 38, 34 + bw, 38 + bh], 26, fill=(0, 0, 0, 110)); im = im.filter(ImageFilter.GaussianBlur(8)); d = ImageDraw.Draw(im)
    edge = RED if state != 'ok' else CYAN
    d.rounded_rectangle([30, 30, 30 + bw, 30 + bh], 26, fill=(14, 20, 34, 235), outline=edge + (255,), width=7)
    d.text((30 + bw / 2, 30 + 52), 'SIDEWAYS SPEED', font=F('Black', 40), fill=(255, 255, 255, 255), anchor='mm')
    # the "box": a slot with room for exactly 5 digits
    sx0, sy0, sx1, sy1 = 30 + 70, 30 + 100, 30 + bw - 70, 30 + 230
    d.rounded_rectangle([sx0, sy0, sx1, sy1], 14, fill=(0, 0, 0, 255), outline=(edge if state != 'ok' else (120, 140, 170)) + (255,), width=4)
    col = (GRN if state == 'ok' else RED) + (255,)
    if state == 'err':
        jit = random.Random(int(t * 30))
        for k in range(3):
            d.text((30 + bw / 2 + jit.randint(-22, 22), (sy0 + sy1) / 2 + jit.randint(-8, 8)), value_txt, font=F('Mono', 112), fill=RED + (int(150 - 40 * k),), anchor='mm')
    else:
        d.text((30 + bw / 2, (sy0 + sy1) / 2 + 4), value_txt, font=F('Mono', 112), fill=col, anchor='mm')
    d.text((30 + bw / 2, 30 + 268), 'BOX LIMIT: 32,767', font=F('Bold', 32), fill=(200, 210, 230, 255), anchor='mm')
    if sc != 1: im = im.resize((int(im.width * sc), int(im.height * sc)), Image.BICUBIC)
    if a < 1: im.putalpha(im.getchannel('A').point(lambda q: int(q * a)))
    scr.img.alpha_composite(im, (int(W / 2 - im.width / 2), int(cy - im.height / 2)))
    if stamp and stamp_u > 0:
        scr.text(W / 2, cy + 10, stamp, 92, 1.0, lerp(2.2, 1.0, back(stamp_u)), fill=RED, font='Black', stroke=10, rot=8)


def chip(scr, cx, cy, title, a, sc):
    if a <= 0.02: return
    im = Image.new('RGBA', (420, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(7):          # pins
        x = 90 + k * 40; d.rectangle([x, 40, x + 16, 70], fill=(200, 200, 205, 255)); d.rectangle([x, 230, x + 16, 260], fill=(200, 200, 205, 255))
    d.rounded_rectangle([60, 66, 360, 234], 18, fill=(36, 40, 50, 255), outline=(10, 10, 12, 255), width=4)
    d.text((210, 120), title, font=F('Black', 38), fill=(255, 255, 255, 255), anchor='mm')
    d.rounded_rectangle([120, 158, 300, 212], 10, fill=RED + (255,)); d.text((210, 186), 'ERROR', font=F('Black', 34), fill=(255, 255, 255, 255), anchor='mm')
    if sc != 1: im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
    if a < 1: im.putalpha(im.getchannel('A').point(lambda q: int(q * a)))
    scr.img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def caption(scr, t, shot):
    if shot in NOCAP: return
    y = CAP_Y.get(shot, 1385)
    for a, b, txt in CAP:
        if a <= t < b:
            scr.pill(CAP_X.get(shot, W / 2), y, txt, 1.0 - ease((t - b + 0.06) / 0.06), back((t - a) / 0.1), 62); return


BLUR = {}
def soft_bg(name, idx, light=0.25):
    k = (name, idx)
    if k not in BLUR:
        im = frame(name, idx).filter(ImageFilter.GaussianBlur(22))
        BLUR[k] = Image.blend(im, Image.new('RGB', (W, H), (235, 242, 255)), light)
    return BLUR[k].copy()


def count_value(t):
    u = ease((t - 7.9) / 1.6); v = int(u ** 0.7 * 32767)
    return f'{v:,}'


def compose(fi):
    t = fi / FPS
    shot = next((s for s in SHOTS if s[1] <= t < s[2]), SHOTS[-1]); name, t0, t1, src = shot
    srcname = SRC.get(name, name); sf = src(t)
    if name == 'card':
        img = soft_bg('climb', 55)
    else:
        img = frame_f(srcname, sf) if name not in ('rewind',) else frame(srcname, round(sf))
    if srcname == 'boom' and name != 'rewind': img = ImageEnhance.Color(ImageEnhance.Contrast(img).enhance(1.12)).enhance(1.18)
    if name == 'boom' and t > 3.3: img = zoom(img, 1 + 0.06 * ease((t - 3.3) / 1.5), 0.5, 0.45)
    if name == 'twist': img = zoom(img, 1 + 0.05 * ease((t - 14.5) / 2.4), 0.5, 0.45)
    if name == 'rewind':        # tape-rewind look: RGB split + scan lines + cool tint
        r, g, b = img.split(); img = Image.merge('RGB', (ImageChops.offset(r, 14, 0), g, ImageChops.offset(b, -14, 0)))
        img = ImageEnhance.Color(img).enhance(0.6)
        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        for y in range(0, H, 8): d.line([0, y, W, y], fill=(0, 0, 0, 40), width=2)
        off = int((t * 2400) % H); d.rectangle([0, off, W, off + 40], fill=(255, 255, 255, 60))
        img = Image.alpha_composite(img.convert('RGBA'), ov).convert('RGB')
    img = img.convert('RGBA'); scr = Screen(img)

    if name == 'boom' and t >= 3.86:          # the culprit: a number in a box, glitching
        gauge(scr, t, 330, '32,767' if (int(t * 12) % 3) else '?????', 'err' if t > 4.1 else 'over', win(t, 3.86, 4.95, 0.1, 0.1), back((t - 3.86) / 0.18))
    if name == 'rewind':
        scr.text(W / 2, 560, '<< REWIND', 96, 1.0, 1.0, fill=(255, 255, 255), font='Black', stroke=9)
    if name == 'launch':
        scr.label(W / 2, 300, 'JUNE 4, 1996', 58, win(t, 5.4, 6.5, 0.12, 0.1), back((t - 5.4) / 0.15))
        scr.label(W / 2, 410, 'FRENCH GUIANA', 42, win(t, 5.5, 6.5, 0.12, 0.1), back((t - 5.5) / 0.15), fill=(255, 255, 255))
        scr.label(W / 2, 505, 'ARIANE 5 · FIRST FLIGHT', 40, win(t, 5.6, 6.5, 0.12, 0.1), back((t - 5.6) / 0.15), fill=(255, 255, 255))
    if name == 'climb':
        if t >= 7.6:
            st = 'ok' if t < 9.55 else 'err'
            val = count_value(t) if t < 9.55 else 'ERROR'
            gauge(scr, t, 330, val, st, ease((t - 7.6) / 0.15), back((t - 7.6) / 0.2) * 0.86)
            if t >= 9.55: scr.text(W / 2 + 150, 1180, "DOESN'T FIT", 70, 1.0, back((t - 9.55) / 0.15), fill=RED, stroke=9)
    if name == 'card':
        scr.text(W / 2, 520, "YOU'D THINK", 96, ease((t - 10.05) / 0.12), back((t - 10.05) / 0.2), fill=(255, 255, 255), stroke=10)
        scr.text(W / 2, 650, 'THE BACKUP', 96, ease((t - 10.35) / 0.12), back((t - 10.35) / 0.2), fill=YEL, stroke=10)
        scr.text(W / 2, 780, 'WOULD SAVE IT', 96, ease((t - 10.65) / 0.12), back((t - 10.65) / 0.2), fill=(255, 255, 255), stroke=10)
        if t >= 11.6:
            u = ease((t - 11.6) / 0.14); ov = Image.new('RGBA', (W, H), (0, 0, 0, 0)); o = ImageDraw.Draw(ov)
            o.line([150, 440, lerp(150, 930, u), lerp(440, 860, u)], fill=RED + (255,), width=30)
            if u > 0.5: v = (u - 0.5) * 2; o.line([930, 440, lerp(930, 150, v), lerp(440, 860, v)], fill=RED + (255,), width=30)
            scr.img.alpha_composite(ov)
            scr.text(W / 2, 1010, 'NOPE.', 170, 1.0, lerp(2.4, 1.0, back((t - 11.64) / 0.16)), fill=RED, stroke=12)
        if t >= 11.95:
            chip(scr, W / 2 - 230, 1330, 'COMPUTER', 1.0, back((t - 11.95) / 0.18) * 0.95)
            chip(scr, W / 2 + 230, 1330, 'BACKUP', 1.0, back((t - 12.1) / 0.18) * 0.95)
            scr.label(W / 2, 1560, 'SAME CODE', 64, ease((t - 12.15) / 0.12), back((t - 12.15) / 0.18))
    if name == 'twist' and t >= 14.6:
        gauge(scr, t, 480, '32,767', 'over', ease((t - 14.6) / 0.15), back((t - 14.6) / 0.2), stamp='NOT NEEDED', stamp_u=(t - 15.84) / 0.18 if t >= 15.84 else 0)

    caption(scr, t, name); img = scr.img.convert('RGB')
    for ta, tb in ((4.85, 0.08), (5.35, 0.1), (6.35, 0.08), (10.0, 0.1), (12.9, 0.08)):
        if ta <= t < ta + tb: img = Image.blend(img, Image.new('RGB', (W, H), (255, 255, 255)), 0.4 * (1 - (t - ta) / tb))
    for tb_ in (13.53, 16.95):            # explosions: white-hot flash
        if tb_ <= t < tb_ + 0.18: img = Image.blend(img, Image.new('RGB', (W, H), (255, 246, 225)), 0.55 * (1 - (t - tb_) / 0.18))
    if t > 17.33: img = Image.blend(img, Image.new('RGB', (W, H), (255, 246, 225)), 0.6 * ease((t - 17.33) / 0.17))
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
