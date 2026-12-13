"""Lake Peigneur reel - VO + synced SFX + original music, ducked; loudnorm -14 LUFS / TP -1.5.
usage: python3 comp/sound.py -> audio/mix.wav. SFX library: 3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx (own work)."""
import os, subprocess, math, numpy as np, soundfile as sf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LIB = os.path.join(R, '../../3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx')
SR = 48000; DUR = float(os.environ.get('DUR', 22.0)); N = int(DUR * SR); rng = np.random.default_rng(1980)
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



# ---------------- original synthesised sounds ----------------
def water_roar(d, lo=40, hi=2500, gurgle=1.0):
    """big whirlpool: band noise + slow swells + low gurgles"""
    t = T(d); n = band(rng.standard_normal(len(t)), lo, hi)
    g = band(rng.standard_normal(len(t)), 60, 300) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t + 1))
    x = n * (1 + 0.3 * np.sin(2 * np.pi * 0.35 * t)) + g * gurgle * 1.5
    return x / np.abs(x).max()


def gush(d):
    t = T(d); x = band(rng.standard_normal(len(t)), 150, 6000) * (1 + 0.15 * np.sin(2 * np.pi * 9 * t))
    return x / np.abs(x).max()


def drill(d):
    """rotary table / drill string: low motor hum + grinding"""
    t = T(d); x = 0.6 * np.sin(2 * np.pi * 52 * t) + 0.3 * np.sin(2 * np.pi * 104 * t) + 0.25 * band(rng.standard_normal(len(t)), 200, 1800) * (1 + 0.5 * np.sin(2 * np.pi * 3 * t))
    return x / np.abs(x).max()


def winch(d):
    t = T(d); x = 0.5 * np.sin(2 * np.pi * (70 + 10 * t) * t) + 0.3 * band(rng.standard_normal(len(t)), 300, 2500) * (np.sin(2 * np.pi * 6 * t) > 0.3)
    return x / np.abs(x).max()


# ---------------- original music: low strings-like pad + pulse, C minor ----------------
NOTE = lambda n: 440 * 2 ** ((n - 69) / 12)


def pad(notes, d, vol=0.0):
    t = T(d); x = np.zeros(len(t))
    for n in notes:
        f = NOTE(n)
        for k, a in ((1, 1.0), (2, 0.35), (3, 0.18), (4, 0.08)):
            x += a * np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6)) * (1 + 0.004 * np.sin(2 * np.pi * 5 * t))
    return x / np.abs(x).max() * env(len(t), 0.6, 0.8)


def tick(f=1200):
    t = T(0.05); return np.sin(2 * np.pi * f * t) * np.exp(-t * 90)


def heart(t0, t1, bpm, vol):
    t = t0
    while t < t1:
        tt = T(0.35); k = np.sin(2 * np.pi * np.cumsum(45 + 60 * np.exp(-tt * 25)) / SR) * np.exp(-tt * 10)
        put(mus, k, t, vol); t += 60 / bpm


