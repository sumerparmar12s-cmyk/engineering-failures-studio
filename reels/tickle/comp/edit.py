"""Tickle-machine reel - picture edit (1080x1920, 30 fps, 22.0 s). 3D frames work/fr/<shot>/f_NNNN.jpg (global frame numbers).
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

# (shot, t0, t1) - must match comp/scene.py CAMS
SHOTS = [('s1', 0.0, 2.45), ('s2', 2.45, 5.1), ('s3', 5.1, 7.8), ('s4', 7.8, 11.1), ('s5', 11.1, 13.0), ('s6', 13.0, 15.4),
         ('s7', 15.4, 16.6), ('s8a', 16.6, 18.55), ('s8b', 18.55, 19.0), ('s8c', 19.0, 19.8), ('s9', 19.8, 22.2)]
CUTS = [s[1] for s in SHOTS[1:]]
CAP = [(0.00, 0.86, 'If your roommate sleeps'), (0.86, 2.30, 'through every alarm...'),
       (2.45, 3.85, 'Grab an old desk fan.'), (3.90, 5.05, 'Pop the cage off.'),
       (5.10, 6.55, 'Bike gear on the shaft.'), (6.58, 7.80, 'Bigger gear on top.'),
       (7.85, 9.40, 'Stand a broom handle on it.'), (9.45, 11.05, 'Tape two sticks in a cross.'),
       (11.12, 12.95, 'A feather duster on every end.'),
       (13.08, 13.80, 'Make two.'), (13.82, 15.00, 'One on each side of the bed...'), (15.30, 16.45, '...and flip the switch.'),
       (19.84, 21.95, "Now he's up before the alarm.")]
CAP_Y = 1600
LIFT = {'s3': (0.85, 1.0), 's2': (0.92, 1.0), 's8b': (0.78, 1.12)}   # (gamma, gain) per shot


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
    img = frame(name, fi)
    if name == 's8b': img = zoom(img, 1.0 + 0.18 * ease((t - t0) / 0.18), 0.5, 0.45)       # crash zoom on the laugh
    if name == 's8a': img = zoom(img, 1.0 + 0.04 * (t - t0) / (t1 - t0), 0.5, 0.5)
    if name == 's1': img = zoom(img, 1.0 + 0.02 * t / 2.45)
    if name == 's9': img = zoom(img, 1.0 + 0.02 * (1 - clamp((t - t0) / (DUR - t0))))     # ends on the opening frame (loop)
    if name in LIFT:                                   # QC: luma mean >= 0.38 and < 8 % of pixels below 0.06
        g, gain = LIFT[name]; lut = [int(255 * min(1.0, gain * (v / 255) ** g)) for v in range(256)]
        img = img.point(lut * 3)
    img = ImageEnhance.Color(img).enhance(1.05)
    for ta in CUTS:
        if ta <= t < ta + 0.05 and ta in (16.6, 18.55): img = Image.blend(img, Image.new('RGB', (W, H), (255, 255, 255)), 0.25 * (1 - (t - ta) / 0.05))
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
