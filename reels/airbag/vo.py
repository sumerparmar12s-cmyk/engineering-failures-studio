"""Kokoro am_michael narration, sentence by sentence, from the FINAL section of script.md -> work/vo_raw.wav + work/segments.json"""
import re, json, os, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
M = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../.toolchain/kokoro/')
k = Kokoro(M + 'kokoro-v1.0.onnx', M + 'voices-v1.0.bin'); SR = 24000; SPEED = float(os.environ.get('SPEED', 1.1))
txt = open('script.md').read().split('## US English FINAL')[1].split('\n', 1)[1].strip()
paras = [p.strip() for p in txt.split('\n\n') if p.strip()]
def sil(s): return np.zeros(int(SR * s), np.float32)
out = [sil(0.15)]; segs = []
for pi, p in enumerate(paras):
    sents = [s.strip() for s in re.findall(r'[^.?!]+(?:\.\.\.|[.?!]+)?', p) if s.strip()]
    for si, s in enumerate(sents):
        a, _ = k.create(s, voice='am_michael', speed=SPEED, lang='en-us'); a = a.astype(np.float32)
        idx = np.where(np.abs(a) > 0.008)[0]
        if len(idx): a = a[max(0, idx[0] - 240): idx[-1] + 1200]
        segs.append(dict(para=pi, start=round(sum(len(x) for x in out) / SR, 3), dur=round(len(a) / SR, 3), text=s)); out.append(a)
        g = 0.42 if si == len(sents) - 1 else 0.2
        if s.endswith('...') or s.endswith('?'): g = 0.5
        out.append(sil(g))
out.append(sil(1.2))
sf.write('work/vo_raw.wav', np.concatenate(out), SR); json.dump(segs, open('work/segments.json', 'w'), indent=1)
print('total', round(sum(len(x) for x in out) / SR, 2))
