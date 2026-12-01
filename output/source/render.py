import cairo, math, random, sys
W, H = 1080, 1920
FPS = 30
DUR = 16.5
PI = math.pi

# ---------------------------------------------------------------- helpers
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, k): return a + (b - a) * k
def ease_io(k): k = clamp(k); return k * k * (3 - 2 * k)
def ease_out(k): k = clamp(k); return 1 - (1 - k) ** 3
def ease_in(k): k = clamp(k); return k ** 3
def back_out(k, s=1.9):
    k = clamp(k) - 1
    return k * k * ((s + 1) * k + s) + 1
def elastic(k):
    k = clamp(k)
    if k in (0, 1): return k
    return 2 ** (-10 * k) * math.sin((k - 0.075) * 2 * PI / 0.3) + 1
def seg(t, a, b): return clamp((t - a) / (b - a))
def kf(t, keys):
    """keys: [(time, value, easefn)] value may be float or tuple"""
    if t <= keys[0][0]: return keys[0][1]
    for i in range(len(keys) - 1):
        t0, v0, _ = keys[i]; t1, v1, e = keys[i + 1]
        if t0 <= t <= t1:
            k = (e or ease_io)((t - t0) / max(1e-6, t1 - t0))
            if isinstance(v0, tuple): return tuple(lerp(a, b, k) for a, b in zip(v0, v1))
            return lerp(v0, v1, k)
    return keys[-1][1]
def hexc(h, a=1.0):
    h = h.lstrip('#'); return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)
def mix(c1, c2, k): return tuple(lerp(a, b, k) for a, b in zip(c1, c2))
def noise1(t, seed=0.0):
    return (math.sin(t * 12.9898 + seed) * 0.5 + math.sin(t * 7.233 + seed * 3.1) * 0.3 + math.sin(t * 23.1 + seed * 1.7) * 0.2)

INK = (0.07, 0.06, 0.09, 1)
LW = 6.5

def fill_stroke(ctx, fill, lw=LW, stroke=INK):
    if fill is not None:
        ctx.set_source_rgba(*fill); ctx.fill_preserve()
    if lw:
        ctx.set_source_rgba(*stroke); ctx.set_line_width(lw)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
    else:
        ctx.new_path()

def rrect(ctx, x, y, w, h, r):
    r = min(r, w / 2, h / 2)
    ctx.new_sub_path()
    ctx.arc(x + w - r, y + r, r, -PI / 2, 0)
    ctx.arc(x + w - r, y + h - r, r, 0, PI / 2)
    ctx.arc(x + r, y + h - r, r, PI / 2, PI)
    ctx.arc(x + r, y + r, r, PI, 1.5 * PI)
    ctx.close_path()

def ellipse(ctx, x, y, rx, ry):
    ctx.save(); ctx.translate(x, y); ctx.scale(max(rx, 0.01), max(ry, 0.01))
    ctx.new_sub_path(); ctx.arc(0, 0, 1, 0, 2 * PI); ctx.restore()

def line(ctx, pts, lw=LW, col=INK):
    ctx.move_to(*pts[0])
    for p in pts[1:]: ctx.line_to(*p)
    ctx.set_source_rgba(*col); ctx.set_line_width(lw)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()

def curve(ctx, p0, c1, c2, p1, lw=LW, col=INK):
    ctx.move_to(*p0); ctx.curve_to(*c1, *c2, *p1)
    ctx.set_source_rgba(*col); ctx.set_line_width(lw); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()

def radial_light(ctx, x, y, r, col, a, op=cairo.OPERATOR_ADD):
    g = cairo.RadialGradient(x, y, 0, x, y, r)
    g.add_color_stop_rgba(0, col[0], col[1], col[2], a)
    g.add_color_stop_rgba(0.45, col[0], col[1], col[2], a * 0.45)
    g.add_color_stop_rgba(1, col[0], col[1], col[2], 0)
    ctx.save(); ctx.set_operator(op); ctx.set_source(g)
    ctx.arc(x, y, r, 0, 2 * PI); ctx.fill(); ctx.restore()

def text_path(ctx, s, size, font="Bangers"):
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    ext = ctx.text_extents(s)
    return ext

def comic_text(ctx, s, x, y, size, fill, outline=INK, ow=None, rot=0, scale=1.0, alpha=1.0,
               font="Bangers", shadow=True, track=0):
    if alpha <= 0 or scale <= 0.001: return
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(scale, scale)
    ctx.select_font_face(font, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(size)
    ext = ctx.text_extents(s)
    ow = ow if ow is not None else size * 0.16
    def path():
        ctx.new_path(); ctx.move_to(-ext.width / 2 - ext.x_bearing, -ext.height / 2 - ext.y_bearing)
        ctx.text_path(s)
    ctx.push_group()
    if shadow:
        ctx.save(); ctx.translate(size * 0.05, size * 0.07); path()
        ctx.set_source_rgba(0, 0, 0, 0.55); ctx.set_line_width(ow * 2); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke_preserve(); ctx.fill(); ctx.restore()
    path(); ctx.set_source_rgba(*outline); ctx.set_line_width(ow * 2); ctx.set_line_join(cairo.LINE_JOIN_ROUND); ctx.stroke()
    path(); ctx.set_source_rgba(*fill); ctx.fill()
    # small highlight band
    path(); ctx.clip()
    ctx.set_source_rgba(1, 1, 1, 0.22)
    ctx.rectangle(-ext.width, -ext.height / 2 - 2, ext.width * 2, ext.height * 0.28); ctx.fill()
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)
    ctx.restore()

# ---------------------------------------------------------------- timeline values
HUS_BASE = (680.0, 1050.0)

def husband_head_pos(t):
    hx, hy = HUS_BASE
    # sit up after hit
    hy = kf(t, [(0, 1050, None), (13.05, 1050, None), (13.4, 945, back_out), (99, 945, None)])
    # giggle shake
    if 2.3 < t < 3.7: hy += math.sin(t * 52) * 5 * (1 - abs((t - 3.0) / 0.7))
    if 8.7 < t < 9.6: hy += math.sin(t * 50) * 4 * (1 - abs((t - 9.15) / 0.45))
    # impact squash push down
    if 12.70 < t < 13.0: hy += 28 * (1 - seg(t, 12.7, 13.0))
    # tremble
    if t > 13.4: hx += math.sin(t * 70) * 3.2; hy += math.sin(t * 61) * 1.5
    elif 10.0 < t < 12.6: hx += math.sin(t * 64) * 1.6
    return hx, hy

def phone_state(t):
    """returns (visible, on, x_off, y_off, angle) relative to head"""
    if t < 4.75: return True, True, 0, 0, 0
    if t < 4.95:
        k = ease_in(seg(t, 4.75, 4.95)); return True, False, -10 * k, 230 * k, 0.3 * k
    if t < 8.25: return False, False, 0, 230, 0.3
    if t < 8.45:
        k = ease_out(seg(t, 8.25, 8.45)); return True, t > 8.38, -10 * (1 - k), 230 * (1 - k), 0.3 * (1 - k)
    if t < 12.72: return True, True, 0, 0, 0
    return False, False, 0, 0, 0

def phone_fly(t):
    if not (12.72 <= t <= 13.5): return None
    k = (t - 12.72)
    x = 800 + 900 * k
    y = 1130 - 1250 * k + 1300 * k * k
    return x, y, k * 18

def wife_state(t):
    """x, feet y, scale, facing, visible, front_layer"""
    vis = t >= 4.3
    x = kf(t, [(0, 232, None), (7.3, 232, None), (7.95, 105, ease_io), (9.1, 105, None), (9.3, 232, ease_out),
               (12.0, 232, None), (12.42, 380, ease_in_out_fast), (99, 380, None)])
    fy = kf(t, [(0, 1262, None), (12.0, 1262, None), (12.42, 1520, ease_in_out_fast), (99, 1520, None)])
    sc = kf(t, [(0, 1.0, None), (12.0, 1.0, None), (12.42, 1.22, ease_in_out_fast), (99, 1.22, None)])
    face = kf(t, [(0, 1, None), (6.95, 1, None), (7.2, -1, ease_io), (9.1, -1, None), (9.2, 1, ease_out), (99, 1, None)])
    if 7.3 < t < 7.95: fy -= abs(math.sin((t - 7.3) * PI * 3.2)) * 10
    if 12.0 < t < 12.42: fy -= abs(math.sin((t - 12.0) * PI * 6)) * 18
    front = t >= 11.98
    return x, fy, sc, face, vis, front

def ease_in_out_fast(k):
    k = clamp(k); return ease_io(k) * 0.3 + k * 0.7

