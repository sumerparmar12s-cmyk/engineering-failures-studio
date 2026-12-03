"""Personified map countries (googly eyes, mouths, gloved arms) + 1812 props, drawn with cairo."""
import math, cairo, numpy as np
from PIL import Image, ImageFilter
from toons import _pil, sticker, INK
def _surf(w, h): s = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h); c = cairo.Context(s); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND); return s, c
def eye(c, x, y, r, look=(0, 0), squint=0.0, blink=0.0):
    c.save(); c.translate(x, y); c.scale(1, max(0.08, 1.15 - blink))
    c.arc(0, 0, r, 0, 2 * math.pi); c.set_source_rgb(1, 1, 1); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(max(2.5, r * 0.14)); c.stroke()
    px, py = look[0] * r * 0.38, look[1] * r * 0.38; c.arc(px, py, r * 0.46, 0, 2 * math.pi); c.set_source_rgb(*INK); c.fill()
    c.arc(px - r * 0.16, py - r * 0.18, r * 0.13, 0, 2 * math.pi); c.set_source_rgb(1, 1, 1); c.fill()
    c.restore()
    if squint > 0:
        c.save(); c.translate(x, y); c.new_path(); c.rectangle(-r * 1.2, -r * 1.4, r * 2.4, r * (0.3 + 0.9 * squint)); c.restore()
def face(c, x, y, s, expr='neutral', look=(0, 0), blink=0.0):
    """s = eye radius in px."""
    gap = s * 1.25
    for sx in (-1, 1): eye(c, x + sx * gap, y, s, look, blink=blink)
    c.set_source_rgb(*INK); c.set_line_width(max(3, s * 0.22))
    if expr in ('angry', 'furious'):
        for sx in (-1, 1): c.move_to(x + sx * gap * 1.55, y - s * 1.5); c.line_to(x + sx * gap * 0.45, y - s * 1.0 - (s * 0.25 if expr == 'furious' else 0)); c.stroke()
    if expr in ('worried', 'confused'):
        c.move_to(x - gap * 1.5, y - s * 1.2); c.line_to(x - gap * 0.5, y - s * 1.55); c.stroke()
        if expr == 'worried': c.move_to(x + gap * 1.5, y - s * 1.2); c.line_to(x + gap * 0.5, y - s * 1.55); c.stroke()
        else: c.move_to(x + gap * 0.5, y - s * 1.35); c.line_to(x + gap * 1.5, y - s * 1.35); c.stroke()
    my = y + s * 1.7; w = s * 1.1
    c.new_path()
    if expr == 'happy': c.move_to(x - w, my - s * 0.2); c.curve_to(x - w * 0.5, my + s * 0.6, x + w * 0.5, my + s * 0.6, x + w, my - s * 0.2); c.stroke()
    elif expr in ('shout', 'furious'):
        c.save(); c.translate(x, my + s * 0.2); c.scale(1, 0.8); c.arc(0, 0, s * 0.75, 0, 2 * math.pi); c.restore(); c.set_source_rgb(0.45, 0.08, 0.1); c.fill_preserve(); c.set_source_rgb(*INK); c.stroke()
    elif expr == 'smug': c.move_to(x - w, my); c.curve_to(x - w * 0.3, my + s * 0.35, x + w * 0.3, my + s * 0.2, x + w, my - s * 0.45); c.stroke()
    elif expr in ('worried', 'confused'): c.move_to(x - w * 0.7, my + s * 0.25); c.curve_to(x - w * 0.2, my - s * 0.15, x + w * 0.2, my + s * 0.35, x + w * 0.7, my); c.stroke()
    elif expr == 'o': c.arc(x, my + s * 0.1, s * 0.35, 0, 2 * math.pi); c.set_source_rgb(0.45, 0.08, 0.1); c.fill_preserve(); c.set_source_rgb(*INK); c.stroke()
    else: c.move_to(x - w * 0.6, my); c.line_to(x + w * 0.6, my); c.stroke()
