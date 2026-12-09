# ======================= Nancy Grace Roman reel =======================
META['roman'] = (760, 720, 12.5, 1.8, 0, 20, 72)
PIC = f'{R}/pics'
ACC_R, ACC_B, ACC_G, ACC_Y, ACC_K, ACC_P = (220, 40, 50), (40, 90, 200), (40, 160, 70), (240, 170, 0), (110, 110, 120), (230, 60, 150)
DC, CAPITOL, PAD39A = (-77.03, 38.9), (-77.009, 38.8899), (-80.6041, 28.6083)
# ---------------- backgrounds ----------------
def _stars():
    rng = np.random.RandomState(7); w, h = 1300, 2300
    y = np.linspace(0, 1, h)[:, None, None]; base = (np.array([10, 14, 34]) * (1 - y) + np.array([3, 4, 12]) * y) * np.ones((1, w, 1))
    a = base.astype(np.float32)
    for n, r, b in ((2600, 1, 150), (500, 2, 220), (90, 3, 255)):
        xs, ys = rng.randint(0, w, n), rng.randint(0, h, n); br = rng.uniform(0.4, 1.0, n) * b
        tint = rng.uniform(0.85, 1.0, (n, 3)); tint[:, 2] = 1.0
        for x, yy, v, tt in zip(xs, ys, br, tint):
            a[max(0, yy - r // 2): yy + (r + 1) // 2, max(0, x - r // 2): x + (r + 1) // 2] = v * tt
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
    return im
STARS = [None]
def space_bg(t):
    if STARS[0] is None: STARS[0] = _stars()
    ox, oy = 110 + 60 * math.sin(t * 0.05), 190 + (t * 3.0) % 180
    return STARS[0].crop((int(ox), int(oy), int(ox) + W, int(oy) + H)).convert('RGBA')
# ---------------- photos ----------------
PICS = {}
def _src(name, maxw):
    k = (name, maxw)
    if k not in PICS:
        im = Image.open(f'{PIC}/{name}.jpg').convert('RGB'); s = min(1.0, maxw / im.width); PICS[k] = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
    return PICS[k]
def kb_crop(src, bw, bh, z, fx=0.5, fy=0.5):
    """Ken Burns: crop a (bw:bh) window zoomed by z around focus (fx, fy) and resize to bw x bh"""
    sw, sh = src.size; ar = bw / bh
    cw, ch = (sw, sw / ar) if sw / sh < ar else (sh * ar, sh)
    cw, ch = cw / z, ch / z; cx = min(max(fx * sw, cw / 2), sw - cw / 2); cy = min(max(fy * sh, ch / 2), sh - ch / 2)
    return src.resize((bw, bh), Image.BILINEAR, box=(cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2))
SHADOW = {}
def photo(img, name, cx, cy, wmax, hmax, t, t0, t1, z0=1.0, z1=1.08, fx=0.5, fy=0.5, gray=0.0, dim=0.0, border=12):
    """framed photo that slides up into place, slowly zooms (Ken Burns), and fades out. Returns its screen rect."""
    a = clamp((t - t0) / 0.45) * clamp((t1 - t) / 0.35)
    if a <= 0.01: return None
    src = _src(name, 2200); ar = src.width / src.height
    w, h = (wmax, wmax / ar) if wmax / ar <= hmax else (hmax * ar, hmax); w, h = int(w), int(h)
    z = z0 + (z1 - z0) * clamp((t - t0) / max(0.1, t1 - t0))
    p = kb_crop(src, w, h, z, fx, fy)
    if gray > 0: p = Image.blend(p, p.convert('L').convert('RGB'), clamp(gray))
    if dim > 0: p = Image.blend(p, Image.new('RGB', p.size, (8, 10, 20)), clamp(dim) * 0.7)
    fr = Image.new('RGBA', (w + 2 * border, h + 2 * border), (250, 248, 242, 255)); fr.paste(p, (border, border))
    if (w, h) not in SHADOW:
        sh = Image.new('RGBA', (w + 2 * border + 80, h + 2 * border + 80), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([40, 52, w + 2 * border + 40, h + 2 * border + 52], 10, fill=(0, 0, 0, 150))
        SHADOW[(w, h)] = sh.filter(ImageFilter.GaussianBlur(16))
    e = eout(clamp((t - t0) / 0.45)); yy = cy + (1 - e) * 70; sc = 0.94 + 0.06 * e
    if not DRY[0]:
        sh = SHADOW[(w, h)]; s2 = sh.resize((int(sh.width * sc), int(sh.height * sc)))
        s2.putalpha(s2.getchannel('A').point(lambda v: int(v * a))); img.alpha_composite(s2, (int(cx - s2.width / 2), int(yy - s2.height / 2)))
        f2 = fr.resize((int(fr.width * sc), int(fr.height * sc)), Image.BILINEAR)
        if a < 1: f2.putalpha(f2.getchannel('A').point(lambda v: int(v * a)))
        img.alpha_composite(f2, (int(cx - f2.width / 2), int(yy - f2.height / 2)))
    OCC.append((cx, yy, (w + 2 * border) * sc, (h + 2 * border) * sc))
    return (cx - w / 2, yy - h / 2, w, h)
def fullphoto(img, name, t, t0, t1, z0=1.0, z1=1.15, fx=0.5, fy=0.5, fx1=None, fy1=None, dim=0.0, fin=0.4, fout=0.4):
    a = clamp((t - t0) / fin) * clamp((t1 - t) / fout)
    if a <= 0.01 or DRY[0]: return
    u = clamp((t - t0) / max(0.1, t1 - t0)); u2 = ease(u)
    fxx = fx + ((fx1 if fx1 is not None else fx) - fx) * u2; fyy = fy + ((fy1 if fy1 is not None else fy) - fy) * u2
    p = kb_crop(_src(name, 3000), W, H, z0 + (z1 - z0) * u, fxx, fyy).convert('RGBA')
    if dim > 0: p = Image.blend(p, Image.new('RGBA', p.size, (5, 6, 14, 255)), dim)
    if a < 1: p.putalpha(int(255 * a))
    img.alpha_composite(p)
# ---------------- cards ----------------
def _font(kind, size): return F(kind, size)
def textcard(lines, w=None, pad=46, bg=(250, 246, 234), ink=(20, 20, 26), radius=26, outline=(25, 25, 30), bar=None):
    """lines = [(text, font_kind, size, colour)]"""
    d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4))); fs = [(tx, F(k, s), s, c) for tx, k, s, c in lines]
    tw = max(d0.textlength(tx, font=f) for tx, f, s, c in fs); w = int(w or tw + 2 * pad); h = int(sum(s * 1.25 for _, _, s, _ in fs) + 2 * pad - 10)
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius, fill=bg + (255,), outline=outline + (255,), width=5)
    if bar: d.rounded_rectangle([0, 0, w - 1, 20], 10, fill=bar + (255,))
    y = pad - 5
    for tx, f, s, c in fs:
        d.text((w / 2, y + s * 0.62), tx, font=f, fill=c, anchor='mm'); y += s * 1.25
    return TO.sticker(im, ow=3)