# ---------------------------------------------------------------- room
WALL_T = hexc('#55618A'); WALL_B = hexc('#4A5579')
def draw_room(ctx, t, door_open):
    # ceiling + wall
    g = cairo.LinearGradient(0, 0, 0, 1265)
    g.add_color_stop_rgba(0, *hexc('#3D4566')[:3], 1); g.add_color_stop_rgba(0.08, *hexc('#3D4566')[:3], 1)
    g.add_color_stop_rgba(0.081, *WALL_T[:3], 1); g.add_color_stop_rgba(1, *WALL_B[:3], 1)
    ctx.set_source(g); ctx.rectangle(-400, -400, W + 800, 1665); ctx.fill()
    line(ctx, [(-400, 154), (W + 400, 154)], 5, hexc('#2B3150'))
    # wallpaper subtle stripes
    ctx.set_source_rgba(1, 1, 1, 0.025)
    for i in range(-8, 30):
        ctx.rectangle(i * 60, 160, 26, 1100); ctx.fill()
    # floor
    g = cairo.LinearGradient(0, 1262, 0, 1920)
    g.add_color_stop_rgba(0, *hexc('#3B3148')[:3], 1); g.add_color_stop_rgba(1, *hexc('#4A3D55')[:3], 1)
    ctx.set_source(g); ctx.rectangle(-400, 1262, W + 800, 1100); ctx.fill()
    for i, yy in enumerate([1330, 1420, 1540, 1690, 1880]):
        line(ctx, [(-400, yy), (W + 400, yy)], 3, hexc('#2E2638', 0.8))
        for j in range(-3, 9):
            xx = j * 190 + (i % 2) * 95
            line(ctx, [(xx, yy), (xx, yy + 90 + i * 20)], 3, hexc('#2E2638', 0.6))
    # baseboard
    ctx.rectangle(-400, 1236, W + 800, 30); fill_stroke(ctx, hexc('#3A3350'), 4)
    # rug
    ellipse(ctx, 560, 1800, 520, 110); fill_stroke(ctx, hexc('#5C4867'), 5)
    ellipse(ctx, 560, 1800, 440, 80); ctx.set_source_rgba(*hexc('#6A5576')); ctx.set_line_width(6)
    ctx.set_dash([18, 14]); ctx.stroke(); ctx.set_dash([])

    # window
    wx, wy, ww, wh = 560, 270, 330, 360
    ctx.rectangle(wx - 14, wy - 14, ww + 28, wh + 28); fill_stroke(ctx, hexc('#2C2F48'), 5)
    g = cairo.LinearGradient(0, wy, 0, wy + wh)
    g.add_color_stop_rgba(0, *hexc('#0F1838')[:3], 1); g.add_color_stop_rgba(1, *hexc('#24335F')[:3], 1)
    ctx.rectangle(wx, wy, ww, wh); ctx.set_source(g); ctx.fill()
    ctx.save(); ctx.rectangle(wx, wy, ww, wh); ctx.clip()
    rnd = random.Random(4)
    for i in range(26):
        sx, sy = wx + rnd.random() * ww, wy + rnd.random() * wh * 0.8
        tw = 0.5 + 0.5 * math.sin(t * (2 + rnd.random() * 3) + i)
        ctx.set_source_rgba(1, 1, 0.9, 0.35 + 0.6 * tw); ctx.arc(sx, sy, 1.8 + rnd.random() * 1.8, 0, 2 * PI); ctx.fill()
    # moon
    radial_light(ctx, wx + 230, wy + 95, 120, (0.9, 0.9, 0.7), 0.35)
    ctx.arc(wx + 230, wy + 95, 44, 0, 2 * PI); ctx.set_source_rgba(*hexc('#F3EBC2')); ctx.fill()
    ctx.arc(wx + 250, wy + 82, 40, 0, 2 * PI); ctx.set_source_rgba(*hexc('#16224A')); ctx.fill()
    # tree silhouette
    ctx.set_source_rgba(*hexc('#0A1128'))
    for cx, cy, r in [(wx + 30, wy + wh - 30, 90), (wx + 110, wy + wh - 10, 80), (wx - 10, wy + wh - 120, 70)]:
        ctx.arc(cx, cy, r, 0, 2 * PI); ctx.fill()
    ctx.restore()
    line(ctx, [(wx + ww / 2, wy), (wx + ww / 2, wy + wh)], 12, hexc('#2C2F48'))
    line(ctx, [(wx, wy + wh / 2), (wx + ww, wy + wh / 2)], 12, hexc('#2C2F48'))
    ctx.rectangle(wx, wy, ww, wh); fill_stroke(ctx, None, 5)
    ctx.rectangle(wx - 30, wy + wh + 10, ww + 60, 22); fill_stroke(ctx, hexc('#363A57'), 5)
    # curtains
    sway = math.sin(t * 1.3) * 6
    for side in (-1, 1):
        cx = wx - 40 if side < 0 else wx + ww + 40
        ctx.move_to(cx - 45 * side * -1, wy - 40)
        ctx.new_path()
        x0 = wx - 70 if side < 0 else wx + ww - 20
        x1 = x0 + 90
        ctx.move_to(x0, wy - 40); ctx.line_to(x1, wy - 40)
        ctx.curve_to(x1 - 10 * side + sway, wy + 200, x1 - 30 * side + sway, wy + 380, x1 - 10 * side + sway, wy + wh + 120)
        ctx.line_to(x0 + sway, wy + wh + 120)
        ctx.curve_to(x0 + 10, wy + 300, x0 - 6, wy + 150, x0, wy - 40)
        ctx.close_path(); fill_stroke(ctx, hexc('#6A5A8C'), 5)
        for k in range(1, 3):
            xx = x0 + k * 30
            line(ctx, [(xx, wy - 30), (xx + sway * 0.6, wy + wh + 110)], 3, hexc('#54477A'))
    ctx.rectangle(wx - 110, wy - 52, ww + 220, 16); fill_stroke(ctx, hexc('#3B3150'), 4)

    # picture frame
    ctx.save(); ctx.translate(455, 450); ctx.rotate(-0.04)
    ctx.rectangle(-55, -70, 110, 140); fill_stroke(ctx, hexc('#6E5240'), 5)
    ctx.rectangle(-40, -55, 80, 110); fill_stroke(ctx, hexc('#8C9BBF'), 3)
    ctx.move_to(-40, 40); ctx.line_to(-10, 0); ctx.line_to(10, 25); ctx.line_to(25, 8); ctx.line_to(40, 35); ctx.line_to(40, 55); ctx.line_to(-40, 55); ctx.close_path()
    fill_stroke(ctx, hexc('#5E7A6A'), 2)
    ctx.arc(20, -25, 10, 0, 2 * PI); fill_stroke(ctx, hexc('#E9D98E'), 2)
    ctx.restore()

def draw_door_back(ctx, t, f):
    """doorway opening + hallway light (behind wife)"""
    dx, dy, dw, dh = 90, 560, 280, 702
    g = cairo.LinearGradient(dx, dy, dx + dw, dy + dh)
    g.add_color_stop_rgba(0, *hexc('#F6CE86')[:3], 1); g.add_color_stop_rgba(1, *hexc('#D79A55')[:3], 1)
    ctx.rectangle(dx, dy, dw, dh); ctx.set_source(g); ctx.fill()
    # hallway wall detail
    ctx.rectangle(dx, dy + dh - 160, dw, 160); ctx.set_source_rgba(*hexc('#B87A45')); ctx.fill()
    ctx.rectangle(dx + 140, dy + 120, 70, 90); fill_stroke(ctx, hexc('#C98F55'), 3, hexc('#8C5A30'))

def draw_door_front(ctx, t, f):
    dx, dy, dw, dh = 90, 560, 280, 702
    # door panel swinging inward toward camera-left (hinge at left)
    pw = dw * (1 - 0.86 * f)
    skew = 60 * f
    ctx.move_to(dx, dy); ctx.line_to(dx + pw, dy - skew * 0.55); ctx.line_to(dx + pw, dy + dh + skew * 0.25); ctx.line_to(dx, dy + dh)
    ctx.close_path(); fill_stroke(ctx, mix(hexc('#7A5A46'), hexc('#5B4234'), f), 5)
    if pw > 60:
        for (py, ph) in [(0.08, 0.36), (0.52, 0.40)]:
            x0 = dx + pw * 0.16; x1 = dx + pw * 0.84
            ctx.move_to(x0, dy + dh * py - skew * 0.4 * (x0 - dx) / max(pw, 1))
            ctx.line_to(x1, dy + dh * py - skew * 0.45)
            ctx.line_to(x1, dy + dh * (py + ph) + skew * 0.15)
            ctx.line_to(x0, dy + dh * (py + ph))
            ctx.close_path(); fill_stroke(ctx, None, 3.5, hexc('#4A3528'))
        kx = dx + pw * 0.86
        ctx.arc(kx, dy + dh * 0.53, 10, 0, 2 * PI); fill_stroke(ctx, hexc('#D9B45A'), 3)
    # frame
    ctx.rectangle(dx - 22, dy - 26, dw + 44, 26); fill_stroke(ctx, hexc('#5B4234'), 5)
    ctx.rectangle(dx - 22, dy, 22, dh); fill_stroke(ctx, hexc('#5B4234'), 5)
    ctx.rectangle(dx + dw, dy, 22, dh); fill_stroke(ctx, hexc('#5B4234'), 5)

def draw_left_wall_strip(ctx):
    ctx.rectangle(-400, 154, 468, 1082)
    g = cairo.LinearGradient(0, 154, 0, 1236)
    g.add_color_stop_rgba(0, *WALL_T[:3], 1); g.add_color_stop_rgba(1, *WALL_B[:3], 1)
    ctx.set_source(g); ctx.fill()
    ctx.set_source_rgba(1, 1, 1, 0.025)
    for i in range(-8, 2): ctx.rectangle(i * 60, 160, 26, 1076); ctx.fill()
    ctx.rectangle(-400, 1236, 468, 30); fill_stroke(ctx, hexc('#3A3350'), 4)
    ctx.rectangle(68, 534, 22, 728); fill_stroke(ctx, hexc('#5B4234'), 5)

