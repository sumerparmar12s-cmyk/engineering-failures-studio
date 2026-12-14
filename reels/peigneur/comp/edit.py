"""Lake Peigneur reel - picture edit (1080x1920, 30 fps, 22.0 s). 3D frames work/fr/<shot>/f_NNNN.jpg.
TEXT RULE (Dec 13 2026): only one small caption line at the bottom, white with a thin black outline. Nothing else on screen.
usage: python3 comp/edit.py video OUT.mp4 | python3 comp/edit.py stills T1 T2 ..."""
import os, subprocess, sys, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
DUR = float(os.environ.get('DUR', 22.0)); NF = int(round(DUR * FPS))
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
FONT = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 54)

# ------------------------------------------------------------------ timeline (s) - shared with comp/sound.py
# (shot, t0, t1, shot fps, first frame)
SHOTS = [('hook', 0.00, 2.75, 30, 0),
         ('rewind', 2.75, 3.15, 30, 0),
         ('calm', 3.15, 7.00, 15, 0),
         ('mine', 7.00, 10.20, 30, 0),
         ('form', 10.20, 12.00, 15, 0),
         ('lift', 12.00, 15.15, 15, 0),
         ('down', 15.15, 17.85, 30, 0),
         ('pop', 17.85, 22.00, 30, 0)]
CUTS = [s[1] for s in SHOTS[1:]]
CAP = [(0.00, 1.20, 'Watch this lake.'), (1.22, 2.70, "In three hours, it's gone."),
       (2.95, 4.70, '1980, Louisiana.'), (4.75, 6.55, 'An oil crew drilled one small hole'), (6.58, 8.55, 'into a salt mine below.'),
       (8.70, 10.05, 'The water rushed in,'), (10.07, 11.75, 'and the hole became a giant drain.'),
       (12.00, 13.55, "You'd think the miners drowned."), (13.60, 15.05, 'Nope. They all got out.'),
       (15.20, 17.70, 'But the rig and 11 barges went down.'),
       (17.90, 19.50, 'Two days later,'), (19.52, 20.70, 'nine barges popped back up.'), (20.72, 21.95, 'Like corks.')]
CAP_Y = 1590


def caption(img, t):
    for a, b, txt in CAP:
        if a <= t < b:
            al = ease((t - a) / 0.08) * (1 - ease((t - b + 0.06) / 0.06))
            if al <= 0.02: return img
            lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            d.text((W / 2, CAP_Y), txt, font=FONT, fill=(255, 255, 255, int(255 * al)), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0, int(255 * al)))
            return Image.alpha_composite(img.convert('RGBA'), lay).convert('RGB')
    return img


_CACHE = {}


def frame(name, idx):
    d = f'{R}/work/fr/{name}'
    n = len([x for x in os.listdir(d) if x.endswith('.jpg')]) if os.path.isdir(d) else 0
    idx = int(clamp(idx, 0, max(0, n - 1)))
    k = (name, idx)
    if k not in _CACHE:
        if len(_CACHE) > 40: _CACHE.clear()
        p = f'{d}/f_{idx:04d}.jpg'
        _CACHE[k] = Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS) if os.path.exists(p) else Image.new('RGB', (W, H), (40, 40, 40))
    return _CACHE[k]


def zoom(img, z, ax=0.5, ay=0.5):
    if abs(z - 1) < 1e-3: return img
    w, h = W / z, H / z; x0 = (W - w) * ax; y0 = (H - h) * ay
    return img.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W, H), Image.LANCZOS)


def compose(fi):
    t = fi / FPS
    shot = next((s for s in SHOTS if s[1] <= t < s[2]), SHOTS[-1]); name, t0, t1, sfps, f0 = shot
    if name == 'rewind':
        # fast reverse of the hook: back up the whirlpool, desaturated, with a smear
        u = (t - t0) / (t1 - t0); idx = int(82 * (1 - ease(u)))
        img = frame('hook', idx)
        img = ImageEnhance.Color(img).enhance(0.35); img = ImageEnhance.Brightness(img).enhance(1.12)
        img = img.filter(ImageFilter.BoxBlur(3))
        lines = Image.new('RGB', (W, H), (0, 0, 0)); g = ImageDraw.Draw(lines)
        for y in range(0, H, 6): g.line([(0, y), (W, y)], fill=(255, 255, 255), width=1)
        img = Image.blend(img, lines, 0.07)
    else:
        img = frame(name, f0 + (t - t0) * sfps)
        if name == 'hook': img = zoom(img, 1.0 + 0.06 * ease(t / 2.75), 0.5, 0.55)
        if name == 'calm': img = zoom(img, 1.0 + 0.03 * (t - t0) / (t1 - t0), 0.5, 0.5)
        if name == 'pop': img = zoom(img, 1.0 + 0.02 * (t - t0) / (t1 - t0), 0.5, 0.5)
    img = ImageEnhance.Color(img).enhance(1.06)
    for ta in CUTS:
        if ta <= t < ta + 0.06 and ta != 3.15: img = Image.blend(img, Image.new('RGB', (W, H), (255, 255, 255)), 0.22 * (1 - (t - ta) / 0.06))
    return caption(img, t)


if __name__ == '__main__':
    if sys.argv[1] == 'stills':
        os.makedirs(f'{R}/work/stills', exist_ok=True)
        for a in sys.argv[2:]: compose(int(round(float(a) * FPS))).save(f'{R}/work/stills/t_{float(a):05.2f}.jpg', quality=90)
    else:
        out = sys.argv[2]
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for fi in range(NF):
            p.stdin.write(compose(fi).tobytes())
            if fi % 60 == 0: print('frame', fi, flush=True)
        p.stdin.close(); p.wait()
