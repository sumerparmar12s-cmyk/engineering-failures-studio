"""Spotlight: put captions + graphics over the rendered frames and mux the sound.
usage: python3 edit.py FRAMES.mp4 OUT.mp4            (FRAMES.mp4 = the joined 1080x1920 render)
       python3 edit.py --still T1,T2,... DIR         (overlay test on grey frames / renders in DIR/t_####.png)"""
import sys, os, json, math, re, subprocess
import numpy as np, cairo
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1080, 1920
TL = json.load(open(f'{R}/work/timeline.json')); FPS = TL['fps']; NF = TL['frames']; S = TL['S']
HEADS = {int(k): v for k, v in TL.get('heads', {}).items()}
WORDS = json.load(open(f'{R}/vo/vo.mp3.words.json'))
def F(name, size): return ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{name}.otf', size)
clamp = lambda x, a=0, b=1: max(a, min(b, x))
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x): x = clamp(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def pop(t, t0, d=0.32): return back((t - t0) / d) if t >= t0 else 0


def shadowed(img, layer, blur=10, off=(0, 6), a=0.75):
    al = layer.getchannel('A').point(lambda q: int(q * a)); sh = Image.new('RGBA', layer.size, (0, 0, 0, 0)); sh.putalpha(al)
    sh = sh.filter(ImageFilter.GaussianBlur(blur)); img.alpha_composite(sh, off); img.alpha_composite(layer)


def scaled(layer, sc, a, cx, cy, img):
    if sc <= 0.02 or a <= 0.02: return
    bb = layer.getbbox()
    if not bb: return
    im = layer.crop(bb); w, h = im.size; im = im.resize((max(1, int(w * sc)), max(1, int(h * sc))), Image.BICUBIC)
    if a < 1: im.putalpha(im.getchannel('A').point(lambda q: int(q * a)))
    full = Image.new('RGBA', (W, H), (0, 0, 0, 0)); full.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2))); shadowed(img, full)


def cairo_layer(fn):
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(sf); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); fn(c)
    a = np.ndarray((H, W, 4), np.uint8, sf.get_data()); return Image.fromarray(a[:, :, [2, 1, 0, 3]].copy(), 'RGBA')


# ---------------- captions: 2-3 words, white, soft shadow, the spoken word a touch bigger
GROUPS, cur = [], []
for w in WORDS:
    cur.append(w)
    if len(cur) == 3 or w['w'][-1] in '.?:!,"' or (len(cur) == 2 and len(''.join(x['w'] for x in cur)) > 13): GROUPS.append(cur); cur = []
if cur: GROUPS.append(cur)
CAPY = 1290


def captions(img, t):
    for i, g in enumerate(GROUPS):
        t1 = min(g[-1]['e'] + 0.2, GROUPS[i + 1][0]['s'] - 0.02) if i + 1 < len(GROUPS) else g[-1]['e'] + 0.6
        if g[0]['s'] - 0.04 <= t < t1:
            f = F('ExtraBold', 76); ws = [x['w'].strip('"').rstrip(',') for x in g]
            lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); sp = d.textlength(' ', font=f)
            wl = [d.textlength(w, font=f) for w in ws]; tot = sum(wl) + sp * (len(ws) - 1)
            if tot > W - 120: f = F('ExtraBold', int(76 * (W - 120) / tot)); wl = [d.textlength(w, font=f) for w in ws]; sp = d.textlength(' ', font=f); tot = sum(wl) + sp * (len(ws) - 1)
            x = W / 2 - tot / 2
            for w, wd, wo in zip(ws, wl, g):
                on = wo['s'] - 0.04 <= t
                d.text((x, CAPY), w, font=f, fill=(255, 255, 255, 255 if on else 150), anchor='lm', stroke_width=3, stroke_fill=(0, 0, 0, 200 if on else 90))
                x += wd + sp
            sc = 0.92 + 0.08 * eout((t - g[0]['s'] + 0.04) / 0.12)
            if sc < 0.999: lay = lay.resize((int(W * sc), int(H * sc)), Image.BICUBIC); tmp = Image.new('RGBA', (W, H), (0, 0, 0, 0)); tmp.alpha_composite(lay, (int((W - lay.width) / 2), int(CAPY - CAPY * sc))); lay = tmp
            shadowed(img, lay, blur=8, off=(0, 5), a=0.8)
            return