def draw_nightstand(ctx, t):
    ctx.rectangle(960, 1050, 180, 250); fill_stroke(ctx, hexc('#6A4A38'), 5)
    ctx.rectangle(975, 1080, 150, 80); fill_stroke(ctx, hexc('#5A3D2E'), 4)
    ctx.arc(1000, 1120, 7, 0, 2 * PI); fill_stroke(ctx, hexc('#D9B45A'), 3)
    # clock
    rrect(ctx, 972, 975, 118, 70, 12); fill_stroke(ctx, hexc('#1E1B26'), 5)
    rrect(ctx, 984, 988, 94, 44, 6); ctx.set_source_rgba(*hexc('#120E14')); ctx.fill()
    colon = (t % 1.0) < 0.5
    ctx.select_font_face("DejaVu Sans Mono", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
    ctx.set_font_size(36)
    s = "2:00" if colon else "2 00"
    e = ctx.text_extents("2:00")
    ctx.move_to(1031 - e.width / 2 - e.x_bearing, 1010 - e.height / 2 - e.y_bearing)
    ctx.set_source_rgba(1, 0.2, 0.15, 1); ctx.show_text(s)
    radial_light(ctx, 1031, 1010, 90, (1, 0.15, 0.1), 0.25)

def draw_bed_back(ctx, t):
    # headboard
    ctx.move_to(410, 1180); ctx.line_to(410, 900); ctx.curve_to(520, 840, 840, 840, 950, 900); ctx.line_to(950, 1180); ctx.close_path()
    fill_stroke(ctx, hexc('#6C4A38'), 6)
    ctx.move_to(440, 1170); ctx.line_to(440, 920); ctx.curve_to(540, 872, 820, 872, 920, 920); ctx.line_to(920, 1170)
    ctx.set_source_rgba(*hexc('#5A3C2D')); ctx.set_line_width(5); ctx.stroke()
    # posts
    for px in (395, 965):
        rrect(ctx, px - 20, 870, 40, 330, 10); fill_stroke(ctx, hexc('#5E4030'), 5)
        ctx.arc(px, 866, 24, 0, 2 * PI); fill_stroke(ctx, hexc('#6C4A38'), 5)
    # mattress back strip
    ctx.move_to(415, 1120); ctx.line_to(945, 1120); ctx.line_to(1010, 1700); ctx.line_to(350, 1700); ctx.close_path()
    fill_stroke(ctx, hexc('#9AA6C8'), 6)
    # pillow
    rrect(ctx, 520, 975, 320, 150, 60); fill_stroke(ctx, hexc('#D2D9EC'), 6)
    curve(ctx, (560, 1000), (640, 1020), (720, 1020), (800, 1000), 3, hexc('#AAB3CF'))

def draw_blanket(ctx, t, hy, sit):
    top = hy + 118 + sit * 60
    rise = math.sin(t * 2.2) * 4 if t < 12.6 else 0
    ctx.move_to(360, 1720)
    ctx.line_to(420, top + 40)
    ctx.curve_to(520, top - 10 - rise, 600, top + 6 - rise, 680, top - rise)
    ctx.curve_to(760, top + 6 - rise, 860, top - 12 - rise, 940, top + 40)
    ctx.line_to(1000, 1720)
    ctx.curve_to(840, 1760, 520, 1760, 360, 1720)
    ctx.close_path(); fill_stroke(ctx, hexc('#6E6994'), 6)
    # folded edge
    ctx.move_to(420, top + 40); ctx.curve_to(520, top - 10 - rise, 600, top + 6 - rise, 680, top - rise)
    ctx.curve_to(760, top + 6 - rise, 860, top - 12 - rise, 940, top + 40)
    ctx.line_to(942, top + 85); ctx.curve_to(820, top + 60, 560, top + 70, 418, top + 85); ctx.close_path()
    fill_stroke(ctx, hexc('#8A86AE'), 5)
    # body bump shading + folds
    for (a, b, c, d) in [((520, top + 180), (560, top + 300), (540, top + 420), (500, 1660)),
                         ((830, top + 190), (800, top + 320), (840, top + 430), (880, 1650)),
                         ((680, top + 300), (690, top + 400), (660, top + 480), (690, 1690))]:
        curve(ctx, a, b, c, d, 3.5, hexc('#57527D'))
    # mattress side front
    ctx.move_to(350, 1700); ctx.curve_to(520, 1745, 840, 1745, 1010, 1700); ctx.line_to(1010, 1790)
    ctx.curve_to(840, 1830, 520, 1830, 350, 1790); ctx.close_path(); fill_stroke(ctx, hexc('#5C567F'), 6)
    for lx in (380, 980):
        rrect(ctx, lx - 18, 1790, 36, 70, 8); fill_stroke(ctx, hexc('#4E3527'), 5)

# ---------------------------------------------------------------- faces
SKIN_H = hexc('#F4E2B2'); SKIN_W = hexc('#F6DCC0')

def draw_eye(ctx, x, y, op, pdx, pdy, wide=1.0, psc=1.0, style='round', closed='calm', lid=0.0, shine=True, flip=1):
    rx, ry = 19 * wide, 24 * wide
    if op < 0.08:
        if closed == 'calm':
            curve(ctx, (x - 17, y + 2), (x - 8, y + 12), (x + 8, y + 12), (x + 17, y + 2), 5.5)
        elif closed == 'tight':
            line(ctx, [(x - 16 * flip, y - 10), (x + 12 * flip, y), (x - 16 * flip, y + 10)], 5.5)
        elif closed == 'happy':
            curve(ctx, (x - 17, y + 6), (x - 8, y - 10), (x + 8, y - 10), (x + 17, y + 6), 5.5)
        return
    ry2 = ry * op
    ctx.save()
    ellipse(ctx, x, y, rx, ry2); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill_preserve(); ctx.clip()
    px, py = x + pdx * rx * 0.55, y + pdy * ry2 * 0.5
    pr = 10 * psc
    ctx.arc(px, py, pr, 0, 2 * PI); ctx.set_source_rgba(*INK); ctx.fill()
    if shine and pr > 4:
        ctx.arc(px - pr * 0.35, py - pr * 0.4, pr * 0.32, 0, 2 * PI); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill()
    if lid > 0:
        ctx.rectangle(x - rx - 2, y - ry2 - 2, rx * 2 + 4, ry2 * 2 * lid + 2)
        ctx.set_source_rgba(*SKIN_H); ctx.fill()
        line(ctx, [(x - rx, y - ry2 + ry2 * 2 * lid), (x + rx, y - ry2 + ry2 * 2 * lid)], 4.5)
    ctx.restore()
    ellipse(ctx, x, y, rx, ry2); fill_stroke(ctx, None, 4.5)

def draw_mouth(ctx, kind, x, y, k=1.0, t=0.0):
    if kind == 'grin':
        ctx.move_to(x - 34, y - 4); ctx.curve_to(x - 30, y + 38, x + 30, y + 38, x + 34, y - 4); ctx.close_path()
        ctx.set_source_rgba(*hexc('#7A1F2B')); ctx.fill_preserve()
        ctx.save(); ctx.clip()
        ctx.rectangle(x - 40, y - 6, 80, 12); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill()
        ellipse(ctx, x + 4, y + 26, 16, 10); ctx.set_source_rgba(*hexc('#E2697A')); ctx.fill()
        ctx.restore()
        ctx.move_to(x - 34, y - 4); ctx.curve_to(x - 30, y + 38, x + 30, y + 38, x + 34, y - 4); ctx.close_path()
        fill_stroke(ctx, None, 5)
    elif kind == 'smile':
        curve(ctx, (x - 24, y), (x - 12, y + 16), (x + 12, y + 16), (x + 24, y), 5.5)
    elif kind == 'smirk':
        curve(ctx, (x - 22, y + 6), (x - 6, y + 10), (x + 12, y + 6), (x + 24, y - 6), 5.5)
    elif kind == 'flat':
        line(ctx, [(x - 18, y + 4), (x + 18, y + 4)], 5.5)
    elif kind == 'press':
        curve(ctx, (x - 20, y + 6), (x - 8, y), (x + 8, y + 8), (x + 20, y + 2), 5.5)
    elif kind == 'O':
        ellipse(ctx, x, y + 8, 14 * k, 18 * k); fill_stroke(ctx, hexc('#6E1C28'), 5)
    elif kind == 'o':
        ellipse(ctx, x, y + 6, 7 * k, 8 * k); fill_stroke(ctx, hexc('#6E1C28'), 4.5)
    elif kind == 'grimace':
        rrect(ctx, x - 30, y - 6, 60, 26, 9); fill_stroke(ctx, (1, 1, 1, 1), 5)
        line(ctx, [(x - 30, y + 7), (x + 30, y + 7)], 3)
        for i in (-15, 0, 15): line(ctx, [(x + i, y - 5), (x + i, y + 19)], 3)
    elif kind == 'wavy':
        pts = [(x - 26 + i * 4, y + 6 + math.sin(i * 1.2 + t * 30) * 4) for i in range(14)]
        line(ctx, pts, 5)
    elif kind == 'beg':
        w = 1 + 0.06 * math.sin(t * 40)
        ctx.move_to(x - 30 * w, y + 22); ctx.curve_to(x - 22, y - 8, x + 22, y - 8, x + 30 * w, y + 22)
        ctx.curve_to(x + 12, y + 14, x - 12, y + 14, x - 30 * w, y + 22); ctx.close_path()
        ctx.set_source_rgba(*hexc('#6E1C28')); ctx.fill_preserve()
        ctx.save(); ctx.clip(); ctx.rectangle(x - 34, y - 6, 68, 9); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill(); ctx.restore()
        ctx.move_to(x - 30 * w, y + 22); ctx.curve_to(x - 22, y - 8, x + 22, y - 8, x + 30 * w, y + 22)
        ctx.curve_to(x + 12, y + 14, x - 12, y + 14, x - 30 * w, y + 22); ctx.close_path()
        fill_stroke(ctx, None, 5)
    elif kind == 'gritted':
        ctx.move_to(x - 32, y + 4); ctx.curve_to(x - 20, y - 8, x + 20, y - 8, x + 32, y + 4)
        ctx.curve_to(x + 20, y + 22, x - 20, y + 22, x - 32, y + 4); ctx.close_path()
        fill_stroke(ctx, (1, 1, 1, 1), 5)
        line(ctx, [(x - 30, y + 5), (x + 30, y + 5)], 3)
        for i in (-16, -5, 6, 17): line(ctx, [(x + i, y - 4), (x + i, y + 15)], 2.6)
    elif kind == 'frown':
        curve(ctx, (x - 22, y + 12), (x - 10, y - 2), (x + 10, y - 2), (x + 22, y + 12), 5.5)
    elif kind == 'lips':
        ctx.move_to(x - 18, y + 4); ctx.curve_to(x - 8, y - 4, x + 8, y - 4, x + 18, y + 4)
        ctx.curve_to(x + 8, y + 14, x - 8, y + 14, x - 18, y + 4); ctx.close_path()
        fill_stroke(ctx, hexc('#C9455E'), 4)

def husband_face(t):
    """returns dict of expression params"""
    d = dict(eL=1.0, eR=1.0, pdx=0.45, pdy=0.45, wide=1.0, psc=1.0, closed='calm', browL=0.0, browR=0.0,
             browY=-58, mouth='grin', blush=0.8, pale=0.0, sweat=0.0, dizzy=False, tears=0.0, lidL=0.0, lidR=0.0, worry=0.0)
    def blink(tc, dur=0.14):
        if abs(t - tc) < dur / 2:
            return 0.05
        return None
    if t < 4.5:
        for b in (1.05, 3.25):
            v = blink(b)
            if v is not None: d['eL'] = d['eR'] = v
        if t < 2.2: d['mouth'] = 'smile'; d['blush'] = 0.5
        d['browL'] = d['browR'] = -0.15
        # pupils drift as reading/scrolling
        d['pdy'] = 0.45 + 0.15 * math.sin(t * 3.0)
    elif t < 4.78:
        k = back_out(seg(t, 4.5, 4.62))
        d['wide'] = lerp(1, 1.35, k); d['psc'] = lerp(1, 0.55, k); d['pdx'] = lerp(0.45, -0.6, k); d['pdy'] = 0
        d['mouth'] = 'O'; d['browY'] = -58 - 14 * k; d['blush'] = 0; d['sweat'] = k
    elif t < 7.5:
        d['eL'] = d['eR'] = 0.0; d['closed'] = 'tight' if t < 5.15 else 'calm'
        d['mouth'] = 'press' if t < 5.15 else 'o'; d['blush'] = 0; d['sweat'] = 1 - seg(t, 5.0, 6.0)
        d['browL'] = d['browR'] = 0.25 if t < 5.15 else 0.0
        if 5.15 <= t: d['mouthk'] = 1 + 0.35 * math.sin(t * 5)
    elif t < 8.35:
        d['eR'] = 0.0; d['closed'] = 'calm'
        k = ease_out(seg(t, 7.5, 7.75))
        d['eL'] = lerp(0.0, 0.6, k); d['lidL'] = 0.25
        dart = kf(t, [(7.75, 0.0, None), (7.85, -0.8, ease_out), (8.0, -0.8, None), (8.08, 0.8, ease_out), (8.2, 0.8, None), (8.3, 0.0, None)])
        d['pdx'] = dart; d['pdy'] = 0.0; d['psc'] = 0.9
        d['mouth'] = 'smirk'; d['blush'] = 0; d['browL'] = -0.35; d['browR'] = 0.15
    elif t < 9.92:
        k = seg(t, 8.35, 8.5)
        d['eL'] = d['eR'] = lerp(0.6, 1.0, k)
        v = blink(9.35)
        if v is not None: d['eL'] = d['eR'] = v
        d['mouth'] = 'grin' if t > 8.5 else 'smirk'; d['browL'] = d['browR'] = -0.15
    elif t < 12.6:
        k = back_out(seg(t, 9.92, 10.05))
        d['wide'] = lerp(1, 1.3, k); d['psc'] = lerp(1, 0.45, k); d['pdx'] = lerp(0.45, -0.75, ease_out(seg(t, 9.92, 10.3))); d['pdy'] = 0
        d['mouth'] = 'grin' if t < 10.0 else ('flat' if t < 11.3 else 'wavy'); d['blush'] = 0
        d['pale'] = ease_io(seg(t, 10.0, 10.6)); d['sweat'] = ease_io(seg(t, 10.3, 10.8)); d['browY'] = -58 - 12 * k
        d['worry'] = ease_io(seg(t, 10.6, 11.0))
    elif t < 12.72:
        d['eL'] = d['eR'] = 0.0; d['closed'] = 'tight'; d['mouth'] = 'grimace'; d['blush'] = 0; d['pale'] = 1; d['sweat'] = 1
        d['browL'] = d['browR'] = 0.3
    elif t < 13.3:
        d['dizzy'] = True; d['mouth'] = 'wavy'; d['blush'] = 0; d['pale'] = 0.6
    else:
        d['wide'] = 1.15; d['psc'] = 0.8; d['pdx'] = -0.3; d['pdy'] = -0.15; d['mouth'] = 'beg'; d['blush'] = 0
        d['pale'] = 0.6; d['sweat'] = 1; d['worry'] = 1; d['tears'] = ease_io(seg(t, 13.4, 13.9))
        d['browY'] = -66
    return d

def draw_husband_head(ctx, t, hx, hy, squash=1.0, bump=0.0):
    f = husband_face(t)
    ctx.save(); ctx.translate(hx, hy + 95 * (1 - squash)); ctx.scale(1 + (1 - squash) * 0.6, squash)
    R = 95
    # ears
    for s in (-1, 1):
        ellipse(ctx, s * 92, 10, 18, 24); fill_stroke(ctx, SKIN_H)
    skin = mix(SKIN_H, hexc('#CFE0E6'), 0.45 * f['pale'])
    ctx.arc(0, 0, R, 0, 2 * PI); fill_stroke(ctx, skin, 7)
    # bump
    if bump > 0:
        ellipse(ctx, -22, -R + 6 - 18 * bump, 34 * bump, 30 * bump); fill_stroke(ctx, hexc('#F2A7A0'), 6)
        ctx.arc(-30, -R - 4 - 18 * bump, 6 * bump, 0, 2 * PI); ctx.set_source_rgba(1, 1, 1, 0.7); ctx.fill()
        ctx.arc(0, 0, R - 3.5, -PI * 0.78, -PI * 0.42); ctx.set_source_rgba(*skin); ctx.set_line_width(4); ctx.stroke()
    # hair tuft
    for i, (a, b) in enumerate([(-0.5, -0.9), (-0.15, -1.05), (0.2, -0.95)]):
        x0 = a * R * 0.6
        curve(ctx, (x0, -R + 4), (x0 + 6, -R - 18), (x0 + 22, -R - 22), (x0 + 30, -R - 10 + i * 4), 6)
    # pale lines on forehead
    if f['pale'] > 0.3:
        for i in range(4):
            line(ctx, [(-40 + i * 24, -R * 0.78), (-40 + i * 24, -R * 0.45)], 4, hexc('#5468A8', f['pale'] * 0.9))
    # blush
    if f['blush'] > 0:
        for s in (-1, 1):
            ellipse(ctx, s * 52, 26, 20, 11); ctx.set_source_rgba(0.95, 0.45, 0.45, 0.45 * f['blush']); ctx.fill()
    ex = 36; ey = -12
    if f['dizzy']:
        for s in (-1, 1):
            ctx.save(); ctx.translate(s * ex, ey); ctx.rotate(t * 14 * s)
            ctx.move_to(0, 0)
            for i in range(40):
                a = i * 0.45; r = i * 0.55
                ctx.line_to(math.cos(a) * r, math.sin(a) * r)
            ctx.set_source_rgba(*INK); ctx.set_line_width(4); ctx.stroke(); ctx.restore()
    else:
        draw_eye(ctx, -ex, ey, f['eL'], f['pdx'], f['pdy'], f['wide'], f['psc'], closed=f['closed'], lid=f['lidL'], flip=1)
        draw_eye(ctx, ex, ey, f['eR'], f['pdx'], f['pdy'], f['wide'], f['psc'], closed=f['closed'], lid=f['lidR'], flip=-1)
    # brows
    by = f['browY']
    for s, ang in ((-1, f['browL']), (1, f['browR'])):
        w = f['worry']
        ix, ox = s * 18, s * 56
        iy = by + ang * 22 * 1 - w * 10
        oy = by - ang * 6 + w * 8
        line(ctx, [(ix, iy), (ox, oy)], 7)
    # tears
    if f['tears'] > 0:
        for s in (-1, 1):
            x0 = s * ex
            ln = 70 * f['tears']
            ctx.move_to(x0 - 8, ey + 18); ctx.line_to(x0 + 8, ey + 18); ctx.line_to(x0 + 9 + s * 4, ey + 18 + ln); ctx.line_to(x0 - 9 + s * 4, ey + 18 + ln); ctx.close_path()
            ctx.set_source_rgba(0.45, 0.75, 1.0, 0.85); ctx.fill()
            for j in range(2):
                ph = ((t * 2.5 + j * 0.5 + (s + 1) * 0.2) % 1.0)
                ctx.arc(x0 + s * (20 + ph * 50), ey + 30 + ph * 40 - math.sin(ph * PI) * 40, 6, 0, 2 * PI)
                ctx.set_source_rgba(0.45, 0.75, 1.0, 0.9 * (1 - ph)); ctx.fill()
    # nose
    curve(ctx, (-4, 10), (-10, 22), (2, 28), (8, 24), 4.5)
    draw_mouth(ctx, f['mouth'], 0, 46, f.get('mouthk', 1.0), t)
    # sweat drops
    if f['sweat'] > 0.01:
        sx, sy = 78, -50 + 30 * ((t * 1.5) % 1.0) * (1 if t > 10 else 0)
        ctx.save(); ctx.translate(sx, sy); ctx.scale(f['sweat'], f['sweat'])
        ctx.move_to(0, -26); ctx.curve_to(14, -4, 14, 14, 0, 14); ctx.curve_to(-14, 14, -14, -4, 0, -26); ctx.close_path()
        fill_stroke(ctx, (0.6, 0.85, 1, 1), 4); ctx.restore()
        if t > 13.3:
            ctx.save(); ctx.translate(-82, -40); ctx.scale(0.7, 0.7)
            ctx.move_to(0, -26); ctx.curve_to(14, -4, 14, 14, 0, 14); ctx.curve_to(-14, 14, -14, -4, 0, -26); ctx.close_path()
            fill_stroke(ctx, (0.6, 0.85, 1, 1), 4); ctx.restore()
    ctx.restore()

def draw_phone(ctx, x, y, ang, on, sc=1.0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(ang); ctx.scale(sc, sc)
    rrect(ctx, -36, -64, 72, 128, 14); fill_stroke(ctx, hexc('#24222E'), 6)
    rrect(ctx, -22, -50, 26, 34, 8); fill_stroke(ctx, hexc('#3A3846'), 3)
    for (cx, cy) in [(-12, -40), (-12, -26)]:
        ctx.arc(cx, cy, 5, 0, 2 * PI); ctx.set_source_rgba(0.1, 0.1, 0.15, 1); ctx.fill()
    if on:
        # rim of screen light
        rrect(ctx, -38, -66, 76, 132, 15); ctx.set_source_rgba(0.6, 0.85, 1, 0.55); ctx.set_line_width(3); ctx.stroke()
    ctx.restore()

def draw_hand(ctx, x, y, r=22, col=SKIN_H):
    ellipse(ctx, x, y, r, r * 0.9); fill_stroke(ctx, col, 5.5)

def draw_husband(ctx, t, layer):
    hx, hy = husband_head_pos(t)
    sit = ease_io(seg(t, 13.05, 13.4))
    if layer == 'body':
        # shoulders / pajama
        top = hy + 70
        ctx.move_to(hx - 150, top + 140); ctx.curve_to(hx - 140, top + 10, hx - 60, top - 6, hx, top - 6)
        ctx.curve_to(hx + 60, top - 6, hx + 140, top + 10, hx + 150, top + 140); ctx.close_path()
        fill_stroke(ctx, hexc('#4F7DB8'), 6)
        ctx.save(); ctx.move_to(hx - 150, top + 140); ctx.curve_to(hx - 140, top + 10, hx - 60, top - 6, hx, top - 6)
        ctx.curve_to(hx + 60, top - 6, hx + 140, top + 10, hx + 150, top + 140); ctx.close_path(); ctx.clip()
        for i in range(-6, 7):
            ctx.rectangle(hx + i * 26, top - 20, 9, 200); ctx.set_source_rgba(1, 1, 1, 0.18); ctx.fill()
        ctx.restore()
        # collar
        ctx.move_to(hx - 40, top - 4); ctx.line_to(hx, top + 40); ctx.line_to(hx + 40, top - 4)
        fill_stroke(ctx, hexc('#3B5F92'), 5)
        return
    if layer == 'head':
        squash = 1.0
        if 12.70 <= t < 12.95:
            k = seg(t, 12.70, 12.95); squash = 1 - 0.28 * (1 - elastic(k))
        bump = 0.0
        if t >= 12.74: bump = elastic(seg(t, 12.74, 13.1))
        draw_husband_head(ctx, t, hx, hy, squash, bump)
        # dizzy stars
        if 12.74 < t < 13.5:
            for i in range(4):
                a = t * 7 + i * PI / 2
                sx = hx + math.cos(a) * 110; sy = hy - 120 + math.sin(a) * 26
                star(ctx, sx, sy, 16, (1, 0.9, 0.2, 1), rot=t * 5)
        return
    if layer == 'hands':
        vis, on, xo, yo, ang = phone_state(t)
        blanket_top = 1050 + 118
        if vis:
            px, py = hx + 125 + xo, hy + 88 + yo
            ctx.save()
            if yo > 0:
                ctx.rectangle(-500, -500, 3000, blanket_top - 4 + 500); ctx.clip()
            tap = 0
            if on and (1.8 < t < 4.4 or 8.6 < t < 9.85):
                tap = max(0, math.sin(t * 15)) * 6
            draw_phone(ctx, px, py, -0.18 + ang, on)
            draw_hand(ctx, px - 40, py + 26)
            draw_hand(ctx, px + 34, py + 30 - tap)
            ctx.restore()
        if t >= 13.25:
            # begging hands, palms together
            k = back_out(seg(t, 13.25, 13.5))
            bx = hx + math.sin(t * 48) * 4; by = hy + 175 - 30 * k
            ctx.save(); ctx.translate(bx, by); ctx.scale(k, k)
            for s in (-1, 1):
                ctx.move_to(0, -48); ctx.curve_to(s * 34, -40, s * 36, 20, s * 26, 40); ctx.line_to(0, 40); ctx.close_path()
                fill_stroke(ctx, SKIN_H, 5.5)
            line(ctx, [(0, -46), (0, 38)], 4)
            # sleeves
            for s in (-1, 1):
                rrect(ctx, s * 28 - 28, 30, 56, 40, 14); fill_stroke(ctx, hexc('#4F7DB8'), 5)
            ctx.restore()
            # tremble lines
            for s in (-1, 1):
                for j in range(2):
                    xx = bx + s * (60 + j * 14)
                    line(ctx, [(xx, by - 20 + j * 10), (xx + s * 6, by - 8 + j * 10)], 4)

def star(ctx, x, y, r, col, rot=0):
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot)
    ctx.move_to(0, -r)
    for i in range(1, 10):
        a = -PI / 2 + i * PI / 5; rr = r if i % 2 == 0 else r * 0.45
        ctx.line_to(math.cos(a) * rr, math.sin(a) * rr)
    ctx.close_path(); fill_stroke(ctx, col, 4); ctx.restore()

# ---------------------------------------------------------------- wife
def wife_pose(t):
    """hands & pillow in local coords (y up negative), facing right"""
    carry = dict(lh=(-62, -235), rh=(78, -255), pil=(96, -268, 1.45))
    raise_ = dict(lh=(-62, -630), rh=(78, -630), pil=(8, -690, 0.05))
    hit = dict(lh=(120, -450), rh=(150, -460), pil=(205, -480, 0.35))
    shoulder = dict(lh=(-66, -392), rh=(80, -255), pil=(-72, -458, 0.55))
    akimbo = dict(lh=(-72, -255), rh=(78, -255), pil=(96, -268, 1.45))
    def L(a, b, k):
        return {n: tuple(lerp(x, y, k) for x, y in zip(a[n], b[n])) for n in a}
    if t < 12.12: return carry, None
    if t < 12.48: return L(carry, raise_, back_out(seg(t, 12.12, 12.48), 1.2)), None
    if t < 12.62:
        p = dict(raise_); p['pil'] = (raise_['pil'][0] - 12 * seg(t, 12.48, 12.62), raise_['pil'][1] + 8, raise_['pil'][2] - 0.15)
        return p, None
    if t < 12.70:
        k = ease_in(seg(t, 12.62, 12.70))
        # arc around shoulder pivot
        sp = (40, -400)
        a0 = math.atan2(raise_['pil'][1] - sp[1], raise_['pil'][0] - sp[0])
        a1 = math.atan2(hit['pil'][1] - sp[1], hit['pil'][0] - sp[0])
        r0 = math.hypot(raise_['pil'][0] - sp[0], raise_['pil'][1] - sp[1]); r1 = math.hypot(hit['pil'][0] - sp[0], hit['pil'][1] - sp[1])
        a = lerp(a0, a1, k); r = lerp(r0, r1, k)
        p = L(raise_, hit, k)
        p['pil'] = (sp[0] + math.cos(a) * r, sp[1] + math.sin(a) * r, lerp(0.05, 0.35, k))
        hr = r * 0.62
        p['rh'] = (sp[0] + math.cos(a) * hr + 10, sp[1] + math.sin(a) * hr)
        p['lh'] = (sp[0] + math.cos(a) * hr - 20, sp[1] + math.sin(a) * hr + 10)
        trail = [(sp[0] + math.cos(lerp(a0, a1, k - d)) * lerp(r0, r1, k - d), sp[1] + math.sin(lerp(a0, a1, k - d)) * lerp(r0, r1, k - d), lerp(0.05, 0.35, k - d)) for d in (0.12, 0.25, 0.4) if k - d > 0]
        return p, trail
    if t < 12.88: return hit, None
    if t < 13.25: return L(hit, shoulder, back_out(seg(t, 12.88, 13.25), 1.3)), None
    return shoulder, None

def wife_face(t):
    d = dict(eye=1.0, squint=0.0, brow=0.0, browRaise=0.0, mouth='lips', red=0.0, pdx=0.4, pdy=0.0, vein=0.0, steam=0.0, angryk=0)
    if t < 6.0:
        d['pdx'] = 0.55; d['squint'] = 0.2
        if abs(t - 5.4) < 0.07: d['eye'] = 0.05
    elif t < 6.9:
        d['squint'] = 0.55; d['browRaise'] = 1.0; d['mouth'] = 'flat'; d['pdx'] = 0.6
    elif t < 9.1:
        d['squint'] = 0.25; d['mouth'] = 'flat'
        if abs(t - 7.1) < 0.07: d['eye'] = 0.05
    elif t < 12.0:
        d['squint'] = 0.5; d['brow'] = 1.0; d['mouth'] = 'frown'; d['pdx'] = 0.6
        d['red'] = 0.3 * seg(t, 9.6, 11.0); d['vein'] = ease_out(seg(t, 9.3, 9.5))
    elif t < 12.9:
        d['squint'] = 0.3; d['brow'] = 1.0; d['mouth'] = 'gritted'; d['red'] = 0.4; d['vein'] = 1; d['pdx'] = 0.7
    else:
        d['squint'] = 0.5; d['brow'] = 1.0; d['mouth'] = 'gritted'; d['red'] = 0.55; d['vein'] = 1; d['steam'] = 1; d['pdx'] = 0.65
    return d

def draw_wife(ctx, t, light=0.0):
    x, fy, sc, face, vis, front = wife_state(t)
    if not vis: return
    pose, trail = wife_pose(t)
    f = wife_face(t)
    ctx.save(); ctx.translate(x, fy); ctx.scale(sc * face, sc)
    breathe = math.sin(t * 2.5) * 3
    tap = 0
    if t > 13.4: tap = max(0, math.sin(t * 16)) * 10
    if 10.6 < t < 12.0: tap = max(0, math.sin(t * 14)) * 8
    # back hair
    hy = -488 + breathe * 0.5
    ctx.move_to(-92, hy - 10); ctx.curve_to(-110, hy + 90, -100, hy + 170, -70, hy + 190)
    ctx.line_to(70, hy + 190); ctx.curve_to(100, hy + 170, 110, hy + 90, 92, hy - 10); ctx.close_path()
    fill_stroke(ctx, hexc('#3B2433'))
    # legs
    for s in (-1, 1):
        lift = tap if s > 0 else 0
        rrect(ctx, s * 26 - 13, -140, 26, 130 - lift, 10); fill_stroke(ctx, SKIN_W, 5.5)
        ellipse(ctx, s * 30 + 8, -12 - lift, 30, 16); fill_stroke(ctx, hexc('#E58FB0'), 5.5)
        ellipse(ctx, s * 30 + 18, -20 - lift, 10, 7); ctx.set_source_rgba(1, 1, 1, 0.9); ctx.fill()
    # nightgown
    sh = -405 + breathe
    if 6.85 < t < 7.05: sh -= 18 * math.sin(seg(t, 6.85, 7.05) * PI)
    ctx.move_to(-48, sh); ctx.curve_to(-70, sh + 120, -110, -180, -115, -125)
    ctx.curve_to(-40, -110, 40, -110, 115, -125); ctx.curve_to(110, -180, 70, sh + 120, 48, sh); ctx.close_path()
    fill_stroke(ctx, hexc('#D36F9B'), 6.5)
    ctx.save(); ctx.move_to(-48, sh); ctx.curve_to(-70, sh + 120, -110, -180, -115, -125)
    ctx.curve_to(-40, -110, 40, -110, 115, -125); ctx.curve_to(110, -180, 70, sh + 120, 48, sh); ctx.close_path(); ctx.clip()
    for i in range(-5, 6):
        for j in range(8):
            ctx.arc(i * 30 + (j % 2) * 15, sh + 30 + j * 38, 5, 0, 2 * PI)
    ctx.set_source_rgba(1, 1, 1, 0.35); ctx.fill()
    ctx.restore()
    curve(ctx, (-40, sh + 4), (-20, sh + 26), (20, sh + 26), (40, sh + 4), 4.5, hexc('#A9476F'))
    # pillow behind arms if carry
    def pillow(px, py, ang, alpha=1.0):
        ctx.save(); ctx.translate(px, py); ctx.rotate(ang)
        ctx.push_group()
        ctx.move_to(-95, -55); ctx.curve_to(-30, -40, 30, -40, 95, -55); ctx.curve_to(80, 0, 80, 0, 95, 55)
        ctx.curve_to(30, 40, -30, 40, -95, 55); ctx.curve_to(-80, 0, -80, 0, -95, -55); ctx.close_path()
        fill_stroke(ctx, hexc('#E7ECF8'), 6)
        curve(ctx, (-50, -10), (-20, 0), (20, 0), (50, -10), 3, hexc('#AFB8D4'))
        ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha); ctx.restore()
    if trail:
        for i, (px, py, a) in enumerate(trail):
            pillow(px, py, a, 0.35 - i * 0.1)
    pil = pose['pil']
    shoulders = ((-46, sh + 14), (46, sh + 14))
    def arm(sp, hp):
        mx = (sp[0] + hp[0]) / 2 + (6 if hp[0] > sp[0] else -6); my = (sp[1] + hp[1]) / 2 + 12
        ctx.move_to(*sp); ctx.curve_to(mx, my, mx, my, *hp)
        ctx.set_source_rgba(*INK); ctx.set_line_width(26); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke_preserve()
        ctx.set_source_rgba(*SKIN_W); ctx.set_line_width(15); ctx.stroke()
        draw_hand(ctx, hp[0], hp[1], 17, SKIN_W)
    behind_arm = t < 12.62 or t >= 13.25
    if behind_arm:
        arm(shoulders[0], pose['lh'])
        pillow(*pil)
        arm(shoulders[1], pose['rh'])
    # head
    hb = breathe * 0.5
    if t > 12.9: hb += math.sin(t * 30) * 1.5
    HX, HY, R = 0, -488 + hb, 80
    skin = mix(SKIN_W, hexc('#F08C7A'), f['red'])
    for s in (-1, 1):
        ellipse(ctx, s * 78, HY + 8, 14, 20); fill_stroke(ctx, skin, 5)
    ctx.arc(HX, HY, R, 0, 2 * PI); fill_stroke(ctx, skin, 7)
    # fringe
    ctx.move_to(-84, HY + 10); ctx.curve_to(-90, HY - 80, -30, HY - 110, 10, HY - 100)
    ctx.curve_to(60, HY - 96, 92, HY - 60, 84, HY + 10); ctx.curve_to(70, HY - 40, 30, HY - 52, 10, HY - 40)
    ctx.curve_to(-10, HY - 60, -60, HY - 50, -84, HY + 10); ctx.close_path(); fill_stroke(ctx, hexc('#3B2433'), 6)
    # bun
    ctx.arc(HX - 10, HY - 110, 40, 0, 2 * PI); fill_stroke(ctx, hexc('#3B2433'), 6)
    curve(ctx, (-30, HY - 120), (-10, HY - 135), (10, HY - 125), (14, HY - 100), 3, hexc('#5A3A4C'))
    # scrunchie
    ellipse(ctx, HX - 8, HY - 82, 32, 10); fill_stroke(ctx, hexc('#F2C14E'), 4)
    # face
    ex, ey = 32, HY + 2
    for s in (-1, 1):
        op = f['eye'] * (1 - f['squint'] * 0.75)
        if f['eye'] < 0.1:
            curve(ctx, (s * ex - 15, ey + 2), (s * ex - 6, ey + 10), (s * ex + 6, ey + 10), (s * ex + 15, ey + 2), 5)
        else:
            ry = 22 * op
            ctx.save(); ellipse(ctx, s * ex, ey, 17, ry); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill_preserve(); ctx.clip()
            ctx.arc(s * ex + f['pdx'] * 9, ey + f['pdy'] * 6, 9.5, 0, 2 * PI); ctx.set_source_rgba(*INK); ctx.fill()
            ctx.arc(s * ex + f['pdx'] * 9 - 3, ey - 3, 3, 0, 2 * PI); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill()
            ctx.restore()
            ellipse(ctx, s * ex, ey, 17, ry); fill_stroke(ctx, None, 4.5)
            # lashes
            top = ey - ry
            for j in (-1, 0, 1):
                line(ctx, [(s * ex + j * 8 + s * 6, top + abs(j) * 3), (s * ex + j * 11 + s * 14, top - 9 + abs(j) * 3)], 3.5)
        # brows
        bk = f['brow']; br = f['browRaise'] if s > 0 else 0
        iy = ey - 34 + bk * 14 - br * 16
        oy = ey - 40 - bk * 4 - br * 10
        line(ctx, [(s * 14, iy), (s * 50, oy)], 6.5)
    curve(ctx, (-3, HY + 22), (-8, HY + 32), (2, HY + 36), (7, HY + 32), 4)
    for s in (-1, 1):
        ellipse(ctx, s * 48, HY + 32, 16, 9); ctx.set_source_rgba(0.95, 0.4, 0.5, 0.45); ctx.fill()
    draw_mouth(ctx, f['mouth'], 0, HY + 50, 1.0, t)
    # anger vein
    if f['vein'] > 0:
        ctx.save(); ctx.translate(52, HY - 50); ctx.scale(f['vein'] * (1 + 0.12 * math.sin(t * 20)), f['vein'] * (1 + 0.12 * math.sin(t * 20)))
        for a in range(4):
            ctx.save(); ctx.rotate(a * PI / 2 + PI / 4)
            curve(ctx, (6, -16), (2, -6), (6, -2), (16, -6), 5, hexc('#D8282F'))
            ctx.restore()
        ctx.restore()
    if not behind_arm:
        arm(shoulders[0], pose['lh'])
        arm(shoulders[1], pose['rh'])
        pillow(*pil)
    ctx.restore()
    # steam (screen-upright, in world)
    if f['steam'] > 0:
        hxw = x; hyw = fy + (-488 - 60) * sc
        for s in (-1, 1):
            for j in range(3):
                ph = (t * 1.6 + j / 3 + (0.15 if s > 0 else 0)) % 1.0
                px = hxw + s * (70 + ph * 40) * sc; py = hyw - ph * 160
                r = (14 + ph * 26) * sc
                ctx.arc(px, py, r, 0, 2 * PI); ctx.set_source_rgba(0.95, 0.95, 1, 0.75 * (1 - ph)); ctx.fill()

