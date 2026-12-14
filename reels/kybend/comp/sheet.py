import sys, glob
from PIL import Image
fs = sys.argv[2:]; ims = [Image.open(f).resize((360, 640)) for f in fs]
c = Image.new('RGB', (360 * len(ims), 640))
for i, im in enumerate(ims): c.paste(im, (i * 360, 0))
c.save(sys.argv[1], quality=85)
