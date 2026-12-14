"""Lock & key reel: 12 AI stills (by the user) animated with push-ins, pans, glows, labels and captions.
usage: python3 edit.py OUT.mp4 [t0 t1]  |  python3 edit.py stills t1 t2 ..."""
import sys, os, json, math, re, subprocess
import numpy as np, cairo, cv2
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
import anim as A
IW, IH, UP = A.IW, A.IH, A.UP
# ---------------- shot list: photo, start, zoom, centre (u,v), parallax from->to, focus depth, dolly from->to ----------------
def sh(i, t0, z, c, p0, p1, f=0.6, d0=0.0, d1=0.12): return dict(i=i, t0=t0, z=z, c=c, p0=p0, p1=p1, f=f, d0=d0, d1=d1)
S = [
    sh(1, 0.00, 1.12, (500, 760), (-34, 6), (30, -6), 0.75, 0.0, 0.14),
    sh(2, T('five'), 1.10, (580, 800), (26, 0), (-26, 0), 0.75, 0.0, 0.12),
    sh(3, T('Look'), 1.18, (500, 860), (-46, -14), (46, 10), 0.55, 0.0, 0.16),
    sh(4, T('Inside'), 1.06, (480, 800), (-40, -8), (40, 8), 0.75, 0.0, 0.10),
    sh(6, T('A', 1), 1.00, (470, 836), (-18, 0), (18, 0), 0.9, 0.0, 0.06),
    sh(4, T('With'), 1.32, (525, 760), (30, 4), (-30, -4), 0.75, 0.04, 0.12),
    sh(2, T('So', 1), 1.22, (650, 790), (-14, 0), (14, 0), 0.75, 0.0, 0.06),
    sh(7, T('Wrong'), 1.06, (520, 780), (-34, 0), (34, 0), 0.7, 0.0, 0.10),
    sh(5, T('But'), 1.05, (520, 770), (34, -8), (-34, 8), 0.7, 0.0, 0.10),
    sh(8, T('Now'), 1.05, (470, 830), (-30, 0), (30, 0), 0.75, 0.0, 0.10),
    sh(9, T("Here's"), 1.05, (480, 836), (-50, -10), (50, 10), 0.75, 0.0, 0.14),
    sh(10, T('In', 2), 1.32, (520, 1080), (-44, 0), (44, 0), 0.6, 0.0, 0.16),
    sh(11, T('Today'), 1.08, (520, 780), (-30, 0), (30, 0), 0.7, 0.0, 0.10),
    sh(12, T('So', 2), 1.05, (480, 836), (30, 0), (-30, 0), 0.7, 0.0, 0.12),
]
for k, s_ in enumerate(S): s_['k'] = k
TIMES = [s['t0'] for s in S] + [END]
def view(k, t):
    s_ = S[k]; t0, t1 = s_['t0'], TIMES[k + 1]; p = A.ease((t - t0 + 0.25) / (t1 - t0 + 0.5))
    px = s_['p0'][0] + (s_['p1'][0] - s_['p0'][0]) * p; py = s_['p0'][1] + (s_['p1'][1] - s_['p0'][1]) * p
    mx = max(abs(s_['p0'][0]), abs(s_['p1'][0])) * 0.8 + 18; my = max(abs(s_['p0'][1]), abs(s_['p1'][1])) * 0.8 + 18
    s = max(s_['z'] * W / IW, (W / 2) / (IW / 2 - mx), (H / 2) / (IH / 2 - my))           # keep the moving camera inside the photo
    u = clamp(s_['c'][0], W / 2 / s + mx, IW - W / 2 / s - mx); v = clamp(s_['c'][1], H / 2 / s + my, IH - H / 2 / s - my)
    return s, u, v, px, py, s_['f'], s_['d0'] + (s_['d1'] - s_['d0']) * p
def M(k, t, x, y):
    s, u, v, px, py, f, dl = view(k, t); return A.project(A.photo(S[k]['i'])[1], s, u, v, px, py, f, dl, W, H, x, y)
