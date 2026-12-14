import sys, glob
from PIL import Image, ImageDraw
fs = sorted(glob.glob(sys.argv[1] + '/*.jpg'), key=lambda f: int(f.split('_')[-1][:4])); W = int(sys.argv[3]) if len(sys.argv) > 3 else 8
a = [Image.open(f) for f in fs]; w, h = 230, 409
im = Image.new('RGB', (w * min(W, len(a)), h * ((len(a) + W - 1) // W)))
for i, x in enumerate(a):
    x = x.resize((w, h)); ImageDraw.Draw(x).text((4, 4), fs[i].split('/')[-1], fill=(255, 255, 0)); im.paste(x, ((i % W) * w, (i // W) * h))
im.save(sys.argv[2], quality=88)
