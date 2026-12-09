from flat3d import merc, imerc
# ---------------- 1860 Chicago street layer (procedural ground under a tilted camera) ----------------
O_LON, O_LAT = -87.6294, 41.8857                 # Lake St & Dearborn St
O_Y = float(merc(O_LAT)); MPU = 111320 * math.cos(math.radians(O_LAT))     # metres per map unit
def L(xm, ym): return O_LON + xm / MPU, float(imerc(O_Y + ym / MPU))
XS = sorted(set([133, 250, 0, -157, -265, -373, -480, -590] + [-860 - 125 * k for k in range(14)] + [-1100 - 0]))   # N-S streets (m east of Dearborn)
YS = sorted(set([0, -156, -278, -400, -520, -640, -760, -880, -1000, -1120, -1240, -1360, -1480, -1600, 140] + [460 + 120 * k for k in range(12)]))
SHORE, RIV0, RIV1, SB0, SB1 = 420, 300, 360, -760, -700
_rng = np.random.RandomState(3)
def _noise(n=512, s=6):
    from scipy.ndimage import gaussian_filter
    a = gaussian_filter(_rng.rand(n, n), s, mode='wrap'); a = (a - a.mean()) / a.std(); return a.astype(np.float32)
N1, N2 = _noise(512, 10), _noise(512, 2)
def _near(v, lines, hw):
    d = np.full(v.shape, 1e9, np.float32)
    for q in lines: d = np.minimum(d, np.abs(v - q))
    return d
def street(cam, W=W, H=H):
    C, f, r, u = cam.basis(); th = math.tan(math.radians(cam.fov / 2))
    sx = ((np.arange(W) + 0.5) / W * 2 - 1) * th * W / H; sy = (1 - (np.arange(H) + 0.5) / H * 2) * th
    dx = f[0] + sx[None, :] * r[0] + sy[:, None] * u[0]; dy = f[1] + sx[None, :] * r[1] + sy[:, None] * u[1]; dz = f[2] + sx[None, :] * r[2] + sy[:, None] * u[2]
    t = -C[2] / np.minimum(dz, -1e-9)
    X = ((C[0] - O_LON) + t * dx) * MPU; Y = ((C[1] - O_Y) + t * dy) * MPU
    X = X.astype(np.float32); Y = Y.astype(np.float32)
    n1 = N1[(Y * 0.25).astype(np.int64) % 512, (X * 0.25).astype(np.int64) % 512]; n2 = N2[(Y * 4).astype(np.int64) % 512, (X * 4).astype(np.int64) % 512]
    out = np.empty((H, W, 3), np.float32)
    lot = np.array([124, 116, 78], np.float32); out[:] = lot + (n1[..., None] * 10 + n2[..., None] * 4) * np.array([1, 1, 0.8], np.float32)
    ex, ey = _near(X, XS, 10), _near(Y, YS, 10)
    st = (ex < 10) | (ey < 10); side = ((ex < 13.5) | (ey < 13.5)) & ~st
    mud = np.array([98, 74, 48], np.float32) + (n1[..., None] * 14 + n2[..., None] * 6) * np.array([1, 0.85, 0.6], np.float32)
    pud = (n1 > 0.9) & st; mud = np.where(pud[..., None], np.array([92, 86, 70], np.float32) + n2[..., None] * 3, mud)
    out = np.where(st[..., None], mud, out)
    plank = np.array([150, 118, 78], np.float32) * (0.92 + 0.08 * (np.floor(np.where(ey < 13.5, X, Y) * 3.3) % 2))[..., None] + n2[..., None] * 4
    out = np.where(side[..., None], plank, out)
    water = (X > SHORE) | ((Y > RIV0) & (Y < RIV1) & (X < SHORE)) | ((X > SB0) & (X < SB1) & (Y < RIV1))
    out = np.where(water[..., None], np.array([46, 98, 118], np.float32) + n1[..., None] * 5, out)
    dist = t * np.sqrt(dx * dx + dy * dy + dz * dz); fog = np.clip((dist / cam.dist - 1.2) / 1.8, 0, 0.45)[..., None]
    return out * (1 - fog) + np.array([170, 190, 200], np.float32) * fog
def base(cam):
    ga = clamp((0.45 - cam.dist) / 0.3)
    if ga >= 0.999: return Image.fromarray(street(cam).clip(0, 255).astype(np.uint8)).convert('RGBA')
    sat = NM.render(cam, W, H)
    if ga <= 0.001: return sat.convert('RGBA')
    out = np.asarray(sat).astype(np.float32) * (1 - ga) + street(cam) * ga
    return Image.fromarray(out.clip(0, 255).astype(np.uint8)).convert('RGBA')
def pxm(cam, lon, lat):
    a = P(cam, lon - 0.00002, lat); b = P(cam, lon + 0.00002, lat); return math.hypot(b[0] - a[0], b[1] - a[1]) / (0.00004 * MPU)