def glove(c, x, y, s, ang=0.0, kind='open'):
    c.save(); c.translate(x, y); c.rotate(ang)
    c.new_path()
    if kind == 'point':
        c.arc(0, 0, s * 0.55, 0, 2 * math.pi); c.set_source_rgb(1, 1, 1); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(s * 0.14); c.stroke()
        c.new_path(); c.move_to(s * 0.3, -s * 0.12); c.line_to(s * 1.25, -s * 0.12); c.arc(s * 1.25, 0, s * 0.12, -math.pi / 2, math.pi / 2); c.line_to(s * 0.3, s * 0.12)
        c.set_source_rgb(1, 1, 1); c.fill_preserve(); c.set_source_rgb(*INK); c.stroke()
    else:
        for i in range(4):
            a = -0.9 + i * 0.6 if kind == 'open' else -0.4 + i * 0.25; L = s * (0.95 if kind == 'open' else 0.6)
            c.new_path(); c.move_to(0, 0); c.line_to(math.cos(a) * L, math.sin(a) * L); c.set_source_rgb(*INK); c.set_line_width(s * 0.42); c.stroke()
            c.new_path(); c.move_to(0, 0); c.line_to(math.cos(a) * L, math.sin(a) * L); c.set_source_rgb(1, 1, 1); c.set_line_width(s * 0.28); c.stroke()
        c.arc(0, 0, s * 0.55, 0, 2 * math.pi); c.set_source_rgb(1, 1, 1); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(s * 0.14); c.stroke()
    c.restore()
def arm(c, x0, y0, x1, y1, s, col, kind='open', bend=0.3):
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2; dx, dy = x1 - x0, y1 - y0; cx, cy = mx - dy * bend, my + dx * bend
    for lw, cc in ((s * 0.8, INK), (s * 0.56, col)):
        c.new_path(); c.move_to(x0, y0); c.curve_to(cx, cy, cx, cy, x1, y1); c.set_source_rgb(*cc); c.set_line_width(lw); c.stroke()
    glove(c, x1, y1, s, math.atan2(y1 - cy, x1 - cx), kind)
def flame(c, x, y, s, t, seed=0):
    """cluster of flickering teardrop flames (outer red-orange, mid orange, inner yellow)."""
    for j, (ox, sz) in enumerate(((-0.45, 0.7), (0.45, 0.75), (0, 1.0))):
        for col, k in (((0.95, 0.25, 0.05), 1.0), ((1, 0.6, 0.1), 0.7), ((1, 0.93, 0.5), 0.4)):
            f = 0.85 + 0.25 * math.sin(t * 14 + j * 2.1 + seed) + 0.1 * math.sin(t * 31 + j)
            h = s * sz * k * 1.6 * f; w = s * sz * k * 0.55; cx = x + ox * s; sway = math.sin(t * 9 + j + seed) * w * 0.35
            c.new_path(); c.move_to(cx - w, y); c.curve_to(cx - w, y - h * 0.45, cx + sway - w * 0.2, y - h * 0.7, cx + sway, y - h)
            c.curve_to(cx + sway + w * 0.2, y - h * 0.7, cx + w, y - h * 0.45, cx + w, y); c.close_path(); c.set_source_rgb(*col); c.fill()
