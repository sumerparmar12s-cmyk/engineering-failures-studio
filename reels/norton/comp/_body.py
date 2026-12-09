# ---------------- places & shapes ----------------
COUNTRIES = {f['properties']['ADMIN']: shape(f['geometry']) for f in json.load(open(f'{R}/work/c50.geojson'))['features']}
MEX = COUNTRIES['Mexico'].buffer(0)
US48 = unary_union([g for n, g in STATES.items() if n not in ('Alaska', 'Hawaii')]).buffer(0)
SF, OAK, DC = (-122.415, 37.785), (-122.27, 37.805), (-77.03, 38.9)
FERRY_A, FERRY_B = (-122.392, 37.7955), (-122.318, 37.808)
BR_SF, BR_YB, BR_OAK = (-122.389, 37.788), (-122.366, 37.808), (-122.302, 37.824)
MPU = 111320 * math.cos(math.radians(37.8))
BLUE, RED, GOLD, GREEN = (0.25, 0.55, 1.0), (0.95, 0.25, 0.2), (1.0, 0.8, 0.1), (0.25, 0.8, 0.35)
ACC_R, ACC_B, ACC_G, ACC_Y, ACC_K, ACC_M = (220, 40, 50), (40, 90, 200), (40, 160, 70), (240, 170, 0), (110, 110, 120), (140, 95, 50)
# ---------------- camera ----------------
CITY = Cm(-122.405, 37.782, 0.2, 42)
KEYS = [(0.0, Cm(-122.40, 37.79, 0.6, 40)), (T('Emperor') - 0.25, Cm(-122.40, 37.79, 0.5, 40)), (T('States') + 0.4, Cm(-98.0, 38.5, 80, 28)), (T('His') + 0.2, Cm(-98.0, 38.5, 78, 28)),
        (T('Norton') + 0.6, CITY), (T('Later') - 0.1, Cm(-122.405, 37.782, 0.19, 42)), (T('Mexico') + 0.2, Cm(-106.0, 31.0, 60, 30)), (T('His', 2) - 0.1, Cm(-106.0, 31.0, 58, 30)),
        (T('Abolish') + 0.2, Cm(-77.6, 38.3, 15, 34)), (T('mind') + 0.4, Cm(-77.6, 38.3, 14, 34)), (T('money') + 0.3, Cm(-122.40, 37.785, 0.22, 42)),
        (T('Ferries') - 0.2, Cm(-122.40, 37.785, 0.21, 42)), (T('Ferries') + 0.7, Cm(-122.35, 37.80, 0.36, 44)), (T('free') + 0.3, Cm(-122.35, 37.80, 0.35, 44)),
        (T('1867') + 0.6, CITY), (T('Emperor', 2) + 0.6, Cm(-122.405, 37.782, 0.19, 42)), (T('bridge') + 0.3, Cm(-122.345, 37.80, 0.34, 48)), (T('Bay') - 0.6, Cm(-122.345, 37.80, 0.33, 48)), (T('Bay') + 1.2, Cm(-122.352, 37.802, 0.24, 52)), (END, Cm(-122.352, 37.802, 0.22, 52))]
def cam_at(t):
    for (t0, a), (t1, b) in zip(KEYS, KEYS[1:]):
        if t < t1: return a.lerp(b, ease((t - t0) / max(0.01, t1 - t0)))
    return KEYS[-1][1]
def geo_route(c, gl, cam, pts, k, dash=True):
    return route(c, gl, [P(cam, *p) for p in pts], k, dash)
def arcpts(a, b, h=0.2, n=24):
    return [(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u + h * 4 * u * (1 - u) * math.hypot(b[0] - a[0], b[1] - a[1])) for u in (i / n for i in range(n + 1))]
def PA(cam, lon, lat, alt):
    x, y, ok = cam.project(np.array([lon]), np.array([lat]), W, H, alt); return float(np.clip(np.nan_to_num(x[0]), -20000, 20000)), float(np.clip(np.nan_to_num(y[0]), -20000, 20000))