# ---------------------------------------------------------------- feathers
FEATHERS = []
_r = random.Random(11)
for i in range(16):
    a = _r.uniform(-PI, 0.2); sp = _r.uniform(250, 750)
    FEATHERS.append((math.cos(a) * sp, math.sin(a) * sp - 150, _r.uniform(-6, 6), _r.uniform(0.6, 1.2), _r.uniform(0, 6)))
HIT_PT = (630, 940)
def draw_feathers(ctx, t):
    if t < 12.70: return
    dt = t - 12.70
    for vx, vy, vr, s, ph in FEATHERS:
        drag = (1 - math.exp(-dt * 3.2)) / 3.2
        x = HIT_PT[0] + vx * drag + math.sin(dt * 4 + ph) * 30 * min(1, dt)
        y = HIT_PT[1] + vy * drag + 70 * dt * dt + 40 * dt
        a = clamp(1 - (dt - 0.7) / 0.6)
        if a <= 0: continue
        ctx.save(); ctx.translate(x, y); ctx.rotate(ph + math.sin(dt * 3 + ph) * 1.2); ctx.scale(s, s)
        ctx.push_group()
        ctx.move_to(-22, 0); ctx.curve_to(-10, -11, 10, -11, 22, 0); ctx.curve_to(10, 9, -10, 9, -22, 0); ctx.close_path()
        fill_stroke(ctx, (1, 1, 1, 1), 3)
        line(ctx, [(-26, 2), (18, 0)], 2.4)
        ctx.pop_group_to_source(); ctx.paint_with_alpha(a); ctx.restore()