def redcoat(phase=0.0, S=120, eat=False):
    s, c = _surf(S, int(S * 1.9)); k = S / 120; c.scale(k, k)
    for i, ph in enumerate((phase, phase + math.pi)):
        th = math.sin(ph) * 0.4; x2 = 60 + math.sin(th) * 70; y2 = 140 + math.cos(th) * 70
        c.move_to(60, 140); c.line_to(x2, y2); c.set_source_rgb(*INK); c.set_line_width(22); c.stroke(); c.move_to(60, 140); c.line_to(x2, y2); c.set_source_rgb(0.95, 0.95, 0.92); c.set_line_width(15); c.stroke()
        c.arc(x2 + 4, y2 + 2, 8, 0, 2 * math.pi); c.set_source_rgb(0.1, 0.1, 0.1); c.fill()
    c.new_path(); c.move_to(30, 145); c.curve_to(25, 90, 40, 75, 60, 75); c.curve_to(80, 75, 95, 90, 90, 145); c.close_path(); c.set_source_rgb(0.82, 0.1, 0.12); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(4); c.stroke()
    c.move_to(36, 82); c.line_to(84, 140); c.move_to(84, 82); c.line_to(36, 140); c.set_source_rgb(1, 1, 1); c.set_line_width(6); c.stroke()
    c.arc(60, 55, 22, 0, 2 * math.pi); c.set_source_rgb(0.98, 0.82, 0.68); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(3.5); c.stroke()
    c.arc(52, 54, 3.5, 0, 6.3); c.arc(68, 54, 3.5, 0, 6.3); c.set_source_rgb(*INK); c.fill()
    c.rectangle(40, 6, 40, 34); c.set_source_rgb(0.08, 0.08, 0.1); c.fill_preserve(); c.set_source_rgb(*INK); c.stroke(); c.rectangle(36, 36, 48, 6); c.fill(); c.arc(60, 12, 5, 0, 6.3); c.set_source_rgb(1, 1, 1); c.fill()
    if eat:
        c.move_to(78, 95); c.line_to(70, 62); c.set_source_rgb(0.6, 0.6, 0.65); c.set_line_width(4); c.stroke(); c.arc(70, 66 + 3 * math.sin(phase * 3), 6, 0, 6.3); c.set_source_rgb(0.75, 0.45, 0.25); c.fill()
    else:
        c.move_to(88, 140); c.line_to(100, 30); c.set_source_rgb(0.35, 0.22, 0.12); c.set_line_width(7); c.stroke(); c.move_to(100, 30); c.line_to(103, 5); c.set_source_rgb(0.75, 0.75, 0.78); c.set_line_width(3); c.stroke()
    return sticker(_pil(s), ow=3)
def whitehouse(S=300, burnt=0.0):
    s, c = _surf(S, int(S * 0.7)); k = S / 300; c.scale(k, k)
    wall = tuple(1 - 0.55 * burnt * v for v in (1, 1.05, 1.1))
    c.rectangle(20, 80, 260, 110); c.set_source_rgb(*wall); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(4); c.stroke()
    c.new_path(); c.move_to(105, 80); c.line_to(150, 45); c.line_to(195, 80); c.close_path(); c.set_source_rgb(*wall); c.fill_preserve(); c.set_source_rgb(*INK); c.stroke()
    for i in range(6): c.rectangle(110 + i * 15, 85, 7, 100); c.set_source_rgb(*(v * 0.9 for v in wall)); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(2); c.stroke()
    for x in (35, 65, 220, 250):
        for y in (100, 145): c.rectangle(x, y, 16, 24); c.set_source_rgb(0.3 + 0.6 * burnt, 0.45 * (1 - burnt) + 0.3 * burnt, 0.6 * (1 - burnt)); c.fill()
    c.rectangle(10, 188, 280, 10); c.set_source_rgb(0.45, 0.6, 0.35); c.fill()
    return sticker(_pil(s), ow=4)
def capitol(S=240):
    s, c = _surf(S, int(S * 0.8)); k = S / 240; c.scale(k, k)
    c.rectangle(20, 110, 200, 70); c.set_source_rgb(0.97, 0.97, 0.95); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(4); c.stroke()
    c.new_path(); c.arc(120, 110, 45, math.pi, 2 * math.pi); c.close_path(); c.set_source_rgb(0.95, 0.95, 0.93); c.fill_preserve(); c.set_source_rgb(*INK); c.stroke()
    c.rectangle(112, 50, 16, 18); c.set_source_rgb(0.95, 0.95, 0.93); c.fill_preserve(); c.set_source_rgb(*INK); c.stroke()
    return sticker(_pil(s), ow=4)
def table(S=240):
    s, c = _surf(S, int(S * 0.7)); k = S / 240; c.scale(k, k)
    c.rectangle(20, 70, 200, 18); c.set_source_rgb(0.55, 0.33, 0.18); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(4); c.stroke()
    for x in (35, 195): c.rectangle(x, 88, 10, 70); c.fill()
    c.save(); c.translate(120, 66); c.scale(1, 0.3); c.arc(0, 0, 60, 0, 2 * math.pi); c.restore(); c.set_source_rgb(1, 1, 1); c.fill_preserve(); c.set_source_rgb(*INK); c.stroke()
    c.save(); c.translate(120, 55); c.scale(1, 0.55); c.arc(0, 0, 32, math.pi, 2 * math.pi); c.restore(); c.set_source_rgb(0.75, 0.42, 0.2); c.fill()
    c.arc(70, 50, 12, 0, 6.3); c.set_source_rgb(0.85, 0.15, 0.2); c.fill(); c.arc(170, 50, 12, 0, 6.3); c.set_source_rgb(0.95, 0.75, 0.2); c.fill()
    return sticker(_pil(s), ow=4)