# ---------------- 2D cards ----------------
def _cr(w, h): s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); return s, cairo.Context(s)
def _txt(c, x, y, s, size=28, col=(0.1, 0.1, 0.12), face='Inter', bold=True, anchor='c'):
    c.select_font_face(face, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL); c.set_font_size(size)
    e = c.text_extents(s); x0 = x - e.width / 2 - e.x_bearing if anchor == 'c' else x - e.x_bearing
    c.move_to(x0, y - e.height / 2 - e.y_bearing); c.set_source_rgb(*col); c.show_text(s); return e.width
def newspaper(img, t, cy, sc):
    if sc <= 0.02: return
    s, c = _cr(900, 760); c.rectangle(0, 0, 900, 760); c.set_source_rgb(0.95, 0.92, 0.84); c.fill()
    _txt(c, 450, 70, 'DAILY EVENING BULLETIN', 50, (0.08, 0.08, 0.08), face='Serif')
    c.rectangle(40, 110, 820, 4); c.set_source_rgb(0.1, 0.1, 0.1); c.fill(); _txt(c, 450, 135, 'SAN FRANCISCO  ·  SEPTEMBER 17, 1859', 26, (0.15, 0.15, 0.15), face='Serif')
    c.rectangle(40, 158, 820, 2); c.fill()
    rng = np.random.RandomState(5)
    for i in range(14):
        y = 195 + i * 26
        if 7 <= i <= 9: continue
        for col in (0, 1):
            x0 = 40 + col * 420; w = 380 - rng.rand() * (60 if i % 5 == 4 else 10); c.rectangle(x0, y, w, 9); c.set_source_rgba(0.35, 0.33, 0.3, 0.55); c.fill()
    k = ease((t - T('Emperor') + 0.25) / 0.7)
    if k > 0: c.rectangle(60, 380, 780 * k, 86); c.set_source_rgba(1, 0.85, 0.1, 0.65); c.fill()
    _txt(c, 450, 405, '"...I, Joshua Norton... declare and proclaim', 34, (0.1, 0.1, 0.1), face='Serif')
    _txt(c, 450, 448, 'myself Emperor of these U. S."', 44, (0.1, 0.1, 0.1), face='Serif')
    for i in range(6):
        y = 510 + i * 26
        for col in (0, 1): c.rectangle(40 + col * 420, y, 380 - (i == 5) * 140, 9); c.set_source_rgba(0.35, 0.33, 0.3, 0.55); c.fill()
    _txt(c, 690, 700, '— NORTON I.', 34, (0.1, 0.1, 0.1), face='Serif')
    c.rectangle(0, 0, 900, 760); c.set_source_rgb(0.15, 0.13, 0.1); c.set_line_width(8); c.stroke()
    paste(img, TO.sticker(TO._pil(s), ow=3), W / 2, cy, sc)
def fortune(img, t, cy, sc):
    if sc <= 0.02: return
    s, c = _cr(700, 380); c.rectangle(0, 0, 700, 380); c.set_source_rgb(0.98, 0.97, 0.94); c.fill()
    _txt(c, 350, 40, "Norton's fortune", 36); k = ease((t - T('lost') + 0.2) / 1.0)
    pts = [(60, 130), (160, 115), (250, 105), (330, 100), (380, 95)] + [(380 + 260 * u, 95 + 230 * (u ** 0.7)) for u in np.linspace(0, 1, 12)[1:]]
    n = max(2, int(len(pts) * min(1, 0.3 + 0.7 * k)))
    c.new_path(); [c.line_to(*p) for p in pts[:n]]; c.set_source_rgb(0.85, 0.15, 0.15) if k > 0.3 else c.set_source_rgb(0.2, 0.6, 0.3); c.set_line_width(9); c.stroke()
    if k > 0.4: _txt(c, 250, 250, 'RICE DEAL (1852)', 34, (0.85, 0.15, 0.15))
    c.rectangle(0, 0, 700, 380); c.set_source_rgb(0.12, 0.12, 0.14); c.set_line_width(8); c.stroke()
    paste(img, TO.sticker(TO._pil(s), ow=3), W / 2, cy, sc)
