"""Windlass reel: rendered 3D frames + captions (yellow pill, black bold, 2-3 words, safe zone) + lever labels + mixed audio.
usage: python3 edit.py RAW.mp4 OUT.mp4            (RAW = the Cycles render, 1080x1920 @24)
       python3 edit.py RAW.mp4 stills t1 t2 ...   (writes work/cap_<t>.png for checking)"""
import sys, os, json, re, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1080, 1920
TL = json.load(open(f'{R}/work/timeline.json')); FPS = TL['fps']; S = TL['S']
WORDS = json.load(open(f'{R}/vo/vo.mp3.words.json'))
def F(name, size): return ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{name}.otf', size)
clamp = lambda x, a=0, b=1: max(a, min(b, x))
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x): x = clamp(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

# caption groups: 2-3 words, break on punctuation
GROUPS, cur = [], []
for w in WORDS:
    cur.append(w)
    if len(cur) == 3 or w['w'][-1] in '.?:!,' or (len(cur) == 2 and len(''.join(x['w'] for x in cur)) > 13): GROUPS.append(cur); cur = []
if cur: GROUPS.append(cur)
CAP_Y = {}            # per-shot caption line (safe zone 890-1420), set after checking stills
def cap_y(t):
    for n, a, b in TL['shots']:
        if a <= t < b: return CAP_Y.get(n, 1330)
    return 1330

def pill(img, cx, cy, txt, a=1.0, sc=1.0, size=64):
    if a <= 0.02 or sc <= 0.02: return
    f = F('Black', size); tw = ImageDraw.Draw(img).textlength(txt, font=f); w, h = int(tw + 60), int(size * 1.5)
    im = Image.new('RGBA', (w + 40, h + 40), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([20, 26, 20 + w, 26 + h], 16, fill=(0, 0, 0, 120))
    im = sh.filter(ImageFilter.GaussianBlur(6)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 20, 20 + w, 20 + h], 16, fill=(255, 214, 0, 255), outline=(0, 0, 0, 255), width=3)
    d.text((20 + w / 2, 20 + h / 2 + 2), txt, font=f, fill=(10, 10, 12), anchor='mm')
    if sc != 1: im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
    if a < 1: im.putalpha(im.getchannel('A').point(lambda q: int(q * a)))
    cx = clamp(cx, im.width / 2 + 20, W - im.width / 2 - 20)
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def caption(img, t):
    for g in GROUPS:
        if g[0]['s'] - 0.04 <= t < g[-1]['e'] + 0.12:
            txt = ' '.join(x['w'] for x in g).strip(',').replace('...', '…').upper()
            txt = re.sub(r'[.,…]+$', '', txt)
            pill(img, W / 2, cap_y(t), txt, sc=0.92 + 0.08 * eout((t - g[0]['s'] + 0.04) / 0.1), size=62)
            return

# physics labels (beat-synced) : (text, t0, t1, x, y)
LABELS = [('LEVER', S['lever'] + 0.3, S['muscle'], 540, 1160),
          ('SMALL PUSH', S['muscle'] + 0.1, S['pull'], 540, 1160),
          ('HUGE PULL', S['pull'] + 0.1, S['sudden'], 540, 1160),
          ('SPANISH WINDLASS', S['windlass'] + 0.9, S['oldschool'] + 2.0, 540, 330)]
def labels(img, t):
    for txt, a, b, x, y in LABELS:
        if a <= t < b: pill(img, x, y, txt, a=clamp((b - t) / 0.2), sc=back((t - a) / 0.3), size=72)

def overlay(fr, t):
    img = Image.fromarray(fr).convert('RGBA'); labels(img, t); caption(img, t); return np.asarray(img.convert('RGB'))

def frames(raw):
    p = subprocess.Popen(['ffmpeg', '-v', 'quiet', '-i', raw, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        yield np.frombuffer(b, np.uint8).reshape(H, W, 3)

if __name__ == '__main__':
    raw = sys.argv[1]
    if sys.argv[2] == 'stills':
        for ts in sys.argv[3:]:
            t = float(ts); b = subprocess.run(['ffmpeg', '-v', 'quiet', '-ss', str(t), '-i', raw, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
            Image.fromarray(overlay(np.frombuffer(b, np.uint8).reshape(H, W, 3), t)).save(f'{R}/work/cap_{t:05.2f}.png')
        sys.exit()
    out = sys.argv[2]
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                            '-i', f'{R}/audio/mix.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-profile:v', 'main', '-level', '4.1',
                            '-preset', 'slow', '-crf', '19', '-maxrate', '4M', '-bufsize', '8M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '160k',
                            '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i, fr in enumerate(frames(raw)):
        enc.stdin.write(overlay(fr, i / FPS).tobytes())
    enc.stdin.close(); enc.wait(); print('EDIT OK', out)
