"""labels for the realistic camel reel -> assets/*.png (system python, PIL)
coke_label.png (bottle wrap), can_label.png (can wrap), vend_panel.png (FactSphere vending door), led.png"""
import os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = f'{R}/assets'; os.makedirs(A, exist_ok=True)
FI = '/usr/share/fonts/opentype/inter/'
RED = (200, 16, 30)
def wave(d, w, h, y0, amp, col, width):
    pts = [(x, y0 + amp * __import__('math').sin(x / w * 6.283 * 1.5)) for x in range(0, w + 1, 8)]
    d.line(pts, fill=col, width=width)
# bottle wrap: label is 4096 x 1024 (wraps 360 deg)
w, h = 4096, 1024; im = Image.new('RGB', (w, h), RED); d = ImageDraw.Draw(im)
wave(d, w, h, h * 0.78, 50, (255, 255, 255), 34)
f = ImageFont.truetype(FI + 'InterDisplay-BlackItalic.otf', 520)
for cx in (w * 0.25, w * 0.75): d.text((cx, h * 0.42), 'Coke', font=f, fill=(255, 255, 255), anchor='mm')
f2 = ImageFont.truetype(FI + 'Inter-Bold.otf', 70)
for cx in (w * 0.25, w * 0.75): d.text((cx, h * 0.9), '30 GALLONS · CAMEL SIZE', font=f2, fill=(255, 255, 255), anchor='mm')
im.filter(ImageFilter.GaussianBlur(0.6)).save(f'{A}/coke_label.png')
# can wrap 2048 x 1024
w, h = 2048, 1024; im = Image.new('RGB', (w, h), RED); d = ImageDraw.Draw(im)
wave(d, w, h, h * 0.72, 40, (255, 255, 255), 26)
f = ImageFont.truetype(FI + 'InterDisplay-BlackItalic.otf', 300)
for cx in (w * 0.25, w * 0.75): d.text((cx, h * 0.42), 'Coke', font=f, fill=(255, 255, 255), anchor='mm')
f2 = ImageFont.truetype(FI + 'Inter-Bold.otf', 46)
for cx in (w * 0.25, w * 0.75): d.text((cx, h * 0.88), '12 FL OZ (355 mL)', font=f2, fill=(255, 255, 255), anchor='mm')
im.save(f'{A}/can_label.png')
# vending door panel: brushed red metal look + FactSphere brand + buttons drawn in 3D separately
w, h = 1024, 1400; im = Image.new('RGB', (w, h), (178, 18, 26)); d = ImageDraw.Draw(im); rr = random.Random(2)
for y in range(h):
    c = rr.randint(-6, 6); d.line([0, y, w, y], fill=(178 + c, 18 + c // 2, 26 + c // 2))
d.rounded_rectangle([60, 70, w - 60, 330], 30, fill=(250, 250, 248))
d.text((w / 2, 165), 'FactSphere', font=ImageFont.truetype(FI + 'Inter-Black.otf', 132), fill=(178, 18, 26), anchor='mm')
d.text((w / 2, 272), 'ICE COLD  ·  HUMP SODA', font=ImageFont.truetype(FI + 'Inter-Bold.otf', 52), fill=(40, 40, 44), anchor='mm')
d.rounded_rectangle([60, 1200, w - 60, 1330], 20, fill=(20, 20, 24))
d.text((w / 2, 1265), 'INSERT COIN →', font=ImageFont.truetype(FI + 'Inter-Bold.otf', 60), fill=(250, 210, 60), anchor='mm')
im.save(f'{A}/vend_panel.png')
# LED price
im = Image.new('RGB', (512, 160), (8, 6, 4)); d = ImageDraw.Draw(im)
d.text((256, 80), '$1.50', font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', 110), fill=(255, 70, 30), anchor='mm')
im.filter(ImageFilter.GaussianBlur(1.2)).save(f'{A}/led.png')
print('textures ok')