# ---------------- thought bubbles (cloud) above a person's head, with puffs trailing down to the head
def head_xy(k, t):
    f = int(t * FPS) + 1; ks = sorted(HEADS)
    if not ks: return None
    f = min(ks, key=lambda q: abs(q - f)); v = HEADS[f].get(k)
    return (v[0] * W, (1 - v[1]) * H) if v else None


def cloud(c, cx, cy, w, h):
    c.new_path(); n = 9
    for i in range(n):
        a = 2 * math.pi * i / n; c.arc(cx + math.cos(a) * w * 0.42, cy + math.sin(a) * h * 0.36, h * 0.34, 0, 2 * math.pi); c.close_path()
    c.rectangle(cx - w * 0.42, cy - h * 0.36, w * 0.84, h * 0.72)


def bubble(img, t, t0, t1, who, lines, accent=(0.86, 0.12, 0.16), default=(W * 0.5, H * 0.45)):
    if not (t0 <= t < t1): return
    hx, hy = head_xy(who, t) or default
    bw, bh = 640, 300; bx = clamp(hx + (150 if hx < W / 2 else -150), bw / 2 + 30, W - bw / 2 - 30); by = clamp(hy - 330, bh / 2 + 160, H - 700)
    k = pop(t, t0, 0.38); a = clamp((t1 - t) / 0.2)

    def fn(c):
        c.set_fill_rule(cairo.FILL_RULE_WINDING)
        for j, (u, r) in enumerate(((0.25, 16), (0.45, 24), (0.66, 34))):   # puffs from the head up to the cloud
            if k * 3 < j: continue
            px, py = hx + (bx - hx) * u, hy - 60 + (by + bh * 0.4 - (hy - 60)) * u
            c.arc(px, py, r, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, 0.97); c.fill()
        c.save(); c.translate(bx, by); c.scale(max(k, 0.01), max(k, 0.01)); c.translate(-bx, -by)
        cloud(c, bx, by, bw, bh); c.set_source_rgba(1, 1, 1, 0.97); c.fill()
        c.restore()
    lay = cairo_layer(fn); lay.putalpha(lay.getchannel('A').point(lambda q: int(q * a))); shadowed(img, lay, blur=14, off=(0, 8), a=0.45)
    if k > 0.55:
        tl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(tl); y = by - 22 * (len(lines) - 1) - 30
        for txt, size, col in lines:
            d.text((bx, y), txt, font=F('Black', size), fill=col + (int(255 * a * clamp((k - 0.55) / 0.3)),), anchor='mm'); y += size * 1.2
        img.alpha_composite(tl)


def stopwatch(img, t, t0, t1):
    if not (t0 <= t < t1): return
    k = pop(t, t0); a = clamp((t1 - t) / 0.2); sec = clamp((t - t0 - 0.15) / 1.0) * 2.0; cx, cy, r = W / 2, 560, 120

    def fn(c):
        c.save(); c.translate(cx, cy); c.scale(k, k)
        c.arc(0, -r - 26, 22, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, a); c.fill()
        c.arc(0, 0, r + 14, 0, 2 * math.pi); c.set_source_rgba(1, 1, 1, a); c.fill()
        c.arc(0, 0, r, 0, 2 * math.pi); c.set_source_rgba(0.08, 0.08, 0.1, a); c.fill()
        c.move_to(0, 0); c.arc(0, 0, r - 10, -math.pi / 2, -math.pi / 2 + 2 * math.pi * sec / 6); c.close_path(); c.set_source_rgba(1, 0.84, 0, 0.9 * a); c.fill()
        ang = -math.pi / 2 + 2 * math.pi * sec / 6; c.move_to(0, 0); c.line_to(math.cos(ang) * (r - 14), math.sin(ang) * (r - 14)); c.set_source_rgba(1, 1, 1, a); c.set_line_width(8); c.stroke()
        c.restore()
    shadowed(img, cairo_layer(fn), blur=12, off=(0, 8), a=0.5)
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lay).text((cx, cy + r + 90), f'{sec:0.1f} SEC', font=F('Black', 84), fill=(255, 214, 0, int(255 * a)), anchor='mm', stroke_width=6, stroke_fill=(0, 0, 0, int(220 * a)))
    shadowed(img, lay)


