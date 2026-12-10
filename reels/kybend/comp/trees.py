"""tree positions where the USGS aerial shows trees (dark green), away from the road -> work/trees.json"""
import json, random, numpy as np
from PIL import Image
random.seed(7)
A = np.asarray(Image.open('work/aerial.jpg').convert('RGB'), np.int32); H = 1500
P = np.array(json.load(open('work/route.json'))['pts'])
out = []
for gx in range(-420, 421, 7):
    for gy in range(-420, 421, 7):
        x = gx + random.uniform(-3, 3); y = gy + random.uniform(-3, 3)
        r, g, b = A[int(H - y), int(x + H)]
        if g > r + 4 and r + g + b < 230 and np.min(np.hypot(P[:, 0] - x, P[:, 1] - y)) > 6.5:
            out.append((round(x, 2), round(y, 2), round(random.uniform(0, 6.28), 2), round(random.uniform(0.9, 1.5), 2), random.randint(0, 2)))
json.dump(out, open('work/trees.json', 'w')); print(len(out))
