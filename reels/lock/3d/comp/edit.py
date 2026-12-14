"""Final cut: rendered frames/video + 2-3 word white captions (soft shadow, lower middle) + audio -> out/lock.mp4 (phone).
usage: python3 edit.py SRC      SRC = work/lock_raw.mp4 (from Kaggle) or a frames folder (f_0000.png ...)"""
import os, sys, json, re, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W, H, FPS, DUR = 1080, 1920, 30, 30.0; NF = int(DUR * FPS)
SRC = sys.argv[1] if len(sys.argv) > 1 else f'{R}/work/lock_raw.mp4'
FONT = ImageFont.truetype('/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf', 78); Y = 1330
words = json.load(open(f'{R}/vo/vo.mp3.words.json'))
# group into 2-3 word captions, never across a sentence end
caps, cur = [], []
for w in words:
    cur.append(w)
    if len(cur) == 3 or re.search(r'[.,?!]$', w['w']) or (len(cur) == 2 and len(w['w']) > 7):
        caps.append(cur); cur = []
if cur: caps.append(cur)
spans = []
for i, c in enumerate(caps):
    s = c[0]['s']; e = caps[i + 1][0]['s'] if i + 1 < len(caps) and caps[i + 1][0]['s'] - c[-1]['e'] < 0.6 else c[-1]['e'] + 0.25
    spans.append((s, e, re.sub(r'[.,]+$', '', ' '.join(x['w'] for x in c)).replace('...', '')))
cache = {}
def overlay(text):
    if text in cache: return cache[text]
    im = Image.new('RGBA', (W, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(im); tw = d.textlength(text, font=FONT); x = (W - tw) / 2
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).text((x, 60), text, font=FONT, fill=(0, 0, 0, 170)); sh = sh.filter(ImageFilter.GaussianBlur(9))
    sh2 = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh2).text((x, 64), text, font=FONT, fill=(0, 0, 0, 110)); sh2 = sh2.filter(ImageFilter.GaussianBlur(3))
    im = Image.alpha_composite(Image.alpha_composite(sh, sh2), im); ImageDraw.Draw(im).text((x, 58), text, font=FONT, fill=(255, 255, 255, 255))
    cache[text] = im; return im
def frames():
    if os.path.isdir(SRC):
        for f in range(NF):
            p = os.path.join(SRC, f'f_{f:04d}.png'); yield Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS)
    else:
        pr = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', SRC, '-vf', f'scale={W}:{H}:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        for f in range(NF):
            b = pr.stdout.read(W * H * 3)
            if len(b) < W * H * 3: break
            yield Image.frombytes('RGB', (W, H), b)
subprocess.run(['python3', f'{R}/comp/audio.py'], check=True)
os.makedirs(f'{R}/out', exist_ok=True)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', f'{R}/work/audio.wav',
                        '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '17', '-profile:v', 'high', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', f'{R}/out/lock.mp4'], stdin=subprocess.PIPE)
for f, im in enumerate(frames()):
    t = f / FPS
    for s, e, txt in spans:
        if s <= t < e:
            a = min(1, (t - s) / 0.08); ov = overlay(txt)
            if a < 1: ov = ov.copy(); ov.putalpha(ov.getchannel('A').point(lambda v: int(v * a)))
            im.paste(ov, (0, Y - 60), ov); break
    enc.stdin.write(im.tobytes())
enc.stdin.close(); enc.wait(); print('done', f'{R}/out/lock.mp4')