# ---------------- cue sheet (times = final edit, see comp/edit.py) ----------------
# 0.00 HOOK: already roaring, barge grinding into the throat
put(sfx, water_roar(3.0), 0.0, -1, fo=0.4)
put(sfx, lib('ocean_bed'), 0.0, -8, dur=3.0, fo=0.4)
put(sfx, lib('sub_drop'), 0.0, -4)
put(sfx, lib('groan'), 0.15, -6, pan=-0.2)
put(sfx, lib('metal_tear'), 1.2, -9, pan=0.2, rate=0.8)
put(sfx, lib('splash'), 0.5, -7, pan=-0.3)
put(sfx, lib('splash'), 1.9, -6, pan=0.3, rate=0.8)
put(sfx, lib('creak'), 2.1, -10)
# 2.75 rewind
put(sfx, lib('rewind'), 2.72, -3, dur=0.5, fo=0.1)
# 3.15 calm lake: birds-free quiet water + drill motor
put(sfx, lib('ocean_bed'), 3.15, -20, dur=3.9, fi=0.2, fo=0.2, rate=1.2)
put(sfx, drill(3.9), 3.15, -12, fi=0.2, fo=0.3)
put(sfx, lib('rig_hum'), 3.15, -15, dur=3.9, fi=0.2, fo=0.3)
# 7.00 the mine: drill grinding through salt, breakthrough 7.73, water bursts 8.5
put(sfx, drill(0.8), 7.0, -6, fo=0.1)
put(sfx, lib('crunch'), 7.70, -3)
put(sfx, lib('clank'), 7.74, -8)
for k, tt in enumerate((7.85, 8.0, 8.12, 8.3)): put(sfx, lib('hit'), tt, -14, pan=(-0.4 if k % 2 else 0.4), rate=1.4)
put(sfx, lib('geyser'), 8.48, -3, dur=1.8, fo=0.4)
put(sfx, gush(1.8), 8.5, -4, fi=0.03, fo=0.3)
put(sfx, lib('pressure_rumble'), 8.5, -8, dur=1.8, fo=0.5)
# 10.2 aerial: vortex forming
put(sfx, water_roar(1.9, 30, 1500), 10.2, -5, fi=0.2, fo=0.2)
put(sfx, lib('swell'), 10.0, -10)
# 12.0 the lift: cage rising, cable winch, water below
put(sfx, winch(3.15), 12.0, -9, fi=0.1, fo=0.3)
put(sfx, lib('clank'), 12.05, -10)
put(sfx, lib('creak'), 13.0, -14)
put(sfx, gush(1.4), 12.0, -18, fo=0.8)
# 15.15 the rig goes down
put(sfx, water_roar(2.8, 30, 2000), 15.15, -2, fi=0.05, fo=0.3)
put(sfx, lib('metal_tear'), 15.6, -5)
put(sfx, lib('groan'), 16.2, -6)
put(sfx, lib('sub_drop'), 16.9, -4)
put(sfx, lib('splash'), 17.1, -7)
# 17.85 calm again, then the pop 19.18, slap down 20.25
put(sfx, lib('ocean_bed'), 17.85, -18, dur=4.15, fi=0.2, fo=0.2)
put(sfx, lib('riser'), 18.5, -12, dur=0.7, fo=0.02)
put(sfx, lib('geyser'), 19.15, -4, dur=1.0, fo=0.3)
put(sfx, lib('splash'), 19.18, -2)
put(sfx, lib('splash'), 20.22, 0, rate=0.75)
put(sfx, lib('thud'), 20.24, -3)
put(sfx, lib('boom'), 20.25, -9)
put(sfx, lib('splash'), 20.6, -10, pan=0.3)
put(sfx, lib('pop'), 20.8, -10)

# music: tense pad + heartbeat under the story, drops out for the burst, light lift for the twist
put(mus, pad((48, 55, 63), 4.1), 3.0, -2)
put(mus, pad((44, 51, 60), 4.2), 6.9, -2)
heart(3.2, 10.2, 84, -8)
put(mus, pad((46, 53, 62), 3.4), 11.9, -3)
put(mus, pad((41, 48, 56), 2.9), 15.1, -2)
put(mus, pad((48, 55, 64, 67), 4.1), 17.9, -3)
for k, tt in enumerate(np.arange(18.0, 21.8, 0.47)): put(mus, tick(NOTE([72, 75, 79, 84][k % 4])), tt, -12)

# ---------------- mix ----------------
vo = load(f'{R}/vo/vo.mp3'); voice = np.zeros((N, 2)); voice[:min(N, len(vo))] = vo[:N]
venv = np.convolve(np.abs(voice[:, 0]), np.ones(int(0.12 * SR)) / int(0.12 * SR), 'same'); venv = venv / (venv.max() + 1e-9)
duck = 1 - 0.75 * np.clip(venv * 6, 0, 1)
sfx_n = sfx / (np.abs(sfx).max() + 1e-9); mus_n = mus / (np.abs(mus).max() + 1e-9)
vpk = np.abs(voice).max()
mix = voice / vpk * 0.9 + sfx_n * 0.75 * (1 - 0.45 * np.clip(venv * 6, 0, 1))[:, None] + mus_n * db(-21) * duck[:, None]
mix = mix * env(N, 0.0, 0.05)[:, None]
sf.write(f'{R}/audio/mix_raw.wav', mix / np.abs(mix).max() * 0.95, SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{R}/audio/mix_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', str(SR), f'{R}/audio/mix.wav'], check=True)
print('mix ok', DUR)