# ---------------- places ----------------
HOTEL = L(8, 32); HOTEL_CAM = Cm(*L(6, 17), 0.0018, 56)
BLOCK = L(-211, 34); CHI = (-87.63, 41.88)
WAGON = L(-157, -60); JACKB = L(-60, -110)
BLUE, RED, GOLD, GREEN = (0.25, 0.55, 1.0), (0.95, 0.25, 0.2), (1.0, 0.8, 0.1), (0.25, 0.8, 0.35)
ACC_R, ACC_B, ACC_G, ACC_Y, ACC_K, ACC_M = (220, 40, 50), (40, 90, 200), (40, 160, 70), (240, 170, 0), (110, 110, 120), (140, 95, 50)
HB = [L(-255, 12), L(-167, 12), L(-167, 70), L(-255, 70)]      # half block, Lake St north side, Clark -> LaSalle
ROLL = [[L(-800, -700), L(-600, -700), L(-600, -400), L(-373, -400)], [L(-50, -900), L(-50, -520), L(-265, -520)], [L(-700, -160), L(-480, -160), L(-480, -278)]]
# ---------------- camera ----------------
KEYS = [(0.0, Cm(*L(5, 15), 0.0019, 56)), (T('steps') - 0.3, HOTEL_CAM), (T('wasn\'t') + 0.2, Cm(*L(6, 15), 0.002, 56)), (T('inside') + 0.3, Cm(*L(6, 14), 0.0022, 55)),
        (T('swamp') + 0.1, Cm(-87.7, 41.85, 3.0, 40)), (T('streets') + 0.25, Cm(*L(-157, -63), 0.001, 56)), (T('spread') + 0.3, Cm(*L(-157, -64), 0.00098, 56)),
        (T('1856') + 0.6, Cm(*L(-120, -200), 0.012, 46)), (T('too') + 0.3, Cm(*L(-120, -200), 0.0115, 46)), (T('Workers') + 0.3, Cm(*L(-60, -106), 0.0018, 54)),
        (T('time', 2) + 0.4, Cm(*L(-60, -106), 0.0017, 54)), (T('1860') + 0.4, Cm(*L(-211, 30), 0.008, 44)), (T('six') - 0.1, Cm(*L(-211, 30), 0.0075, 44)),
        (T('men') + 0.5, Cm(*L(-211, 26), 0.0026, 54)), (T('watch') + 0.4, Cm(*L(-211, 24), 0.0029, 54)), (T('rolled') + 0.2, Cm(*L(-420, -400), 0.03, 42)),
        (T('Sometimes') - 0.2, Cm(*L(-420, -400), 0.029, 42)), (T('business') + 0.3, Cm(*L(-290, -398), 0.0013, 56)), (T('inside', 2) + 0.4, Cm(*L(-274, -398), 0.0013, 56)),
        (T('Tremont') - 0.1, Cm(*L(6, 14), 0.0024, 55)), (T('noticed') + 0.4, Cm(*L(6, 15), 0.0023, 56)), (T('Chicago', 3) + 0.4, Cm(-87.66, 41.86, 3.0, 42)), (END, Cm(-87.66, 41.86, 3.2, 42))]
def cam_at(t):
    for (t0, a), (t1, b) in zip(KEYS, KEYS[1:]):
        if t < t1: return a.lerp(b, ease((t - t0) / max(0.01, t1 - t0)))
    return KEYS[-1][1]
# ---------------- 2D cross-section cards ----------------
def _cr(): s = cairo.ImageSurface(cairo.FORMAT_ARGB32, 900, 620); return s, cairo.Context(s)
def _txt(c, x, y, s, size=28, col=(0.1, 0.1, 0.12), bold=True):
    c.select_font_face('Inter', cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL); c.set_font_size(size)
    e = c.text_extents(s); c.move_to(x - e.width / 2 - e.x_bearing, y - e.height / 2 - e.y_bearing); c.set_source_rgb(*col); c.show_text(s)
def _frame(c):
    c.new_path(); c.rectangle(0, 0, 900, 620); g = cairo.LinearGradient(0, 0, 0, 620); g.add_color_stop_rgb(0, 0.78, 0.88, 0.97); g.add_color_stop_rgb(1, 0.93, 0.95, 0.98); c.set_source(g); c.fill()