# ---------------------------------------------------------------- world-space fx
def float_text(ctx, s, x, y, size, col, t0, t1, t, rot=0.0, font="Bangers"):
    if not (t0 <= t <= t1): return
    k = back_out(seg(t, t0, t0 + 0.22), 2.4)
    a = 1 - seg(t, t1 - 0.2, t1)
    comic_text(ctx, s, x, y, size, col, rot=rot, scale=k, alpha=a, font=font)

def draw_world_fx(ctx, t):
    hx, hy = husband_head_pos(t)
    # hehehe
    if 2.3 <= t <= 3.8:
        for i, ch in enumerate("he he he"):
            if ch == ' ': continue
            tt = t - 2.3 - i * 0.05
            if tt < 0: continue
            k = back_out(clamp(tt / 0.18))
            a = 1 - seg(t, 3.55, 3.8)
            comic_text(ctx, ch, hx - 70 + i * 26, hy - 165 - tt * 30 + math.sin(t * 18 + i) * 6, 46,
                       hexc('#FFE27A'), scale=k, alpha=a, rot=math.sin(i) * 0.2)
    if 8.75 <= t <= 9.8:
        for i, ch in enumerate("he he"):
            if ch == ' ': continue
            tt = t - 8.75 - i * 0.05
            if tt < 0: continue
            comic_text(ctx, ch, hx - 50 + i * 26, hy - 165 - tt * 30 + math.sin(t * 18 + i) * 6, 44,
                       hexc('#FFE27A'), scale=back_out(clamp(tt / 0.18)), alpha=1 - seg(t, 9.6, 9.8), rot=math.sin(i) * 0.2)
    # shock "!"
    float_text(ctx, "!", hx + 115, hy - 120 - 10 * seg(t, 4.52, 4.9), 120, hexc('#FF4B3E'), 4.52, 5.05, t, rot=0.15)
    # Zzz
    if 5.15 <= t <= 7.45:
        for j in range(3):
            ph = ((t - 5.15) * 0.75 + j / 3) % 1.0
            if (t - 5.15) * 0.75 < j / 3: continue
            a = math.sin(ph * PI) * (1 - seg(t, 7.3, 7.45))
            comic_text(ctx, "Z", hx + 120 + ph * 70 + math.sin(ph * 6) * 10, hy - 90 - ph * 150, 34 + ph * 30,
                       hexc('#BFD7FF'), alpha=a, rot=-0.2)
    # wife "?"
    wx, wfy, wsc, *_ = wife_state(t)
    float_text(ctx, "?", wx + 90, wfy - 640 + math.sin(t * 6) * 6, 100, hexc('#FFE27A'), 6.15, 6.9, t, rot=0.12)
    # glint
    if 8.18 <= t <= 8.5:
        k = math.sin(seg(t, 8.18, 8.5) * PI)
        star4(ctx, hx - 36 + 24, hy - 12 - 22, 34 * k, t * 6)
    # wife "!!"
    float_text(ctx, "!!", wx + 90, wfy - 650, 110, hexc('#FF4B3E'), 9.22, 9.8, t, rot=-0.1)
    # THWACK
    if 12.70 <= t <= 13.35:
        k = back_out(seg(t, 12.70, 12.82), 2.6); a = 1 - seg(t, 13.15, 13.35)
        burst(ctx, HIT_PT[0] - 30, HIT_PT[1] - 170, 190 * k, hexc('#FFE14D'), t, alpha=a)
        comic_text(ctx, "THWACK!", HIT_PT[0] - 30, HIT_PT[1] - 170, 96, hexc('#FF3B30'), rot=-0.12, scale=k, alpha=a)
    # SORRY bubble
    if 13.55 <= t <= 14.5:
        k = back_out(seg(t, 13.55, 13.75), 2.2)
        bx, by = hx + 100, hy - 195
        ctx.save(); ctx.translate(bx, by); ctx.scale(k, k); ctx.rotate(0.06 + math.sin(t * 40) * 0.02)
        rrect(ctx, -140, -62, 280, 124, 50)
        ctx.move_to(-70, 50); ctx.line_to(-120, 120); ctx.line_to(-20, 58)
        ctx.set_source_rgba(1, 1, 1, 1); ctx.fill()
        rrect(ctx, -140, -62, 280, 124, 50); fill_stroke(ctx, None, 6)
        line(ctx, [(-70, 62), (-120, 120), (-26, 62)], 6)
        ctx.rectangle(-72, 54, 48, 12); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill()
        comic_text(ctx, "SORRY!!", math.sin(t * 50) * 2, 0, 74, hexc('#2B7BFF'), shadow=False)
        ctx.restore()

