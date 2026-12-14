"""Preview overlays for a key still: ms timer (top right), yellow arrows, 2-3 word caption (white bold, soft shadow).
usage: python3 overlay_still.py IN.png OUT.png "30 ms" "blasts the airbag open" ARROWS
ARROWS = "x0,y0,x1,y1;..." in 0-1 image fractions (tail -> head)"""
import sys, math
from PIL import Image, ImageDraw, ImageFilter, ImageFont
src, dst, timer, cap = sys.argv[1:5]; arrows = sys.argv[5] if len(sys.argv) > 5 else ''
im = Image.open(src).convert('RGBA'); W, H = im.size; s = W / 1080
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
for f in ('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', '/usr/share/fonts/truetype/msttcorefonts/Arial_Bold.ttf'):
    try: ImageFont.truetype(f, 10); BOLD = f
    except OSError: pass


def shadowed(layer_fn):
    sh = Image.new('RGBA', im.size, (0, 0, 0, 0)); layer_fn(ImageDraw.Draw(sh), (0, 0, 0, 170), 4 * s)
    sh = sh.filter(ImageFilter.GaussianBlur(6 * s)); im.alpha_composite(sh)
    fg = Image.new('RGBA', im.size, (0, 0, 0, 0)); layer_fn(ImageDraw.Draw(fg), None, 0); im.alpha_composite(fg)


# yellow arrows
for a in filter(None, arrows.split(';')):
    x0, y0, x1, y1 = [float(v) for v in a.split(',')]; x0, x1 = x0 * W, x1 * W; y0, y1 = y0 * H, y1 * H
    ang = math.atan2(y1 - y0, x1 - x0); hl = 34 * s; hw = 26 * s
    bx, by = x1 - hl * math.cos(ang), y1 - hl * math.sin(ang)
    head = [(x1, y1), (bx + hw * math.sin(ang), by - hw * math.cos(ang)), (bx - hw * math.sin(ang), by + hw * math.cos(ang))]

    def arrow(d, col, off, x0=x0, y0=y0, bx=bx, by=by, head=head):
        c = col or (255, 214, 0, 255); o = off
        d.line([(x0 + o, y0 + o), (bx + o, by + o)], fill=c, width=int(14 * s)); d.polygon([(px + o, py + o) for px, py in head], fill=c)
    shadowed(arrow)

# timer pill, top right
ft = ImageFont.truetype(BOLD, int(64 * s)); tw = ft.getlength(timer)
def pill(d, col, off):
    x1 = W - 50 * s; x0 = x1 - tw - 56 * s; y0 = 120 * s; y1 = y0 + 96 * s
    d.rounded_rectangle([x0 + off, y0 + off, x1 + off, y1 + off], radius=48 * s, fill=col or (255, 214, 0, 255))
    if not col: d.text((x0 + 28 * s, y0 + 14 * s), timer, font=ft, fill=(0, 0, 0, 255))
shadowed(pill)

# caption: white bold, soft shadow, lower middle (safe zone)
fc = ImageFont.truetype(BOLD, int(76 * s)); cw = fc.getlength(cap); cx = (W - cw) / 2; cyy = 1180 * s
def caption(d, col, off):
    d.text((cx + off, cyy + off), cap, font=fc, fill=col or (255, 255, 255, 255), stroke_width=int(3 * s) if not col else 0, stroke_fill=(0, 0, 0, 255))
shadowed(caption)
im.convert('RGB').save(dst); print('saved', dst)
