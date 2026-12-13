"""Elephant coffee/gasoline reel - VO + synced SFX + original synth music, ducked; loudnorm -14 LUFS / TP -1.5.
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


def gulp():
    t = T(0.18); f = 320 * np.exp(-t * 9) + 90; return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14)


def jet(d=1.0, lo=900, hi=9000):
    """pressurised liquid jet: hiss with turbulent flutter"""
    t = T(d); n = band(rng.standard_normal(len(t)), lo, hi)
    fl = 0.75 + 0.25 * np.sin(2 * np.pi * 13 * t + 2 * np.sin(2 * np.pi * 3 * t))
    x = n * fl * env(len(t), 0.04, 0.15); return x / np.abs(x).max()


def patter(d=1.5, rate=60):
    """droplets landing: many tiny clicks + soft noise"""
    t = T(d); x = band(rng.standard_normal(len(t)), 1500, 7000) * 0.25
    for i in rng.integers(0, len(t) - 500, int(d * rate)):
        k = np.arange(400); x[i:i + 400] += np.sin(2 * np.pi * rng.uniform(900, 3500) * k / SR) * np.exp(-k / 70) * rng.uniform(0.2, 1)
    x = x * env(len(t), 0.1, 0.3); return x / np.abs(x).max()


def suction(d=1.0):
    """trunk sucking water: low gurgle + rising whistle"""
    t = T(d); g = band(rng.standard_normal(len(t)), 120, 900) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 7 * t)))
    w = 0.25 * np.sin(2 * np.pi * np.cumsum(500 + 300 * t / d) / SR) * band(rng.standard_normal(len(t)), 200, 2000)
    x = (g + w) * env(len(t), 0.08, 0.2); return x / np.abs(x).max()


def trumpet(d=1.1):
    """elephant trumpet (synth): bright brassy glide with growl and formants"""
    t = T(d); f0 = 420 + 260 * np.sin(np.pi * np.clip(t / d, 0, 1)) + 18 * np.sin(2 * np.pi * 7 * t)
    ph = np.cumsum(f0) / SR; saw = 2 * (ph % 1) - 1; growl = 1 + 0.35 * np.sin(2 * np.pi * 31 * t)
    x = band(saw * growl, 300, 4200) + 0.4 * band(saw, 1800, 3200)
    x = x * env(len(t), 0.06, 0.35); return x / np.abs(x).max()


def rumble(d=1.2):
    t = T(d); x = band(rng.standard_normal(len(t)), 25, 140) * env(len(t), 0.2, 0.4); return x / np.abs(x).max()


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


# ---------------- cue sheet (times = final edit, comp/edit.py SHOTS) ----------------
# 0.00 coffee: jet already firing from frame 1, splatter on the truck, then slurp from the pot
put(sfx, jet(1.85), 0.0, -6, fo=0.15)
put(sfx, patter(1.9, 90), 0.05, -9, pan=0.35, fo=0.3)
put(sfx, lib('splash'), 0.0, -14, pan=0.35, dur=1.0, fo=0.4)
put(sfx, slurp(1.3), 2.45, -6, fo=0.2)
put(sfx, rumble(1.0), 2.2, -12)
# 3.75 suck: suction in the trough, water drops, trunk to mouth, gush
put(sfx, suction(1.1), 4.0, -5)
for tt in (4.3, 4.65, 5.0): put(sfx, gulp(), tt, -10)
put(sfx, lib('whoosh2'), 5.55, -14, rate=0.8)
put(sfx, lib('splash'), 6.05, -8, dur=0.8, fo=0.3)
put(sfx, suction(0.6), 6.55, -9)
# 7.00 bath: trunk swings up, shower over the back
put(sfx, lib('whoosh'), 7.0, -12, rate=0.8)
put(sfx, jet(1.8, 700, 7000), 7.4, -8, fo=0.3)
put(sfx, patter(1.9, 140), 7.5, -7, pan=-0.3, fo=0.3)
# 9.40 out: jet fired straight at the lens, splat
put(sfx, rumble(0.8), 9.6, -12)
put(sfx, jet(1.4, 1000, 11000), 10.65, -4, fo=0.2)
put(sfx, lib('splash'), 10.72, -3, dur=0.9, fo=0.3)
# 12.30 gas station: glugging can, plastic crinkles as it collapses
put(sfx, lib('gas_hiss'), 12.3, -24, dur=2.2, fi=0.2, fo=0.3)
tt = 12.75
while tt < 14.4: put(sfx, gulp(), tt, -7, rate=0.8); tt += 0.21
for tt in (13.2, 13.6, 13.95, 14.2): put(sfx, lib('crunch'), tt, -12, rate=1.7, dur=0.25)
# 14.60 PUNCH (no voice): gasoline jet, whoosh ignition at frame 20, blast at frame 40, burning wreck, trumpet
B0 = 14.6
put(sfx, jet(0.95, 900, 8000), B0 + 12 / 30, -8, fo=0.1)
put(sfx, lib('flame_burst'), B0 + 20 / 30, -2)
put(sfx, lib('fire_bed'), B0 + 20 / 30, -8, fi=0.1, dur=3.0, fo=0.3)
put(sfx, lib('explosion_big'), B0 + 40 / 30, 3)
put(sfx, lib('boom'), B0 + 40 / 30, -2)
put(sfx, lib('metal_tear'), B0 + 42 / 30, -8, pan=0.3)
for k in range(8): put(sfx, lib('clank'), B0 + 47 / 30 + k * 0.11, -12 - k, pan=0.4 - 0.1 * k, rate=1.2 + 0.1 * k, dur=0.3)
put(sfx, lib('thud'), B0 + 60 / 30, -4)
put(sfx, trumpet(1.1), B0 + 50 / 30, -4, pan=-0.2)

# music: original bouncy tune under the story, cut dead at the punch
tune(0.0, 14.55, 0)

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