def _building(c, x0, x1, yb, h, lift=0.0, door_q=0.0):
    yb -= lift
    if lift > 1:
        c.rectangle(x0 + 10, yb, x1 - x0 - 20, lift); c.set_source_rgb(0.25, 0.2, 0.15); c.fill()
        for k in range(5):
            jx = x0 + 25 + k * (x1 - x0 - 50) / 4; c.rectangle(jx - 9, yb + 4, 18, lift - 4); c.set_source_rgb(0.35, 0.36, 0.4); c.fill()
    c.rectangle(x0, yb - h, x1 - x0, h); c.set_source_rgb(0.66, 0.32, 0.22); c.fill_preserve(); c.set_source_rgb(0.2, 0.1, 0.08); c.set_line_width(4); c.stroke()
    for r in range(3):
        for k in range(3):
            c.rectangle(x0 + 30 + k * (x1 - x0 - 60) / 3 + 8, yb - h + 25 + r * 62, 44, 40); c.set_source_rgb(0.15, 0.2, 0.28); c.fill()
    dx = (x0 + x1) / 2; c.rectangle(dx - 26, yb - 70, 52, 70); c.set_source_rgb(0.3, 0.16, 0.08); c.fill()
    if door_q > 0:
        c.new_path(); c.arc(dx, yb - 35, 62 * door_q, 0, 6.3); c.set_source_rgba(0.9, 0.15, 0.15, 1); c.set_line_width(8); c.stroke()
        _txt(c, dx + 70, yb - 120, '?', 90 * door_q, (0.9, 0.15, 0.15))
def _man(c, x, y, s=1.0, col=(0.1, 0.1, 0.12)):
    c.set_source_rgb(*col); c.new_path(); c.arc(x, y - 78 * s, 13 * s, 0, 6.3); c.fill()
    c.rectangle(x - 12 * s, y - 64 * s, 24 * s, 38 * s); c.fill(); c.rectangle(x - 10 * s, y - 28 * s, 8 * s, 28 * s); c.fill(); c.rectangle(x + 2 * s, y - 28 * s, 8 * s, 28 * s); c.fill()
    c.rectangle(x - 16 * s, y - 92 * s, 32 * s, 4 * s); c.fill(); c.rectangle(x - 10 * s, y - 112 * s, 20 * s, 21 * s); c.fill()
def section(img, t, cy, sc):
    if sc <= 0.02: return
    s, c = _cr(); _frame(c); yg = 470
    kp = ease((t - T('Lay') + 0.1) / 0.7); kb = ease((t - T('Bury') + 0.1) / 0.6); kr = ease((t - T('raise') + 0.1) / 0.8)
    kq = clamp((t - T('buildings') + 0.3) / 0.3) * clamp((T('Lift') + 0.3 - t) / 0.3); kl = ease((t - T('Lift') + 0.1) / 1.0)
    c.rectangle(0, yg, 900, 150); c.set_source_rgb(0.45, 0.36, 0.25); c.fill()                     # old ground
    c.rectangle(330, yg - 10, 570, 10); c.set_source_rgb(0.36, 0.27, 0.17); c.fill()             # old muddy street
    _txt(c, 760, yg + 40, 'old street', 35, (1, 1, 1))
    px = 960 - 350 * kp
    if kp > 0:
        c.new_path(); c.arc(px, yg - 46, 38, 0, 6.3); c.set_source_rgb(0.55, 0.35, 0.22); c.fill_preserve(); c.set_source_rgb(0.2, 0.12, 0.08); c.set_line_width(5); c.stroke()
        c.new_path(); c.arc(px, yg - 46, 24, 0, 6.3); c.set_source_rgb(0.15, 0.1, 0.07); c.fill()
        if kb < 0.3: _txt(c, px, yg - 120, 'new sewer', 37)
    lift = 120
    if kb > 0:
        top = yg - 10 - lift * kb; c.rectangle(330, top, 570, yg - 10 - top + 1); c.set_source_rgba(0.6, 0.47, 0.3, 1); c.fill()
        c.new_path(); c.arc(px, yg - 46, 38, 0, 6.3); c.set_source_rgba(0.55, 0.35, 0.22, 0.35 * (1 - kb) + 0.25); c.fill()
        if kb > 0.6: _txt(c, 610, yg - 70, 'sewer, buried', 32, (0.25, 0.15, 0.08))
    if kr > 0:
        ny = yg - 10 - lift; c.rectangle(330, ny - 8, 570, 10); c.set_source_rgb(0.38, 0.38, 0.4); c.fill()
        ax = 860; c.set_source_rgb(0.9, 0.15, 0.15); c.set_line_width(6); c.move_to(ax, yg - 10); c.line_to(ax, yg - 10 - lift * kr); c.stroke()
        c.move_to(ax - 14, yg - 10 - lift * kr + 18); c.line_to(ax, yg - 10 - lift * kr); c.line_to(ax + 14, yg - 10 - lift * kr + 18); c.stroke()
        _txt(c, 700, ny - 40, '+ several feet', 43, (0.85, 0.12, 0.12)); _man(c, 500, ny - 8, 0.9 * kr)
        _txt(c, 760, ny + 30, 'new street', 32, (1, 1, 1))
    _building(c, 60, 320, yg, 250, lift * kl, kq)
    if kl > 0.95: _txt(c, 190, 80, 'LIFTED!', 59, (0.15, 0.6, 0.25))
    c.rectangle(0, 0, 900, 620); c.set_source_rgb(0.12, 0.12, 0.14); c.set_line_width(10); c.stroke()
    im = TO._pil(s); paste(img, im, W / 2, cy, sc)
