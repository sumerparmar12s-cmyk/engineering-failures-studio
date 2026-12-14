"""Kokoro VO, narrator am_michael -> vo/vo.mp3, vo/lines.json.  Run from reels/tickle."""
import json, subprocess, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
M = '/home/user/engineering-failures-studio/.toolchain/kokoro/'
k = Kokoro(M + 'kokoro-v1.0.onnx', M + 'voices-v1.0.bin'); SR = 24000
L = [
 ('L1', "If your roommate sleeps through every alarm..."),
 ('L2', "Grab an old desk fan. Pop the cage off."),
 ('L3', "Bike gear on the shaft. Bigger gear on top."),
 ('L4', "Stand a broom handle on it. Tape two sticks in a cross."),
 ('L5', "A feather duster on every end."),
 ('L6', "Make two. One on each side of the bed... and flip the switch."),
 ('L7', "Now he's up before the alarm."),
]
GAP = {'L1': 0.35, 'L2': 0.15, 'L3': 0.15, 'L4': 0.15, 'L5': 0.25, 'L6': 3.75}
def say(txt, voice, speed):
    a, _ = k.create(txt, voice=voice, speed=speed, lang='en-us'); a = a.astype(np.float32)
    nz = np.nonzero(np.abs(a) > 0.01)[0]; return a[max(0, nz[0] - 600): nz[-1] + 1200]
out = [np.zeros(int(0.15 * SR), np.float32)]; meta = []
def t(): return sum(len(x) for x in out) / SR
for name, txt in L:
    a = say(txt, 'am_michael', 1.15)
    meta.append(dict(id=name, text=txt, start=round(t(), 3), end=round(t() + len(a) / SR, 3))); out.append(a)
    out.append(np.zeros(int(GAP.get(name, 0.22) * SR), np.float32))
v = np.concatenate(out); v = v / np.abs(v).max() * 0.9
sf.write('vo/vo_raw.wav', v, SR); json.dump(meta, open('vo/lines.json', 'w'), indent=1)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'vo/vo_raw.wav', '-af', 'highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,loudnorm=I=-16:TP=-1.5', '-ar', '44100', '-b:a', '192k', 'vo/vo.mp3'], check=True)
for m in meta: print(m['id'], m['start'], m['end'], m['text'][:50])
print('total', round(len(v) / SR, 2))
