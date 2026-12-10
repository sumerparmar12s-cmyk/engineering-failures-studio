"""Centralia sound: VO + synced SFX (cue sheet in production_plan.md) + original synthesised music, ducked, -14 LUFS.
usage: python3 comp/sound.py   -> audio/mix.wav   (SFX library: 3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx, own work)"""
import os, subprocess, numpy as np, soundfile as sf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LIB = os.path.join(R, '../../3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx')
SR = 48000; DUR = 37.0; N = int(DUR * SR); rng = np.random.default_rng(1962)
os.makedirs(f'{R}/audio', exist_ok=True)
T = lambda d: np.arange(int(d * SR)) / SR


def load(path):
    tmp = f'{R}/audio/_tmp.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', path, '-ac', '2', '-ar', str(SR), tmp], check=True)
    x, _ = sf.read(tmp, dtype='float32'); return x


def lib(name): return load(f'{LIB}/{name}.flac')


def band(x, lo, hi):
    X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1 / SR)
    m = ((f >= lo) & (f <= hi)).astype(float); m = np.convolve(m, np.ones(64) / 64, 'same')
    return np.fft.irfft(X * (m[:, None] if X.ndim == 2 else m), len(x), axis=0)


def st(x, pan=0.0):
    if x.ndim == 2: return x
    return np.stack([x * (1 - max(0, pan)), x * (1 + min(0, pan))], 1)


def env(n, a, r):
    e = np.ones(n); A, B = int(a * SR), int(r * SR)
    if A: e[:A] = np.linspace(0, 1, A)
    if B: e[-B:] *= np.linspace(1, 0, B)
    return e


def db(v): return 10 ** (v / 20)


sfx = np.zeros((N, 2)); mus = np.zeros((N, 2))


def put(bus, x, t, vol_db=0.0, pan=0.0, dur=None, fi=0.0, fo=0.0):
    x = st(np.asarray(x, dtype=np.float64), pan)
    if dur: x = x[:int(dur * SR)]
    x = x * env(len(x), fi, fo)[:, None] * db(vol_db)
    i = int(t * SR); j = min(N, i + len(x))
    if j > i: bus[i:j] += x[:j - i]


# ---------------- synthesised sounds (original) ----------------
def step_grass():
    t = T(0.22); n = rng.standard_normal(len(t))
    x = band(n, 300, 5000) * np.exp(-t * 28) * 0.8 + band(rng.standard_normal(len(t)), 60, 250) * np.exp(-t * 40) * 0.6
    return x / np.abs(x).max()


def crack(d=0.35):
    """soil/turf tearing: dense crackle of tiny grains"""
    t = T(d); x = np.zeros(len(t))
    for k in range(int(d * 140)):
        i = rng.integers(0, len(t) - 400); g = rng.standard_normal(300) * np.exp(-np.arange(300) / 40)
        x[i:i + 300] += g * rng.uniform(0.3, 1)
    x = band(x, 200, 6000) + band(rng.standard_normal(len(t)), 40, 160) * 0.5
    return x / np.abs(x).max() * env(len(t), 0.01, 0.1)


def crumble(d=1.8):
    """collapse: low rumble + falling soil grains, decaying"""
    t = T(d); r = band(rng.standard_normal(len(t)), 25, 140) * np.exp(-t * 2.2)
    g = np.zeros(len(t))
    for k in range(900):
        i = int(rng.beta(1.2, 3) * (len(t) - 600)); g[i:i + 500] += rng.standard_normal(500) * np.exp(-np.arange(500) / 60) * rng.uniform(0.1, 1)
    g = band(g, 300, 7000) * np.exp(-t * 1.4)
    x = r * 1.0 + g * 0.6; return x / np.abs(x).max()


def trickle(d=2.5):
    t = T(d); g = np.zeros(len(t))
    for k in range(int(d * 40)):
        i = rng.integers(0, len(t) - 400); g[i:i + 300] += rng.standard_normal(300) * np.exp(-np.arange(300) / 30) * rng.uniform(0.05, 0.6)
    return band(g, 800, 7000) / (np.abs(g).max() + 1e-9)