def title(img, t, t0, t1):
    if not (t0 <= t < t1): return
    a = clamp((t1 - t) / 0.25)
    for j, (txt, size, col, dy) in enumerate((('THE', 70, (255, 255, 255), -95), ('SPOTLIGHT', 150, (255, 214, 0), 20), ('EFFECT', 150, (255, 214, 0), 175))):
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lay).text((W / 2, 430 + dy), txt, font=F('Black', size), fill=col + (255,), anchor='mm', stroke_width=8, stroke_fill=(0, 0, 0))
        scaled(lay, pop(t, t0 + 0.12 * j), a, W / 2, 430 + dy, img)


def stamp(img, t, t0, t1, txt, cx, cy, size=96, rot=-7, col=(222, 32, 44)):
    if not (t0 <= t < t1): return
    sc = 1 + 1.1 * (1 - eout((t - t0) / 0.16)); a = clamp((t - t0) / 0.06) * clamp((t1 - t) / 0.2)
    f = F('Black', size); tw = ImageDraw.Draw(img).textlength(txt, font=f); w, h = int(tw + 70), int(size * 1.45)
    im = Image.new('RGBA', (w + 20, h + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 10, 10 + w, 10 + h], 20, outline=col + (255,), width=11); d.text((10 + w / 2, 10 + h / 2), txt, font=f, fill=col + (255,), anchor='mm')
    im = im.rotate(rot, Image.BICUBIC, expand=True); full = Image.new('RGBA', (W, H), (0, 0, 0, 0)); full.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
    scaled(full, sc, a, cx, cy, img)


def overlay(img, t):
    stamp(img, t, 15.0, 18.5, 'ALL EYES ON YOU?', W / 2, 470)
    bubble(img, t, 21.5, 23.8, 'girl', [('JOB INTERVIEW', 64, (20, 20, 24)), ('TOMORROW · 9 AM', 50, (210, 30, 40))])
    bubble(img, t, 24.0, 26.7, 'guy', [('CAR PAYMENT', 64, (20, 20, 24)), ('$489 DUE FRIDAY', 50, (210, 30, 40))])
    bubble(img, t, 28.2, 31.0, 'kid', [('IS MY HAIR', 64, (20, 20, 24)), ('OKAY??', 64, (210, 30, 40))])
    stopwatch(img, t, 33.34, 34.56)
    title(img, t, 37.6, 39.8)
    captions(img, t)


if __name__ == '__main__':
    if sys.argv[1] == '--still':
        d = sys.argv[3]
        for t in [float(x) for x in sys.argv[2].split(',')]:
            p = f'{d}/t_{int(t * FPS) + 1:04d}.png'
            base = Image.open(p).convert('RGBA').resize((W, H)) if os.path.exists(p) else Image.new('RGBA', (W, H), (90, 90, 95, 255))
            overlay(base, t); base.convert('RGB').save(f'{d}/o_{t:05.2f}.png')
        sys.exit()
    src, out = sys.argv[1], sys.argv[2]
    dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', src, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-vf', f'scale={W}:{H}', '-'], stdout=subprocess.PIPE)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', f'{R}/work/audio14.wav',
                            '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '5M', '-bufsize', '10M', '-pix_fmt', 'yuv420p',
                            '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    i = 0
    while True:
        buf = dec.stdout.read(W * H * 3)
        if len(buf) < W * H * 3: break
        img = Image.frombuffer('RGB', (W, H), buf).convert('RGBA'); overlay(img, i / FPS)
        enc.stdin.write(img.convert('RGB').tobytes()); i += 1
        if i % 120 == 0: print('frame', i, flush=True)
    enc.stdin.close(); enc.wait(); print('EDIT_DONE', i, 'frames ->', out)
