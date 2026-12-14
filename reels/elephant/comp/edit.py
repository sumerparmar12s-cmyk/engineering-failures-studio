"""Elephant reel - picture edit (1080x1920, 30 fps). 3D frames work/fr/<shot>/NNNN.jpg.
TEXT RULE (Dec 13 2026): one small caption line at the bottom, plain white with a thin black outline, nothing else on screen.
usage: python3 comp/edit.py video OUT.mp4 | python3 comp/edit.py stills T1 T2 ..."""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
DUR = float(os.environ.get('DUR', 18.0)); NF = int(round(DUR * FPS))
clamp = lambda x, a=0.0, b=1.0: max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)

# timeline (s) - shared with comp/sound.py
SHOTS = [('coffee', 0.00, 3.75), ('suck', 3.75, 7.00), ('bath', 7.00, 9.40),
         ('out', 9.40, 12.30), ('gas', 12.30, 14.60), ('boom', 14.60, 18.00)]
CAP = [(0.00, 0.88, 'If an elephant drank'), (0.88, 1.70, 'a gallon of coffee,'), (1.70, 2.60, 'would its trunk'),
       (2.60, 3.60, 'spray espresso?'), (3.84, 4.45, 'Truth is,'), (4.56, 5.46, 'a trunk is a vacuum'),
       (5.46, 6.95, 'and a fire hose in one.'), (7.22, 7.98, 'It sucks up about'), (7.98, 9.25, 'two gallons at a time.'),
       (9.38, 10.24, 'And whatever goes'), (10.24, 10.70, 'into that trunk...'), (10.70, 12.20, 'comes right back out.'),
       (12.54, 13.12, 'So... what if'), (13.12, 14.10, 'it drank gasoline?')]
CAP_Y = 1560
FONT = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 58)


def shot_at(t):
    for name, a, b in SHOTS:
        if a <= t < b: return name, a, b
    return SHOTS[-1]


def frame(t):
    name, a, b = shot_at(t); i = int(round((t - a) * FPS))
    d = f'{R}/work/fr/{name}'; n = len([x for x in os.listdir(d) if x.endswith('.jpg')]) if os.path.isdir(d) else 0
    i = max(0, min(i, n - 1))
    im = Image.open(f'{d}/{i:04d}.jpg').convert('RGB')
    z = 1.0 + 0.035 * ease((t - a) / max(0.1, b - a))                          # slow push inside each shot
    w2, h2 = int(W * z), int(H * z); im = im.resize((w2, h2), Image.LANCZOS)
    im = im.crop(((w2 - W) // 2, (h2 - H) // 2, (w2 - W) // 2 + W, (h2 - H) // 2 + H))
    return im.filter(ImageFilter.UnsharpMask(radius=1.6, percent=60, threshold=2))


def caption(im, t):
    for a, b, txt in CAP:
        if a <= t < b:
            al = ease((t - a) / 0.08) * (1 - ease((t - b + 0.06) / 0.06))
            if al <= 0.02: return im
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            d.text((W / 2, CAP_Y), txt, font=FONT, fill=(255, 255, 255, int(255 * al)), anchor='mm',
                   stroke_width=5, stroke_fill=(0, 0, 0, int(255 * al)))
            return Image.alpha_composite(im.convert('RGBA'), lay).convert('RGB')
    return im


def compose(f):
    t = f / FPS
    return caption(frame(t), t)


if __name__ == '__main__':
    if sys.argv[1] == 'stills':
        os.makedirs(f'{R}/work/stills', exist_ok=True)
        for a in sys.argv[2:]: compose(int(round(float(a) * FPS))).save(f'{R}/work/stills/t_{float(a):05.2f}.jpg', quality=90)
    else:
        out = sys.argv[2]
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'medium', '-crf', '16', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        for f in range(NF):
            p.stdin.write(compose(f).tobytes())
            if f % 60 == 0: print('frame', f, flush=True)
        p.stdin.close(); p.wait(); print('video ok', out)