# ---------------- per-shot motion inside the photos ----------------
P4C, P5C, P7C = [365, 445, 525, 605, 683], [391, 470, 550, 627, 708], [351, 429, 511, 586, 666, 744]
def source(k, t):
    s_ = S[k]; i = s_['i']; lt = t - s_['t0']; img, dep = A.photo(i)
    if k == 0:      # hand brings the key toward the lock
        m = A.clean(~A.sky(A.orig(1)) & A.box(0, 0, 570, IH)); u = A.ease(lt / 2.4)
        return A.move_layer(1, m, 'p1hand', A.rot(330, 900, -4 + 5 * u, tx=-26 + 50 * u, ty=22 - 34 * u))
    if k in (1, 6):  # key slides into the keyhole
        o = A.orig(2).astype(np.int16); goldk = (o[..., 1] > 0.66 * o[..., 0]) & (o[..., 0] > 110)
        m = A.clean((~A.sky(A.orig(2)) & A.box(0, 0, 582, IH)) | (goldk & A.box(560, 648, 742, 874)))
        u = A.ease(lt / 1.2) if k == 1 else 1.0
        return A.move_layer(2, m, 'p2key', A.rot(0, 0, 0, tx=-30 * (1 - u), ty=3 * (1 - u)), telea=A.box(575, 600, 800, 900))
    if k == 3 or k == 5:   # pins bob in their chambers, springs breathe
        jam = T('jammed')
        dys = [16 * math.sin(lt * 5.5 + j * 1.3) for j in range(5)]
        if k == 5 and t > jam: dys = [d + 9 * math.sin(t * 38 + j) * clamp((t - jam) / 0.1) * clamp((jam + 0.9 - t) / 0.2) for j, d in enumerate(dys)]
        return A.columns(img, dep, P4C, 440, 470, 822, 1110, dys)
    if k == 4:      # gold pin flies up, silver pin drops in, spring drops and bounces
        o = A.orig(6); ns = ~A.sky(o)
        mg, ms, mp = A.clean(ns & A.box(300, 1165, 660, IH)), A.clean(ns & A.box(300, 660, 660, 1162)), A.clean(ns & A.box(300, 0, 660, 658))
        bg = A.plate_bg(6, mg | ms | mp, 'p6all'); d0 = np.full_like(dep, float(dep.min()))
        tg, ts, tp = T('gold') - 0.35, T('silver') - 0.35, T('spring') - 0.35
        yg = 900 * (1 - A.back((t - tg) / 0.55)); ys = -1100 * (1 - A.back((t - ts) / 0.55)); yp = -1100 * (1 - A.back((t - tp) / 0.5))
        bounce = 1 + 0.12 * math.sin((t - tp - 0.5) * 18) * math.exp(-max(0, t - tp - 0.5) * 5) if t > tp + 0.5 else 1
        im, d = A.move_layer(6, mg, 'p6g', A.rot(0, 0, 0, tx=0, ty=yg), base=bg, dbase=d0)
        im, d = A.move_layer(6, ms, 'p6s', A.rot(0, 0, 0, ty=ys), base=im, dbase=d)
        im, d = A.move_layer(6, mp, 'p6p', A.rot(478, 650, 0, sy=bounce, ty=yp), base=im, dbase=d)
        return im, d
    if k == 7:      # wrong key: pins jump to wrong heights, stack wiggles
        dys = [10 * math.sin(lt * 31 + j * 2.1) * clamp(1 - abs(lt - 1.4) / 1.4) for j in range(6)]
        return A.columns(img, dep, P7C, 440, 598, 915, 945, dys, hw=30)
    if k == 8:      # right key: pins start at uneven heights and rise into one line
        st = [46, -34, 60, -22, 38]; t0, t1 = T('lifts'), T('line') - 0.1
        dys = [o * (1 - A.back((t - (t0 + j * (t1 - t0) / 6)) / 0.45)) + (3 * math.sin(lt * 25 + j) if t < t0 else 0) for j, o in enumerate(st)]
        return A.columns(img, dep, P5C, 480, 505, 800, 1080, dys)
    if k == 9:      # key turns (bow foreshortens) and the bolt pulls back
        o = A.orig(8); mb = A.clean(~A.sky(o) & A.box(0, 470, 178, 940)); mt = A.clean(~A.sky(o) & A.box(880, 668, IW, 908))
        th = 78 * A.ease((t - T('Now')) / 1.6); bgk = A.plate_bg(8, mb | mt, 'p8both', telea=A.box(120, 470, IW, 940))
        im, d = A.move_layer(8, mb, 'p8bow', A.rot(90, 705, 0, sy=math.cos(math.radians(th))), base=bgk)
        return A.move_layer(8, mt, 'p8bolt', A.rot(0, 0, 0, tx=-30 * A.ease((t - T('pulls')) / 0.5)), base=im.astype(np.uint8), dbase=d)
    if k == 11:     # lamp flame flickers, warm light breathes
        g = 1 + 0.18 * math.sin(t * 13) + 0.1 * math.sin(t * 29 + 1)
        if 'flame' not in A._C:
            yy, xx = np.mgrid[0:IH * UP, 0:IW * UP]; A._C['flame'] = np.exp(-(((xx / UP - 152) / 70) ** 2 + ((yy / UP - 235) / 95) ** 2)).astype(np.float32)[..., None]
        return np.clip(img * (1 + (g - 1) * A._C['flame'] * 1.4), 0, 255), dep
    if k == 12:     # cutter spins (flutes travel), machine hums
        if 'cut' not in A._C:
            A._C['cut'] = cv2.GaussianBlur(A.up(A.box(568, 600, 790, 800)), (0, 0), 6)
        H_, W_ = img.shape[:2]; per = 46; sh_ = (t * 260) % per
        mx = np.tile(np.arange(W_, dtype=np.float32), (H_, 1)); my = np.tile(np.arange(H_, dtype=np.float32)[:, None], (1, W_)) + sh_ * UP * A._C['cut']
        jx = 1.2 * math.sin(t * 90); return cv2.remap(img.astype(np.float32), mx + jx, my, cv2.INTER_CUBIC), dep
    return img, dep