def banknote(img, t, cy, sc):
    if sc <= 0.02: return
    s, c = _cr(820, 400); c.rectangle(0, 0, 820, 400); c.set_source_rgb(0.9, 0.93, 0.84); c.fill()
    for i in range(3): c.rectangle(14 + i * 8, 14 + i * 8, 792 - i * 16, 372 - i * 16); c.set_source_rgb(0.2, 0.42, 0.3); c.set_line_width(3); c.stroke()
    _txt(c, 410, 80, 'EMPIRE OF NORTON I.', 44, (0.12, 0.3, 0.2), face='Serif'); _txt(c, 410, 150, 'promises to pay the bearer', 28, (0.2, 0.3, 0.25), face='Serif', bold=False)
    _txt(c, 410, 240, 'FIFTY CENTS', 64, (0.12, 0.3, 0.2), face='Serif')
    for x in (80, 740): c.new_path(); c.arc(x, 240, 50, 0, 6.3); c.set_source_rgb(0.2, 0.42, 0.3); c.set_line_width(5); c.stroke(); _txt(c, x, 240, '50¢', 32, (0.12, 0.3, 0.2))
    _txt(c, 410, 330, 'Norton I., Emperor', 30, (0.2, 0.3, 0.25), face='Serif', bold=False)
    paste(img, TO.sticker(TO._pil(s), ow=3), W / 2, cy, sc)
def census(img, t, cy, sc):
    if sc <= 0.02: return
    s, c = _cr(900, 420); c.rectangle(0, 0, 900, 420); c.set_source_rgb(0.95, 0.92, 0.84); c.fill()
    _txt(c, 450, 50, 'UNITED STATES CENSUS  ·  1870', 40, (0.12, 0.12, 0.12), face='Serif')
    xs = (40, 430, 540, 860); heads = ('Name', 'Age', 'Occupation')
    for x in xs: c.move_to(x, 100); c.line_to(x, 400); c.set_source_rgb(0.4, 0.35, 0.3); c.set_line_width(2); c.stroke()
    for y in (100, 160, 240, 320, 400): c.move_to(40, y); c.line_to(860, y); c.stroke()
    for h_, x0, x1 in zip(heads, xs, xs[1:]): _txt(c, (x0 + x1) / 2, 130, h_, 30, (0.25, 0.2, 0.15))
    _txt(c, 235, 200, 'Joshua Norton', 40, (0.1, 0.12, 0.3), face='Serif'); _txt(c, 485, 200, '50', 40, (0.1, 0.12, 0.3), face='Serif')
    k = ease((t - T('Emperor', 2) + 0.1) / 0.4)
    if k > 0: _txt(c, 700, 200, 'Emperor', 46, (0.1, 0.12, 0.3), face='Serif')
    else: _txt(c, 700, 200, '...', 40, (0.1, 0.12, 0.3), face='Serif')
    kc = ease((t - T('Emperor', 2) - 0.1) / 0.6)
    if kc > 0:
        c.new_path(); c.save(); c.translate(700, 200); c.scale(1.0, 0.45); c.arc_negative(0, 0, 160, -0.3, -0.3 - 6.4 * kc); c.restore(); c.set_source_rgb(0.9, 0.15, 0.15); c.set_line_width(7); c.stroke()
    for y in (280, 360):
        for x0, x1 in zip(xs, xs[1:]): c.rectangle(x0 + 20, y - 4, (x1 - x0) * 0.6, 8); c.set_source_rgba(0.35, 0.33, 0.3, 0.35); c.fill()
    c.rectangle(0, 0, 900, 420); c.set_source_rgb(0.15, 0.13, 0.1); c.set_line_width(8); c.stroke()
    paste(img, TO.sticker(TO._pil(s), ow=3), W / 2, cy, sc)
