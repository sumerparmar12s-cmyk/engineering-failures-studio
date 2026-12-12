"""Original artwork (PIL) for the whale reel: crate label, 1970 car-dealer ad. Writes work/*.png."""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import os, random
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); W = f'{R}/work'; os.makedirs(W, exist_ok=True)
B = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; SB = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
f = lambda p, s: ImageFont.truetype(p, s)


def ctext(d, cx, y, s, font, fill):
    w = d.textlength(s, font=font); d.text((cx - w / 2, y), s, font=font, fill=fill)


def label():
    im = Image.new('RGB', (1024, 320), (196, 22, 16)); d = ImageDraw.Draw(im)
    d.rectangle((12, 12, 1011, 307), outline=(250, 240, 225), width=10)
    ctext(d, 512, 40, 'DANGER', f(B, 70), (250, 240, 225))
    ctext(d, 512, 140, 'EXPLOSIVES', f(B, 120), (250, 240, 225))
    im.save(f'{W}/explosives.png')


def ad():
    """vintage newspaper car-dealer ad (invented dealer name, original drawing of a cartoon whale)"""
    w, h = 900, 1180; im = Image.new('RGB', (w, h), (240, 230, 205)); d = ImageDraw.Draw(im)
    random.seed(3)
    for _ in range(9000):
        x, y = random.randrange(w), random.randrange(h); c = random.randint(205, 232); d.point((x, y), fill=(c, c - 8, c - 30))
    d.rectangle((18, 18, w - 19, h - 19), outline=(30, 25, 20), width=8); d.rectangle((34, 34, w - 35, h - 35), outline=(30, 25, 20), width=2)
    ctext(d, w / 2, 70, 'GET A', f(SB, 86), (30, 25, 20))
    ctext(d, w / 2, 165, 'WHALE', f(B, 190), (20, 70, 120))
    ctext(d, w / 2, 370, 'OF A DEAL!', f(SB, 96), (30, 25, 20))
    # cartoon whale
    cx, cy = w / 2, 640
    d.ellipse((cx - 250, cy - 120, cx + 200, cy + 120), fill=(60, 110, 160), outline=(20, 40, 60), width=6)
    d.polygon([(cx + 180, cy - 10), (cx + 330, cy - 110), (cx + 300, cy), (cx + 330, cy + 100)], fill=(60, 110, 160), outline=(20, 40, 60))
    d.chord((cx - 220, cy - 10, cx + 150, cy + 120), 0, 180, fill=(225, 235, 240))
    d.ellipse((cx - 150, cy - 50, cx - 120, cy - 20), fill=(20, 20, 20))
    d.arc((cx - 200, cy - 10, cx - 60, cy + 60), 20, 120, fill=(20, 40, 60), width=5)
    for i in range(3): d.line((cx - 60 + i * 30, cy - 120, cx - 90 + i * 40, cy - 210), fill=(90, 160, 220), width=8)
    ctext(d, w / 2, 800, '1970 MODELS', f(B, 64), (30, 25, 20))
    ctext(d, w / 2, 880, 'LOW, LOW PRICES', f(B, 52), (170, 30, 20))
    d.line((80, 970, w - 80, 970), fill=(30, 25, 20), width=3)
    ctext(d, w / 2, 1000, 'COASTAL MOTORS', f(SB, 58), (30, 25, 20))
    ctext(d, w / 2, 1080, 'NEW & USED  ·  OPEN SUNDAY', f(B, 34), (30, 25, 20))
    im = im.filter(ImageFilter.GaussianBlur(0.6)); im.save(f'{W}/ad.png')


if __name__ == '__main__':
    label(); ad()