def section2(img, t, cy, sc):
    if sc <= 0.02: return
    s, c = _cr(); _frame(c); yt = 330; yo = 470; k = ease((t - T('old') + 0.2) / 0.8)
    c.rectangle(0, yt, 900, 290); c.set_source_rgb(0.5, 0.42, 0.3); c.fill(); c.rectangle(0, yt - 10, 900, 12); c.set_source_rgb(0.4, 0.4, 0.42); c.fill()
    _txt(c, 690, yt - 40, 'today', 40); _man(c, 450, yt - 10, 1.4, (0.12, 0.12, 0.16))
    if k > 0:
        c.set_dash([22, 14]); c.set_source_rgba(1, 0.85, 0.1, k); c.set_line_width(7); c.move_to(0, yo); c.line_to(900 * k, yo); c.stroke(); c.set_dash([])
        _txt(c, 450, yo + 45, '1850s street level', 45, (1, 0.9, 0.2))
        c.set_source_rgb(0.9, 0.15, 0.15); c.set_line_width(6); c.move_to(600, yt); c.line_to(600, yo); c.stroke()
        _txt(c, 700, (yt + yo) / 2, 'several feet', 37, (1, 1, 1))
    c.rectangle(0, 0, 900, 620); c.set_source_rgb(0.12, 0.12, 0.14); c.set_line_width(10); c.stroke()
    paste(img, TO._pil(s), W / 2, cy, sc)
def bracket(c, x, y0, y1, k, col=(1, 0.2, 0.2)):
    if k <= 0: return
    y1 = y0 + (y1 - y0) * k
    for lw, cc in ((12, (0.05, 0.05, 0.08)), (6, col)):
        c.new_path(); c.move_to(x - 16, y0); c.line_to(x, y0); c.line_to(x, y1); c.line_to(x - 16, y1); c.set_source_rgb(*cc); c.set_line_width(lw); c.stroke()
def gpoly(c, gl, cam, pts, col, a):
    if a <= 0: return
    q = [P(cam, *p) for p in pts]
    for ctx, fillc, lw in ((c, True, 5), (gl, False, 16)):
        ctx.new_path(); [ctx.line_to(*p) for p in q]; ctx.close_path()
        if fillc: ctx.set_source_rgba(*col, 0.35 * a); ctx.fill_preserve(); ctx.set_source_rgba(1, 1, 1, a); ctx.set_line_width(lw); ctx.stroke()
        else: ctx.set_source_rgba(*col, 0.9 * a); ctx.set_line_width(lw); ctx.stroke()
def gap_poly(cam, ctr, fl, fr, up, a, key, posts):
    """dark gap + jack posts under a lifted building: front-left / front-right ground corners (metres from ctr)"""
    if up <= 1 or a <= 0: return
    ox, oy = (ctr[0] - O_LON) * MPU, (float(merc(ctr[1])) - O_Y) * MPU
    A, B = P(cam, *L(ox + fl[0], oy + fl[1])), P(cam, *L(ox + fr[0], oy + fr[1]))
    def fn(img_, A=A, B=B, up=up, a=a):
        d = ImageDraw.Draw(img_); d.polygon([A, B, (B[0], B[1] - up), (A[0], A[1] - up)], fill=(48, 38, 28, int(255 * a)))
        d.line([A, B], fill=(30, 22, 16, int(255 * a)), width=3)
        for k in range(posts + 1):
            u = k / posts; x, y = A[0] + (B[0] - A[0]) * u, A[1] + (B[1] - A[1]) * u; w = max(2, up * 0.08)
            d.rectangle([x - w, y - up * 0.55, x + w, y], fill=(120, 122, 130, int(255 * a))); d.rectangle([x - w * 1.8, y - up, x + w * 1.8, y - up * 0.55], fill=(140, 100, 60, int(255 * a)))
    DRAW.append((key, fn))
# ---------------- frame ----------------
def lift_hotel(t):
    if t < T('Every') - 0.1: return 0.0
    if t < T('He', 2): return 0.65 * ease((t - T('Every') + 0.1) / (T('head') - T('Every') + 0.3))
    return 0.65 + 0.35 * ease((t - T('He', 2)) / 3.0)