def star4(ctx, x, y, r, rot):
    if r <= 0.5: return
    ctx.save(); ctx.translate(x, y); ctx.rotate(rot * 0.2)
    ctx.move_to(0, -r)
    for i in range(1, 8):
        a = -PI / 2 + i * PI / 4; rr = r if i % 2 == 0 else r * 0.18
        ctx.line_to(math.cos(a) * rr, math.sin(a) * rr)
    ctx.close_path(); ctx.set_source_rgba(1, 1, 0.85, 1); ctx.fill()
    ctx.restore()
    radial_light(ctx, x, y, r * 1.6, (1, 1, 0.8), 0.6)

def burst(ctx, x, y, r, col, t, alpha=1.0):
    if r < 1: return
    ctx.save(); ctx.translate(x, y)
    ctx.push_group()
    rnd = random.Random(int(t * 15))
    n = 16
    ctx.move_to(r, 0)
    for i in range(1, n * 2):
        a = i * PI / n
        rr = r * (1.0 + rnd.uniform(-0.08, 0.12)) if i % 2 == 0 else r * 0.68
        ctx.line_to(math.cos(a) * rr * 1.25, math.sin(a) * rr * 0.85)
    ctx.close_path(); fill_stroke(ctx, col, 7)
    ctx.pop_group_to_source(); ctx.paint_with_alpha(alpha)
    ctx.restore()

