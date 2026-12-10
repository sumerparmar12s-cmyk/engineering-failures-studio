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


# ---- no text over the farmer: his projected box per frame (work/bbox.json from comp/bbox.py), padded for flesh/clothes
BB = json.load(open(f'{R}/work/bbox.json'))
def mike_boxes(t0, t1):
    out = []
    for f in range(max(0, int(t0 * FPS) - 2), min(len(BB), int(t1 * FPS) + 3)):
        b = BB[f]
        if not b or b[2] < 0 or b[0] > 1080 or b[3] < 0 or b[1] > 1920: continue
        b = [max(-50, b[0]), max(-50, b[1]), min(1130, b[2]), min(1970, b[3])]
        h = max(40, b[3] - b[1]); px, py = max(22, 0.10 * h), max(20, 0.04 * h)
        out.append((b[0] - px, b[1] - py * 1.5, b[2] + px, b[3] + py))
    return out
def pill_wh(txt, size): return ImageDraw.Draw(Image.new('L', (1, 1))).textlength(txt, font=F('Black', size)) + 60, size * 1.5
def hits(r, boxes): return sum(max(0, min(r[2], b[2]) - max(r[0], b[0])) * max(0, min(r[3], b[3]) - max(r[1], b[1])) for b in boxes)
def place(txt, size, t0, t1, pref_y, lo=890, hi=1420, extra=()):
    w, h = pill_wh(txt, size); boxes = mike_boxes(t0, t1) + list(extra); best = None
    ys = sorted(range(int(lo + h / 2), int(hi - h / 2) + 1, 10), key=lambda y: abs(y - pref_y))
    ys2 = sorted(range(int(200 + h / 2), int(1640 - h / 2) + 1, 10), key=lambda y: abs(y - pref_y))      # fallback: wider band
    for xs, yy in (((540,), ys), ((w / 2 + 22, 1080 - w / 2 - 22), ys), ((540, w / 2 + 30, 1080 - w / 2 - 30), ys2)):
        for y in yy:
            for x in xs:
                r = (x - w / 2 - 8, y - h / 2 - 8, x + w / 2 + 8, y + h / 2 + 8); o = hits(r, boxes)
                if o == 0: return x, y, r
                if best is None or o < best[0]: best = (o, x, y, r)
    return best[1], best[2], best[3]

def cap_text(g): return re.sub(r'[.,…]+$', '', ' '.join(x['w'] for x in g).strip(',').replace('...', '…').upper())

# physics labels (beat-synced) : (text, t0, t1, preferred y, lo, hi)
LABELS = [('LEVER', S['lever'] + 0.3, S['muscle'], 1160, 890, 1420),
          ('SMALL PUSH', S['muscle'] + 0.1, S['pull'], 1160, 890, 1420),
          ('HUGE PULL', S['pull'] + 0.1, S['sudden'], 1160, 890, 1420)]
LAB_POS = [place(txt, 72, a, b, py, lo, hi) for txt, a, b, py, lo, hi in LABELS]
CUTS = [a for n, a, b in TL['shots']][1:]
CAP_POS = []          # per group: list of (t0, t1, x, y) pieces, re-placed at every camera cut
for g in GROUPS:
    t0, t1 = g[0]['s'] - 0.04, g[-1]['e'] + 0.12
    edges = [t0] + [c for c in CUTS if t0 < c < t1] + [t1]; pieces = []
    for a_, b_ in zip(edges, edges[1:]):
        extra = [r for (txt, a, b, *_), (_, _, r) in zip(LABELS, LAB_POS) if a < b_ and b > a_]
        sz = 62
        for sz in (62, 52, 44):
            x, y, r = place(cap_text(g), sz, a_, b_, 1330, extra=extra)
            if hits(r, mike_boxes(a_, b_) + extra) == 0: break
        pieces.append((a_, b_, x, y, sz))
    CAP_POS.append(pieces)

def caption(img, t):
    for g, pieces in zip(GROUPS, CAP_POS):
        for a_, b_, x, y, sz in pieces:
            if a_ <= t < b_:
                pill(img, x, y, cap_text(g), sc=0.92 + 0.08 * eout((t - g[0]['s'] + 0.04) / 0.1), size=sz)
                return

def labels(img, t):
    for (txt, a, b, *_), (x, y, _) in zip(LABELS, LAB_POS):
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
