"""Full-reel sound: real road recording (radio aporee, PD mark) under the 3D shots, synthetic whooshes / ticks / thuds /
quake rumble / river bed / paper rustle / evening crickets, Kokoro VO on top, ducked.  No music. -> audio/full.wav (-14 LUFS)"""
import subprocess, os, sys
import numpy as np
from scipy.signal import butter, sosfilt
import soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000; FPS = 24; DUR = 2304 / FPS
rng = np.random.default_rng(11)
def load(p, ch=2):
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'quiet', '-i', p, '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    return a.reshape(-1, ch).copy()
def filt(x, kind, f, order=4): return sosfilt(butter(order, f, kind, fs=SR, output='sos'), x, axis=0).astype(np.float32)
def fade(x, a=0.01, b=0.01):
    n = len(x); ia, ib = min(n // 2, int(a * SR)), min(n // 2, int(b * SR)); g = np.ones(n, np.float32)
    if ia: g[:ia] = np.linspace(0, 1, ia)
    if ib: g[-ib:] = np.linspace(1, 0, ib)
    return x * g[:, None]
def put(out, x, t, gain=1.0):
    i = int(t * SR); n = min(len(x), len(out) - i)
    if n > 0 and i >= 0: out[i:i + n] += x[:n] * gain
def norm(x, peak=1.0): return (x / (np.abs(x).max() + 1e-9) * peak).astype(np.float32)
def noise(d): return rng.normal(0, 1, (int(d * SR), 2)).astype(np.float32)
fr = lambda f: (f - 1) / FPS
ROAD = load(f'{R}/audio/src/aporee_67961_78686.mp3')
def seg(t0, dur): return ROAD[int(t0 * SR): int((t0 + dur) * SR)].copy()

def whoosh(d=0.7, rise=True, lo=(300, 2500), hi=(1500, 7000)):
    n = int(d * SR); tt = np.linspace(0, 1, n)[:, None]; nz = noise(d)
    a = filt(nz, 'bandpass', list(lo), 2); b = filt(nz, 'bandpass', list(hi), 2)
    env = np.sin(np.pi * np.clip(tt, 0, 1)) ** 1.6
    x = (a * (1 - tt) + b * tt) if rise else (b * (1 - tt) + a * tt)
    return norm(x * env, 0.6)
def tick(f0=1800):
    n = int(0.07 * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f0 * t) * np.exp(-t * 80) + 0.4 * np.sin(2 * np.pi * f0 * 2.01 * t) * np.exp(-t * 130)
    return np.stack([x, x], 1).astype(np.float32)
def pop(f0=900):
    n = int(0.12 * SR); t = np.arange(n) / SR; f = f0 * (1 + 1.2 * np.exp(-t * 40))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35); return np.stack([x, x], 1).astype(np.float32)
def thud(d=0.6, f0=70):
    n = int(d * SR); t = np.arange(n) / SR; f = f0 * (1 + 1.5 * np.exp(-t * 18))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7); nz = filt(noise(d)[:, 0:1], 'lowpass', 900, 2)[:, 0] * np.exp(-t * 25) * 0.5
    y = x + nz; return np.stack([y, y], 1).astype(np.float32)
def rumble(d=4.0):
    t = np.arange(int(d * SR)) / SR; x = filt(noise(d), 'lowpass', 120, 4) * 6
    env = (1 - np.exp(-t * 12)) * np.exp(-t * 0.65) * (1 + 0.35 * np.sin(2 * np.pi * 7 * t)); return norm(x * env[:, None], 0.95)
def rustle(d=0.7):
    t = np.arange(int(d * SR)) / SR; x = filt(noise(d), 'bandpass', [1200, 6000], 2)
    cr = (rng.random(len(t)) > 0.9965).astype(np.float32) * rng.normal(0, 3, len(t)); env = np.sin(np.pi * t / d) ** 0.7
    return norm((x * 0.6 + cr[:, None]) * env[:, None], 0.5)
def river(d):
    t = np.arange(int(d * SR)) / SR; b = np.cumsum(rng.normal(0, 1, (len(t), 2)), 0).astype(np.float32); b = filt(b - b.mean(0), 'highpass', 60, 2)
    w = filt(noise(d), 'bandpass', [250, 1800], 2) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t + np.array([0, 1.3]))[:, None] if False else 1)
    return fade(norm(filt(b, 'lowpass', 700, 2) * 0.6 + w * 0.4, 0.5), 0.5, 0.6)
def crickets(d):
    t = np.arange(int(d * SR)) / SR; x = np.zeros(len(t), np.float32)
    for ph, f0 in ((0.0, 4300), (0.37, 4650)):
        gate = ((np.mod(t * 2.1 + ph, 1.0) < 0.28) * (np.mod(t * 46, 1.0) < 0.55)).astype(np.float32)
        x += np.sin(2 * np.pi * f0 * t) * filt(gate[:, None], 'lowpass', 300, 2)[:, 0]
    return fade(np.stack([x, np.roll(x, 300)], 1), 0.4, 0.4)