def stamp(img, text, cx, cy, k, rot=-12, col=(215, 30, 40)):
    if k <= 0: return
    f = F('ExtraBold', 110); d0 = ImageDraw.Draw(Image.new('RGBA', (4, 4))); w = int(d0.textlength(text, font=f)) + 80
    im = Image.new('RGBA', (w, 190), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle([6, 6, w - 6, 184], 18, outline=col + (255,), width=12)
    d.text((w / 2, 95), text, font=f, fill=col + (255,), anchor='mm'); im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
    s_ = 1.6 - 0.6 * back(k) if k < 1 else 1.0; paste(img, im, cx, cy, s_ * 0.85)
def bridge(c, gl, cam, k):
    """San Francisco-Oakland Bay Bridge drawn in 3D: west suspension span (SF - Yerba Buena) + east span to Oakland"""
    if k <= 0: return
    dk = 150 / MPU; tw = 520 / MPU; L_ = lambda a, b, u: (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
    pts = [L_(BR_SF, BR_YB, u) for u in np.linspace(0, 1, 40)] + [L_(BR_YB, BR_OAK, u) for u in np.linspace(0, 1, 50)[1:]]
    n = max(2, int(len(pts) * k)); deck = [PA(cam, *p, dk) for p in pts[:n]]
    for ctx, lw, col in ((gl, 16, (1, 0.85, 0.3, 0.5)), (c, 15, (0.05, 0.05, 0.08, 0.9)), (c, 9, (0.85, 0.86, 0.9, 1))):
        ctx.new_path(); [ctx.line_to(*p) for p in deck]; ctx.set_source_rgba(*col); ctx.set_line_width(lw); ctx.stroke()
    towers = [0.0, 0.25, 0.5, 0.75, 1.0]; tops = []
    for u in towers:
        if u * 40 > n: break
        p = L_(BR_SF, BR_YB, u); b_, tp = PA(cam, *p, 0), PA(cam, *p, tw if 0 < u < 1 else dk * 1.3); tops.append((u, tp))
        for lw, col in ((14, (0.05, 0.05, 0.08)), (8, (0.75, 0.77, 0.82))): c.new_path(); c.move_to(*b_); c.line_to(*tp); c.set_source_rgb(*col); c.set_line_width(lw); c.stroke()
    for (u0, a), (u1, b) in zip(tops, tops[1:]):
        c.new_path()
        for v in np.linspace(0, 1, 16):
            p = L_(BR_SF, BR_YB, u0 + (u1 - u0) * v); h = dk + (tw - dk) * (1 - 4 * v * (1 - v)) * 0.95 + dk * 0.1
            c.line_to(*PA(cam, *p, h))
        c.set_source_rgba(0.9, 0.92, 0.96, 1); c.set_line_width(3.5); c.stroke()
    if n > 40:
        for u in np.linspace(0.05, 1, 12):
            if 40 + u * 49 > n: break
            p = L_(BR_YB, BR_OAK, u); a, b = PA(cam, *p, dk), PA(cam, *p, dk * (1.6 if u < 0.35 else 1.25))
            c.new_path(); c.move_to(*a); c.line_to(*b); c.set_source_rgb(0.75, 0.77, 0.82); c.set_line_width(4); c.stroke()
# ---------------- frame ----------------
def frame(t):
    SLOTS.clear(); OCC.clear(); DRAW.clear(); cam = cam_at(t)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255)) if DRY[0] else NM.render(cam, W, H).convert('RGBA')
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    gs = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); gl = cairo.Context(gs); gl.set_line_cap(cairo.LINE_CAP_ROUND); gl.set_line_join(cairo.LINE_JOIN_ROUND)
    late = []
    ttl = lambda *q, **kw: late.append(lambda: title(*q, **kw))
    sfp = P(cam, *SF)
    # ======== HOOK: the newspaper letter ========
    if t < T('His') + 0.3:
        a = clamp((T('His') + 0.3 - t) / 0.4)
        ttl(img, 'Sept. 17, 1859', t, 0.0, T('A') - 0.1, 110, y=300, col=(255, 214, 0))
        if t >= T('A') - 0.3 and t < T('States') + 0.3:
            pulse(c, *sfp, t); late.append(lambda: pill(img, (sfp[0], sfp[1] + 70), 'San Francisco', accent=ACC_R, size=42, sc=pop(t, T('San') - 0.2) * clamp((T('States') + 0.2 - t) / 0.3)))
        if t >= T('newspaper') - 0.4 and t < T('United'):
            late.append(lambda: newspaper(img, t, 760, pop(t, T('newspaper') - 0.4) * clamp((T('United') - t) / 0.3)))
        ua = clamp((t - T('States') + 0.1) / 0.5) * a
        if ua > 0:
            highlight(c, gl, cam, US48, GOLD, ua); late.append(lambda ua=ua: pill(img, (W / 2, 330), 'EMPEROR OF THE U.S.', accent=ACC_Y, size=64, sc=pop(t, T('States') - 0.1) * ua))
            late.append(lambda ua=ua: pill(img, (W / 2, 455), '...says one man', accent=ACC_K, size=44, sc=pop(t, T('States') + 0.4) * ua))
    # ======== WHO: Joshua Norton, the rice deal, the city plays along ========
    if T('His') - 0.2 <= t < T('blue') + 0.2:
        a = clamp((t - T('His') + 0.2) / 0.4) * clamp((T('blue') + 0.2 - t) / 0.3)
        ex_, ey_ = (W / 2, 1230) if T('businessman') - 0.3 <= t < T('Most') + 0.1 else sfp
        put('emperor_pose', ex_, ey_, 210 * a * eout((t - T('Norton') + 0.3) / 0.4), t, top=True)
        late.append(lambda a=a: pill(img, (sfp[0], sfp[1] + 60), 'Joshua Norton', accent=ACC_B, size=46, sc=pop(t, T('Norton') - 0.2) * a))
        if T('businessman') - 0.3 <= t < T('Most') + 0.1:
            late.append(lambda: fortune(img, t, 560, 1.3 * pop(t, T('businessman') - 0.3) * clamp((T('Most') + 0.1 - t) / 0.3)))
            if t >= T('lost') - 0.2: late.append(lambda: pill(img, (W / 2, 900), 'LOST EVERYTHING', accent=ACC_R, size=48, sc=pop(t, T('lost') - 0.2)))
        if t >= T('Most') - 0.2:
            if t < T('San', 2) + 0.2: late.append(lambda a=a: pill(img, (W / 2, 330), 'Most cities: laugh', accent=ACC_K, size=50, sc=pop(t, T('Most') - 0.2) * a))
            if t >= T('played') - 0.3:
                late.append(lambda a=a: pill(img, (W / 2, 330), 'San Francisco: PLAYED ALONG', accent=ACC_Y, size=50, sc=pop(t, T('played') - 0.3) * a))
                for k in range(6):
                    ang = (k / 6) * math.pi * 2 + 0.4; q = (sfp[0] + math.cos(ang) * 260, sfp[1] + math.sin(ang) * 95 + 40); nm = ('crowd_a', 'crowd_b', 'crowd_c')[k % 3]
                    put(nm, q[0], q[1], 150 * a * eout((t - T('played') + 0.3 - k * 0.05) / 0.3), t, phase=k * 0.13, flip=q[0] > sfp[0])
    # ======== THE UNIFORM ========
    if T('blue') - 0.2 <= t < T('His', 2) + 0.2:
        a = clamp((t - T('blue') + 0.2) / 0.3) * clamp((T('Later') + 0.1 - t) / 0.4); ms = 330; ex, ey = W / 2, 1060
        if a > 0:
            put('emperor_pose', ex, ey, ms * a, t, top=True, occ=False)
            labs = [('blue', 'blue uniform', (ex - 300, ey - 330), (ex - 30, ey - 290)), ('epaulettes', 'gold epaulettes', (ex + 300, ey - 470), (ex + 40, ey - 430)),
                    ('hat', 'tall hat + feather', (ex - 290, ey - 640), (ex - 20, ey - 640)), ('sword', 'a sword', (ex + 300, ey - 170), (ex + 60, ey - 230))]
            for w_, lab, lp, tip in labs:
                if t >= T(w_) - 0.25:
                    k = ease((t - T(w_) + 0.25) / 0.4) * a
                    for ctx, lw, col in ((c, 9, (0.05, 0.05, 0.08)), (c, 4, (1, 0.85, 0.1))):
                        ctx.new_path(); ctx.move_to(*lp); ctx.line_to(lp[0] + (tip[0] - lp[0]) * k, lp[1] + (tip[1] - lp[1]) * k); ctx.set_source_rgb(*col); ctx.set_line_width(lw); ctx.stroke()
                    late.append(lambda lp=lp, lab=lab, w_=w_, a=a: pill(img, lp, lab, accent=ACC_Y, size=38, sc=pop(t, T(w_) - 0.25) * a))
        if t >= T('Later') - 0.3:
            ma = clamp((t - T('Protector') + 0.3) / 0.5) * clamp((T('His', 2) + 0.2 - t) / 0.3)
            highlight(c, gl, cam, MEX, GREEN, ma); highlight(c, gl, cam, US48, GOLD, ma * 0.6)
            mp = P(cam, -102.5, 24.0)
            late.append(lambda: pill(img, (W / 2, 330), '+1 more title...', accent=ACC_K, size=48, sc=pop(t, T('title') - 0.3) * clamp((T('His', 2) + 0.2 - t) / 0.3)))
            late.append(lambda mp=mp, ma=ma: pill(img, (mp[0], mp[1]), 'PROTECTOR OF MEXICO', accent=ACC_G, size=50, sc=pop(t, T('Protector') - 0.2) * ma))
    # ======== ABOLISH CONGRESS ========
    if T('His', 2) - 0.2 <= t < T('printed') + 0.3:
        a = clamp((t - T('His', 2) + 0.2) / 0.4) * clamp((T('printed') + 0.3 - t) / 0.4); dp = P(cam, *DC)
        if t >= T('Abolish') - 0.4:
            pulse(c, *dp, t); late.append(lambda dp=dp, a=a: pill(img, (dp[0] + 40, dp[1] - 80), 'U.S. Congress (Washington)', accent=ACC_B, size=40, sc=pop(t, T('Congress') - 0.3) * a))
        late.append(lambda a=a: pill(img, (W / 2, 330), 'Order #1:', accent=ACC_K, size=48, sc=pop(t, T('first') - 0.2) * a * clamp((T('Abolish') - t) / 0.2) if t < T('Abolish') else 0))
        if t >= T('Abolish') - 0.2 and t < T('Congress', 3) - 0.1: late.append(lambda a=a: pill(img, (W / 2, 330), 'ABOLISH CONGRESS', accent=ACC_R, size=60, sc=pop(t, T('Abolish') - 0.2) * a))
        if t >= T('Congress', 2) - 0.3:
            ep = (210, 1250); put('emperor_decree', ep[0], ep[1], 230 * a * eout((t - T('Congress', 2) + 0.3) / 0.3), t, top=True)
            late.append(lambda: say(img, 'abol', 'Congress is hereby...\nABOLISHED!', (ep[0] + 40, ep[1] - 470), t, T('Congress', 2) - 0.1, T('Congress', 3) - 0.05, tail='left', size=44))
        if t >= T('abolished') - 0.1: late.append(lambda dp=dp, a=a: stamp(img, 'ABOLISHED', dp[0] + 60, dp[1] + 170, clamp((t - T('abolished') + 0.1) / 0.25) * a))
        if t >= T('ignored') - 0.2: late.append(lambda a=a: pill(img, (W / 2, 330), 'Congress: ignored him', accent=ACC_K, size=46, sc=pop(t, T('ignored') - 0.2) * a))
        if t >= T('army') - 0.3: late.append(lambda a=a: pill(img, (W / 2, 445), 'Army: ignored him', accent=ACC_K, size=46, sc=pop(t, T('army') - 0.3) * a))
        if t >= T('mind') - 0.3: late.append(lambda a=a: pill(img, (W / 2, 560), "Norton: didn't mind", accent=ACC_Y, size=46, sc=pop(t, T('mind') - 0.3) * a))
    # ======== HIS OWN MONEY, FREE RIDES ========
    if T('printed') - 0.2 <= t < T('In', 2) + 0.3:
        a = clamp((t - T('printed') + 0.2) / 0.4) * clamp((T('In', 2) + 0.3 - t) / 0.4)
        na = a * clamp((T('Ferries') + 0.2 - t) / 0.3)
        if na > 0:
            late.append(lambda na=na: banknote(img, t, 700, 1.15 * pop(t, T('own') - 0.3) * na * clamp((T('restaurants') - t) / 0.25)))
            if t >= T('restaurants') - 0.3:
                put('shopkeeper', sfp[0] + 150, sfp[1], 190 * na, t, top=True); put('emperor_walk', sfp[0] - 120, sfp[1] + 10, 190 * na, 0.0, top=True)
                late.append(lambda na=na: pill(img, (sfp[0] + 150, sfp[1] + 60), 'Some restaurants TOOK IT', accent=ACC_G, size=40, sc=pop(t, T('took') - 0.3) * na))
        if t >= T('Ferries') - 0.2:
            fa = a * clamp((t - T('Ferries') + 0.2) / 0.4); k = ease((t - T('Ferries')) / 2.0)
            e = geo_route(c, gl, cam, arcpts(FERRY_A, FERRY_B, 0.12), k)
            if e: put('ferry', e[0], e[1], 38 * fa, t, top=True)
            late.append(lambda fa=fa: pill(img, (W / 2, 330), 'FREE rides: ferries & trains', accent=ACC_B, size=46, sc=pop(t, T('Ferries') - 0.2) * fa))
            o_ = P(cam, *OAK); late.append(lambda o_=o_, fa=fa: pill(img, (o_[0], o_[1] - 60), 'Oakland', accent=ACC_K, size=38, sc=pop(t, T('trains')) * fa))
            s_ = P(cam, *SF); late.append(lambda s_=s_, fa=fa: pill(img, (s_[0], s_[1] + 70), 'San Francisco', accent=ACC_R, size=38, sc=pop(t, T('trains')) * fa))
    # ======== 1867: ARRESTED, RELEASED, SALUTED ========
    if T('In', 2) - 0.2 <= t < T('The', 6) + 0.3:
        a = clamp((t - T('In', 2) + 0.2) / 0.4) * clamp((T('The', 6) + 0.3 - t) / 0.4)
        ttl(img, '1867', t, T('1867') - 0.2, T('officer') - 0.1, 140, y=300, col=(255, 214, 0))
        if t < T('police') - 0.1:
            u = (t - T('officer') + 0.3) * 18
            put('emperor_walk', sfp[0] - 60 + u, sfp[1] + 20, 200 * a, t, top=True); put('cop_arrest', sfp[0] - 170 + u, sfp[1] + 30, 200 * a * clamp((t - T('officer') + 0.3) / 0.3), t, top=True)
            if t >= T('arrested') - 0.2: late.append(lambda a=a: pill(img, (W / 2, 330), 'ARRESTED', accent=ACC_R, size=60, sc=pop(t, T('arrested') - 0.2) * a))
            if t >= T('furious') - 0.3:
                for k in range(5):
                    q = (sfp[0] - 360 + k * 170 + (k % 2) * 20, sfp[1] + 230 + (k % 2) * 40); put('crowd_angry', q[0], q[1], 150 * a * eout((t - T('furious') + 0.3 - k * 0.05) / 0.3), t, phase=k * 0.17, flip=k % 2 == 1)
                late.append(lambda a=a: pill(img, (W / 2, 445), 'The city: FURIOUS', accent=ACC_R, size=50, sc=pop(t, T('furious') - 0.2) * a))
        else:
            if t < T('After') - 0.1:
                put('emperor_pose', sfp[0], sfp[1], 210 * a, t, top=True)
                late.append(lambda a=a: pill(img, (W / 2, 330), 'Police chief: SET HIM FREE', accent=ACC_G, size=48, sc=pop(t, T('police') - 0.1) * a))
                if t >= T('apologized') - 0.3: late.append(lambda a=a: pill(img, (W / 2, 445), '...and APOLOGIZED', accent=ACC_Y, size=50, sc=pop(t, T('apologized') - 0.3) * a))
            else:
                u = (t - T('After')) * 26
                put('emperor_walk', sfp[0] - 180 + u, sfp[1] + 30, 200 * a, t, top=True)
                for k, dx in enumerate((-40, 200)):
                    put('cop_salute', sfp[0] + dx, sfp[1] - 40 + k * 10, 180 * a, (t - T('saluted') + 0.2 - k * 0.15) if t >= T('saluted') - 0.2 + k * 0.15 else 0.0, once=True, flip=True)
                late.append(lambda a=a: pill(img, (W / 2, 330), 'Officers SALUTED him', accent=ACC_B, size=50, sc=pop(t, T('saluted') - 0.3) * a))
    # ======== 1870 CENSUS ========
    if T('The', 6) - 0.2 <= t < T('And', 5) + 0.3:
        a = clamp((t - T('The', 6) + 0.2) / 0.4) * clamp((T('And', 5) + 0.3 - t) / 0.4)
        put('emperor_pose', sfp[0], sfp[1] + 360, 180 * a, t, top=True, occ=False)
        late.append(lambda a=a: census(img, t, 600, 1.12 * pop(t, T('1870') - 0.2) * a))
        if t >= T('Emperor', 2) - 0.1: late.append(lambda a=a: pill(img, (W / 2, 330), 'Job: EMPEROR', accent=ACC_Y, size=56, sc=pop(t, T('Emperor', 2)) * a))
    # ======== THE BRIDGE ========
    if t >= T('And', 5) - 0.2:
        a = clamp((t - T('And', 5) + 0.2) / 0.4)
        sp_, op_ = P(cam, *BR_SF), P(cam, *BR_OAK)
        if t < T('1936') + 0.2:
            ra = a * clamp((T('1936') + 0.2 - t) / 0.4)
            if t >= T('bridge') - 0.2: geo_route(c, gl, cam, arcpts(BR_SF, BR_OAK, 0.0), ease((t - T('bridge') + 0.2) / 1.2) * ra)
            late.append(lambda ra=ra: pill(img, (W / 2, 330), 'Order: BUILD A BRIDGE', accent=ACC_Y, size=50, sc=pop(t, T('Build') - 0.2) * ra))
            ep = (230, 1250); put('emperor_decree', ep[0], ep[1], 210 * ra, t, top=True)
            if t >= T('People') - 0.2: late.append(lambda ra=ra: pill(img, (W / 2, 445), 'People LAUGHED', accent=ACC_K, size=50, sc=pop(t, T('People') - 0.2) * ra))
        late.append(lambda sp_=sp_: pill(img, (sp_[0] - 60, sp_[1] + 80), 'San Francisco', accent=ACC_R, size=40, sc=pop(t, T('San', 3) - 0.2) if t >= T('bridge') else 0))
        late.append(lambda op_=op_: pill(img, (op_[0], op_[1] - 70), 'Oakland', accent=ACC_B, size=40, sc=pop(t, T('Oakland') - 0.2) if t >= T('Oakland') - 0.2 else 0))
        if t >= T('1936') - 0.2:
            ttl(img, '1936', t, T('1936') - 0.2, T('San', 4) - 0.1, 140, y=300, col=(255, 214, 0))
            bridge(c, gl, cam, ease((t - T('the', 7) + 0.1) / 1.6))
            if t >= T('Bay') - 0.2: late.append(lambda: pill(img, (W / 2, 450), 'THE BAY BRIDGE', accent=ACC_Y, size=60, sc=pop(t, T('Bay') - 0.2)))
            if t >= T('Just') - 0.3:
                put('emperor_pose', W - 210, 1240, 210 * eout((t - T('Just') + 0.3) / 0.4), t, top=True)
                late.append(lambda: pill(img, (W / 2, 330), 'Just like the Emperor ordered.', accent=ACC_G, size=46, sc=pop(t, T('Just') - 0.2)))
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