def rustle(d=1.2):
    t = T(d); x = band(rng.standard_normal(len(t)), 1500, 8000) * (0.4 + 0.6 * np.abs(np.sin(t * 7))) ** 2
    return x / np.abs(x).max() * env(len(t), 0.1, 0.3)


def grab():
    t = T(0.15); x = band(rng.standard_normal(len(t)), 150, 3000) * np.exp(-t * 60); return x / np.abs(x).max()


def drill(d=0.9):
    t = T(d); x = np.sin(2 * np.pi * 55 * t + 3 * np.sin(2 * np.pi * 7 * t)) * 0.6 + band(rng.standard_normal(len(t)), 80, 1200) * 0.5
    x *= (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 9 * t))); return x / np.abs(x).max() * env(len(t), 0.03, 0.2)


def hiss(d):
    t = T(d); x = band(rng.standard_normal(len(t)), 900, 6000) * (0.8 + 0.2 * np.sin(t * 1.3)); return x / np.abs(x).max()


# ---------------- SFX cue sheet (t = video seconds; frame/30 from the 3D timelines) ----------------
put(sfx, step_grass(), 0.20, -10, -0.1); put(sfx, step_grass(), 0.47, -8, 0.1)                        # foot contacts f6, f14
put(sfx, crack(0.4), 0.50, -9); put(sfx, crack(0.3), 0.72, -7, 0.15)                                    # cells settle f14-26
put(sfx, crumble(2.0), 0.88, -3); put(sfx, lib('sub_drop'), 0.86, -9)                                    # ground drops f27
put(sfx, band(rng.standard_normal(int(0.6 * SR)), 300, 3000) * np.linspace(0, 1, int(0.6 * SR)) ** 2, 0.95, -20, fo=0.15)  # air rush
put(sfx, lib('thud'), 1.56, -10)                                                                          # catches the root f47
put(sfx, lib('creak'), 1.6, -16)
put(sfx, hiss(8.0), 1.0, -28, fi=1.0, fo=1.0)                                                             # smoke from the hole
put(sfx, lib('pressure_rumble'), 1.0, -26, dur=7.8, fi=1.0, fo=1.0)                                       # faint deep fire
put(sfx, trickle(2.4), 3.2, -17)                                                                          # soil trickles while he hangs
put(sfx, lib('creak'), 3.55, -18, 0.2)
put(sfx, grab(), 6.3, -9); put(sfx, grab(), 6.38, -12, 0.2)                                               # hands meet f18
put(sfx, rustle(1.8), 6.6, -18); put(sfx, trickle(2.0), 6.6, -20)                                          # pull, cloth, soil
put(sfx, lib('fire_bed'), 8.8, -12, dur=5.0, fi=0.3, fo=0.5)                                              # tunnel fire
put(sfx, lib('flame_burst'), 9.1, -16)
put(sfx, lib('whoosh2'), 13.62, -14)                                                                      # into the map
put(sfx, lib('marker'), 14.85, -18)                                                                       # pin
put(sfx, lib('braam'), 16.2, -20, dur=1.8, fo=0.6)
put(sfx, lib('stamp'), 17.97, -6); put(sfx, lib('hit'), 17.97, -12)                                       # red X
put(sfx, lib('fire_bed'), 18.26, -10, dur=2.9, fi=0.15, fo=0.3); put(sfx, lib('flame_burst'), 18.4, -14)  # trash fire
put(sfx, lib('wind_bed'), 18.26, -24, dur=2.8, fo=0.3)
for k, t in enumerate((21.1, 21.37, 21.64)): put(sfx, drill(0.9), t, -14, (k - 1) * 0.3)                 # bore pipes f0-60
put(sfx, lib('fire_bed'), 21.04, -18, dur=7.2, fi=0.4, fo=0.8)
for k in range(16): put(sfx, lib('tick'), 23.2 + k * 0.1, -18)                                            # counter
for k in range(5): put(sfx, lib('thud'), 26.4 + k * 0.15, -18 - k)                                        # houses removed f158+
put(sfx, lib('wind_bed'), 28.2, -15, dur=8.8, fi=0.4, fo=1.6)                                             # empty lot
put(sfx, hiss(8.6), 28.2, -26, fi=0.8, fo=1.6)                                                            # vents

