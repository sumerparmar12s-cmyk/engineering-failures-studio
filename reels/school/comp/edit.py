"""School-bed reel - picture edit (1080x1920, 30 fps, 22.0 s). 3D frames work/fr/<shot>/f_NNNN.jpg (global frame numbers).
TEXT RULE: only one small caption line at the bottom, white with a thin black outline. Nothing else on screen.
usage: python3 comp/edit.py video OUT.mp4 | python3 comp/edit.py stills T1 T2 ..."""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
DUR = float(os.environ.get('DUR', 22.0)); NF = int(round(DUR * FPS))
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
FONT = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 52)

# (shot, t0, t1) - must match comp/scene.py shot()
SHOTS = [('s1', 0.0, 2.7), ('s2', 2.7, 5.6), ('s3', 5.6, 7.75), ('s4', 7.75, 10.5), ('s5', 10.5, 11.9), ('s5b', 11.9, 12.9),
         ('s6', 12.9, 14.1), ('s7', 14.1, 15.0), ('s8', 15.0, 16.4), ('s9', 16.4, 18.1), ('s10', 18.1, 20.4), ('s11', 20.4, 22.0)]
CUTS = [s[1] for s in SHOTS[1:]]
CAP = [(0.00, 1.18, 'If your kid won\'t get out'), (1.18, 2.50, 'of bed for school...'),
       (2.75, 3.85, 'Grab an old treadmill.'), (4.02, 5.40, 'Slide it under his mattress.'),
       (5.62, 6.66, 'Tie his backpack'), (6.66, 7.55, 'to the ceiling fan.'),
       (7.78, 8.95, 'A toaster on max...'), (8.98, 10.35, 'aimed right at his mouth.'),
       (10.50, 11.80, 'Point it at the front door...'), (11.92, 12.85, '...and press start.'),
       (18.00, 18.98, "Now he's first"), (18.98, 19.95, 'at the bus stop...'), (20.05, 21.90, '...even on Saturday.')]
CAP_Y = 1600
LIFT = {'s4': (0.82, 1.04)}   # (gamma, gain) per shot: s4 failed the luma QC (0.375 mean, 9 % dark)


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


def frame(name, g):
    d = f'{R}/work/fr/{name}'
    for gg in (g, g - 1, g + 1, g - 2):
        p = f'{d}/f_{gg:04d}.jpg'
        if os.path.exists(p): break
    else:
        fs = sorted(x for x in os.listdir(d) if x.endswith('.jpg')) if os.path.isdir(d) else []
        if not fs: return Image.new('RGB', (W, H), (40, 40, 40))
        p = f'{d}/' + min(fs, key=lambda x: abs(int(x[2:6]) - g))
    if p not in _CACHE:
        if len(_CACHE) > 30: _CACHE.clear()
        _CACHE[p] = Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS)
    return _CACHE[p]


def zoom(img, z, ax=0.5, ay=0.5):
    if abs(z - 1) < 1e-3: return img
    w, h = W / z, H / z; x0 = (W - w) * ax; y0 = (H - h) * ay
    return img.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((W, H), Image.LANCZOS)


def compose(fi):
    t = fi / FPS
    name, t0, t1 = next((s for s in SHOTS if s[1] <= t < s[2]), SHOTS[-1])
    img = frame(name, fi); u = clamp((t - t0) / (t1 - t0))
    if name == 's1': img = zoom(img, 1.0 + 0.03 * u)
    if name == 's3': img = zoom(img, 1.0 + 0.03 * u, 0.5, 0.3)
    if name == 's5b': img = zoom(img, 1.0 + 0.16 * ease((t - 12.15) / 0.12), 0.5, 0.5)            # punch-in on START
    if name == 's7': img = zoom(img, 1.0 + 0.14 * ease((t - 14.5) / 0.1), 0.45, 0.45)              # crash zoom on the bite
    if name == 's8': img = zoom(img, 1.0 + 0.05 * u)
    if name == 's10': img = zoom(img, 1.0 + 0.04 * u)
    if name in LIFT:                                   # QC: luma mean >= 0.38 and < 8 % of pixels below 0.06
        g, gain = LIFT[name]; lut = [int(255 * min(1.0, gain * (v / 255) ** g)) for v in range(256)]
        img = img.point(lut * 3)
    img = ImageEnhance.Color(img).enhance(1.05)
    for ta in (14.1, 16.4):                            # white flash on the two big cuts
        if ta <= t < ta + 0.05: img = Image.blend(img, Image.new('RGB', (W, H), (255, 255, 255)), 0.25 * (1 - (t - ta) / 0.05))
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
