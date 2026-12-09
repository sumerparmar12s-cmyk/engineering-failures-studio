"""Lock & key reel: 12 AI stills (by the user) animated with push-ins, pans, glows, labels and captions.
usage: python3 edit.py OUT.mp4 [t0 t1]  |  python3 edit.py stills t1 t2 ..."""
import sys, os, json, math, re, subprocess
import numpy as np, cairo
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1080, 1920, 30
WORDS = json.load(open(f'{R}/vo/vo.mp3.words.json')); END = round(WORDS[-1]['e'] + 1.5, 2)
def F(name, size): return ImageFont.truetype(f'/usr/share/fonts/opentype/inter/Inter-{name}.otf', size)
norm = lambda s: re.sub(r'[^a-z0-9]', '', s.lower())
def T(word, n=1):
    k = 0
    for w in WORDS:
        if norm(w['w']) == norm(word):
            k += 1
            if k == n: return w['s']
    raise SystemExit(f'word not found: {word} #{n}')
clamp = lambda x, a=0, b=1: max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x): x = clamp(x); c = 1.7; return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def pop(t, t0, d=0.35): return back((t - t0) / d) if t >= t0 else 0
def fade(t, t0, t1, d=0.25): return clamp((t - t0) / d) * clamp((t1 - t) / d)
# ---------------- source photos: 2x Lanczos upscale + light sharpening, cached ----------------
IW, IH = 941, 1672; UP = 2
SRC = {}
def src(i):
    if i not in SRC:
        im = Image.open(f'{R}/pics/{i:02d}.png').convert('RGB').resize((IW * UP, IH * UP), Image.LANCZOS)
        SRC[i] = im.filter(ImageFilter.UnsharpMask(radius=2.2, percent=70, threshold=2))
    return SRC[i]
# ---------------- shot list (times from the voiceover words) ----------------
# (image, t0, z0, z1, (u0, v0), (u1, v1))  zoom 1 = photo fills the frame; u,v = view centre in photo pixels
S = [
    (1, 0.00, 1.10, 1.32, (470, 800), (560, 720)),
    (2, T('five'), 1.05, 1.30, (640, 840), (720, 800)),
    (3, T('Look'), 1.25, 1.25, (330, 860), (620, 860)),
    (4, T('Inside'), 1.02, 1.18, (500, 830), (520, 760)),
    (6, T('A', 1), 1.00, 1.10, (470, 836), (470, 836)),
    (4, T('With'), 1.30, 1.50, (520, 700), (520, 700)),
    (2, T('So', 1), 1.25, 1.35, (700, 800), (720, 790)),
    (7, T('Wrong'), 1.05, 1.22, (500, 800), (560, 760)),
    (5, T('But'), 1.02, 1.20, (480, 820), (540, 700)),
    (8, T('Now'), 1.05, 1.18, (470, 830), (520, 830)),
    (9, T("Here's"), 1.25, 1.02, (620, 860), (480, 836)),
    (10, T('In', 2), 1.45, 1.60, (470, 1120), (560, 1080)),
    (11, T('Today'), 1.05, 1.25, (470, 800), (600, 700)),
    (12, T('So', 2), 1.02, 1.15, (470, 836), (420, 880)),
]
TIMES = [s[1] for s in S] + [END]
def view(k, t):
    i, t0, z0, z1, a, b = S[k]; t1 = TIMES[k + 1]; p = ease((t - t0) / max(0.1, t1 - t0 + 0.3))
    z = (z0 + (z1 - z0) * p) * (1 + 0.07 * (1 - eout((t - t0) / 0.45)))           # punch-in at each cut, then slow glide
    s = z * W / IW; u = a[0] + (b[0] - a[0]) * p; v = a[1] + (b[1] - a[1]) * p
    hw, hh = W / 2 / s, H / 2 / s; u = clamp(u, hw, IW - hw); v = clamp(v, hh, IH - hh)
    return s, u, v
def M(k, t, x, y):
    s, u, v = view(k, t); return (x - u) * s + W / 2, (y - v) * s + H / 2
def plate(k, t):
    s, u, v = view(k, t); im = src(S[k][0]); f = s / UP   # screen px per source px
    x0, y0 = (u - W / 2 / s) * UP, (v - H / 2 / s) * UP
    return im.transform((W, H), Image.AFFINE, (1 / f, 0, x0, 0, 1 / f, y0), resample=Image.BICUBIC).convert('RGBA')