def showcard(img, key, mk, cx, cy, t, t0, t1, sc=1.0):
    a = clamp((t1 - t) / 0.3)
    if t < t0 or a <= 0: return
    im = art(key, mk); paste(img, im, cx, cy, pop(t, t0) * sc * (0.85 + 0.15 * a))
def tile(text, col, w=330, h=210, size=74, ink=(255, 255, 255), sub=None):
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w - 1, h - 1], 26, fill=col + (255,), outline=(255, 255, 255, 255), width=6)
    d.text((w / 2, h / 2 - (18 if sub else 0)), text, font=F('ExtraBold', size), fill=ink, anchor='mm')
    if sub: d.text((w / 2, h - 40), sub, font=F('Bold', 30), fill=ink, anchor='mm')
    return TO.sticker(im, ow=3)
def stamp2(img, lines, cx, cy, k, rot=-9, col=(220, 35, 45), size=86):
    if k <= 0: return
    def mk():
        f = F('ExtraBold', size); d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4))); w = int(max(d0.textlength(l, font=f) for l in lines)) + 90; h = int(len(lines) * size * 1.15 + 70)
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([8, 8, w - 8, h - 8], 20, fill=(255, 255, 255, 215), outline=col + (255,), width=12)
        for i, l in enumerate(lines): d.text((w / 2, 35 + size * 0.6 + i * size * 1.15), l, font=f, fill=col + (255,), anchor='mm')
        return im.rotate(rot, expand=True, resample=Image.BICUBIC)
    im = art(('stamp',) + tuple(lines) + (col,), mk); s_ = 1.5 - 0.5 * back(k) if k < 1 else 1.0; paste(img, im, cx, cy, s_)
def counter_card(img, key, label, value, cx, cy, sc, col=(255, 214, 0), vsize=120, w=880):
    if sc <= 0.02: return
    im = Image.new('RGBA', (w, int(vsize * 1.25 + 120)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, im.width - 1, im.height - 1], 28, fill=(12, 14, 28, 235), outline=(255, 255, 255, 255), width=5)
    d.text((w / 2, 62), label, font=F('Bold', 44), fill=(230, 232, 240), anchor='mm')
    d.text((w / 2, 100 + vsize * 0.62), value, font=F('ExtraBold', vsize), fill=col, anchor='mm')
    paste(img, im, cx, cy, sc)