# ---------------- music (original synthesis) ----------------
def pad(freqs, d, a=1.0, r=1.5, bright=0.3):
    t = T(d); x = np.zeros(len(t))
    for f in freqs:
        for k, amp in ((1, 1.0), (2, bright), (3, bright * 0.4)):
            x += amp * np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6)) * (1 + 0.003 * np.sin(2 * np.pi * 0.2 * t))
    x *= 0.85 + 0.15 * np.sin(2 * np.pi * 0.17 * t); return x / np.abs(x).max() * env(len(t), a, r)


def pulse(f, d, bpm=70):
    t = T(d); beat = (t * bpm / 60) % 1.0; e = np.exp(-beat * 9)
    x = np.sin(2 * np.pi * f * t) * e + 0.3 * np.sin(2 * np.pi * 2 * f * t) * e; return x / np.abs(x).max()


D2, A2, F2, C3, E3, Bb2, G2 = 73.42, 110.0, 87.31, 130.81, 164.81, 116.54, 98.0
put(mus, pad([D2, A2], 9.0, 0.6, 1.0, 0.2), 0.0, -4)                                  # curiosity / suspense
put(mus, pad([D2, F2, A2], 5.0, 0.6, 1.0, 0.35), 4.0, -8)
put(mus, pulse(D2 / 2, 5.2, 76), 8.7, -6); put(mus, pad([D2, F2, Bb2], 5.2, 0.4, 0.8, 0.3), 8.7, -7)   # danger underground
put(mus, pad([G2, Bb2, D2 * 2], 4.6, 0.4, 0.8, 0.25), 13.7, -9)                       # discovery (map)
put(mus, pad([A2, C3, E3], 4.8, 0.3, 1.0, 0.2), 16.2, -10)                            # explanation
put(mus, pulse(A2 / 2, 7.2, 64), 21.0, -9); put(mus, pad([F2, A2, C3], 7.2, 0.6, 1.2, 0.25), 21.0, -9)
put(mus, pad([D2, F2, A2, C3], 8.8, 1.2, 3.5, 0.15), 28.2, -7)                        # emotional ending, fades out

# ---------------- mix ----------------
vo = load(f'{R}/vo/vo.mp3'); voice = np.zeros((N, 2)); voice[:min(N, len(vo))] = vo[:N]
venv = np.convolve(np.abs(voice[:, 0]), np.ones(int(0.12 * SR)) / int(0.12 * SR), 'same'); venv = venv / (venv.max() + 1e-9)
duck = 1 - 0.75 * np.clip(venv * 6, 0, 1)                                              # -12 dB under speech
mus_n = mus / (np.abs(mus).max() + 1e-9); sfx_n = sfx / (np.abs(sfx).max() + 1e-9)
vpk = np.abs(voice).max()
mix = voice / vpk * 0.9 + sfx_n * 0.55 * (1 - 0.45 * np.clip(venv * 6, 0, 1))[:, None] + mus_n * db(-21) * duck[:, None]
mix *= np.minimum(1, np.maximum(0, (DUR - np.arange(N) / SR) / 1.4))[:, None]          # fade with the picture
sf.write(f'{R}/audio/mix_raw.wav', (mix / np.abs(mix).max() * 0.9).astype(np.float32), SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{R}/audio/mix_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', str(SR), f'{R}/audio/mix.wav'], check=True)
os.remove(f'{R}/audio/_tmp.wav'); print('ok audio/mix.wav')