# ---------------- overlay helpers ----------------
def pill(img, cx, cy, txt, a=1.0, sc=1.0, size=54, bg=(255, 214, 0), fg=(12, 12, 14), accent=(230, 40, 50)):
    if a <= 0.02 or sc <= 0.02: return
    f = F('Black', size); tw = ImageDraw.Draw(img).textlength(txt, font=f); w, h = int(tw + 76), int(size * 1.6)
    im = Image.new('RGBA', (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([20, 28, 20 + w, 28 + h], 18, fill=(0, 0, 0, 150)); im = sh.filter(ImageFilter.GaussianBlur(8)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 20, 20 + w, 20 + h], 18, fill=bg + (255,), outline=(0, 0, 0, 255), width=4)
    if accent: d.rounded_rectangle([20, 20, 38, 20 + h], 8, fill=accent + (255,))
    d.text((20 + w / 2 + (9 if accent else 0), 20 + h / 2), txt, font=f, fill=fg, anchor='mm')
    if sc != 1: im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
    if a < 1: im.putalpha(im.getchannel('A').point(lambda q: int(q * a)))
    cx = clamp(cx, im.width / 2 + 10, W - im.width / 2 - 10)
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
def head(img, t, txt, t0, t1, y=300, **kw):   # top keyword pill: pops in, fades out
    if t0 <= t < t1: pill(img, W / 2, y, txt, a=clamp((t1 - t) / 0.2), sc=pop(t, t0), **kw)
def big(img, txt, cx, cy, size, a=1.0, sc=1.0, col=(255, 255, 255), rot=0, sw=10):
    if a <= 0.02 or sc <= 0.02: return
    f = F('Black', size); d0 = ImageDraw.Draw(img); bb = d0.textbbox((0, 0), txt, font=f, stroke_width=sw)
    im = Image.new('RGBA', (bb[2] - bb[0] + 60, bb[3] - bb[1] + 60), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((im.width / 2, im.height / 2), txt, font=f, fill=col, anchor='mm', stroke_width=sw, stroke_fill=(0, 0, 0))
    if rot: im = im.rotate(rot, Image.BICUBIC, expand=True)
    if sc != 1: im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
    if a < 1: im.putalpha(im.getchannel('A').point(lambda q: int(q * a)))
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
def stamp(img, txt, cx, cy, t, t0, t1, col=(225, 30, 40), size=120, rot=-8):
    if not (t0 <= t < t1): return
    sc = 1 + 1.2 * (1 - eout((t - t0) / 0.18)); a = clamp((t - t0) / 0.08) * clamp((t1 - t) / 0.2)
    f = F('Black', size); tw = ImageDraw.Draw(img).textlength(txt, font=f); w, h = int(tw + 80), int(size * 1.45)
    im = Image.new('RGBA', (w + 20, h + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 10, 10 + w, 10 + h], 22, fill=(255, 255, 255, 235), outline=col + (255,), width=12)
    d.text((10 + w / 2, 10 + h / 2), txt, font=f, fill=col, anchor='mm')
    big_ = im.rotate(rot, Image.BICUBIC, expand=True).resize((int(im.width * sc), int(im.height * sc)), Image.BICUBIC) if True else im
    big_ = big_.rotate(0); big_.putalpha(big_.getchannel('A').point(lambda q: int(q * a)))
    img.alpha_composite(big_, (int(cx - big_.width / 2), int(cy - big_.height / 2)))
def vec(img, fn, glow=True):
    """draw with cairo onto a layer (fn(ctx)); optional soft glow under it"""
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(sf); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); fn(c)
    a = np.ndarray((H, W, 4), np.uint8, sf.get_data()); lay = Image.fromarray(a[:, :, [2, 1, 0, 3]].copy(), 'RGBA')
    if glow: img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(14)))
    img.alpha_composite(lay)
def label(img, txt, tip, at, t, t0, t1, size=44):
    """small pill at `at` with a white leader line to `tip` (screen coords)"""
    if not (t0 <= t < t1): return
    k = eout((t - t0) / 0.3); a = clamp((t1 - t) / 0.2)
    def fn(c):
        x0, y0 = at; x1, y1 = x0 + (tip[0] - x0) * k, y0 + (tip[1] - y0) * k
        c.set_source_rgba(0, 0, 0, 0.8 * a); c.set_line_width(10); c.move_to(x0, y0); c.line_to(x1, y1); c.stroke()
        c.set_source_rgba(1, 1, 1, a); c.set_line_width(5); c.move_to(x0, y0); c.line_to(x1, y1); c.stroke()
        if k > 0.95:
            c.arc(tip[0], tip[1], 11, 0, 6.3); c.set_source_rgba(1, 0.84, 0, a); c.fill_preserve(); c.set_source_rgba(0, 0, 0, a); c.set_line_width(3); c.stroke()
    vec(img, fn, glow=False); pill(img, at[0], at[1], txt, a=a, sc=pop(t, t0), size=size, accent=None)