def frame(t):
    SLOTS.clear(); OCC.clear(); DRAW.clear(); cam = cam_at(t)
    img = Image.new('RGBA', (W, H), (0, 0, 0, 255)) if DRY[0] else base(cam)
    s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); c = cairo.Context(s); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
    gs = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); gl = cairo.Context(gs); gl.set_line_cap(cairo.LINE_CAP_ROUND); gl.set_line_join(cairo.LINE_JOIN_ROUND)
    late = []
    ttl = lambda *q, **kw: late.append(lambda: title(*q, **kw))
    def hotel_scene(a, guest=None, workers=0.0, tag=None):
        m = pxm(cam, *HOTEL); hp = P(cam, *HOTEL); lf = lift_hotel(t); up = lf * 3.0 * m      # 6 ft lift, drawn 3x so it reads on screen
        put('tremont', hp[0], hp[1] - up, m * a, occ=False)
        gap_poly(cam, HOTEL, (-22.3, -6.8), (16.5, -16.5), up, a, hp[1] + 0.5, 16)
        stp = P(cam, *L(4.8, 18.6))
        def steps(img_, stp=stp, up=up, m=m, a=a):
            d = ImageDraw.Draw(img_); w = 7.5 * m; hh = up + 0.9 * m; n = 6
            for k in range(n):
                y0 = stp[1] - hh * (k + 1) / n; y1 = stp[1] - hh * k / n; inset = k * w * 0.05
                d.rectangle([stp[0] - w / 2 + inset, y0, stp[0] + w / 2 - inset, y1], fill=(214 - k * 6, 204 - k * 6, 180 - k * 6, int(255 * a)), outline=(120, 110, 95, int(255 * a)), width=2)
        DRAW.append((stp[1] + 1, steps))
        if workers > 0:
            for k in range(7):
                q = P(cam, *L(-16 + k * 4.8, 11.0 - k * 1.2)); put('jack_worker', q[0], q[1], m * 3.2 * workers, t, fps=24, phase=0.0, top=True)
        return m, hp, up, stp
    # ======== COLD OPEN: the guest and the steeper steps ========
    if t < T('Here\'s') + 0.2:
        a = clamp((T('Here\'s') + 0.2 - t) / 0.5)
        wk = clamp((t - T('wasn\'t') + 0.2) / 0.5)
        m, hp, up, stp = hotel_scene(a, workers=wk * a)
        ttl(img, '1861', t, 0.0, T('man') - 0.1, 150, y=300, col=(255, 214, 0))
        gx = P(cam, *L(-10 + 9 * ease(t / 3.0), 16.0)) if t < T('Every') else P(cam, *L(-1.0, 16.5))
        if t < T('Every') - 0.1: put('guest_walk', gx[0], gx[1], m * 5.5 * a, t, top=True)
        else: put('guest_puzzled', gx[0], gx[1], m * 5.5 * a, t, top=True)
        if T('fancy') - 0.3 <= t < T('Every') + 0.2: late.append(lambda: pill(img, (W / 2, 330), 'a fancy Chicago hotel', accent=ACC_Y, size=46, sc=pop(t, T('fancy') - 0.2) * clamp((T('Every') + 0.2 - t) / 0.3)))
        days = [(T('Every'), 'DAY 1'), (T('steps') + 0.2, 'DAY 2'), (T('little') + 0.1, 'DAY 3'), (T('By'), 'DAY 4'), (T('checks', 2), 'CHECK-OUT')]
        for i, (t0, lab) in enumerate(days):
            t1 = days[i + 1][0] if i + 1 < len(days) else T('He', 2) - 0.1
            if t0 - 0.1 <= t < t1: late.append(lambda lab=lab, t0=t0: pill(img, (W / 2, 330), lab, accent=ACC_K, size=56, sc=pop(t, t0 - 0.1)))
        if T('steeper') - 0.3 <= t < T('By'):
            late.append(lambda stp=stp: pill(img, (stp[0] + 230, stp[1] - 60), 'steeper...', accent=ACC_R, size=40, sc=pop(t, T('steeper') - 0.3)))
        if T('windows') - 0.2 <= t < T('He', 2):
            wp = P(cam, *L(-0.3, 21.7)); kc = ease((t - T('windows') + 0.2) / 0.6); rr = 30 + 1.2 * m
            def ring(wp=wp, up=up, m=m, kc=kc, rr=rr):
                d = ImageDraw.Draw(img); cx, cy = wp[0], wp[1] - up - 1.6 * m
                d.arc([cx - rr, cy - rr, cx + rr, cy + rr], -110, -110 + 380 * kc, fill=(255, 214, 0, 255), width=9)
            late.insert(0, ring)
            late.append(lambda wp=wp, up=up, m=m: pill(img, (wp[0] - 40, wp[1] - up - 4.2 * m - 40), 'above his head?!', accent=ACC_R, size=40, sc=pop(t, T('above') - 0.2)))
        late.append(lambda gx=gx, m=m: say(img, 'wait', 'Wait. Was that window\nalways up there?', (gx[0] + 30, gx[1] - 12.5 * m), t, T('Wait') - 0.1, T('He', 2) - 0.05, tail='left', size=40))
        if t >= T('whole') - 0.2:
            late.append(lambda a=a: pill(img, (W / 2, 330), 'THE WHOLE HOTEL WAS LIFTED', accent=ACC_R, size=44, sc=pop(t, T('whole') - 0.2) * a))
            if t >= T('him') - 0.2: late.append(lambda a=a: pill(img, (W / 2, 450), '...with him INSIDE', accent=ACC_Y, size=48, sc=pop(t, T('him') - 0.2) * a))
        if T('He', 2) - 0.2 <= t < T('whole') - 0.1:
            late.append(lambda: pill(img, (W / 2, 330), 'Not his imagination.', accent=ACC_K, size=46, sc=pop(t, T('He', 2) - 0.1)))
    # ======== WHY: a swamp, rivers of mud ========
    if T('Here\'s') - 0.3 <= t < T('So') + 0.6:
        a = clamp((t - T('Here\'s') + 0.3) / 0.4) * clamp((T('So') + 0.6 - t) / 0.5)
        if t < T('streets') - 0.2:
            cp = P(cam, *CHI); k = clamp((t - T('built') + 0.3) / 0.5)
            if cam.dist > 0.2:
                pulse(c, cp[0], cp[1], t); circle(c, gl, cp[0] + 20, cp[1], 170, ease((t - T('swamp') + 0.3) / 0.6), col=(0.55, 0.75, 0.3))
                late.append(lambda cp=cp: pill(img, (cp[0] - 60, cp[1] + 80), 'Chicago', accent=ACC_R, size=44, sc=pop(t, T('Chicago', 2) - 0.2)))
                late.append(lambda cp=cp, k=k: pill(img, (cp[0] + 40, cp[1] - 230), 'built on a SWAMP', accent=(90, 140, 60), size=46, sc=pop(t, T('swamp') - 0.2) * k))
                late.append(lambda: pill(img, (W / 2 + 200, 600), 'Lake Michigan', accent=ACC_B, size=36, sc=pop(t, T('Chicago', 2)) * clamp((T('streets') - 0.3 - t) / 0.3)))
        else:
            m = pxm(cam, *WAGON); wp = P(cam, *WAGON)
            put('wagon_stuck', wp[0], wp[1], m * 2.4 * a, t, fps=16)
            late.append(lambda a=a: pill(img, (W / 2, 330), 'Streets = rivers of MUD', accent=ACC_M, size=48, sc=pop(t, T('rivers') - 0.2) * a))
            if t >= T('Dirty') - 0.3:
                for k_, (dx_, dy_) in enumerate(((-9, -7), (8, -9), (11, 4), (-12, 6))):
                    q = P(cam, *L(-157 + dx_, -60 + dy_)); r_ = 0.9 * m * (2.2 + 0.25 * math.sin(t * 3 + k_))
                    c.save(); c.translate(*q); c.scale(1, 0.45); c.new_path(); c.arc(0, 0, r_ * 1.4, 0, 6.3); c.restore(); c.set_source_rgba(0.45, 0.6, 0.2, 0.55 * a * clamp((t - T('Dirty') + 0.3) / 0.4)); c.fill()
                late.append(lambda a=a: pill(img, (W / 2, 450), 'Dirty water sat there', accent=(90, 140, 60), size=42, sc=pop(t, T('Dirty') - 0.2) * a))
            if t >= T('disease') - 0.2:
                late.append(lambda a=a: pill(img, (W / 2, 565), 'Disease spread (1854: cholera)', accent=ACC_R, size=40, sc=pop(t, T('disease') - 0.2) * a))
    # ======== 1856: THE PLAN (cross-section) ========
    if T('So') - 0.2 <= t < T('Workers') + 0.3:
        a = clamp((t - T('So') + 0.2) / 0.4) * clamp((T('Workers') + 0.3 - t) / 0.4)
        ttl(img, '1856', t, T('1856') - 0.2, T('Lay') - 0.1, 140, y=300, col=(255, 214, 0))
        if t < T('Lay') - 0.1: late.append(lambda a=a: pill(img, (W / 2, 450), 'a WILD plan', accent=ACC_R, size=56, sc=pop(t, T('wild') - 0.2) * a))
        if t >= T('Lay') - 0.4: late.append(lambda a=a: section(img, t, 720, pop(t, T('Lay') - 0.4) * a))
        if t >= T('Easy') - 0.2: late.append(lambda a=a: pill(img, (W / 2, 330), 'Easy. LIFT THEM TOO.', accent=ACC_G, size=52, sc=pop(t, T('Easy') - 0.2) * a))
        elif t >= T('buildings') - 0.3: late.append(lambda a=a: pill(img, (W / 2, 330), 'But... the buildings?', accent=ACC_R, size=50, sc=pop(t, T('buildings') - 0.3) * a))
    # ======== JACKSCREWS, ALL TOGETHER ========
    if T('Workers') - 0.3 <= t < T('In', 2) + 0.4:
        a = clamp((t - T('Workers') + 0.3) / 0.4) * clamp((T('In', 2) + 0.4 - t) / 0.4)
        m = pxm(cam, *JACKB); bp = P(cam, *L(-60, -100))
        turns = max(0.0, t - T('together') + 0.2); lf = (math.floor(turns / 1.0) + ease((turns % 1.0) / 0.5)) * 0.35 * m if turns > 0 else 0
        put('block', bp[0], bp[1] - lf, m * 0.62 * a, occ=False)
        gap_poly(cam, L(-60, -100), (-30.77 * 0.62, -1.68 * 0.62), (28.33 * 0.62, -12.1 * 0.62), lf, a, bp[1] + 0.5, 10)
        for k in range(6):
            q = P(cam, *L(-76 + k * 6.4, -114.5)); on = t >= T('jackscrews') - 0.3 + k * 0.08
            put('jack_worker', q[0], q[1], m * 3.0 * a * (eout((t - T('jackscrews') + 0.3 - k * 0.08) / 0.3) if on else 0), (t - T('together')) if t >= T('together') else 0.0, fps=24, top=True)
        late.append(lambda a=a: pill(img, (W / 2, 330), 'JACKSCREWS', accent=ACC_K, size=54, sc=pop(t, T('jackscrews') - 0.2) * a))
        if t >= T('together') - 0.2: late.append(lambda a=a: pill(img, (W / 2, 450), 'all together...', accent=ACC_B, size=46, sc=pop(t, T('together') - 0.2) * a))
        if t >= T('tiny') - 0.2: late.append(lambda a=a: pill(img, (W / 2, 565), 'a TINY bit at a time', accent=ACC_Y, size=46, sc=pop(t, T('tiny') - 0.2) * a))
    # ======== 1860: LAKE STREET ========
    if T('In', 2) - 0.2 <= t < T('Smaller') + 0.4:
        a = clamp((t - T('In', 2) + 0.2) / 0.4) * clamp((T('Smaller') + 0.4 - t) / 0.4)
        ttl(img, '1860', t, T('1860') - 0.2, T('six') - 0.1, 140, y=300, col=(255, 214, 0))
        if t < T('men') + 0.6:
            ma = a * clamp((T('men') + 0.6 - t) / 0.4)
            gpoly(c, gl, cam, HB, GOLD, ma * clamp((t - T('half') + 0.3) / 0.4) if t >= T('half') - 0.3 else ma * clamp((t - T('1860')) / 0.5))
            for lab, p_, acc in (('Lake St', L(-330, 0), ACC_K), ('Clark St', L(-157, -50), ACC_K), ('LaSalle St', L(-265, -50), ACC_K)):
                q = P(cam, *p_); late.append(lambda q=q, lab=lab, acc=acc, ma=ma: pill(img, q, lab, accent=acc, size=32, sc=pop(t, T('1860') + 0.2) * ma))
        m = pxm(cam, *BLOCK); bp = P(cam, *BLOCK)
        prog = ease((t - T('lifted', 2) + 0.2) / (T('days') - T('lifted', 2) + 0.4)); lf = prog * 1.42 * 3 * m
        ba = a * clamp((t - T('six') + 0.3) / 0.5)
        if ba > 0:
            put('block', bp[0], bp[1] - lf, m * 1.0 * ba, occ=False)
            gap_poly(cam, BLOCK, (-30.77, -1.68), (28.33, -12.1), lf, ba, bp[1] + 0.5, 18)
            for k in range(8):
                q = P(cam, *L(-236 + k * 7.0, 24.0)); put('jack_worker', q[0], q[1], m * 3.0 * ba, t, fps=24, phase=(k % 3) * 0.1, top=True)
            stats = [('six', 1, '600 MEN', ACC_B), ('Six', 2, '6,000 JACKS', ACC_K), ('Four', 1, '4 ft 8 in UP', ACC_R), ('five', 1, 'in 5 DAYS', ACC_G)]
            for i, (w_, n_, lab, acc) in enumerate(stats):
                t0 = T(w_, n_)
                if t0 - 0.2 <= t < T('Thousands') - 0.1:
                    late.append(lambda i=i, lab=lab, acc=acc, t0=t0, ba=ba: pill(img, (W / 2 - 210 + (i % 2) * 420, 330 + (i // 2) * 115), lab, accent=acc, size=50, sc=pop(t, t0 - 0.2) * ba))
            if t >= T('Four') - 0.2:
                ex = bp[0] + 31 * m; bracket(c, ex, bp[1] + 2, bp[1] - lf, clamp((t - T('Four') + 0.2) / 0.4) * ba)
            if t >= T('shops') - 0.3:
                q = P(cam, *L(-200, 21)); put('shopkeeper', q[0], q[1], m * 3.2 * ba * eout((t - T('shops') + 0.3) / 0.3), t, top=True)
                late.append(lambda ba=ba: pill(img, (W / 2, 330 + 115 * 2), 'Shops NEVER closed', accent=ACC_G, size=48, sc=pop(t, T('never') - 0.2) * ba * clamp((T('Thousands') - 0.1 - t) / 0.2) if t < T('Thousands') else 0))
            if t >= T('Thousands') - 0.3:
                for k in range(11):
                    q = P(cam, *L(-246 + k * 6.2 + (k % 2) * 2, 17.5 - (k % 2) * 3.0)); nm = ('crowd_a', 'crowd_b', 'crowd_c')[k % 3]
                    put(nm, q[0], q[1], m * 3.2 * ba * eout((t - T('Thousands') + 0.3 - k * 0.04) / 0.3), t, phase=k * 0.11, top=True)
                late.append(lambda ba=ba: pill(img, (W / 2, 330), 'Crowds of THOUSANDS came to watch', accent=ACC_Y, size=40, sc=pop(t, T('Thousands') - 0.2) * ba))
    # ======== WOODEN BUILDINGS ROLLED ACROSS TOWN ========
    if T('Smaller') - 0.3 <= t < T('And', 4) + 0.4:
        a = clamp((t - T('Smaller') + 0.3) / 0.4) * clamp((T('And', 4) + 0.4 - t) / 0.4)
        late.append(lambda a=a: pill(img, (W / 2, 330), 'Wooden buildings: ROLLED on logs', accent=ACC_M, size=42, sc=pop(t, T('rolled') - 0.3) * a))
        if cam.dist > 0.008:
            for i, rt in enumerate(ROLL):
                k = ease((t - T('rolled') + 0.3 - i * 0.2) / 2.2); e = geo_route(c, gl, cam, rt, k) if k > 0 else None
                if e: put('house_roll', e[0], e[1], pxm(cam, *rt[0]) * 20 * a, t, top=True)
        else:
            u = (t - T('business') + 0.4); hp_ = L(-300 + 11 * u, -404); q = P(cam, *hp_); m = pxm(cam, *hp_)
            put('house_roll', q[0], q[1], m * 2.4 * a, t, top=True)
            late.append(lambda a=a: pill(img, (W / 2, 450), 'Business still going on INSIDE', accent=ACC_G, size=42, sc=pop(t, T('business') - 0.2) * a))
    # ======== THE TREMONT HOUSE ========
    if T('And', 4) - 0.3 <= t < T('So', 2) + 0.4:
        a = clamp((t - T('And', 4) + 0.3) / 0.4) * clamp((T('So', 2) + 0.4 - t) / 0.4)
        m, hp, up, stp = hotel_scene(a, workers=a * clamp((T('Most') - t) / 0.5))
        late.append(lambda a=a: pill(img, (W / 2, 330), 'THE TREMONT HOUSE (1861)', accent=ACC_Y, size=48, sc=pop(t, T('Tremont') - 0.2) * a))
        if t >= T('floors') - 0.3: late.append(lambda a=a: pill(img, (W / 2 - 200, 450), '6 floors of brick', accent=ACC_M, size=42, sc=pop(t, T('floors') - 0.3) * a))
        if t >= T('raised') - 0.2:
            late.append(lambda a=a: pill(img, (W / 2 + 230, 450), '+6 FEET', accent=ACC_R, size=50, sc=pop(t, T('raised') - 0.2) * a))
            bracket(c, hp[0] + 25 * m, hp[1] + 2, hp[1] - up, clamp((t - T('raised') + 0.2) / 0.5) * a)
        if t >= T('Most') - 0.3:
            gx = P(cam, *L(-1.0, 16.5)); put('guest_puzzled', gx[0], gx[1], m * 5.5 * a * eout((t - T('Most') + 0.3) / 0.3), t, top=True)
            late.append(lambda a=a: pill(img, (W / 2, 565), 'Most guests NEVER noticed', accent=ACC_G, size=46, sc=pop(t, T('Most') - 0.2) * a))
    # ======== ENDING: under your feet ========
    if t >= T('So', 2) - 0.3:
        a = clamp((t - T('So', 2) + 0.3) / 0.5)
        if t < T('old') - 0.3:
            cp = P(cam, *CHI)
            if cam.dist > 0.1: pulse(c, cp[0], cp[1], t); late.append(lambda cp=cp: pill(img, (cp[0], cp[1] + 70), 'Downtown Chicago today', accent=ACC_B, size=42, sc=pop(t, T('downtown') - 0.2)))
        if t >= T('remember') - 0.3: late.append(lambda: pill(img, (W / 2, 330), 'remember...', accent=ACC_K, size=48, sc=pop(t, T('remember') - 0.2)))
        if t >= T('old') - 0.5: late.append(lambda: section2(img, t, 760, pop(t, T('old') - 0.5)))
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
def geo_route(c, gl, cam, pts, k, dash=True):
    return route(c, gl, [P(cam, *p) for p in pts], k, dash)
if __name__ == '__main__':
    if sys.argv[1] == 'frames':
        for tt in map(float, sys.argv[3:]): frame(tt).save(f'{sys.argv[2]}_{tt:05.1f}.png')
    else:
        a, b = (float(sys.argv[2]), float(sys.argv[3])) if len(sys.argv) > 3 else (0, END)
        enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '16', '-pix_fmt', 'yuv420p', sys.argv[1]], stdin=subprocess.PIPE)
        for fi in range(int(round(a * FPS)), int(round(min(b, END) * FPS))):
            enc.stdin.write(np.asarray(frame(fi / FPS)).tobytes())
        enc.stdin.close(); enc.wait()
