"""Kokoro VO, narrator am_michael -> vo/vo.mp3, vo/lines.json.  Run from reels/crush."""
import json, subprocess, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
M = '/home/user/engineering-failures-studio/.toolchain/kokoro/'
k = Kokoro(M + 'kokoro-v1.0.onnx', M + 'voices-v1.0.bin'); SR = 24000
L = [
 ('L1', "Nobody crashed these trains by mistake. They sold tickets."),
 ('L2', "Forty thousand people came to watch. But the crash... wasn't the dangerous part."),
 ('L3', "Texas. September, eighteen ninety-six."),
 ('L4', "Railroad agent William Crush wanted to sell more tickets. His plan? Smash two old engines together, head-on, in front of a crowd."),
 ('L5', "They built a whole town just for one day. Wells. Lemonade stands. Even a jail. And they named it... Crush, Texas."),
 ('L6', "You'd think somebody checked if the boilers could explode. Nope. One engineer warned them. Nobody listened."),
 ('L7', "At five p.m., Crush waved his hat. The engineers opened the throttles... and jumped."),
 ('L8', "Two trains. Forty-five miles an hour. Straight at each other."),
 ('L9', "Then both boilers exploded."),
 ('L10', "Iron rained down on the crowd. Pieces the size of a postage stamp... to half a wheel."),
 ('L11', "Two people were killed. A photographer lost an eye to a flying bolt."),
 ('L12', "And William Crush? Fired that same day. Hired back the very next day."),
 ('L13', "Because now, the whole country knew his railroad. A disaster... that sold tickets."),
]
GAP = {'L1': 0.35, 'L2': 0.35, 'L3': 0.3, 'L5': 0.3, 'L6': 0.3, 'L7': 0.25, 'L8': 0.5, 'L9': 0.3, 'L10': 0.35, 'L11': 0.45, 'L12': 0.3}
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
