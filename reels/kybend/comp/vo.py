"""Kokoro am_michael VO per script line -> vo/vo.wav + vo/lines.json (start/end per line)"""
import json, re, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
M = '/home/user/engineering-failures-studio/.toolchain/kokoro/'
k = Kokoro(M + 'kokoro-v1.0.onnx', M + 'voices-v1.0.bin'); SR = 24000
lines = [l.split('|', 1) for l in open('script.md').read().split('## Narration (final)')[1].strip().splitlines() if '|' in l]
SAY = {'2010': 'twenty-ten', '2020': 'twenty-twenty', '1811': 'eighteen-eleven', '1812': 'eighteen-twelve', '36 degrees, 30 minutes': 'thirty-six degrees, thirty minutes',
       'New Madrid': 'New Mad-rid', '18 people': 'eighteen people', 'Only 9': 'Only nine'}
GAP = {'L1': 0.25, 'L7': 0.45, 'L12': 0.45, 'L13': 0.35, 'L16': 0.3, 'L18': 0.45}
out = [np.zeros(int(0.15 * SR), np.float32)]; meta = []
def t(): return sum(len(x) for x in out) / SR
for name, txt in lines:
    s = txt
    for a, b in SAY.items(): s = s.replace(a, b)
    a, _ = k.create(s, voice='am_michael', speed=1.15, lang='en-us'); a = a.astype(np.float32)
    nz = np.nonzero(np.abs(a) > 0.01)[0]; a = a[max(0, nz[0] - 600): nz[-1] + 1200]
    meta.append(dict(id=name, text=txt, start=round(t(), 3), end=round(t() + len(a) / SR, 3))); out.append(a)
    out.append(np.zeros(int(GAP.get(name, 0.2) * SR), np.float32))
v = np.concatenate(out); sf.write('vo/vo_raw.wav', v, SR); json.dump(meta, open('vo/lines.json', 'w'), indent=1)
for m in meta: print(m['id'], m['start'], m['end'])
print('total', len(v) / SR)
