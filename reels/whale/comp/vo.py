"""Kokoro VO, narrator am_michael -> vo/vo.mp3, vo/lines.json.  Run from reels/whale."""
import json, subprocess, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
M = '/home/user/engineering-failures-studio/.toolchain/kokoro/'
k = Kokoro(M + 'kokoro-v1.0.onnx', M + 'voices-v1.0.bin'); SR = 24000
L = [
 ('L1', "This man's brand-new car just got crushed... by a whale."),
 ('L2', "No ocean. No storm. Just a parking lot... and a really bad plan."),
 ('L3', "Florence, Oregon. November, nineteen seventy."),
 ('L4', "A dead sperm whale washed up on the beach. Forty-five feet long. Eight tons. And it stank."),
 ('L5', "The job of getting rid of it went to... the highway department."),
 ('L6', "You'd think they'd just bury it. Nope. They treated it like a boulder. Their plan? Dynamite."),
 ('L7', "Twenty cases. Half a ton of explosives."),
 ('L8', "One veteran with explosives training warned them. Twenty sticks would do. Not twenty cases."),
 ('L9', "They lit it anyway."),
 ('L10', "The blast threw whale high into the sky... and then, it all came down."),
 ('L11', "On the crowd. On the cars. Up to eight hundred feet away."),
 ('L12', "And most of the whale? Still lying right there on the beach. Even the seagulls flew away."),
 ('L13', "That crushed car? It belonged to a local explosives expert. He'd bought it just days before... at a sale promising, a whale of a deal."),
]
GAP = {'L1': 0.3, 'L2': 0.35, 'L3': 0.3, 'L5': 0.25, 'L6': 0.3, 'L8': 0.35, 'L9': 0.6, 'L10': 0.25, 'L11': 0.3, 'L12': 0.45}
def say(txt, voice, speed):
    a, _ = k.create(txt, voice=voice, speed=speed, lang='en-us'); a = a.astype(np.float32)
    nz = np.nonzero(np.abs(a) > 0.01)[0]; return a[max(0, nz[0] - 600): nz[-1] + 1200]
out = [np.zeros(int(0.15 * SR), np.float32)]; meta = []
def t(): return sum(len(x) for x in out) / SR
for name, txt in L:
    a = say(txt, 'am_michael', 1.2)
    meta.append(dict(id=name, text=txt, start=round(t(), 3), end=round(t() + len(a) / SR, 3))); out.append(a)
    out.append(np.zeros(int(GAP.get(name, 0.22) * SR), np.float32))
v = np.concatenate(out); v = v / np.abs(v).max() * 0.9
sf.write('vo/vo_raw.wav', v, SR); json.dump(meta, open('vo/lines.json', 'w'), indent=1)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'vo/vo_raw.wav', '-af', 'highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,loudnorm=I=-16:TP=-1.5', '-ar', '44100', '-b:a', '192k', 'vo/vo.mp3'], check=True)
for m in meta: print(m['id'], m['start'], m['end'], m['text'][:50])
print('total', round(len(v) / SR, 2))
