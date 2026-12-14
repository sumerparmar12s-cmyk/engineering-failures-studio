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
    st = Image.new('L', (w, h), 0); d = ImageDraw.Draw(st)
    for k in range(18):                                           # soft age stains near the edges
        x, y = random.choice([random.randint(0, w), random.choice([0, w])]), random.choice([random.randint(0, h), random.choice([0, h])])
        r = random.randint(30, 90); d.ellipse((x - r, y - r, x + r, y + r), fill=110)
    st = st.filter(ImageFilter.GaussianBlur(40))
    im = Image.composite(Image.new('RGB', (w, h), (222, 202, 160)), im, st)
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


def chalkboard():
    w, h = 1600, 800; im = Image.new('RGB', (w, h), (46, 92, 68)); d = ImageDraw.Draw(im); random.seed(5)
    for k in range(9000):                                         # chalk dust / smudges
        x, y = random.randint(0, w - 1), random.randint(0, h - 1); c = random.randint(52, 70); d.point((x, y), fill=(c, c + 40, c + 18))
    for k in range(14):
        x, y = random.randint(0, w), random.randint(0, h); d.ellipse((x - 120, y - 30, x + 120, y + 30), fill=(58, 104, 80))
    im = im.filter(ImageFilter.GaussianBlur(3)); d = ImageDraw.Draw(im); ch = (236, 236, 226)
    sc = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf', 96) if os.path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf') else f(SERR, 96)
    d.text((110, 90), 'December 25th', font=sc, fill=ch)
    d.text((110, 260), 'Arithmetic:', font=f(SERR, 80), fill=ch)
    d.text((160, 380), '12 x 7 = 84', font=f(SERR, 80), fill=ch)
    d.text((160, 500), '144 / 12 = 12', font=f(SERR, 80), fill=ch)
    d.line((110, 210, 1300, 210), fill=ch, width=5)
    im.save(f'{W}/chalkboard.png')


def newspaper():
    """original 1870-style front page (invented masthead, no real paper's name)"""
    w, h = 1400, 1900; im = paper(w, h, seed=7); d = ImageDraw.Draw(im); ink = (30, 24, 18)
    center(d, 70, 'THE EVENING LEDGER', f(SER, 92), ink, w)
    d.line((60, 200, w - 60, 200), fill=ink, width=5); d.line((60, 212, w - 60, 212), fill=ink, width=2)
    center(d, 222, 'WASHINGTON  ·  JUNE 29, 1870  ·  PRICE TWO CENTS', f(SERR, 34), ink, w)
    d.line((60, 272, w - 60, 272), fill=ink, width=2)
    center(d, 320, 'CHRISTMAS', f(SER, 180), (150, 20, 18), w)
    center(d, 545, 'A FEDERAL HOLIDAY', f(SER, 104), ink, w)
    center(d, 700, 'Congress Passes the Act; the President Signs', f(SERR, 50), ink, w)
    d.line((60, 790, w - 60, 790), fill=ink, width=2)
    random.seed(3)
    for col in range(3):                                           # body columns: grey "text" lines (illegible filler)
        x0 = 70 + col * 430
        for r in range(40):
            y = 830 + r * 26; L = random.randint(300, 400) if r % 9 != 8 else random.randint(120, 250)
            d.line((x0, y, x0 + L, y), fill=(120, 108, 92), width=9)
        if col < 2: d.line((x0 + 410, 820, x0 + 410, 1880), fill=ink, width=2)
    im.save(f'{W}/newspaper.png')


def bible():
    """an open old book (generic, no real page text) for the 'not in the Bible' beat"""
    w, h = 1400, 900; im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 40, w - 20, h - 20), 30, fill=(120, 30, 22, 255))            # red leather cover
    for side in (0, 1):
        pg = paper(640, 800, seed=11 + side).convert('RGBA'); im.alpha_composite(pg, (50 + side * 660, 60))
    d = ImageDraw.Draw(im); random.seed(9)
    for side in (0, 1):
        x0 = 100 + side * 660
        d.text((x0, 100), ['CHAPTER I', 'CHAPTER II'][side], font=f(SER, 38), fill=(150, 20, 18))
        for r in range(22):
            y = 180 + r * 30; L = random.randint(430, 540)
            d.line((x0, y, x0 + L, y), fill=(110, 95, 80), width=8)
    d.line((w / 2, 60, w / 2, h - 40), fill=(90, 70, 50), width=6)
    im.save(f'{W}/bible.png')


if __name__ == '__main__':
    if not os.path.exists(f'{W}/notice.png'): notice()
    if not os.path.exists(f'{W}/chalkboard.png'): chalkboard()
    if not os.path.exists(f'{W}/newspaper.png'): newspaper()
    if not os.path.exists(f'{W}/bible.png'): bible()
