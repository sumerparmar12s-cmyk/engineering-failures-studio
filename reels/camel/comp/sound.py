"""Camel soda reel - VO + synced SFX + original synth music, ducked; loudnorm -14 LUFS / TP -1.5.
usage: python3 comp/sound.py -> audio/mix.wav. SFX library: 3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx (own work)."""
import os, subprocess, math, numpy as np, soundfile as sf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LIB = os.path.join(R, '../../3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx')
SR = 48000; DUR = float(os.environ.get('DUR', 18.0)); N = int(DUR * SR); rng = np.random.default_rng(42)
os.makedirs(f'{R}/audio', exist_ok=True)
T = lambda d: np.arange(int(d * SR)) / SR


def load(path):
    tmp = f'{R}/audio/_tmp.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-ac', '2', '-ar', str(SR), tmp], check=True)
    x, _ = sf.read(tmp, dtype='float32'); return x


_LC = {}
def lib(name):
    if name not in _LC: _LC[name] = load(f'{LIB}/{name}.flac')
    return _LC[name]


def band(x, lo, hi):
    X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1 / SR)
    m = ((f >= lo) & (f <= hi)).astype(float); m = np.convolve(m, np.ones(64) / 64, 'same')
    return np.fft.irfft(X * (m[:, None] if X.ndim == 2 else m), len(x), axis=0)


def st(x, pan=0.0):
    if x.ndim == 2: return x
    return np.stack([x * (1 - max(0, pan)), x * (1 + min(0, pan))], 1)


def env(n, a, r):
    e = np.ones(n); A, B = min(n, int(a * SR)), min(n, int(r * SR))
    if A: e[:A] = np.linspace(0, 1, A)
    if B: e[-B:] *= np.linspace(1, 0, B)
    return e


def db(v): return 10 ** (v / 20)


sfx = np.zeros((N, 2)); mus = np.zeros((N, 2))


def put(bus, x, t, vol_db=0.0, pan=0.0, dur=None, fi=0.0, fo=0.0, rate=1.0):
    x = np.asarray(x, dtype=np.float64)
    if rate != 1.0:                                                     # pitch/speed change by resampling
        idx = np.arange(0, len(x) - 1, rate); x = np.stack([np.interp(idx, np.arange(len(x)), x[:, c]) for c in range(x.shape[1])], 1) if x.ndim == 2 else np.interp(idx, np.arange(len(x)), x)
    x = st(x, pan)
    if dur: x = x[:int(dur * SR)]
    x = x * env(len(x), fi, fo)[:, None] * db(vol_db)
    i = int(t * SR); j = min(N, i + len(x))
    if j > i: bus[i:j] += x[:j - i]



# ---------------- original synthesised cartoon sounds ----------------
def slurp(d=1.0):
    t = T(d); n = band(rng.standard_normal(len(t)), 300, 3000)
    gurgle = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * (9 + 5 * np.sin(2 * np.pi * 1.3 * t)) * t))
    x = n * gurgle * env(len(t), 0.05, 0.15) + 0.4 * np.sin(2 * np.pi * np.cumsum(300 + 200 * t / d) / SR) * gurgle
    return x / np.abs(x).max()


def fizz(d=1.5):
    t = T(d); n = band(rng.standard_normal(len(t)), 3500, 14000) * 0.4
    pops = np.zeros(len(t)); idx = rng.integers(0, len(t) - 400, int(d * 90))
    for i in idx: k = np.arange(300); pops[i:i + 300] += np.sin(2 * np.pi * rng.uniform(2000, 6000) * k / SR) * np.exp(-k / 40) * rng.uniform(0.3, 1)
    x = (n + pops) * env(len(t), 0.1, 0.4); return x / np.abs(x).max()


def gulp():
    t = T(0.18); f = 320 * np.exp(-t * 9) + 90; return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14)


def burp(d=0.75):
    t = T(d); f0 = 78 + 8 * np.sin(2 * np.pi * 5 * t) + rng.standard_normal(len(t)).cumsum() / SR * 30
    ph = np.cumsum(f0) / SR; saw = 2 * (ph % 1) - 1
    x = band(saw * (1 + 0.3 * rng.standard_normal(len(t))), 70, 1400) * env(len(t), 0.03, 0.25)
    return x / np.abs(x).max()


def coin():
    t = T(0.9); x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * dcy) for f, a, dcy in ((2730, 1, 5), (4120, 0.7, 7), (6310, 0.5, 9), (8900, 0.3, 12)))
    return x / np.abs(x).max()


def thunk():
    t = T(0.25); f = 180 * np.exp(-t * 20) + 60
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 18) + band(rng.standard_normal(len(t)), 800, 5000) * np.exp(-t * 60) * 0.5
    return x / np.abs(x).max()


def squeak():
    t = T(0.35); f = 1300 + 1100 * t / 0.35 + 90 * np.sin(2 * np.pi * 28 * t)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(len(t), 0.01, 0.1)


def boing(d=0.6):
    t = T(d); f = 160 * (1 + 0.35 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 4))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5)


def clank_pail(): return band(lib('clank'), 400, 9000)


# ---------------- original music: bouncy pizzicato in C major, 112 bpm ----------------
BPM = 112; B8 = 60 / BPM / 2
NOTE = lambda n: 440 * 2 ** ((n - 69) / 12)


def pluck(f, d=0.2):
    t = T(d); x = sum(np.sin(2 * np.pi * f * k * t) / k ** 1.4 for k in range(1, 6)) * np.exp(-t * 18)
    return x * env(len(t), 0.002, 0.03)


