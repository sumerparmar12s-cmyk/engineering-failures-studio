"""Original 2D art for the Christmas-ban reel (system python + PIL): the 1659 fine notice (paper texture)."""
import os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W = f'{R}/work'; os.makedirs(W, exist_ok=True)
SER = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
SERR = '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
f = lambda p, s: ImageFont.truetype(p, s)


def paper(w, h, seed=1):
    random.seed(seed); im = Image.new('RGB', (w, h), (238, 226, 196)); px = im.load()
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            n = random.randint(-9, 9); c = (238 + n, 226 + n, 196 + n)
            for dy in (0, 1):
                for dx in (0, 1):
                    if x + dx < w and y + dy < h: px[x + dx, y + dy] = c
    d = ImageDraw.Draw(im)
    for k in range(18):                                           # soft age stains near the edges
        x, y = random.choice([random.randint(0, w), random.choice([0, w])]), random.choice([random.randint(0, h), random.choice([0, h])])
        r = random.randint(30, 90); d.ellipse((x - r, y - r, x + r, y + r), fill=(222, 202, 160))
    return im.filter(ImageFilter.GaussianBlur(1.2))


def center(d, y, txt, font, fill, W_):
    w = d.textlength(txt, font=font); d.text(((W_ - w) / 2, y), txt, font=font, fill=fill)


def notice():
    w, h = 900, 1200; im = paper(w, h); d = ImageDraw.Draw(im); ink = (40, 26, 16); red = (170, 20, 18)
    d.rectangle((30, 30, w - 30, h - 30), outline=ink, width=5); d.rectangle((44, 44, w - 44, h - 44), outline=ink, width=2)
    center(d, 90, 'BY ORDER OF THE', f(SERR, 46), ink, w)
    center(d, 150, 'GENERAL COURT', f(SER, 70), ink, w)
    center(d, 240, 'MASSACHUSETTS BAY  ·  1659', f(SERR, 40), ink, w)
    d.line((120, 320, w - 120, 320), fill=ink, width=3)
    center(d, 370, 'NOTICE', f(SER, 120), red, w)
    for i, t in enumerate(('Whosoever shall be found', 'observing any such day as', 'CHRISTMAS', 'by forbearing of labor,', 'feasting, or any other way,', 'shall pay for every offence')):
        center(d, 540 + i * 66, t, f(SER if t == 'CHRISTMAS' else SERR, 54 if t == 'CHRISTMAS' else 42), ink, w)
    center(d, 960, 'FINE: 5 SHILLINGS', f(SER, 78), red, w)
    d.line((120, 1070, w - 120, 1070), fill=ink, width=3)
    im.save(f'{W}/notice.png')


if __name__ == '__main__':
    if not os.path.exists(f'{W}/notice.png'): notice()
