"""Full-reel sound for the Northwest Angle reel: real road recording (radio aporee, PD mark) under the 3D road shots,
synthetic gravel crunch, forest birds + wind at the booth, a phone ringback for the video call, whooshes / ticks / pops / thuds,
winter wind + ice creaks, paper rustle on the old map, line 'zips', evening crickets. Kokoro VO on top, ducked. No music.
-> audio/full.wav (-14 LUFS)"""
import subprocess, os, sys
import numpy as np
from scipy.signal import butter, sosfilt
import soundfile as sf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000; FPS = 24; DUR = 2340 / FPS
rng = np.random.default_rng(21)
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
def st(x): return np.stack([x, x], 1).astype(np.float32)
ROAD = load(f'{R}/audio/src/aporee_67961_78686.mp3')
def seg(t0, dur): return ROAD[int(t0 * SR): int((t0 + dur) * SR)].copy()

def whoosh(d=0.7, rise=True, lo=(300, 2500), hi=(1500, 7000)):
    n = int(d * SR); tt = np.linspace(0, 1, n)[:, None]; nz = noise(d)
    a = filt(nz, 'bandpass', list(lo), 2); b = filt(nz, 'bandpass', list(hi), 2)
    env = np.sin(np.pi * np.clip(tt, 0, 1)) ** 1.6
    x = (a * (1 - tt) + b * tt) if rise else (b * (1 - tt) + a * tt)
    return norm(x * env, 0.6)
def swish(d=0.28):                                          # sharp blade-like slice
    n = int(d * SR); tt = np.linspace(0, 1, n)[:, None]; x = filt(noise(d), 'bandpass', [2500, 9000], 2)
    return norm(x * (tt ** 2.5 * np.exp(-((tt - 0.75) ** 2) / 0.01) + 0.0), 0.8)
def tick(f0=1800):
    n = int(0.07 * SR); t = np.arange(n) / SR
    return st(np.sin(2 * np.pi * f0 * t) * np.exp(-t * 80) + 0.4 * np.sin(2 * np.pi * f0 * 2.01 * t) * np.exp(-t * 130))
def pop(f0=900):
    n = int(0.12 * SR); t = np.arange(n) / SR; f = f0 * (1 + 1.2 * np.exp(-t * 40))
    return st(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 35))
def thud(d=0.6, f0=70):
    n = int(d * SR); t = np.arange(n) / SR; f = f0 * (1 + 1.5 * np.exp(-t * 18))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7); nz = filt(noise(d)[:, 0:1], 'lowpass', 900, 2)[:, 0] * np.exp(-t * 25) * 0.5
    return st(x + nz)
def zip_(d=0.9, f0=300, f1=1400):                           # a line being drawn
    t = np.arange(int(d * SR)) / SR; f = f0 + (f1 - f0) * (t / d) ** 0.7
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.3 + filt(noise(d)[:, 0:1], 'bandpass', [2000, 6000], 2)[:, 0] * 0.5
    return fade(st(x * np.sin(np.pi * t / d) ** 0.5), 0.02, 0.08)
def rustle(d=0.7):
    t = np.arange(int(d * SR)) / SR; x = filt(noise(d), 'bandpass', [1200, 6000], 2)
    cr = (rng.random(len(t)) > 0.9965).astype(np.float32) * rng.normal(0, 3, len(t)); env = np.sin(np.pi * t / d) ** 0.7
    return norm((x * 0.6 + cr[:, None]) * env[:, None], 0.5)
def gravel(d, dens=0.03):                                   # tyres on gravel: dense little crunches
    n = int(d * SR); c = (rng.random(n) < dens * 0.05).astype(np.float32) * rng.normal(0, 1, n)
    c = filt(st(c), 'bandpass', [900, 7000], 2); b = filt(noise(d), 'bandpass', [150, 1200], 2) * 0.25
    return norm(c + b, 0.8)
def chirp(d=0.12, f0=3200, f1=5200):
    t = np.arange(int(d * SR)) / SR; f = f0 + (f1 - f0) * np.sin(np.pi * t / d)
    return st(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / d) ** 2)
def birds(d, n=9):
    x = np.zeros((int(d * SR), 2), np.float32)
    for _ in range(n):
        t0 = rng.uniform(0, d - 0.6); f0 = rng.uniform(2600, 4200); pan = rng.uniform(0.3, 1.0)
        for k in range(rng.integers(2, 5)):
            c = chirp(rng.uniform(0.06, 0.14), f0, f0 * rng.uniform(1.2, 1.6)) * np.array([pan, 1.3 - pan]); put(x, c, t0 + k * 0.13, 0.5)
    return x
def wind(d, lo=150, hi=900, rate=0.35):
    t = np.arange(int(d * SR)) / SR; x = filt(noise(d), 'bandpass', [lo, hi], 2)
    g = 0.6 + 0.4 * np.sin(2 * np.pi * rate * t[:, None] + np.array([[0, 1.1]]))
    return fade(norm(x * g, 0.6), 0.3, 0.4)
