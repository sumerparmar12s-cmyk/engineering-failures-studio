"""Original artwork (PIL) for the Crash at Crush reel: 1896 excursion ticket, telegram card, newspaper front page,
postage stamp + half-wheel icons. Writes work/*.png. All designs are original; the newspaper name is invented."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os, random, math
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W = f'{R}/work'; os.makedirs(W, exist_ok=True)
B = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; SB = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
SR = '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'; MONO = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
f = lambda p, s: ImageFont.truetype(p, s)
INK = (35, 28, 22)


def ctext(d, cx, y, s, font, fill):
    w = d.textlength(s, font=font); d.text((cx - w / 2, y), s, font=font, fill=fill)


def paper(w, h, col=(242, 232, 205), seed=3):
    im = Image.new('RGBA', (w, h), col + (255,)); d = ImageDraw.Draw(im); random.seed(seed)
    for _ in range(w * h // 60):
        x, y = random.randrange(w), random.randrange(h); c = random.randint(-18, 6)
        d.point((x, y), fill=(col[0] + c, col[1] + c, col[2] + c - 6, 255))
    return im, d


def ticket():
    w, h = 980, 470; im, d = paper(w, h, (236, 205, 140), 5)
    d.rectangle((14, 14, w - 15, h - 15), outline=INK, width=6); d.rectangle((28, 28, w - 29, h - 29), outline=INK, width=2)
    d.line((740, 28, 740, h - 29), fill=INK, width=3)
    for y in range(40, h - 40, 22): d.ellipse((734, y, 746, y + 10), fill=(236, 205, 140))
    ctext(d, 385, 48, 'M. K. & T. RAILWAY', f(SB, 46), INK)
    ctext(d, 385, 110, 'GRAND EXCURSION', f(B, 64), (150, 25, 18))
    ctext(d, 385, 190, 'TO', f(SB, 34), INK)
    ctext(d, 385, 228, 'CRUSH, TEXAS', f(SB, 78), INK)
    ctext(d, 385, 330, 'SEE THE GREAT TRAIN COLLISION', f(B, 30), INK)
    ctext(d, 385, 378, 'SEPT. 15, 1896  ·  ROUND TRIP', f(B, 30), INK)
    ctext(d, 860, 80, 'GOOD', f(B, 36), INK); ctext(d, 860, 125, 'FOR ONE', f(B, 30), INK); ctext(d, 860, 165, 'PASSAGE', f(B, 30), INK)
    ctext(d, 860, 260, 'No.', f(SB, 30), INK); ctext(d, 860, 300, '04817', f(MONO, 40), (150, 25, 18))
    im.filter(ImageFilter.GaussianBlur(0.5)).save(f'{W}/ticket.png')


def telegram(word, col):
    w, h = 900, 560; im, d = paper(w, h, (246, 240, 222), 7)
    d.rectangle((12, 12, w - 13, h - 13), outline=INK, width=5)
    ctext(d, w / 2, 36, 'TELEGRAM', f(SB, 70), INK)
    d.line((60, 130, w - 60, 130), fill=INK, width=3)
    lines = ['TO: W. G. CRUSH', 'PASSENGER DEPT.', ''] + (['YOU ARE DISMISSED', 'EFFECTIVE AT ONCE'] if word == 'FIRED' else ['RETURN TO WORK', 'AT ONCE'])
    for i, s in enumerate(lines): d.text((80, 160 + i * 62), s, font=f(MONO, 46), fill=INK)
    im = im.filter(ImageFilter.GaussianBlur(0.5))
    # rubber stamp
    st = Image.new('RGBA', (620, 230), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    sd.rounded_rectangle((10, 10, 610, 220), 24, outline=col + (235,), width=14)
    ctext(sd, 310, 30, word, f(B, 150), col + (235,))
    random.seed(len(word))
    for _ in range(900):
        x, y = random.randrange(620), random.randrange(230); sd.point((x, y), fill=(0, 0, 0, 0))
    st = st.rotate(-14, Image.BICUBIC, expand=True)
    im.alpha_composite(st, (w - st.width - 20, h - st.height + 10))
    im.save(f'{W}/tele_{word.lower()}.png')


def newspaper():
    w, h = 900, 1150; im, d = paper(w, h, (238, 232, 214), 9)
    ctext(d, w / 2, 30, 'THE PRAIRIE HERALD', f(SB, 78), INK)
    d.line((40, 130, w - 40, 130), fill=INK, width=4); d.line((40, 140, w - 40, 140), fill=INK, width=1)
    ctext(d, w / 2, 146, 'TEXAS  ·  WEDNESDAY, SEPTEMBER 16, 1896  ·  FIVE CENTS', f(SR, 24), INK)
    d.line((40, 182, w - 40, 182), fill=INK, width=2)
    ctext(d, w / 2, 200, 'EXTRA!', f(B, 70), (150, 25, 18))
    ctext(d, w / 2, 290, 'ENGINES MEET', f(SB, 104), INK)
    ctext(d, w / 2, 405, 'AT CRUSH', f(SB, 104), INK)
    ctext(d, w / 2, 530, 'Boilers Burst Before Forty Thousand', f(SR, 36), INK)
    # woodcut-style drawing: two engines reared up nose to nose, steam cloud
    ox, oy = 90, 610; d.rectangle((ox, oy, w - 90, oy + 330), outline=INK, width=3)
    for i in range(60):
        a = random.uniform(0, 2 * math.pi); r = random.uniform(20, 120); cx, cy = w / 2 + r * math.cos(a) * 1.6, oy + 120 + r * math.sin(a) * 0.7
        d.ellipse((cx - 30, cy - 22, cx + 30, cy + 22), outline=INK, width=2)
    for sg in (-1, 1):
        x0 = w / 2 + sg * 20; pts = [(x0, oy + 160), (x0 + sg * 230, oy + 250), (x0 + sg * 230, oy + 300), (x0, oy + 215)]
        d.polygon(pts, fill=(80, 70, 60), outline=INK)
        for k in range(3):
            cx = x0 + sg * (60 + k * 70); d.ellipse((cx - 28, oy + 262 - sg * 0, cx + 28, oy + 318), outline=INK, width=4)
    d.line((ox, oy + 318, w - 90, oy + 318), fill=INK, width=4)
    for c in range(3):
        x = 60 + c * 270
        for k in range(5): d.line((x, 975 + k * 30, x + 240, 975 + k * 30), fill=(120, 110, 95), width=6)
    im.filter(ImageFilter.GaussianBlur(0.6)).save(f'{W}/news.png')


def stamp_icon():
    s = 240; im = Image.new('RGBA', (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle((10, 10, s - 10, s - 10), fill=(250, 246, 235, 255))
    for k in range(10, s - 10, 22):
        for (x, y) in ((k, 10), (k, s - 10), (10, k), (s - 10, k)): d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=(0, 0, 0, 0))
    d.rectangle((40, 40, s - 40, s - 40), fill=(40, 110, 60, 255))
    d.ellipse((80, 70, 160, 150), fill=(235, 225, 200, 255))
    ctext(d, s / 2, 160, '2c', f(B, 40), (250, 246, 235))
    im.save(f'{W}/i_stamp.png')


def halfwheel_icon():
    s = 520; im = Image.new('RGBA', (s, s // 2 + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = (s / 2, s / 2 + 10); r = 240
    d.pieslice((c[0] - r, c[1] - r, c[0] + r, c[1] + r), 180, 360, fill=(180, 30, 20, 255), outline=(20, 20, 20, 255), width=10)
    d.pieslice((c[0] - r * 0.82, c[1] - r * 0.82, c[0] + r * 0.82, c[1] + r * 0.82), 180, 360, fill=(0, 0, 0, 0))
    for k in range(8):
        a = math.pi + math.pi * (k + 0.5) / 8; d.line((c[0], c[1], c[0] + r * 0.82 * math.cos(a), c[1] + r * 0.82 * math.sin(a)), fill=(180, 30, 20, 255), width=16)
    d.ellipse((c[0] - 40, c[1] - 40, c[0] + 40, c[1] + 40), fill=(60, 60, 60, 255))
    for k in range(9):                                       # jagged break edge
        x = c[0] - r + k * (2 * r / 8); d.polygon([(x - 14, c[1]), (x, c[1] + 22), (x + 14, c[1])], fill=(20, 20, 20, 255))
    im.save(f'{W}/i_halfwheel.png')


if __name__ == '__main__':
    ticket(); telegram('FIRED', (200, 30, 25)); telegram('HIRED', (30, 150, 60)); newspaper(); stamp_icon(); halfwheel_icon()