def portrait(S=180):
    s, c = _surf(S, int(S * 1.25)); k = S / 180; c.scale(k, k)
    c.rectangle(10, 10, 160, 205); c.set_source_rgb(0.75, 0.55, 0.15); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(5); c.stroke()
    c.rectangle(28, 28, 124, 169); c.set_source_rgb(0.35, 0.3, 0.25); c.fill()
    c.arc(90, 90, 30, 0, 6.3); c.set_source_rgb(0.95, 0.85, 0.75); c.fill(); c.new_path(); c.arc(90, 80, 33, math.pi * 1.05, math.pi * 1.95); c.set_source_rgb(0.95, 0.95, 0.95); c.set_line_width(14); c.stroke()
    c.move_to(50, 197); c.curve_to(55, 140, 125, 140, 130, 197); c.set_source_rgb(0.1, 0.1, 0.12); c.fill()
    return sticker(_pil(s), ow=4)
def us_flag15(S=300, t=0.0):
    s, c = _surf(S, int(S * 0.8)); k = S / 300; c.scale(k, k)
    c.move_to(20, 230); c.line_to(20, 10); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()
    w, h = 250, 150
    def wav(x, y): return x, y + 10 * math.sin(x / 40 + t * 6) * (x - 22) / w
    for i in range(15):
        y0 = 15 + i * h / 15
        c.new_path(); pts = [wav(22 + x, y0) for x in range(0, w + 1, 10)] + [wav(22 + x, y0 + h / 15 + 0.6) for x in range(w, -1, -10)]
        [(c.move_to if j == 0 else c.line_to)(*p) for j, p in enumerate(pts)]; c.close_path(); c.set_source_rgb(*((0.75, 0.1, 0.15) if i % 2 == 0 else (1, 1, 1))); c.fill()
    c.new_path(); pts = [wav(22 + x, 15) for x in range(0, 111, 10)] + [wav(22 + x, 15 + h * 8 / 15) for x in range(110, -1, -10)]
    [(c.move_to if j == 0 else c.line_to)(*p) for j, p in enumerate(pts)]; c.close_path(); c.set_source_rgb(0.15, 0.2, 0.45); c.fill()
    for r in range(3):
        for q in range(5): x, y = wav(36 + q * 20, 30 + r * 22); c.arc(x, y, 4, 0, 6.3); c.set_source_rgb(1, 1, 1); c.fill()
    return sticker(_pil(s), ow=4)
def parchment(title, lines, S=420, stamp=None):
    s, c = _surf(S, int(S * 1.15)); k = S / 420; c.scale(k, k)
    c.new_path(); c.move_to(30, 25); c.curve_to(150, 10, 270, 35, 390, 20); c.line_to(395, 440); c.curve_to(270, 455, 150, 430, 25, 450); c.close_path()
    g = cairo.LinearGradient(0, 0, 420, 0); g.add_color_stop_rgb(0, 0.86, 0.76, 0.55); g.add_color_stop_rgb(0.5, 0.97, 0.91, 0.75); g.add_color_stop_rgb(1, 0.84, 0.73, 0.52); c.set_source(g); c.fill_preserve(); c.set_source_rgb(0.4, 0.28, 0.15); c.set_line_width(4); c.stroke()
    c.select_font_face('Serif', 0, 1); c.set_source_rgb(0.22, 0.14, 0.08); c.set_font_size(40)
    for i, ln in enumerate(title.split('\n')): e = c.text_extents(ln); c.move_to(210 - e.width / 2, 90 + i * 46); c.show_text(ln)
    c.select_font_face('Serif', 1, 0); c.set_font_size(27)
    y0 = 110 + 46 * len(title.split('\n'))
    for i, ln in enumerate(lines): e = c.text_extents(ln); c.move_to(210 - e.width / 2, y0 + i * 38); c.show_text(ln)
    if stamp:
        c.save(); c.translate(210, 360); c.rotate(-0.15); c.select_font_face('Sans', 0, 1); c.set_font_size(48); e = c.text_extents(stamp)
        c.rectangle(-e.width / 2 - 18, -48, e.width + 36, 66); c.set_source_rgb(0.8, 0.1, 0.12); c.set_line_width(7); c.stroke(); c.move_to(-e.width / 2, 0); c.show_text(stamp); c.restore()
    return sticker(_pil(s), ow=4)
