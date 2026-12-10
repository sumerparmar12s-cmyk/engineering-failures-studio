"""Sample sound: real road recording (radio aporee, PD mark, Hwy 534 Ontario) for roar / pass-by, synthetic whoosh + ticks,
Kokoro VO on top. -> audio/mix.wav (loudnorm -14 LUFS)"""
import subprocess, os
import numpy as np
from scipy.signal import butter, sosfilt
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000; FPS = 24; DUR = 132 / FPS
def load(p, ch=2):
    a = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'quiet', '-i', p, '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True).stdout, np.float32)
    return a.reshape(-1, ch).copy()
def filt(x, kind, f, order=4):
    return sosfilt(butter(order, f, kind, fs=SR, output='sos'), x, axis=0)
def fade(x, a=0.01, b=0.01):
    n = len(x); ia, ib = int(a * SR), int(b * SR); g = np.ones(n, np.float32)
    if ia: g[:ia] = np.linspace(0, 1, ia)
    if ib: g[-ib:] = np.linspace(1, 0, ib)
    return x * g[:, None]
def put(out, x, t, gain=1.0):
    i = int(t * SR); n = min(len(x), len(out) - i)
    if n > 0: out[i:i + n] += x[:n] * gain
fr = lambda f: (f - 1) / FPS
ROAD = load(f'{R}/audio/src/aporee_67961_78686.mp3')
def seg(t0, dur): return ROAD[int(t0 * SR): int((t0 + dur) * SR)].copy()
def norm(x, peak=1.0): return x / (np.abs(x).max() + 1e-9) * peak

out = np.zeros((int(DUR * SR) + SR, 2), np.float32)
# c1 (on the truck, wheel close-up): the loudest second of a close pass = tyre roar on asphalt, plus a low engine body
c1 = seg(223.7 - 0.55, fr(27) + 0.02); c1 = norm(filt(c1, 'highpass', 40), 0.9)
t = np.arange(len(c1)) / SR; eng = (0.5 * np.sin(2 * np.pi * 62 * t) + 0.3 * np.sin(2 * np.pi * 124 * t + 1) + 0.15 * np.sin(2 * np.pi * 186 * t)) * (1 + 0.15 * np.sin(2 * np.pi * 9 * t))
c1 = c1 + 0.25 * eng[:, None].astype(np.float32)
put(out, fade(c1, 0.003, 0.004), 0.0, 0.17)
# c2 (static by the sign): real pass-by, its peak lined up with the truck passing the camera (~f41)
pk = 175.5; tpass = fr(41)
c2 = seg(pk - (tpass - fr(27)), fr(55) - fr(27) + 0.02); put(out, fade(norm(c2, 0.95), 0.004, 0.004), fr(27), 0.2)
# c3 (drone, 38 m up): distant tyre hiss + wind
c3 = seg(199.1 - 0.4, fr(85) - fr(55)); c3 = filt(norm(c3, 0.5), 'lowpass', 1800)
rng = np.random.default_rng(3); wind = filt(rng.normal(0, 1, (len(c3), 2)).astype(np.float32), 'bandpass', [150, 900], 2) * 0.12
put(out, fade((c3 + wind).astype(np.float32), 0.004, 0.05), fr(55), 0.45)
# c4 + map: rising whoosh as the camera flies up into the map
n = int(1.3 * SR); tt = np.linspace(0, 1, n); nz = rng.normal(0, 1, (n, 2)).astype(np.float32)
lo = filt(nz, 'bandpass', [300, 2500], 2); hi = filt(nz, 'bandpass', [1500, 7000], 2)
env = (np.sin(np.pi * np.clip(tt * 1.15, 0, 1)) ** 1.5)[:, None]; mixw = (lo * (1 - tt[:, None]) + hi * tt[:, None]) * env
put(out, norm(mixw, 0.5).astype(np.float32), fr(85), 0.3)
# ticks for the map labels
def tick(f0=1800):
    n = int(0.06 * SR); t = np.arange(n) / SR; x = np.sin(2 * np.pi * f0 * t) * np.exp(-t * 90) + 0.4 * np.sin(2 * np.pi * f0 * 2.01 * t) * np.exp(-t * 140)
    return np.stack([x, x], 1).astype(np.float32)
for f in (119, 121, 122): put(out, tick(1700 if f == 119 else 2100), fr(f), 0.22)

# VO + ducking
vo = np.zeros_like(out)
for t0, p in ((0.15, 'vo/h0.wav'), (2.6, 'vo/h1.wav')):
    v = load(f'{R}/{p}', 1); put(vo, np.repeat(v, 2, 1), t0, 1.0)
env = np.abs(vo[:, 0]); k = int(0.08 * SR); env = np.convolve(env, np.ones(k) / k, 'same'); env = np.clip(env / (env.max() + 1e-9) * 3, 0, 1)
mix = out * (1 - 0.55 * env)[:, None] * 0.75 + vo * 1.0
mix = mix[:int(DUR * SR)]
import soundfile as sf
sf.write(f'{R}/audio/mix_raw.wav', mix, SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{R}/audio/mix_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', '48000', f'{R}/audio/mix.wav'], check=True)
print('mix ok', len(mix) / SR)