def bassn(f, d=0.22):
    t = T(d); return (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 9) * env(len(t), 0.005, 0.03)


def tune(t0, t1, vol=0.0):
    prog = ((48, (60, 64, 67, 72)), (53, (60, 65, 69, 72)), (55, (59, 62, 67, 71)), (48, (60, 64, 67, 76)))
    mel = (0, 2, 1, 3, 2, 1, 0, 2)
    i = 0; t = t0
    while t < t1:
        bar = (i // 8) % 4; b, ch = prog[bar]; s = i % 8
        put(mus, pluck(NOTE(ch[mel[s]])), t, vol - 4, pan=0.3 if s % 2 else -0.3)
        if s % 2 == 0: put(mus, bassn(NOTE(b if s % 4 == 0 else b + 7)), t, vol - 2)
        if s % 4 == 2: put(mus, band(rng.standard_normal(int(0.05 * SR)), 5000, 12000) * np.exp(-np.arange(int(0.05 * SR)) / 300), t, vol - 14)
        i += 1; t += B8


# ---------------- cue sheet (times = final edit, see comp/edit.py) ----------------
# 0.0 drink: slurp from frame 1, bottle crunches
put(sfx, slurp(2.4), 0.0, -3, fo=0.2)
for tt in (0.55, 1.2, 1.8): put(sfx, lib('crunch'), tt, -8, rate=1.3)
for tt in (0.9, 1.5, 2.1): put(sfx, gulp(), tt, -6)
# 2.5 hump jiggle + fizz
put(sfx, boing(0.9), 2.5, -5)
put(sfx, fizz(1.6), 2.5, -7, fo=0.3)
# 4.0 trough: lapping water + gulps every 14 frames, clock ticks (time-lapse)
t_ = T(3.75); lap = band(rng.standard_normal(len(t_)), 250, 2500) * (0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 2.1 * t_)))
put(sfx, lap / np.abs(lap).max(), 4.0, -16, fi=0.2, fo=0.3)
tt = 4.1
while tt < 7.7: put(sfx, gulp(), tt, -8); tt += 14 / 30
put(sfx, lib('splash'), 4.02, -14, dur=0.8, fo=0.3)
tt = 4.1
while tt < 7.6: put(sfx, lib('tick'), tt, -14); tt += 0.25
put(sfx, lib('ding'), 7.35, -8)
# 7.75 x-ray
put(sfx, lib('whoosh'), 7.7, -8)
put(sfx, lib('modem_blip'), 7.95, -14, dur=0.4)
put(sfx, lib('pop'), 8.9, -4)                                   # water drop pops
for k in range(10): put(sfx, lib('pop'), 9.1 + k * 0.15, -14, rate=0.7 + 0.05 * k)   # fat cubes stack
put(sfx, lib('stamp'), 9.42, -8)
put(sfx, lib('ding'), 10.32, -12)
# 12.0 vending hump: door creaks open, coin, clunk
put(sfx, lib('creak'), 12.25, -7, dur=0.9, fo=0.2)
put(sfx, lib('modem_blip'), 12.9, -14, dur=0.4)
put(sfx, lib('whoosh2'), 13.45, -12, rate=1.5)
put(sfx, coin(), 13.8, -6)
put(sfx, lib('thud'), 14.1, -8)
# 14.6 fire: cans every 4 frames from frame 8
for k in range(10):
    tt = 14.6 + (8 + 4 * k) / 30; put(sfx, thunk(), tt, -5, pan=0.2); put(sfx, lib('whoosh2'), tt + 0.02, -14, rate=1.6, dur=0.25)
put(sfx, lib('clank'), 14.6 + 18 / 30, -3, pan=0.4)                  # first can hits the trash can, lid flies
put(sfx, lib('hit'), 14.6 + 18 / 30, -6, pan=0.4)
put(sfx, lib('clank'), 14.6 + 32 / 30, -6, pan=0.45, rate=0.8)        # trash can tips over
put(sfx, lib('thud'), 14.6 + 35 / 30, -6, pan=0.45)
for k in range(6): put(sfx, lib('clank'), 15.2 + k * 0.17, -16, pan=0.5, rate=1.6, dur=0.2)
put(sfx, burp(0.8), 14.6 + 78 / 30, 0)

# music: bouncy tune under the story, drops out for the burp
tune(0.0, 17.15, 0)
put(mus, lib('ding'), 17.75, -6)

# ---------------- mix ----------------
vo = load(f'{R}/vo/vo.mp3'); voice = np.zeros((N, 2)); voice[:min(N, len(vo))] = vo[:N]
venv = np.convolve(np.abs(voice[:, 0]), np.ones(int(0.12 * SR)) / int(0.12 * SR), 'same'); venv = venv / (venv.max() + 1e-9)
duck = 1 - 0.6 * np.clip(venv * 6, 0, 1)
sfx_n = sfx / (np.abs(sfx).max() + 1e-9); mus_n = mus / (np.abs(mus).max() + 1e-9)
vpk = np.abs(voice).max()
mix = voice / vpk * 0.9 + sfx_n * 0.7 * (1 - 0.45 * np.clip(venv * 6, 0, 1))[:, None] + mus_n * db(-19) * duck[:, None]
mix = mix * env(N, 0.0, 0.05)[:, None]
sf.write(f'{R}/audio/mix_raw.wav', mix / np.abs(mix).max() * 0.95, SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{R}/audio/mix_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', str(SR), f'{R}/audio/mix.wav'], check=True)
print('mix ok', DUR)
