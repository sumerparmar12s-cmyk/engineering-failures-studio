"""Kokoro am_michael VO per script line -> vo/vo.wav + vo/lines.json (start/end per line)"""
import json, re, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
M = '/home/user/engineering-failures-studio/.toolchain/kokoro/'
k = Kokoro(M + 'kokoro-v1.0.onnx', M + 'voices-v1.0.bin'); SR = 24000
lines = [l.split('|', 1) for l in open('script.md').read().split('## Narration (final)')[1].strip().splitlines() if '|' in l]
SAY = {'2020': 'twenty-twenty', '1783': 'seventeen eighty-three', '1755': 'seventeen fifty-five', '1818': 'eighteen eighteen', '1700s': 'seventeen hundreds', '149': 'one hundred forty-nine', '150': 'a hundred and fifty', '35 years': 'thirty-five years', '49th': 'forty-ninth', 'lower 48': 'lower forty-eight',
       'U.S.': 'U.S.'}
GAP = {'L1': 0.2, 'L3': 0.35, 'L5': 0.3, 'L9': 0.45, 'L11': 0.3, 'L15': 0.4, 'L18': 0.45}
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