def ring(c, x, y, rx, ry, k, col=(1, 0.84, 0), lw=9):
    if k <= 0: return
    c.save(); c.translate(x, y); c.scale(rx, ry); c.new_path(); a0 = -2.2; c.arc(0, 0, 1, a0, a0 + 2 * math.pi * 1.05 * k); c.restore()
    c.set_source_rgba(0, 0, 0, 0.7); c.set_line_width(lw + 6); c.stroke_preserve(); c.set_source_rgba(*col, 1); c.set_line_width(lw); c.stroke()
def arrow(c, pts, k, col=(1, 0.84, 0), lw=16):
    """thick arrow drawn along a polyline (k 0..1)"""
    if k <= 0: return
    seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]; L = sum(seg) * k; path = [pts[0]]
    for (a, b), s in zip(zip(pts, pts[1:]), seg):
        if L <= 0: break
        u = min(1, L / max(s, 1e-6)); path.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)); L -= s
    (xa, ya), (xb, yb) = path[-2], path[-1]; ang = math.atan2(yb - ya, xb - xa); hl = lw * 2.4
    for wdt, col_ in ((lw + 8, (0, 0, 0, 0.75)), (lw, col + (1,))):
        c.new_path(); c.move_to(*path[0]); [c.line_to(*p) for p in path[1:]]; c.set_source_rgba(*col_); c.set_line_width(wdt); c.stroke()
        c.new_path(); c.move_to(xb + math.cos(ang) * hl * 0.6, yb + math.sin(ang) * hl * 0.6)
        c.line_to(xb + math.cos(ang + 2.5) * hl, yb + math.sin(ang + 2.5) * hl); c.line_to(xb + math.cos(ang - 2.5) * hl, yb + math.sin(ang - 2.5) * hl); c.close_path()
        c.set_source_rgba(*col_); c.fill_preserve(); c.set_line_width(wdt - lw + 2); c.stroke()
def counter(img, t, t0, t1, v0, v1, fmt, cx, cy, size=120, sub=None):
    if not (t0 <= t < t1): return
    v = v0 + (v1 - v0) * eout((t - t0) / 1.4); a = clamp((t1 - t) / 0.25)
    big(img, fmt(v), cx, cy, size, a=a, sc=pop(t, t0), col=(255, 214, 0))
    if sub: big(img, sub, cx, cy + size * 0.85, int(size * 0.42), a=a, sc=pop(t, t0 + 0.1))
# ---------------- captions: 1-3 words, white with the spoken word in yellow, fixed safe-zone line ----------------
GROUPS, cur = [], []
for w in WORDS:
    cur.append(w)
    if len(cur) == 3 or w['w'][-1] in '.?:!,': GROUPS.append(cur); cur = []
if cur: GROUPS.append(cur)
CAPY = 1330
def subtitle(img, t):
    CAPY = 1315 if S[4][1] <= t < TIMES[5] else 1330
    for g in GROUPS:
        if g[0]['s'] - 0.05 <= t < g[-1]['e'] + 0.15:
            f = F('ExtraBold', 70); ws = [x['w'].rstrip('.,') if x['w'].endswith((',',)) else x['w'] for x in g]; d = ImageDraw.Draw(img); sp = d.textlength(' ', font=f)
            wl = [d.textlength(w, font=f) for w in ws]; x = W / 2 - (sum(wl) + sp * (len(ws) - 1)) / 2
            sc = 0.9 + 0.1 * eout((t - g[0]['s'] + 0.05) / 0.12)
            for w, wd, wo in zip(ws, wl, g):
                on = wo['s'] - 0.02 <= t < wo['e'] + 0.05
                d.text((x, CAPY), w, font=f, fill=(255, 214, 0) if on else (255, 255, 255), anchor='lm', stroke_width=9, stroke_fill=(0, 0, 0)); x += wd + sp
            return