def creak(d=0.9, f0=110):                                    # lake ice: a groaning, falling resonance
    t = np.arange(int(d * SR)) / SR; f = f0 * (1.6 - 0.8 * t / d) * (1 + 0.05 * np.sin(2 * np.pi * 23 * t))
    x = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.3; x = filt(x[:, None], 'bandpass', [80, 1600], 2)[:, 0]
    ping = np.sin(2 * np.pi * np.cumsum(2400 - 1700 * t / d) / SR) * np.exp(-t * 6) * 0.4
    return fade(st((x * np.sin(np.pi * t / d) + ping)), 0.01, 0.1)
def ringback(d):                                            # US ringback: 440 + 480 Hz, 2 s on / 4 s off (one ring here)
    t = np.arange(int(d * SR)) / SR; x = (np.sin(2 * np.pi * 440 * t) + np.sin(2 * np.pi * 480 * t)) * 0.5
    x = filt(x[:, None], 'bandpass', [300, 3400], 2)[:, 0]; return fade(st(x), 0.02, 0.05)
def beep(f0=1320, d=0.14):
    t = np.arange(int(d * SR)) / SR; return fade(st(np.sin(2 * np.pi * f0 * t)), 0.005, 0.03)
def crickets(d):
    t = np.arange(int(d * SR)) / SR; x = np.zeros(len(t), np.float32)
    for ph, f0 in ((0.0, 4300), (0.37, 4650)):
        gate = ((np.mod(t * 2.1 + ph, 1.0) < 0.28) * (np.mod(t * 46, 1.0) < 0.55)).astype(np.float32)
        x += np.sin(2 * np.pi * f0 * t) * filt(gate[:, None], 'lowpass', 300, 2)[:, 0]
    return fade(np.stack([x, np.roll(x, 300)], 1), 0.4, 0.4)
def water(d):
    t = np.arange(int(d * SR)) / SR; b = np.cumsum(rng.normal(0, 1, (len(t), 2)), 0).astype(np.float32); b = filt(b - b.mean(0), 'highpass', 60, 2)
    return fade(norm(filt(b, 'lowpass', 700, 2) * 0.6 + filt(noise(d), 'bandpass', [250, 1800], 2) * 0.4, 0.5), 0.4, 0.5)
def hum(d, f=70):
    tt = np.arange(int(d * SR)) / SR; h = (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * 2 * f * tt)) * (1 + 0.2 * np.sin(2 * np.pi * 6 * tt))
    return fade(st(h), 0.3, 0.4)

