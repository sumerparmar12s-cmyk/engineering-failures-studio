"""Depth maps for the 12 photos (Depth Anything V2 small, ONNX). Writes work/depth/NN.npy (0 = far, 1 = near), 941x1672."""
import numpy as np, onnxruntime as ort, os, sys
from PIL import Image
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.makedirs(f'{R}/work/depth', exist_ok=True)
s = ort.InferenceSession('/home/user/engineering-failures-studio/.toolchain/depth/da2s.onnx', providers=['CPUExecutionProvider'])
inp = s.get_inputs()[0].name; print(s.get_inputs()[0].shape)
for i in range(1, 13):
    im = Image.open(f'{R}/pics/{i:02d}.png').convert('RGB'); w, h = im.size
    x = np.asarray(im.resize((518, 924), Image.BICUBIC), np.float32) / 255; x = (x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
    d = s.run(None, {inp: x.transpose(2, 0, 1)[None].astype(np.float32)})[0][0]
    d = np.asarray(Image.fromarray(d.astype(np.float32)).resize((w, h), Image.BICUBIC)); d = (d - d.min()) / (d.max() - d.min() + 1e-6)
    np.save(f'{R}/work/depth/{i:02d}.npy', d.astype(np.float32)); Image.fromarray((d * 255).astype(np.uint8)).save(f'{R}/work/depth/{i:02d}.png'); print(i, flush=True)