out = np.zeros((int(DUR * SR) + SR, 2), np.float32)
# ---- 3D hook (as in the sample)
c1 = seg(223.7 - 0.55, fr(27) + 0.02); c1 = norm(filt(c1, 'highpass', 40), 0.9)
t = np.arange(len(c1)) / SR; eng = (0.5 * np.sin(2 * np.pi * 62 * t) + 0.3 * np.sin(2 * np.pi * 124 * t + 1) + 0.15 * np.sin(2 * np.pi * 186 * t)) * (1 + 0.15 * np.sin(2 * np.pi * 9 * t))
c1 = (c1 + 0.25 * eng[:, None]).astype(np.float32)
put(out, fade(c1, 0.003, 0.004), 0.0, 0.17)
c2 = seg(175.5 - (fr(41) - fr(27)), fr(55) - fr(27) + 0.02); put(out, fade(norm(c2, 0.95), 0.004, 0.004), fr(27), 0.2)
c3 = seg(199.1 - 0.4, fr(105) - fr(55)); c3 = filt(norm(c3, 0.5), 'lowpass', 1800)
wind = filt(noise(len(c3) / SR), 'bandpass', [150, 900], 2) * 0.12
put(out, fade((c3 + wind[:len(c3)]).astype(np.float32), 0.004, 0.25), fr(55), 0.45)
put(out, whoosh(1.3), fr(85), 0.3)
# ---- map story: whooshes on moves / cuts
put(out, whoosh(1.6), 5.2, 0.28)                       # out to the USA
put(out, whoosh(1.0, rise=False), 8.95, 0.32)         # dive into the Bend
from edit import CUTS
for c in CUTS:
    if c in (5.29, 9.0): continue
    put(out, whoosh(0.45), c - 0.2, 0.16)
put(out, whoosh(2.6, lo=(200, 1500), hi=(800, 4000)), 42.1, 0.22)   # long fly west along the line
# label ticks / pops
TICKS = [6.75, 7.0, 10.95, 11.7, 14.55, 15.85, 18.9, 22.25, 22.65, 23.05, 26.85, 27.75, 31.7, 34.25, 34.95, 38.9, 45.75, 53.55, 54.45,
         57.55, 61.75, 66.75, 69.6, 72.1, 74.6, 76.35, 88.4, 89.9, 92.15, 94.4]
for i, tk in enumerate(TICKS): put(out, tick(1700 + 300 * (i % 3)), tk, 0.2)
put(out, pop(700), 9.65, 0.3)
for i in range(18): put(out, pop(1100 + 40 * i), 16.4 + i * 0.03, 0.06)
for i in range(9): put(out, pop(500 - 20 * i), 20.25 + i * 0.07, 0.06)
import edit as E
for k, c in enumerate(E.CROSS):
    i = int(np.argmin([np.hypot(c[0] - p[0], c[1] - p[1]) for p in E.RIV])); put(out, pop(800 + 200 * k), 46.7 + 4.3 * (E.VCUM[i] / E.VCUM[-1]), 0.28)
for tk in (28.9, 56.2): put(out, thud(0.5, 90), tk, 0.45)      # "?"
put(out, thud(0.9, 55), 44.95, 0.6)                           # the line hits the river
for tk in (75.15, 81.15): put(out, thud(0.5, 80), tk, 0.6)     # MYTH / STILL KENTUCKY stamps
put(out, rumble(4.2), 59.35, 0.85)                            # New Madrid quake
put(out, rumble(1.6), 65.95, 0.45); put(out, whoosh(0.8, rise=False), 65.9, 0.22)
put(out, thud(0.7, 60), 59.4, 0.5)
for tk in (31.45, 71.85): put(out, rustle(0.8), tk, 0.35)      # old paper maps
for a, b in ((13.5, 15.66), (21.8, 24.3), (46.6, 51.5), (63.4, 67.84)): put(out, river(b - a), a, 0.12)
# route drawing: soft engine hum while the dot drives
for a, b in ((24.75, 28.1), (88.35, 91.4)):
    tt = np.arange(int((b - a) * SR)) / SR; h = (np.sin(2 * np.pi * 70 * tt) + 0.4 * np.sin(2 * np.pi * 140 * tt)) * (1 + 0.2 * np.sin(2 * np.pi * 6 * tt))
    put(out, fade(np.stack([h, h], 1).astype(np.float32), 0.3, 0.4), a, 0.04)
# ---- 3D road again (L19): hook shots 1-54 reused, then the golden-hour drive home
put(out, fade(c1, 0.01, 0.004), 82.94, 0.17)
put(out, fade(norm(c2, 0.95), 0.004, 0.02), 82.94 + fr(27), 0.2)
ev = seg(136.4 - 1.9, 3.0); put(out, fade(filt(norm(ev, 0.8), 'lowpass', 5000), 0.05, 0.4), 85.2, 0.22)
put(out, crickets(3.2), 85.1, 0.035)
# quiet air bed so the map parts are never dead silent
bed = filt(noise(DUR), 'bandpass', [80, 600], 2); put(out, norm(bed, 0.04), 0, 1.0)

vo = load(f'{R}/vo/vo.mp3', 1); vo = np.repeat(vo, 2, 1); V = np.zeros_like(out); put(V, vo, 0.0)
env = np.abs(V[:, 0]); k = int(0.08 * SR); env = np.convolve(env, np.ones(k) / k, 'same'); env = np.clip(env / (env.max() + 1e-9) * 3, 0, 1)
mix = out * (1 - 0.55 * env)[:, None] * 0.75 + V
mix = mix[:int(DUR * SR)]
sf.write(f'{R}/audio/full_raw.wav', mix, SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{R}/audio/full_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', '48000', f'{R}/audio/full.wav'], check=True)
bg = out[:len(mix)] * (1 - 0.55 * env[:len(mix)])[:, None] * 0.75
def db(x): return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
m = env[:len(mix)] > 0.3
print('VO dB', db(V[:len(mix)][m]), 'bg under VO dB', db(bg[m]), 'len', len(mix) / SR)