out = np.zeros((int(DUR * SR) + SR, 2), np.float32)
# ---- 3D hook: wheel close-up on gravel, then the truck passes the CANADA sign
c1 = norm(filt(seg(223.7 - 0.9, 2.05), 'highpass', 40), 0.9)
t = np.arange(len(c1)) / SR; eng = (0.5 * np.sin(2 * np.pi * 62 * t) + 0.3 * np.sin(2 * np.pi * 124 * t + 1) + 0.15 * np.sin(2 * np.pi * 186 * t)) * (1 + 0.15 * np.sin(2 * np.pi * 9 * t))
c1 = (c1 + 0.25 * st(eng)).astype(np.float32)
put(out, fade(c1, 0.003, 0.004), 0.0, 0.17); put(out, gravel(2.0, 0.05), 0.0, 0.16)
c2 = seg(175.5 - 0.7, 1.3); put(out, fade(norm(c2, 0.95), 0.004, 0.01), 2.0, 0.2); put(out, fade(gravel(1.3, 0.035), 0.004, 0.01), 2.0, 0.1)
put(out, whoosh(0.5), 1.8, 0.15); put(out, whoosh(0.9, rise=False), 3.1, 0.28)
# ---- the drive on the map
put(out, hum(3.0), 5.0, 0.035); put(out, gravel(3.0, 0.012), 5.0, 0.035)
put(out, whoosh(1.2, rise=False), 8.0, 0.3); put(out, pop(800), 9.1, 0.3)
# ---- the booth: forest air, birds, the truck idling, the screen beep, then the video call rings
put(out, wind(2.6, 200, 1200, 0.25), 9.55, 0.18); put(out, birds(2.6, 7), 9.55, 0.08); put(out, hum(2.5, 48), 9.6, 0.05)
put(out, beep(1320), 9.6 + 34 / FPS, 0.16); put(out, beep(1760), 9.6 + 34 / FPS + 0.16, 0.14)
put(out, ringback(1.35), 12.25, 0.07); put(out, whoosh(0.4), 12.05, 0.15)
# ---- map story
put(out, whoosh(0.6), 13.6, 0.22); put(out, thud(0.6, 80), 14.47, 0.5); put(out, thud(0.5, 95), 14.72, 0.35)
put(out, whoosh(1.4), 15.7, 0.3)
put(out, whoosh(1.5, rise=False), 18.7, 0.25); put(out, whoosh(1.1, rise=False), 20.3, 0.25)
put(out, water(2.3), 22.2, 0.14)
for i in range(10): put(out, tick(2000 + 50 * i), 24.8 + i * 0.09, 0.09)        # counter
put(out, pop(1000), 28.76, 0.35); put(out, thud(0.4, 100), 28.76, 0.3)
put(out, hum(4.0), 30.5, 0.035); put(out, gravel(4.0, 0.012), 30.5, 0.03)
for tk in (32.92, 34.46): put(out, beep(990, 0.1), tk, 0.12); put(out, pop(700), tk + 0.05, 0.25)
put(out, wind(3.9, 300, 2500, 0.6), 35.05, 0.3); put(out, creak(1.0, 120), 36.3, 0.2); put(out, creak(0.8, 90), 37.55, 0.18)
put(out, whoosh(1.0), 38.8, 0.2); put(out, thud(0.5, 90), 42.2, 0.45)
put(out, rustle(0.9), 43.3, 0.4); put(out, thud(0.6, 70), 44.86, 0.5); put(out, rustle(0.7), 48.4, 0.35); put(out, thud(0.5, 85), 51.44, 0.45)
put(out, tick(1500), 53.1, 0.2)
put(out, whoosh(0.6), 54.45, 0.22); put(out, pop(900), 54.74, 0.3)
put(out, whoosh(1.8, lo=(200, 1500), hi=(800, 4000)), 57.35, 0.25); put(out, zip_(1.6, 250, 900), 57.75, 0.08); put(out, pop(700), 58.6, 0.3)
put(out, pop(600), 61.82, 0.32); put(out, water(1.6), 61.6, 0.08); put(out, tick(1300), 63.5, 0.2); put(out, thud(0.6, 75), 65.06, 0.5)
put(out, hum(3.2, 55), 66.5, 0.04); put(out, thud(0.6, 70), 68.16, 0.55)
put(out, tick(1800), 69.92, 0.2); put(out, pop(900), 72.3, 0.25); put(out, zip_(0.9, 400, 1300), 73.4, 0.1); put(out, tick(2000), 74.48, 0.2)
put(out, whoosh(1.4), 75.0, 0.22); put(out, zip_(1.0, 300, 1100), 75.9, 0.09)
put(out, tick(1600), 77.24, 0.2); put(out, whoosh(0.6), 79.45, 0.28); put(out, thud(0.5, 110), 79.66, 0.45); put(out, water(1.4), 80.6, 0.1)
put(out, swish(0.3), 82.45, 0.5); put(out, swish(0.25), 83.05, 0.4); put(out, pop(800), 83.96, 0.3); put(out, tick(2100), 86.08, 0.22)
# ---- the golden-hour drive home (3D), the CANADA sign again, the map
ev = seg(136.4 - 2.0, 3.0); put(out, fade(filt(norm(ev, 0.8), 'lowpass', 5000), 0.05, 0.3), 87.4, 0.2); put(out, gravel(3.0, 0.02), 87.4, 0.07)
put(out, crickets(4.2), 87.3, 0.03); put(out, birds(3.0, 3), 87.4, 0.04)
put(out, fade(norm(c2, 0.95), 0.004, 0.06), 90.4, 0.17); put(out, whoosh(0.5), 90.25, 0.15)
put(out, whoosh(1.2, rise=False), 91.6, 0.25)
for tk in (93.08, 93.76): put(out, tick(1900), tk, 0.2)
put(out, pop(650), 95.96, 0.3); put(out, thud(0.7, 60), 96.0, 0.3)
from edit import CUTS
for c in CUTS:
    if c in (3.25, 8.05, 13.75, 15.7, 18.7, 57.4, 75.0, 91.65): continue
    put(out, whoosh(0.4), c - 0.18, 0.12)
bed = filt(noise(DUR), 'bandpass', [80, 600], 2); put(out, norm(bed, 0.04), 0, 1.0)

vo = load(f'{R}/vo/vo.mp3', 1); vo = np.repeat(vo, 2, 1); V = np.zeros_like(out); put(V, vo, 0.0)
env = np.abs(V[:, 0]); k = int(0.08 * SR); env = np.convolve(env, np.ones(k) / k, 'same'); env = np.clip(env / (env.max() + 1e-9) * 3, 0, 1)
mix = out * (1 - 0.55 * env)[:, None] * 0.75 + V
fo = int(0.5 * SR); mix = mix[:int(DUR * SR)]; mix[-fo:] *= np.linspace(1, 0, fo)[:, None]
sf.write(f'{R}/audio/full_raw.wav', mix, SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{R}/audio/full_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', '48000', f'{R}/audio/full.wav'], check=True)
bg = out[:len(mix)] * (1 - 0.55 * env[:len(mix)])[:, None] * 0.75
def db(x): return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
m = env[:len(mix)] > 0.3
print('VO dB', db(V[:len(mix)][m]), 'bg under VO dB', db(bg[m]), 'len', len(mix) / SR)