# ---------------------------------------------------------------- lighting
def door_open_f(t): return ease_out(seg(t, 4.0, 4.7)) if t < 99 else 1

def lighting(ctx, t):
    # night multiply tint
    ctx.save(); ctx.set_operator(cairo.OPERATOR_MULTIPLY)
    ctx.set_source_rgba(0.62, 0.68, 0.92, 1); ctx.paint(); ctx.restore()
    # moon beam
    ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
    g = cairo.LinearGradient(700, 400, 600, 1500)
    g.add_color_stop_rgba(0, 0.25, 0.3, 0.45, 0.25); g.add_color_stop_rgba(1, 0.25, 0.3, 0.45, 0)
    ctx.move_to(560, 640); ctx.line_to(890, 640); ctx.line_to(1000, 1600); ctx.line_to(420, 1600); ctx.close_path()
    ctx.set_source(g); ctx.fill(); ctx.restore()
    # door light
    f = door_open_f(t)
    if f > 0:
        ctx.save(); ctx.set_operator(cairo.OPERATOR_ADD)
        g = cairo.LinearGradient(230, 1262, 700, 1900)
        g.add_color_stop_rgba(0, 0.55, 0.38, 0.15, 0.55 * f); g.add_color_stop_rgba(1, 0.55, 0.38, 0.15, 0)
        ctx.move_to(100, 1262); ctx.line_to(370, 1262); ctx.line_to(900, 1920); ctx.line_to(120, 1920); ctx.close_path()
        ctx.set_source(g); ctx.fill(); ctx.restore()
        radial_light(ctx, 230, 900, 520, (0.5, 0.33, 0.12), 0.25 * f)
    # phone light
    hx, hy = husband_head_pos(t)
    vis, on, xo, yo, ang = phone_state(t)
    if on:
        flick = 1 + 0.06 * math.sin(t * 9) + 0.04 * math.sin(t * 23)
        if 8.38 < t < 8.5: flick *= seg(t, 8.38, 8.5)
        radial_light(ctx, hx + 90, hy + 40, 340, (0.3, 0.45, 0.8), 0.32 * flick)
        radial_light(ctx, hx + 60, hy, 140, (0.35, 0.5, 0.75), 0.18 * flick)
    # clock glow
    radial_light(ctx, 1031, 1010, 70, (0.6, 0.08, 0.05), 0.3)

# ---------------------------------------------------------------- scene assembly
def draw_world(ctx, t):
    f = door_open_f(t)
    draw_room(ctx, t, f)
    if f > 0: draw_door_back(ctx, t, f)
    x, fy, sc, face, vis, front = wife_state(t)
    if vis and not front: draw_wife(ctx, t)
    draw_left_wall_strip(ctx)
    draw_door_front(ctx, t, f)
    draw_nightstand(ctx, t)
    draw_bed_back(ctx, t)
    hx, hy = husband_head_pos(t)
    draw_husband(ctx, t, 'body')
    draw_husband(ctx, t, 'head')
    sit = ease_io(seg(t, 13.05, 13.4))
    draw_blanket(ctx, t, 1050, 0)
    draw_husband(ctx, t, 'hands')
    pf = phone_fly(t)
    if pf:
        for i, d in enumerate((0.06, 0.03)):
            p2 = phone_fly(t - d)
            if p2:
                ctx.push_group(); draw_phone(ctx, p2[0], p2[1], p2[2], True); ctx.pop_group_to_source(); ctx.paint_with_alpha(0.25 + i * 0.15)
        draw_phone(ctx, pf[0], pf[1], pf[2], True)
    if vis and front: draw_wife(ctx, t)
    lighting(ctx, t)
    draw_feathers(ctx, t)
    draw_world_fx(ctx, t)

