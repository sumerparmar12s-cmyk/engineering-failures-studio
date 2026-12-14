"""Kokoro am_michael VO per script line -> vo/vo.wav + vo/lines.json (start/end per line)"""
import json, re, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
M = '/home/user/engineering-failures-studio/.toolchain/kokoro/'
k = Kokoro(M + 'kokoro-v1.0.onnx', M + 'voices-v1.0.bin'); SR = 24000
lines = [l.split('|', 1) for l in open('script_final.md').read().split('## Narration (final)')[1].strip().splitlines() if '|' in l]
SAY = {'2.3 million': 'two point three million', '15th, 1919': 'fifteenth, nineteen nineteen', '35 miles': 'thirty-five miles', 'About 150': 'About a hundred and fifty'}
GAP = {'L1': 0.3, 'L2': 0.25, 'L3': 0.3, 'L4': 0.3, 'L6': 0.3, 'L7': 0.3, 'L8': 0.25, 'L9': 0.35, 'L11': 0.3, 'L12': 0.35}
out = [np.zeros(int(0.15 * SR), np.float32)]; meta = []
def t(): return sum(len(x) for x in out) / SR
for name, txt in lines:
    s = txt
    for a, b in SAY.items(): s = s.replace(a, b)
    a, _ = k.create(s, voice='am_michael', speed=1.22, lang='en-us'); a = a.astype(np.float32)
    nz = np.nonzero(np.abs(a) > 0.01)[0]; a = a[max(0, nz[0] - 600): nz[-1] + 1200]
    meta.append(dict(id=name, text=txt, start=round(t(), 3), end=round(t() + len(a) / SR, 3))); out.append(a)
    out.append(np.zeros(int(GAP.get(name, 0.2) * SR), np.float32))
v = np.concatenate(out); sf.write('vo/vo_raw.wav', v, SR); json.dump(meta, open('vo/lines.json', 'w'), indent=1)
for m in meta: print(m['id'], m['start'], m['end'])
print('total', len(v) / SR)