def ship(S=240, flag_col=(0.82, 0.1, 0.12)):
    s, c = _surf(S, int(S * 0.95)); k = S / 240; c.scale(k, k)
    c.new_path(); c.move_to(15, 160); c.line_to(225, 160); c.curve_to(210, 205, 40, 205, 15, 160); c.close_path(); c.set_source_rgb(0.35, 0.22, 0.12); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(4); c.stroke()
    c.move_to(20, 172); c.line_to(220, 172); c.set_source_rgb(0.95, 0.85, 0.3); c.set_line_width(5); c.stroke()
    for mx, top in ((80, 25), (150, 40)):
        c.move_to(mx, top); c.line_to(mx, 162); c.set_source_rgb(*INK); c.set_line_width(6); c.stroke()
        for w_, y_ in ((60, top + 15), (76, top + 60)):
            c.new_path(); c.move_to(mx - w_ / 2, y_); c.curve_to(mx - w_ / 2 + 6, y_ + 30, mx + w_ / 2 - 6, y_ + 30, mx + w_ / 2, y_); c.line_to(mx + w_ / 2 - 3, y_ + 38); c.curve_to(mx, y_ + 46, mx, y_ + 46, mx - w_ / 2 + 3, y_ + 38); c.close_path()
            c.set_source_rgb(1, 0.98, 0.93); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(3); c.stroke()
        c.rectangle(mx + 3, top - 4, 28, 16); c.set_source_rgb(*flag_col); c.fill()
    return sticker(_pil(s), ow=4)
def bubble(text, size=50, tail='left', col=(1, 1, 1)):
    from toons import bubble as B
    return B(text, size, tail=tail, col=col)
if __name__ == '__main__':
    s, c = _surf(1400, 700); c.set_source_rgb(0.3, 0.45, 0.55); c.paint()
    c.new_path(); c.arc(220, 330, 170, 0, 6.3); c.set_source_rgb(0.25, 0.45, 0.9); c.fill_preserve(); c.set_source_rgb(*INK); c.set_line_width(4); c.stroke()
    face(c, 220, 300, 32, 'furious', (0.5, -0.2)); arm(c, 340, 330, 470, 240, 34, (0.25, 0.45, 0.9), 'point')
    face(c, 620, 300, 28, 'worried', (-0.6, 0)); face(c, 900, 300, 28, 'confused', (0.3, 0.3)); face(c, 1180, 300, 28, 'smug')
    flame(c, 900, 600, 70, 0.3)
    out = _pil(s)
    for i, im in enumerate([redcoat(0.4), redcoat(1.2, eat=True), whitehouse(260), whitehouse(260, 0.8), capitol(200), table(220), portrait(150), us_flag15(260, 0.5), ship(200)]):
        out.alpha_composite(im, (20 + (i % 9) * 150, 480 if i < 2 else 20)) if False else None
    row = [redcoat(0.4), redcoat(1.2, eat=True), whitehouse(240), whitehouse(240, 0.8), table(200), portrait(130), us_flag15(240, 0.5), ship(190), parchment('Treaty of\nGhent', ['December 24, 1814', 'Borders: same'], 220, 'NOTHING')]
    canvas = Image.new('RGBA', (2200, 700), (60, 90, 110, 255)); canvas.alpha_composite(out, (0, 0)); x = 1420
    for im in row:
        if x + im.width > 2200: x = 1420
        canvas.alpha_composite(im, (x if x + im.width <= 2200 else 1420, 20 if row.index(im) < 5 else 360)); x += im.width + 10
    canvas.convert('RGB').resize((1650, 525)).save('/tmp/claude-0/fr/chars.png')