def camera(t):
    """returns (cx, cy, zoom)"""
    shots = [
        (0.00, 1.70, lambda k: (lerp(540, 600, k), lerp(980, 1010, k), lerp(1.0, 1.12, k))),
        (1.70, 4.00, lambda k: (700, lerp(1085, 1080, k), lerp(2.05, 2.3, k))),
        (4.00, 4.50, lambda k: (lerp(470, 440, k), 1000, lerp(1.12, 1.18, k))),
        (4.50, 6.00, lambda k: (690, 1060, lerp(2.15, 2.5, back_out(clamp(k * 10), 1.5)) + 0.08 * k)),
        (6.00, 7.40, lambda k: (lerp(430, 450, k), 1000, lerp(1.32, 1.38, k))),
        (7.40, 9.00, lambda k: (690, 1065, lerp(2.4, 2.6, k))),
        (9.00, 9.40, lambda k: (235, 830, lerp(1.85, 1.95, k))),
        (9.40, 9.88, lambda k: (232, 785, lerp(3.2, 3.7, ease_out(clamp(k * 3))))),
        (9.88, 10.45, lambda k: (685, 1045, lerp(3.0, 3.5, ease_out(clamp(k * 3))))),
        (10.45, 12.00, lambda k: (470, 1000, lerp(1.25, 1.34, k))),
        (12.00, 13.30, lambda k: (lerp(480, 560, ease_io(k)), lerp(1050, 1020, k), lerp(1.2, 1.4, ease_io(k)))),
        (13.30, 99, lambda k: (lerp(590, 600, k), lerp(1000, 990, k), lerp(1.55, 1.7, clamp(k)))),
    ]
    for a, b, fn in shots:
        if a <= t < b:
            return fn(seg(t, a, min(b, a + 1.2) if b == 99 else b))
    return 540, 960, 1

def shake(t):
    amp = 0
    if 12.70 <= t < 13.1: amp = 34 * (1 - seg(t, 12.7, 13.1)) ** 2
    if 10.6 <= t < 10.85: amp = 16 * (1 - seg(t, 10.6, 10.85))
    if 4.5 <= t < 4.62: amp = 10
    if 9.4 <= t < 9.55: amp = 12
    if 9.88 <= t < 10.0: amp = 10
    return noise1(t * 7, 1.3) * amp, noise1(t * 7, 4.7) * amp

def render_view(ctx, t, cam, vw, vh):
    cx, cy, z = cam
    ctx.save(); ctx.translate(vw / 2, vh / 2); ctx.scale(z, z); ctx.translate(-cx, -cy)
    draw_world(ctx, t)
    ctx.restore()

def vignette(ctx, w, h, a=0.55):
    g = cairo.RadialGradient(w / 2, h / 2, min(w, h) * 0.35, w / 2, h / 2, max(w, h) * 0.75)
    g.add_color_stop_rgba(0, 0, 0, 0, 0); g.add_color_stop_rgba(1, 0, 0, 0.05, a)
    ctx.set_source(g); ctx.rectangle(0, 0, w, h); ctx.fill()

def render_frame(t):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(0, 0, 0); ctx.paint()
    SPLIT = 14.45
    if t < SPLIT:
        sx, sy = shake(t)
        ctx.save(); ctx.translate(sx, sy)
        cx, cy, z = camera(t)
        ctx.translate(W / 2, H / 2); ctx.scale(z, z); ctx.translate(-cx, -cy)
        draw_world(ctx, t)
        ctx.restore()
        vignette(ctx, W, H)
    else:
        # comic split: wife on top, husband on bottom
        ctx.set_source_rgb(0.97, 0.95, 0.9); ctx.paint()
        k = ease_out(seg(t, SPLIT, SPLIT + 0.35))
        tt = t
        wx, wfy, wsc, *_ = wife_state(tt)
        hx, hy = husband_head_pos(tt)
        panels = [
            (0, (wx + 10, wfy - 520 * wsc, 2.05), -1),
            (1, (hx + 10, hy + 70, 2.15), 1),
        ]
        for idx, (cx, cy, z), d in panels:
            ctx.save()
            ox = d * (1 - k) * W
            ctx.translate(ox, 0)
            y0 = idx * H / 2
            ctx.rectangle(0, y0, W, H / 2); ctx.clip()
            ctx.translate(0, y0)
            sx, sy = (math.sin(t * 60) * 3, math.sin(t * 53) * 2) if idx == 1 else (0, 0)
            ctx.translate(sx, sy)
            ctx.translate(W / 2, H / 4); ctx.scale(z, z); ctx.translate(-cx, -cy)
            draw_world(ctx, tt)
            ctx.restore()
            ctx.save(); ctx.translate(ox, idx * H / 2); vignette(ctx, W, H / 2, 0.45); ctx.restore()
        # speed/focus lines in top panel
        ctx.save(); ctx.rectangle(0, 0, W, H / 2); ctx.clip()
        rnd = random.Random(int(t * 12))
        for i in range(36):
            a = i / 36 * 2 * PI + rnd.uniform(-0.05, 0.05)
            r0 = rnd.uniform(380, 470)
            ctx.move_to(W / 2 + math.cos(a) * r0, H / 4 + math.sin(a) * r0 * 0.8)
            ctx.line_to(W / 2 + math.cos(a) * 1200, H / 4 + math.sin(a) * 1200)
            ctx.set_source_rgba(1, 0.3, 0.2, 0.18 * k); ctx.set_line_width(rnd.uniform(3, 10)); ctx.stroke()
        ctx.restore()
        # divider
        dk = ease_out(seg(t, SPLIT + 0.15, SPLIT + 0.45))
        ctx.save(); ctx.translate(W / 2, H / 2); ctx.rotate(-0.035)
        ctx.rectangle(-W * 0.6 * dk, -11, W * 1.2 * dk, 22); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill()
        ctx.rectangle(-W * 0.6 * dk, -11, W * 1.2 * dk, 22); ctx.set_source_rgba(*INK); ctx.set_line_width(6); ctx.stroke()
        ctx.restore()
        comic_text(ctx, "VS", W / 2, H / 2, 110, hexc('#FFD23F'), rot=-0.08, scale=back_out(seg(t, SPLIT + 0.35, SPLIT + 0.6), 2.5))
        # end tag
        if t > 15.05:
            kk = ease_out(seg(t, 15.05, 15.4))
            ctx.save(); ctx.translate(0, (1 - kk) * 200)
            rrect(ctx, 90, H - 230, W - 180, 120, 40); ctx.set_source_rgba(0, 0, 0, 0.72); ctx.fill()
            comic_text(ctx, "TAG SOMEONE WHO DOES THIS", W / 2, H - 170, 70, (1, 1, 1, 1), shadow=False, ow=6)
            ctx.restore()

    # screen-space titles
    if 0.35 <= t <= 1.75:
        k = back_out(seg(t, 0.35, 0.6), 2.0); a = 1 - seg(t, 1.5, 1.75)
        ctx.save(); ctx.translate(0, 0)
        comic_text(ctx, "2:00 AM", W / 2, 300, 150, hexc('#FFE27A'), scale=k, alpha=a, rot=-0.04)
        ctx.restore()
    if 10.6 <= t <= 12.0:
        k = seg(t, 10.6, 10.72); s = lerp(2.6, 1.0, ease_in(k)); a = 1 - seg(t, 11.8, 12.0)
        ctx.save(); ctx.translate(W / 2, 520); ctx.rotate(-0.12); ctx.scale(s, s)
        ctx.push_group()
        rrect(ctx, -330, -105, 660, 210, 24); ctx.set_source_rgba(1, 1, 1, 0.92); ctx.fill()
        rrect(ctx, -330, -105, 660, 210, 24); ctx.set_source_rgba(0.85, 0.1, 0.12, 1); ctx.set_line_width(16); ctx.stroke()
        rrect(ctx, -305, -82, 610, 164, 16); ctx.set_line_width(5); ctx.stroke()
        comic_text(ctx, "BUSTED!", 0, 0, 170, hexc('#E0141E'), outline=(0.35, 0, 0, 1), shadow=False, ow=7)
        ctx.pop_group_to_source(); ctx.paint_with_alpha(a * clamp(k * 3))
        ctx.restore()

    # impact frames
    if 12.69 <= t < 12.725:
        ctx.set_operator(cairo.OPERATOR_DIFFERENCE); ctx.set_source_rgb(1, 1, 1); ctx.paint(); ctx.set_operator(cairo.OPERATOR_OVER)
    elif 12.725 <= t < 12.79:
        ctx.set_source_rgba(1, 1, 1, 0.55 * (1 - seg(t, 12.725, 12.79))); ctx.paint()
    # fades
    if t < 0.4:
        ctx.set_source_rgba(0, 0, 0, 1 - t / 0.4); ctx.paint()
    if t > DUR - 0.35:
        ctx.set_source_rgba(0, 0, 0, seg(t, DUR - 0.35, DUR)); ctx.paint()
    # subtle grain
    rnd = random.Random(int(t * 1000))
    ctx.set_source_rgba(1, 1, 1, 0.035)
    for i in range(500):
        ctx.rectangle(rnd.random() * W, rnd.random() * H, 2, 2)
    ctx.fill()
    surf.flush()
    return surf

def frame_bytes(i):
    t = i / FPS
    surf = render_frame(t)
    return bytes(surf.get_data())

if __name__ == '__main__':
    if sys.argv[1] == 'still':
        for ts in sys.argv[3:]:
            t = float(ts)
            render_frame(t).write_to_png(f"{sys.argv[2]}/f_{t:05.2f}.png")
    else:
        import subprocess
        from multiprocessing import Pool
        out = sys.argv[2]
        n = int(DUR * FPS)
        p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgra', '-s', f'{W}x{H}', '-r', str(FPS),
                              '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for i, b in enumerate(pool.imap(frame_bytes, range(n), chunksize=4)):
                p.stdin.write(b)
                if i % 60 == 0: print(i, flush=True)
        p.stdin.close(); p.wait()