def sparkle(c, x, y, r, k, col=(1, 0.88, 0.35)):
    if k <= 0: return
    r = r * back(k); c.new_path()
    for i in range(8):
        ang = i * math.pi / 4; rr = r if i % 2 == 0 else r * 0.28; c.line_to(x + math.cos(ang) * rr, y + math.sin(ang) * rr)
    c.close_path(); c.set_source_rgba(*col, 1); c.fill()
def sprite_at(img, name, fr, cx, cy, sc, alpha=1.0):
    if sc <= 0.01 or DRY[0]:
        if sc > 0.01: im = sprite(name, 0); OCC.append((cx, cy, im.width * sc * 0.8, im.height * sc * 0.8))
        return
    im = sprite(name, fr % META[name][6]); i = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.BICUBIC)
    if alpha < 1: i.putalpha(i.getchannel('A').point(lambda v: int(v * alpha)))
    img.alpha_composite(i, (int(cx - i.width / 2), int(cy - i.height / 2))); OCC.append((cx, cy, i.width * 0.8, i.height * 0.8))
# ---------------- map windows ----------------
MAPS = [(T('1959') - 0.3, T('chief') - 0.4, [(0.0, Cm(-84.0, 37.5, 70, 28)), (1.6, Cm(-77.03, 38.88, 11, 36)), (9, Cm(-77.03, 38.88, 10, 36))]),
        (T('But') - 0.3, T('For') - 0.4, [(0.0, Cm(-77.03, 38.88, 11, 36)), (2.5, Cm(-77.01, 38.88, 8.5, 38))]),
        (T('Florida') - 1.2, T('On') - 0.05, [(0.0, Cm(-80.7, 28.2, 12, 34)), (1.4, Cm(-80.62, 28.58, 0.55, 46)), (9, Cm(-80.62, 28.58, 0.5, 46))])]
def map_cam(t):
    for t0, t1, keys in MAPS:
        if t0 - 0.4 <= t < t1 + 0.4:
            u = t - t0
            for (a0, ca), (a1, cb) in zip(keys, keys[1:]):
                if u < a1: return ca.lerp(cb, ease((u - a0) / (a1 - a0))), clamp((t - t0 + 0.4) / 0.4) * clamp((t1 + 0.4 - t) / 0.4)
            return keys[-1][1], clamp((t1 + 0.4 - t) / 0.4)
    return None, 0