# ---------------- frame ----------------
VIG = None
def vignette():
    global VIG
    if VIG is None:
        y, x = np.mgrid[0:H, 0:W]; r = np.hypot((x - W / 2) / (W * 0.62), (y - H / 2) / (H * 0.62))
        VIG = Image.fromarray((np.clip((r - 0.75) * 1.1, 0, 0.38) * 255).astype(np.uint8)); VIG = Image.merge('RGBA', [Image.new('L', (W, H), 0)] * 3 + [VIG])
    return VIG
def frame(t):
    k = max(j for j, s in enumerate(S) if s[1] <= t + 1e-6)
    img = plate(k, t); d0 = 0.22
    if k > 0 and t - S[k][1] < d0:                                  # quick dissolve from the previous shot
        prev = plate(k - 1, t); a = ease((t - S[k][1]) / d0); img = Image.blend(prev, img, a)
    img.alpha_composite(vignette())
    i = S[k][0]
    # --- per shot graphics ---
    if k == 0:
        if t < 0.55: big(img, 'STOP.', W / 2, 330, 170, a=clamp((0.55 - t) / 0.15), sc=pop(t, 0.0, 0.2))
        head(img, t, 'YOUR FRONT DOOR', 0.6, TIMES[1])
    if k == 1:
        head(img, t, '5 TINY PINS', T('pins', 1), TIMES[2])
        vec(img, lambda c: ring(c, *M(1, t, 752, 780), 120, 175, eout((t - T('pins', 1)) / 0.5)))
    if k == 2:
        head(img, t, 'THE HILLS', T('hills'), TIMES[3])
        x0, y0 = M(2, t, 450, 915); x1, y1 = M(2, t, 840, 915)
        vec(img, lambda c: ring(c, (x0 + x1) / 2, y0, (x1 - x0) / 2 + 40, 95, eout((t - T('hills')) / 0.5)))
    if k == 3:
        for j, px in enumerate([372, 448, 524, 600, 676]):
            t0 = T('five', 2) + 0.12 * j; x, y = M(3, t, px, 300)
            if t >= t0:
                def fn(c, x=x, y=y, sc=pop(t, t0)):
                    c.arc(x, y, 34 * sc, 0, 6.3); c.set_source_rgb(1, 0.84, 0); c.fill_preserve(); c.set_source_rgb(0, 0, 0); c.set_line_width(4); c.stroke()
                vec(img, fn, glow=False); big(img, str(j + 1), x, y - 2, 44, sc=pop(t, t0), col=(12, 12, 14), sw=0)
    if k == 4:
        label(img, 'GOLD PIN', M(4, t, 395, 1420), (215, 1470), t, T('gold'), TIMES[5])
        label(img, 'SILVER PIN', M(4, t, 590, 900), (860, 880), t, T('silver'), TIMES[5])
        label(img, 'SPRING', M(4, t, 430, 380), (210, 400), t, T('spring'), TIMES[5])
    if k == 5:
        head(img, t, 'NO KEY', T('With'), T('The', 2) - 0.1, bg=(255, 255, 255))
        head(img, t, 'JAMMED', T('jammed') - 0.05, TIMES[6], bg=(225, 30, 40), fg=(255, 255, 255), accent=None)
    if k == 6:
        a = clamp((t - S[6][1]) / 0.25)
        dark = Image.new('RGBA', (W, H), (0, 0, 0, int(120 * a))); img.alpha_composite(dark)
        big(img, 'ANY KEY', W / 2, 700, 150, sc=pop(t, S[6][1] + 0.1)); big(img, 'WORKS?', W / 2, 870, 150, sc=pop(t, T('push') - 0.1), col=(255, 214, 0))
    if k == 7:
        stamp(img, 'WRONG', W / 2, 330, t, T('Wrong'), T('One') + 0.5)
        head(img, t, 'TOO HIGH', T('high') - 0.1, T('or', 1) - 0.05, y=310)
        head(img, t, 'TOO LOW', T('low') - 0.1, T('and', 2) - 0.02, y=310)
        head(img, t, 'NOTHING TURNS', T('nothing') - 0.05, TIMES[8], y=310, bg=(225, 30, 40), fg=(255, 255, 255), accent=None)
        rx, ry = M(7, t, 600, 760); pu = 0.5 + 0.5 * math.sin(t * 9)
        vec(img, lambda c: ring(c, rx, ry, 95 + 10 * pu, 150 + 10 * pu, eout((t - T('Wrong')) / 0.4), col=(1, 0.2, 0.2)))
        if t >= T('high') - 0.1 and t < T('or', 1): vec(img, lambda c: arrow(c, [(rx + 150, ry + 60), (rx + 150, ry - 120)], eout((t - T('high') + 0.1) / 0.3)))
        if t >= T('low') - 0.1 and t < T('and', 2): vec(img, lambda c: arrow(c, [(rx + 150, ry - 120), (rx + 150, ry + 60)], eout((t - T('low') + 0.1) / 0.3)))
    if k == 8:
        head(img, t, 'THE RIGHT KEY', T('right', 3) - 0.1, T('perfect') - 0.1)
        head(img, t, 'ONE PERFECT LINE', T('perfect') - 0.1, TIMES[9])
        t0 = T('lifts'); xa, ya = M(8, t, 330, 668); xb, yb = M(8, t, 770, 668)
        if t >= t0:
            u = eout((t - t0) / 0.9); fl = 0.75 + 0.25 * math.sin(t * 8)
            def fn(c):
                c.set_source_rgba(1, 0.92, 0.35, fl); c.set_line_width(12); c.move_to(xa, ya); c.line_to(xa + (xb - xa) * u, yb); c.stroke()
            vec(img, fn)
    if k == 9:
        head(img, t, 'THE CORE SPINS', S[9][1], T('pulls') - 0.1)
        head(img, t, 'BOLT PULLS BACK', T('pulls') - 0.1, TIMES[10])
        cx, cy = M(9, t, 330, 790); s, _, _ = view(9, t); sp = (t - S[9][1]) * 3.2
        def fn(c):
            for j in range(2):
                a0 = sp + j * math.pi; c.new_path(); c.save(); c.translate(cx, cy); c.scale(1, 1.6); c.arc(0, 0, 95 * s / 1.3, a0, a0 + 1.9); c.restore()
                c.set_source_rgba(0.3, 0.85, 1, 0.95); c.set_line_width(10); c.stroke()
        vec(img, fn)
        if t >= T('pulls'):
            bx, by = M(9, t, 860, 840); vec(img, lambda c: arrow(c, [(bx - 60, by + 150), (bx + 70, by + 150)], eout((t - T('pulls')) / 0.4), col=(0.3, 0.85, 1)))
    if k == 10:
        if t < T('This') : stamp(img, 'PLOT TWIST', W / 2, 330, t, S[10][1], T('This'), col=(20, 20, 24), size=100, rot=-5)
        counter(img, t, T('thousands') - 0.1, TIMES[11], 0, 4000, lambda v: f'{int(round(v, -1)):,}', W / 2, 330, size=130, sub='YEARS AGO')
        head(img, t, 'ANCIENT EGYPT', T('Ancient'), T('wood') - 0.1, y=560)
        head(img, t, 'MADE OF WOOD', T('wood') - 0.1, TIMES[11], y=560)
    if k == 11:
        head(img, t, 'THE 1800s', S[11][1], TIMES[12])
        head(img, t, 'POCKET SIZE', T('pocket') - 0.1, TIMES[12], y=420, bg=(255, 255, 255))
    if k == 12:
        head(img, t, 'TODAY', S[12][1], T('about') - 0.1)
        t0 = T('about') - 0.1
        if t >= t0:
            v = min(60, (t - t0) / 1.2 * 60); big(img, f'0:{int(v):02d}', W / 2, 330, 140, sc=pop(t, t0), col=(255, 214, 0))
    if k == 13:
        head(img, t, 'WELCOME HOME', T('let') - 0.1, END)
        if T('five', 3) <= t < T('let') - 0.1: big(img, '5 TINY PINS', W / 2, 330, 110, sc=pop(t, T('five', 3)), col=(255, 214, 0))
    if t > END - 0.5: img.alpha_composite(Image.new('RGBA', (W, H), (0, 0, 0, int(255 * clamp((t - END + 0.5) / 0.5)))))
    subtitle(img, t)
    return img.convert('RGB')
if __name__ == '__main__':
    if sys.argv[1] == 'stills':
        for tt in sys.argv[2:]: frame(float(tt)).save(f'{R}/stills/s_{float(tt):05.2f}.jpg', quality=92)
        sys.exit()
    out = sys.argv[1]; t0, t1 = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (0, END); t1 = min(t1, END)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    for n in range(int(round(t0 * FPS)), int(round(t1 * FPS))): p.stdin.write(frame(n / FPS).tobytes())
    p.stdin.close(); p.wait()
