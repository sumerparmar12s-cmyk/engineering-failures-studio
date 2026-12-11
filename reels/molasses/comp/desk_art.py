"""Original artwork for S11 (system python + PIL): work/drawing.png, work/seal.png"""
import os
from PIL import Image, ImageDraw, ImageFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def font(sz, bold=False):
    return ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-%s.otf' % ('Bold' if bold else 'Regular'), sz)


def drawing(path):
    """ink-on-linen style tank drawing (original artwork): elevation, plan, dimensions, title block"""
    W, H = 2400, 1700; im = Image.new('RGB', (W, H), (232, 222, 196)); d = ImageDraw.Draw(im); ink = (40, 44, 58)
    d.rectangle([40, 40, W - 40, H - 40], outline=ink, width=6)
    x0, x1, yb, yt = 220, 1300, 1350, 520                                   # elevation
    d.rectangle([x0, yt, x1, yb], outline=ink, width=5)
    for k in range(1, 7): y = yb - (yb - yt) * k / 7; d.line([x0, y, x1, y], fill=ink, width=2)
    for k in range(1, 12): x = x0 + (x1 - x0) * k / 12; d.line([x, yb, x, yb - 60], fill=ink, width=1)
    d.polygon([(x0 - 10, yt), ((x0 + x1) / 2, yt - 110), (x1 + 10, yt)], outline=ink, width=4)
    d.ellipse([x0 + 470, yb - 150, x0 + 560, yb - 60], outline=ink, width=3)
    d.line([x0, yb + 80, x1, yb + 80], fill=ink, width=2); d.text(((x0 + x1) / 2, yb + 115), "90'-0\" DIA.", fill=ink, font=font(44), anchor='mm')
    d.line([x1 + 80, yt, x1 + 80, yb], fill=ink, width=2); d.text((x1 + 120, (yt + yb) / 2), "50'-0\"", fill=ink, font=font(44), anchor='lm')
    d.text(((x0 + x1) / 2, yt - 170), 'ELEVATION', fill=ink, font=font(48, True), anchor='mm')
    cx, cy, r = 1850, 760, 330                                              # plan
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=ink, width=5); d.ellipse([cx - r + 24, cy - r + 24, cx + r - 24, cy + r - 24], outline=ink, width=2)
    d.line([cx - r - 40, cy, cx + r + 40, cy], fill=ink, width=1); d.line([cx, cy - r - 40, cx, cy + r + 40], fill=ink, width=1)
    d.text((cx, cy - r - 90), 'PLAN', fill=ink, font=font(48, True), anchor='mm')
    d.rectangle([1500, 1250, W - 80, H - 80], outline=ink, width=4)       # title block
    d.text((1530, 1285), 'STEEL STORAGE TANK', fill=ink, font=font(52, True))
    d.text((1530, 1360), 'PLATE THICKNESS & RIVETING SCHEDULE', fill=ink, font=font(34))
    d.text((1530, 1410), 'STRESS CALCULATIONS ATTACHED', fill=ink, font=font(34))
    d.text((1530, 1480), 'SCALE 1/8" = 1\'-0"', fill=ink, font=font(34))
    d.line([1530, 1590, 2050, 1590], fill=ink, width=2); d.text((1530, 1600), 'ENGINEER', fill=ink, font=font(28))
    im.save(path)


def seal(path):
    S = 1024; im = Image.new('RGBA', (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); red = (176, 28, 30, 235)
    d.ellipse([30, 30, S - 30, S - 30], outline=red, width=34); d.ellipse([120, 120, S - 120, S - 120], outline=red, width=12)
    d.text((S / 2, S / 2 - 70), 'APPROVED', fill=red, font=font(150, True), anchor='mm')
    d.text((S / 2, S / 2 + 90), 'ENGINEER', fill=red, font=font(96, True), anchor='mm')
    im.save(path)



if __name__ == '__main__':
    os.makedirs(f'{R}/work', exist_ok=True); drawing(f'{R}/work/drawing.png'); seal(f'{R}/work/seal.png')
