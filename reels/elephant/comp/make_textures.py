"""Sign / label textures (system python + PIL). usage: python3 make_textures.py NAME '{"lines":[[text, size_frac_of_h, color],...],"w":..,"h":..,"bg":..}'
-> assets/NAME.png  (lines are stacked and centred; size is a fraction of the image height)"""
import sys, json, os
from PIL import Image, ImageDraw, ImageFont
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FI = '/usr/share/fonts/opentype/inter/'
name, spec = sys.argv[1], json.loads(sys.argv[2])
w, h = spec['w'], spec['h']; im = Image.new('RGB', (w, h), spec['bg']); d = ImageDraw.Draw(im)
fonts = [ImageFont.truetype(FI + ('InterDisplay-Black.otf' if i == 0 else 'Inter-Bold.otf'), int(h * s)) for i, (t, s, c) in enumerate(spec['lines'])]
heights = [f.getbbox(t)[3] - f.getbbox(t)[1] for (t, s, c), f in zip(spec['lines'], fonts)]
gap = h * 0.06; tot = sum(heights) + gap * (len(heights) - 1); y = (h - tot) / 2
for (t, s, c), f, hh in zip(spec['lines'], fonts, heights):
    d.text((w / 2, y + hh / 2), t, font=f, fill=c, anchor='mm'); y += hh + gap
im.save(f'{R}/assets/{name}.png'); print('tex', name)