def plate(k, t):
    img, dep = source(k, t); s, u, v, px, py, f, dl = view(k, t)
    if k in (5, 9) and False: pass
    out, _ = A.camera(img, dep, s, u, v, px, py, f, dl, W, H)
    return Image.fromarray(out).convert('RGBA')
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
    CAPY = 1315 if S[4]['t0'] <= t < TIMES[5] else 1330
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
    k = max(j for j, s in enumerate(S) if s['t0'] <= t + 1e-6)
    img = plate(k, t); d0 = 0.22
    if k > 0 and t - S[k]['t0'] < d0:                                  # quick dissolve from the previous shot
        prev = plate(k - 1, t); a = ease((t - S[k]['t0']) / d0); img = Image.blend(prev, img, a)
    img.alpha_composite(vignette())
    i = S[k]['i']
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
        for j, px in enumerate(P4C):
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
        a = clamp((t - S[6]['t0']) / 0.25)
        dark = Image.new('RGBA', (W, H), (0, 0, 0, int(120 * a))); img.alpha_composite(dark)
        big(img, 'ANY KEY', W / 2, 700, 150, sc=pop(t, S[6]['t0'] + 0.1)); big(img, 'WORKS?', W / 2, 870, 150, sc=pop(t, T('push') - 0.1), col=(255, 214, 0))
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
        head(img, t, 'THE CORE SPINS', S[9]['t0'], T('pulls') - 0.1)
        head(img, t, 'BOLT PULLS BACK', T('pulls') - 0.1, TIMES[10])
        cx, cy = M(9, t, 330, 790); s = view(9, t)[0] / (W / IW); sp = (t - S[9]['t0']) * 3.2
        def fn(c):
            for j in range(2):
                a0 = sp + j * math.pi; c.new_path(); c.save(); c.translate(cx, cy); c.scale(1, 1.6); c.arc(0, 0, 95 * s / 1.3, a0, a0 + 1.9); c.restore()
                c.set_source_rgba(0.3, 0.85, 1, 0.95); c.set_line_width(10); c.stroke()
        vec(img, fn)
        if t >= T('pulls'):
            bx, by = M(9, t, 860, 840); vec(img, lambda c: arrow(c, [(bx - 60, by + 150), (bx + 70, by + 150)], eout((t - T('pulls')) / 0.4), col=(0.3, 0.85, 1)))
    if k == 10:
        if t < T('This') : stamp(img, 'PLOT TWIST', W / 2, 330, t, S[10]['t0'], T('This'), col=(20, 20, 24), size=100, rot=-5)
        counter(img, t, T('thousands') - 0.1, TIMES[11], 0, 4000, lambda v: f'{int(round(v, -1)):,}', W / 2, 330, size=130, sub='YEARS AGO')
        head(img, t, 'ANCIENT EGYPT', T('Ancient'), T('wood') - 0.1, y=560)
        head(img, t, 'MADE OF WOOD', T('wood') - 0.1, TIMES[11], y=560)
    if k == 11:
        head(img, t, 'THE 1800s', S[11]['t0'], TIMES[12])
        head(img, t, 'POCKET SIZE', T('pocket') - 0.1, TIMES[12], y=420, bg=(255, 255, 255))
    if k == 12:
        head(img, t, 'TODAY', S[12]['t0'], T('about') - 0.1)
        t0 = T('about') - 0.1
        if t >= t0:
            v = min(60, (t - t0) / 1.2 * 60); big(img, f'0:{int(v):02d}', W / 2, 330, 140, sc=pop(t, t0), col=(255, 214, 0))
    if k == 13:
        head(img, t, 'WELCOME HOME', T('let') - 0.1, END)
        if T('five', 3) <= t < T('let') - 0.1: big(img, '5 TINY PINS', W / 2, 330, 110, sc=pop(t, T('five', 3)), col=(255, 214, 0))
    if k == 2:      # light glint sweeps along the key
        lt = t - S[2]['t0']; gx = -300 + 1700 * ((lt * 0.55) % 1.0)
        def fn(c):
            g = cairo.LinearGradient(gx - 140, 0, gx + 140, 0); g.add_color_stop_rgba(0, 1, 1, 1, 0); g.add_color_stop_rgba(0.5, 1, 0.97, 0.85, 0.32); g.add_color_stop_rgba(1, 1, 1, 1, 0)
            c.save(); c.translate(gx, 960); c.rotate(0.35); c.translate(-gx, -960); c.rectangle(gx - 140, -400, 280, 2800); c.set_source(g); c.fill(); c.restore()
        vec(img, fn, glow=False)
    if k == 12:     # gold shavings fly off the cutter
        lt = t - S[12]['t0']; ox, oy = M(12, t, 735, 785)
        pts = A.flakes(7, lt, (ox, oy), spread=(-2.9, -0.3), speed=1100, grav=1800, life=0.8, rate=90)
        pts += A.flakes(11, lt, (ox, oy), spread=(-0.5, 0.4), speed=900, grav=1800, life=0.7, rate=50)
        def fn(c):
            for x, y, r, a, ang in pts:
                c.save(); c.translate(x, y); c.rotate(ang); c.scale(1, 0.45); c.arc(0, 0, r, 0, 6.3); c.restore()
                c.set_source_rgba(1, 0.82, 0.35, a); c.fill()
        vec(img, fn, glow=True)
    if k in (10, 11, 13):   # warm dust motes in the light
        lt = t - S[k]['t0']; pts = A.dust(k, lt, 46)
        def fn(c):
            for x, y, r, a in pts: c.arc(x, y, r, 0, 6.3); c.set_source_rgba(1, 0.93, 0.75, a * 0.8); c.fill()
        vec(img, fn, glow=True)
    if k == 13:     # sunlight grows as the door opens
        a = 0.25 * A.ease((t - S[13]['t0']) / 2.5) * (0.85 + 0.15 * math.sin(t * 3))
        g = Image.new('RGBA', (W, H), (0, 0, 0, 0)); yy, xx = np.mgrid[0:H:4, 0:W:4]
        m = np.exp(-(((xx - 980) / 520.0) ** 2 + ((yy - 300) / 620.0) ** 2)) * 255 * a
        g = Image.fromarray(np.dstack([np.full_like(m, 255), np.full_like(m, 236), np.full_like(m, 190), m]).astype(np.uint8)).resize((W, H), Image.BILINEAR)
        img.alpha_composite(g)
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
