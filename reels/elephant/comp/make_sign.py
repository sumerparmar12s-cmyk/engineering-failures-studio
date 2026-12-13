"""weathered white barn sign 'FACTSPHERE / FARM · EST. 2024' (channel name inside the 3D world) -> assets/factsphere_sign.png"""
import os, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
w, h = 2048, 640
im = Image.new('RGB', (w, h), (236, 232, 220)); d = ImageDraw.Draw(im); rr = random.Random(3)
for k in range(9000):
    x, y = rr.randint(0, w - 1), rr.randint(0, h - 1); c = rr.randint(190, 226); d.point((x, y), fill=(c, c - 3, c - 12))
for k in range(14):                                   # plank seams
    y = int(h * (k + 1) / 5)
    if y < h: d.line([0, y, w, y], fill=(205, 200, 188), width=3)
d.rectangle([18, 18, w - 18, h - 18], outline=(150, 22, 20), width=22)
f1 = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Black.otf', 250); f2 = ImageFont.truetype('/usr/share/fonts/opentype/inter/Inter-Bold.otf', 110)
d.text((w / 2, h * 0.42), 'FACTSPHERE', font=f1, fill=(158, 24, 22), anchor='mm')
d.text((w / 2, h * 0.80), 'FARM  ·  EST. 2024', font=f2, fill=(40, 34, 30), anchor='mm')
for k in range(2500):                                 # paint wear over the letters
    x, y = rr.randint(0, w - 1), rr.randint(0, h - 1); c = rr.randint(200, 230); d.ellipse([x, y, x + rr.randint(1, 4), y + rr.randint(1, 3)], fill=(c, c - 4, c - 14))
im = im.filter(ImageFilter.GaussianBlur(0.8)); os.makedirs(f'{R}/assets', exist_ok=True); im.save(f'{R}/assets/factsphere_sign.png')
