"""Kokoro VO: family cheer (two voices together) + narrator am_michael -> vo/vo.mp3, vo/lines.json"""
import json, subprocess, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
M = '/home/user/engineering-failures-studio/.toolchain/kokoro/'
k = Kokoro(M + 'kokoro-v1.0.onnx', M + 'voices-v1.0.bin'); SR = 24000
L = [
 ('L1', "That'll be five shillings."),
 ('L2', "Sounds like a joke? In sixteen fifty-nine, in Massachusetts... it was the law."),
 ('L3', "Yep. America once banned Christmas."),
 ('L4', "And the people who banned it? Not who you'd think."),
 ('L5', "Massachusetts Bay Colony. May, sixteen fifty-nine."),
 ('L6', "You'd think it was some cruel king. Nope. It was the Puritans... people who came here for religious freedom."),
 ('L7', "To them, Christmas wasn't in the Bible. No date. No feast. Just an excuse to party."),
 ('L8', "And back then? It kind of was. Drinking, gambling, rowdy crowds going door to door, demanding food and drink."),
 ('L9', "So the rule was simple. No day off. No feasting. No celebrating. Or pay five shillings."),
 ('L10', "That ban lasted twenty-two years."),
 ('L11', "And even after it ended, Boston schools still held class on Christmas Day... as late as eighteen seventy."),
 ('L12', "That same year, Congress finally made Christmas a federal holiday."),
 ('L13', "So this year, say Merry Christmas as loud as you want. It's free now."),
]
GAP = {'L1': 0.35, 'L3': 0.3, 'L4': 0.35, 'L5': 0.3, 'L6': 0.3, 'L8': 0.3, 'L9': 0.35, 'L10': 0.3, 'L11': 0.3, 'L12': 0.4}
def say(txt, voice, speed=1.15):
    a, _ = k.create(txt, voice=voice, speed=speed, lang='en-us'); a = a.astype(np.float32)
    nz = np.nonzero(np.abs(a) > 0.01)[0]; return a[max(0, nz[0] - 600): nz[-1] + 1200]
# family cheer: woman + man + (higher, faster) second woman as the kid, slightly offset
c1, c2, c3 = say('Merry Christmas!', 'af_heart', 1.0), say('Merry Christmas!', 'am_adam', 1.0), say('Merry Christmas!', 'af_bella', 1.1)
n = max(len(c1), len(c2) + 900, len(c3) + 400); cheer = np.zeros(n, np.float32)
cheer[:len(c1)] += c1 * 0.8; cheer[900:900 + len(c2)] += c2 * 0.7; cheer[400:400 + len(c3)] += c3 * 0.7
out = [np.zeros(int(0.25 * SR), np.float32), cheer, np.zeros(int(0.12 * SR), np.float32)]; meta = [dict(id='L0', text='Merry Christmas! (family)', start=0.25, end=round(0.25 + n / SR, 3))]
def t(): return sum(len(x) for x in out) / SR
for name, txt in L:
    a = say(txt, 'am_michael', 1.22)
    meta.append(dict(id=name, text=txt, start=round(t(), 3), end=round(t() + len(a) / SR, 3))); out.append(a)
    out.append(np.zeros(int(GAP.get(name, 0.22) * SR), np.float32))
v = np.concatenate(out); v = v / np.abs(v).max() * 0.9
sf.write('vo/vo_raw.wav', v, SR); json.dump(meta, open('vo/lines.json', 'w'), indent=1)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'vo/vo_raw.wav', '-af', 'highpass=f=70,acompressor=threshold=-20dB:ratio=3:attack=5:release=80,loudnorm=I=-16:TP=-1.5', '-ar', '44100', '-b:a', '192k', 'vo/vo.mp3'], check=True)
for m in meta: print(m['id'], m['start'], m['end'], m['text'][:50])
print('total', round(len(v) / SR, 2))