# ---------------- frame ----------------
def frame(t):
    SLOTS.clear(); OCC.clear(); DRAW.clear()
    cam, ma = map_cam(t)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255)) if DRY[0] else space_bg(t)
    if cam is not None and not DRY[0]:
        m = NM.render(cam, W, H).convert('RGBA')
        if ma < 1: m.putalpha(int(255 * ma))
        img.alpha_composite(m)
    late = []; L = late.append
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    gs = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); gl = cairo.Context(gs); gl.set_line_cap(cairo.LINE_CAP_ROUND)
    ttl = lambda *q, **kw: L(lambda: title(img, *q, **kw))
    def ON(a, b): return a - 0.5 <= t < b + 0.5
    # ===== HOOK: the counselor's line =====
    t_end = T('The') - 0.1
    if ON(0, t_end):
        a = clamp((t_end - t) / 0.35)
        def q():
            lines = [('"What lady would take', 'play', 66, (25, 25, 30))]
            if t >= T('mathematics') - 0.1: lines.append(('mathematics...', 'play', 78, (200, 30, 60)))
            if t >= T('instead') - 0.1: lines.append(('instead of Latin?"', 'play', 66, (25, 25, 30)))
            im = art(('q', len(lines)), lambda: textcard(lines, w=900, bar=(200, 30, 60)))
            paste(img, im, W / 2, 470 + (3 - len(lines)) * 40, pop(t, 0.0) * (0.9 + 0.1 * a) if a > 0 else 0)
        L(q)
        if t >= T('mathematics') - 0.1:
            km = pop(t, T('mathematics') - 0.1) * a; kl = pop(t, T('Latin') - 0.15) * a; pick = clamp((t - T('Latin') - 0.25) / 0.3)
            L(lambda km=km: paste(img, art('tm', lambda: tile('MATH', (60, 90, 200))), 300, 900, km * (1 - 0.12 * pick)))
            L(lambda kl=kl: paste(img, art('tl', lambda: tile('LATIN', (150, 110, 70))), 780, 900, kl * (1 + 0.06 * pick)))
            if pick > 0:
                def marks(pick=pick):
                    paste(img, art('nox', lambda: tile('X', (220, 40, 50), w=110, h=110, size=70)), 420, 810, back(pick) * a)
                    paste(img, art('yes', lambda: tile('OK', (40, 160, 70), w=130, h=110, size=56)), 900, 810, back(pick) * a)
                L(marks)
        if t >= T('school') - 0.2 and t < T('Around') - 0.1:
            L(lambda: pill(img, (W / 2, 250), 'A school counselor, to a teenage girl', accent=ACC_K, size=40, sc=pop(t, T('school') - 0.2) * clamp((T('Around') - 0.1 - t) / 0.2)))
        ttl('Around 1940', t, T('Around') - 0.1, t_end, 104, y=250, col=(255, 214, 0))
    # ===== NANCY =====
    t0, t1 = T('The') - 0.3, T('So') - 0.1
    if ON(t0, t1):
        dimk = clamp((t - T('Everyone') + 0.1) / 0.4)
        r = photo(img, 'nancy_model', W / 2, 640, 880, 700, t, t0, t1, 1.0, 1.12, 0.4, 0.45, dim=dimk)
        if t < T('Everyone'): L(lambda: pill(img, (W / 2, 1090), 'Nancy Grace Roman', accent=ACC_P, size=54, sc=pop(t, T('Nancy') - 0.2) * clamp((T('Everyone') - t) / 0.25)))
        if T('stars') - 0.2 <= t < T('Everyone') + 0.2:
            for i, (x, y, rr) in enumerate(((140, 300, 30), (950, 260, 24), (1000, 560, 34), (90, 760, 26), (980, 990, 28), (180, 1040, 22))):
                late.append(lambda x=x, y=y, rr=rr, i=i: None)
                sparkle(c, x, y, rr * (1 + 0.15 * math.sin(t * 6 + i)), clamp((t - T('stars') + 0.2 - i * 0.06) / 0.3) * clamp((T('Everyone') + 0.2 - t) / 0.3))
        if t >= T('Everyone') - 0.2:
            L(lambda: pill(img, (W / 2, 250), 'Everyone told her:', accent=ACC_K, size=44, sc=pop(t, T('Everyone') - 0.2) * clamp((t1 - t) / 0.3)))
        if t >= T('Women') - 0.1:
            L(lambda: stamp2(img, ["WOMEN CAN'T BE", 'SCIENTISTS'], W / 2, 650, clamp((t - T('Women') + 0.1) / 0.25) * clamp((t1 - t) / 0.3)))
    # ===== BIG QUESTION + HEAD FAKE =====
    t0, t1 = T('So') - 0.1, T('PhD') - 0.4
    if ON(t0, t1):
        a = clamp((t1 - t) / 0.3); flip = clamp((t - T('Not') + 0.05) / 0.3)
        L(lambda: paste(img, art('qa', lambda: tile('GIVE UP?', (90, 90, 105), w=420, h=300, size=68)), 290, 640, pop(t, t0) * a * (1 - 0.15 * flip)))
        if flip <= 0: L(lambda: paste(img, art('qb', lambda: tile('?', (230, 60, 150), w=420, h=300, size=170)), 790, 640, pop(t, t0 + 0.15) * a * (1 + 0.04 * math.sin(t * 9))))
        else:
            L(lambda: paste(img, art('qb2', lambda: tile('NOT EVEN', (230, 60, 150), w=420, h=300, size=62, sub='CLOSE.')), 790, 640, back(flip) * a))
            L(lambda: stamp2(img, ['NO'], 290, 640, flip * a, rot=-12, size=110))
        if t < T('Not'): L(lambda: pill(img, (W / 2, 330), 'So... did she give up?', accent=ACC_P, size=50, sc=pop(t, t0) * a))
        else: L(lambda: pill(img, (W / 2, 330), 'PLOT TWIST', accent=ACC_R, size=60, sc=back(flip) * a))
    # ===== PhD =====
    t0, t1 = T('PhD') - 0.4, T('1959') - 0.2
    if ON(t0, t1):
        L(lambda: showcard(img, 'phd', lambda: textcard([('UNIVERSITY OF CHICAGO', 'play', 46, (60, 40, 20)), ('Doctor of Philosophy', 'Bold', 52, (25, 25, 30)), ('ASTRONOMY', 'ExtraBold', 92, (200, 30, 60)), ('1949', 'play', 62, (60, 40, 20))], w=860, bar=(200, 160, 60)), W / 2, 650, t, t0, t1))
    # ===== 1959: NASA (map) =====
    t0, t1 = MAPS[0][0], MAPS[0][1] + 2.2
    if ON(t0, t1):
        dp = P(cam, *DC) if cam is not None else (W / 2, 800)
        ttl('1959', t, T('1959') - 0.1, T('became') + 0.4, 150, y=270, col=(255, 214, 0))
        if T('1959') <= t < T('chief') - 0.3:
            pulse(c, *dp, t); L(lambda: pill(img, (dp[0], dp[1] + 80), 'NASA  ·  Washington, D.C.', accent=ACC_B, size=46, sc=pop(t, T('1959') + 0.3) * clamp((T('chief') - 0.3 - t) / 0.3)))
        pt0, pt1 = T('became') - 0.2, T('Her', 2) - 0.1
        r = photo(img, 'nancy_panel', W / 2, 700, 980, 640, t, pt0, pt1, 1.0, 1.1, 0.3, 0.4)
        if t >= T('chief') - 0.3: L(lambda: pill(img, (W / 2, 1100), "NASA's first Chief of Astronomy", accent=ACC_P, size=48, sc=pop(t, T('chief') - 0.3) * clamp((pt1 - t) / 0.3)))
    # ===== THE DREAM: a telescope in space =====
    t0, t1 = T('Her', 2) - 0.1, T('But') - 0.1
    if ON(t0, t1):
        a = clamp((t - t0) / 0.4) * clamp((t1 - t) / 0.3)
        if a > 0 and not DRY[0]:
            # Earth limb + glowing atmosphere
            c.new_path(); c.arc(W / 2, 2950, 1900, 0, 2 * math.pi); g = cairo.LinearGradient(0, 1050, 0, 1500); g.add_color_stop_rgba(0, 0.25, 0.55, 0.95, a); g.add_color_stop_rgba(1, 0.05, 0.15, 0.4, a); c.set_source(g); c.fill()
            gl.new_path(); gl.arc(W / 2, 2950, 1925, 0, 2 * math.pi); gl.set_source_rgba(0.45, 0.75, 1.0, 0.9 * a); gl.set_line_width(40); gl.stroke()
        k = eout((t - t0 - 0.2) / 0.6)
        sprite_at(img, 'roman', int(t * 10), W / 2, 640 + (1 - k) * 300, 0.75 * k * a) if False else None
        if a > 0:
            def scope(a=a, k=k):   # simple generic telescope glyph (the dream, before it had a name)
                if DRY[0]: OCC.append((W / 2, 620, 420, 300)); return
                s2 = cairo.ImageSurface(cairo.FORMAT_ARGB32, 520, 360); g2 = cairo.Context(s2); g2.translate(260, 180); g2.rotate(-0.35)
                for (x0, w0, col) in ((-170, 90, (0.15, 0.25, 0.55)), (80, 90, (0.15, 0.25, 0.55))):
                    g2.rectangle(x0, -55, w0, 110); g2.set_source_rgb(*col); g2.fill_preserve(); g2.set_source_rgb(1, 1, 1); g2.set_line_width(4); g2.stroke()
                g2.rectangle(-80, -50, 160, 100); g2.set_source_rgb(0.85, 0.86, 0.9); g2.fill_preserve(); g2.set_source_rgb(0.1, 0.1, 0.12); g2.set_line_width(5); g2.stroke()
                g2.rectangle(-95, -58, 20, 116); g2.set_source_rgb(0.2, 0.2, 0.24); g2.fill()
                im = TO._pil(s2); im = im.resize((int(im.width * (0.6 + 0.4 * k)), int(im.height * (0.6 + 0.4 * k)))); im.putalpha(im.getchannel('A').point(lambda v: int(v * a)))
                img.alpha_composite(im, (int(W / 2 - im.width / 2), int(620 - im.height / 2 + (1 - k) * 120))); OCC.append((W / 2, 620, im.width, im.height))
            L(scope)
            L(lambda a=a: pill(img, (W / 2, 300), 'THE DREAM: a telescope in space', accent=ACC_P, size=46, sc=pop(t, t0) * a))
            L(lambda a=a: pill(img, (W / 2, 990), 'above the blurry air', accent=ACC_B, size=40, sc=pop(t, T('space') - 0.1) * a))
    # ===== CONGRESS: too expensive (map) =====
    t0, t1 = T('But') - 0.3, T('It', 2) - 0.2
    if ON(t0, t1):
        cp = P(cam, *CAPITOL) if cam is not None else (W / 2, 800)
        if t < T('For') - 0.3:
            pulse(c, *cp, t); L(lambda: pill(img, (cp[0], cp[1] + 80), 'U.S. Congress', accent=ACC_B, size=46, sc=pop(t, T('Congress') - 0.2) * clamp((T('For') - 0.3 - t) / 0.3)))
            if t >= T('cost') - 0.15: L(lambda: stamp2(img, ['TOO EXPENSIVE'], W / 2, 520, clamp((t - T('cost') + 0.15) / 0.25) * clamp((T('For') - 0.3 - t) / 0.3)))
        pt0 = T('told', 2) - 0.3
        r = photo(img, 'nancy_aldrin', W / 2, 760, 960, 720, t, pt0, t1, 1.0, 1.08, 0.45, 0.42)
        if r is not None and t >= T('For') - 0.1:
            tip = (r[0] + r[2] * 0.42, r[1] + r[3] * 0.25)
            L(lambda tip=tip: say(img, 'mv1', 'For the price of ONE\nmovie night a year...', (tip[0] - 60, tip[1]), t, T('For') - 0.1, T('every') - 0.05, tail='left', size=46))
            L(lambda tip=tip: say(img, 'mv2', '...every American gets\n15 YEARS of discoveries!', (tip[0] - 60, tip[1]), t, T('every') - 0.05, T('discoveries') + 0.7, tail='left', size=46))
        if t >= T('fifteen') - 0.2:
            L(lambda: showcard(img, 'eq', lambda: textcard([('1 movie ticket a year', 'Bold', 46, (25, 25, 30)), ('=', 'ExtraBold', 56, (200, 30, 60)), ('15 years of discoveries', 'ExtraBold', 52, (40, 120, 60))], w=760, bar=(230, 60, 150)), W / 2, 1180, t, T('fifteen') - 0.2, t1))
    # ===== 20 YEARS -> YES -> HUBBLE =====
    t0, t1 = T('It', 2) - 0.2, T('That', 2) - 0.1
    if ON(t0, t1):
        a = clamp((t1 - t) / 0.3); u = clamp((t - T('took') + 0.1) / (T('Then') - T('took')))
        yr = int(round(1959 + 18 * ease(u)))
        L(lambda: counter_card(img, 'yrs', 'Waiting for a YES...', str(yr), W / 2, 560, pop(t, t0) * a, col=(255, 214, 0) if t < T('yes') - 0.1 else (90, 220, 120), vsize=170, w=760))
        if not DRY[0]:
            bx, by, bw = 190, 760, 700; c.new_path(); c.rectangle(bx, by, bw, 26); c.set_source_rgba(1, 1, 1, 0.25 * a); c.fill()
            c.new_path(); c.rectangle(bx, by, bw * ease(u), 26); c.set_source_rgba(1, 0.84, 0.0, a); c.fill()
        if t >= T('yes') - 0.15: L(lambda: stamp2(img, ['CONGRESS: YES'], W / 2, 930, clamp((t - T('yes') + 0.15) / 0.25) * a, rot=6, col=(30, 150, 70)))
    # ===== MOTHER OF HUBBLE -> 2018 -> END? WRONG =====
    t0, t1 = T('That', 2) - 0.2, T('August') - 0.3
    if ON(t0, t1):
        gk = clamp((t - T('passed') + 0.1) / 0.8)
        r = photo(img, 'nancy_hubble', W / 2, 700, 1000, 700, t, t0, t1, 1.0, 1.12, 0.3, 0.5, gray=gk, dim=0.35 * clamp((t - T('End') + 0.1) / 0.3))
        if t >= T('Hubble') - 0.2 and t < T('passed') - 0.1: L(lambda: pill(img, (W / 2, 260), 'THAT TELESCOPE = HUBBLE', accent=ACC_B, size=56, sc=pop(t, T('Hubble') - 0.2) * clamp((T('passed') - 0.1 - t) / 0.3)))
        if t >= T('Mother') - 0.25 and t < T('End') - 0.1: L(lambda: pill(img, (W / 2, 1080), '"The Mother of Hubble"', accent=ACC_P, size=60, sc=pop(t, T('Mother') - 0.25) * clamp((T('End') - 0.1 - t) / 0.3)))
        if t >= T('passed') - 0.1 and t < T('End') - 0.1: ttl('1925 - 2018', t, T('passed') - 0.1, T('End') - 0.1, 96, y=260, col=(235, 235, 240))
        if t >= T('End') - 0.1:
            L(lambda: paste(img, art('end', lambda: textcard([('THE END?', 'play', 110, (25, 25, 30))], w=620)), W / 2, 700, pop(t, T('End') - 0.1) * clamp((t1 - t) / 0.3)))
            if t >= T('Wrong') - 0.05:
                L(lambda: stamp2(img, ['WRONG.'], W / 2, 700, clamp((t - T('Wrong') + 0.05) / 0.22) * clamp((t1 - t) / 0.3), rot=-10, size=120))
                L(lambda: pill(img, (W / 2, 300), 'PLOT TWIST', accent=ACC_R, size=60, sc=pop(t, T('Wrong')) * clamp((t1 - t) / 0.3)))
    # ===== LAUNCH: Aug 30, 2026 =====
    t0, t1 = T('August') - 0.3, MAPS[2][0] + 0.2
    if ON(t0, t1 + 0.3):
        fullphoto(img, 'launch_smoke', t, t0, t1 + 0.4, 1.05, 1.3, 0.35, 0.35, 0.42, 0.3)
        ttl('August 30, 2026', t, T('August') - 0.1, t1 + 0.2, 92, y=290, col=(255, 255, 255))
    if MAPS[2][0] <= t < MAPS[2][1] + 0.3 and cam is not None:
        pp = P(cam, *PAD39A); pulse(c, *pp, t)
        L(lambda: pill(img, (pp[0], pp[1] + 90), 'Kennedy Space Center, Florida', accent=ACC_R, size=44, sc=pop(t, MAPS[2][0] + 1.0)))
    t0, t1 = T('On') - 0.2, T('named') + 0.1
    if ON(t0, t1):
        fullphoto(img, 'launch_sun', t, t0, t1 + 0.3, 1.05, 1.25, 0.37, 0.4, 0.37, 0.25)
        if t >= T('board') - 0.1: L(lambda: pill(img, (W / 2, 300), 'On board: a telescope...', accent=ACC_Y, size=50, sc=pop(t, T('board') - 0.1) * clamp((t1 + 0.2 - t) / 0.3)))
    # ===== THE TELESCOPE + 1,000,000 MILES =====
    t0, t1 = T('named') + 0.0, T('On', 2) - 0.1
    if ON(t0, t1):
        a = clamp((t1 - t) / 0.35); k = eout((t - t0) / 0.6)
        fly = ease((t - T('flew') + 0.2) / 2.2)
        ex, ey = 230, 1120
        if t >= T('flew') - 0.3 and not DRY[0]:
            ea = clamp((t - T('flew') + 0.3) / 0.4) * a
            g = cairo.RadialGradient(ex - 30, ey - 30, 10, ex, ey, 120); g.add_color_stop_rgba(0, 0.45, 0.75, 1, ea); g.add_color_stop_rgba(1, 0.05, 0.25, 0.65, ea)
            c.new_path(); c.arc(ex, ey, 115, 0, 6.3); c.set_source(g); c.fill()
            gl.new_path(); gl.arc(ex, ey, 122, 0, 6.3); gl.set_source_rgba(0.5, 0.8, 1, 0.8 * ea); gl.set_line_width(22); gl.stroke()
            route(c, gl, [(ex + 80, ey - 80), (560, 820), (850, 520)], fly * a)
        sx, sy = (W / 2, 680) if t < T('flew') - 0.3 else (W / 2 + (850 - W / 2) * fly, 680 + (520 - 680) * fly)
        ssc = (0.95 * k if t < T('flew') - 0.3 else 0.95 - 0.45 * fly) * a
        sprite_at(img, 'roman', int(t * 12), sx, sy, ssc)
        if t < T('flew') - 0.3:
            L(lambda: pill(img, (W / 2, 1100), 'Nancy Grace Roman Space Telescope', accent=ACC_P, size=50, sc=pop(t, T('Nancy', 2) - 0.2) * clamp((T('flew') - 0.3 - t) / 0.3)))
        else:
            miles = int(round(930000 * fly / 1000.0)) * 1000
            L(lambda: counter_card(img, 'mi', 'Distance from Earth', f'{miles:,} mi', W / 2, 300, pop(t, T('flew') - 0.3) * a, vsize=104, w=820))
            L(lambda: pill(img, (ex, ey + 160), 'Earth', accent=ACC_B, size=40, sc=pop(t, T('flew')) * a))
    # ===== FIRST PICTURES (Dec 7) =====
    t0, t1 = T('On', 2) - 0.1, T('One', 2) - 0.1
    if ON(t0, t1):
        ttl('December 7, 2026', t, t0, t1, 92, y=270, col=(255, 214, 0))
        photo(img, 'first7', W / 2, 720, 1010, 700, t, t0 + 0.1, t1, 1.0, 1.1)
        L(lambda: pill(img, (W / 2, 1080), "Roman's first pictures", accent=ACC_P, size=50, sc=pop(t, T('first', 2) - 0.2) * clamp((t1 - t) / 0.3)))
    # ===== 300 MILLION STARS =====
    t0, t1 = T('One', 2) - 0.2, T('The', 7) - 0.1
    if ON(t0, t1 + 0.3):
        fullphoto(img, 'mw', t, t0, t1 + 0.4, 1.0, 2.2, 0.5, 0.5, 0.52, 0.48)
        u = clamp((t - T('three') + 0.1) / 0.9); n = int(300_000_000 * ease(u))
        L(lambda: counter_card(img, 'st', 'Stars in ONE image', f'{n:,}', W / 2, 330, pop(t, T('single') - 0.2) * clamp((t1 - t) / 0.3), vsize=104, w=900))
        L(lambda: pill(img, (W / 2, 520), 'The heart of the Milky Way', accent=ACC_Y, size=40, sc=pop(t, T('single') + 0.3) * clamp((t1 - t) / 0.3)))
    # ===== ORION: weeks vs 10 hours =====
    t0, t1 = T('The', 7) - 0.2, T('The', 8) - 0.1
    if ON(t0, t1 + 0.3):
        fullphoto(img, 'orion', t, t0, t1 + 0.4, 1.0, 1.35, 0.5, 0.45, 0.5, 0.4)
        L(lambda: pill(img, (W / 2, 290), 'The Orion Nebula', accent=ACC_P, size=56, sc=pop(t, T('Orion') - 0.2) * clamp((t1 - t) / 0.3)))
        if t >= T('Older') - 0.2:
            def race():
                a = pop(t, T('Older') - 0.2) * clamp((t1 - t) / 0.3)
                if a <= 0.02: return
                im = Image.new('RGBA', (920, 330), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, 919, 329], 28, fill=(12, 14, 28, 230), outline=(255, 255, 255, 255), width=5)
                d.text((40, 70), 'Older telescopes', font=F('Bold', 42), fill=(235, 235, 240), anchor='lm')
                ko = clamp((t - T('Older') + 0.1) / 1.0); d.rounded_rectangle([40, 105, 40 + 840 * ko, 145], 12, fill=(220, 60, 60))
                if ko > 0.6: d.text((880, 70), 'WEEKS', font=F('ExtraBold', 44), fill=(255, 120, 110), anchor='rm')
                if t >= T('Roman', 3) - 0.15:
                    d.text((40, 210), 'Roman', font=F('Bold', 42), fill=(235, 235, 240), anchor='lm')
                    kr = clamp((t - T('Roman', 3) + 0.15) / 0.25); d.rounded_rectangle([40, 245, 40 + 60 * kr, 285], 12, fill=(70, 210, 110))
                    if t >= T('Ten') - 0.1: d.text((880, 210), '10 HOURS', font=F('ExtraBold', 48), fill=(110, 240, 150), anchor='rm')
                paste(img, im, W / 2, 1020, a)
            L(race)
    # ===== ENDING: Latin -> math callback + her telescope =====
    t0 = T('The', 8) - 0.1
    if t >= t0 - 0.5:
        fullphoto(img, 'carina', t, t0, END + 2, 1.0, 1.2, 0.5, 0.5, 0.55, 0.45, dim=0.55, fin=0.5)
        sw = clamp((t - T('now') + 0.1) / 0.4)
        if t < T('name', 2) - 0.2:
            a = clamp((T('name', 2) - 0.2 - t) / 0.3)
            L(lambda: paste(img, art('tm', lambda: tile('MATH', (60, 90, 200))), 300, 700, pop(t, t0) * a * (0.88 + 0.2 * sw)))
            L(lambda: paste(img, art('tl', lambda: tile('LATIN', (150, 110, 70))), 780, 700, pop(t, t0 + 0.1) * a * (1.06 - 0.2 * sw)))
            L(lambda: pill(img, (W / 2, 330), 'Told to stick with Latin...', accent=ACC_K, size=48, sc=pop(t, T('told', 3) - 0.2) * a))
        else:
            photo(img, 'nancy_model', W / 2, 520, 640, 470, t, T('name', 2) - 0.2, END + 2, 1.0, 1.06, 0.4, 0.45)
            sprite_at(img, 'roman', int(t * 12), W / 2, 1010, 0.62 * eout((t - T('telescope', 5) + 0.3) / 0.5))
            L(lambda: pill(img, (W / 2, 210), 'Her name. In space.', accent=ACC_P, size=54, sc=pop(t, T('telescope', 5) - 0.2)))
    # ---- composite ----
    if not DRY[0]:
        g = TO._pil(gs).filter(ImageFilter.GaussianBlur(10)); img.alpha_composite(g); img.alpha_composite(TO._pil(s))
    for _, fn in sorted(DRAW, key=lambda z: z[0]):
        fn(Image.new('RGBA', (W, H)) if DRY[0] else img)
    for fn in late: fn()
    if DRY[0]: return list(SLOTS + OCC)
    subtitle(img, t)
    ImageDraw.Draw(img).rectangle([0, H - 8, int(W * t / END), H], fill=(255, 214, 0, 255))
    return img.convert('RGB')
if __name__ == '__main__':
    if sys.argv[1] == 'frames':
        for tt in map(float, sys.argv[3:]): frame(tt).save(f'{sys.argv[2]}_{tt:05.1f}.png')
    else:
        a, b = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (0, END)
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', sys.argv[1]], stdin=subprocess.PIPE)
        for fi in range(int(round(a * FPS)), int(round(min(b, END) * FPS))):
            enc.stdin.write(np.asarray(frame(fi / FPS)).tobytes())
        enc.stdin.close(); enc.wait()
