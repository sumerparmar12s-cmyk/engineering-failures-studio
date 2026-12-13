"""School-bed reel - VO + synced SFX + original music, ducked; loudnorm -14 LUFS / TP -1.5.
usage: python3 comp/sound.py -> audio/mix.wav. SFX library: 3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx (own work).
Everything else synthesised here."""
import os, subprocess, numpy as np, soundfile as sf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LIB = os.path.join(R, '../../3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx')
SR = 48000; DUR = float(os.environ.get('DUR', 22.0)); N = int(DUR * SR); rng = np.random.default_rng(2026)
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
    if rate != 1.0:
        idx = np.arange(0, len(x) - 1, rate); x = np.stack([np.interp(idx, np.arange(len(x)), x[:, c]) for c in range(x.shape[1])], 1) if x.ndim == 2 else np.interp(idx, np.arange(len(x)), x)
    x = st(x, pan)
    if dur: x = x[:int(dur * SR)]
    x = x * env(len(x), fi, fo)[:, None] * db(vol_db)
    i = int(t * SR); j = min(N, i + len(x))
    if j > i: bus[i:j] += x[:j - i]


# ---------------- original synthesised sounds ----------------
def alarm(d):
    """digital bedside alarm: 4 fast beeps per second-ish pattern, 2.9 kHz square-ish"""
    t = T(d); gate = ((t % 0.5) < 0.32) & (((t % 0.5) % 0.08) < 0.05)
    x = np.sign(np.sin(2 * np.pi * 2900 * t)) * 0.5 + np.sin(2 * np.pi * 2900 * t) * 0.5
    return band(x * gate, 600, 9000) * 0.8


def tape_rip(d=0.55):
    t = T(d); x = band(rng.standard_normal(len(t)), 900, 9000) * (0.5 + 0.5 * (rng.random(len(t)) > 0.6))
    x *= np.minimum(1, t / 0.03) * np.exp(-((t - d * 0.4) / (d * 0.45)) ** 2 * 1.5)
    return x / np.abs(x).max()


def click(f=2400):
    t = T(0.03); return (np.sin(2 * np.pi * f * t) + 0.6 * rng.standard_normal(len(t))) * np.exp(-t * 300)


def motor(d, t_ramp=0.6):
    """old desk fan motor: 60 Hz hum + rising whir + gear chatter"""
    t = T(d); r = np.clip(t / t_ramp, 0, 1); ph = np.cumsum(2 * np.pi * (90 + 70 * r) / SR)
    x = 0.5 * np.sin(2 * np.pi * 60 * t) + 0.35 * np.sin(ph) + 0.2 * np.sin(2 * ph)
    x += 0.35 * band(rng.standard_normal(len(t)), 300, 2400) * r * (0.6 + 0.4 * np.sin(2 * np.pi * 14 * t))   # gear teeth
    return x / np.abs(x).max() * np.minimum(1, t / 0.08)


def swish(d=0.28):
    t = T(d); x = band(rng.standard_normal(len(t)), 1500, 8000) * np.sin(np.pi * t / d) ** 2
    return x / np.abs(x).max()


def bed_creak(d=0.35):
    t = T(d); f = 180 + 120 * np.sin(np.pi * t / d); x = np.sin(np.cumsum(2 * np.pi * f / SR)) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 38 * t)))
    return band(x, 120, 3000) * np.sin(np.pi * t / d) / 2



def beep(f=1900, d=0.12):
    t = T(d); return np.sin(2 * np.pi * f * t) * env(len(t), 0.004, 0.03)


def belt(d):
    """treadmill: motor whine rising + belt slap + roller rumble"""
    t = T(d); r = np.clip(t / 0.9, 0, 1); ph = np.cumsum(2 * np.pi * (220 + 380 * r) / SR)
    x = 0.4 * np.sin(ph) + 0.15 * np.sin(2 * ph) + 0.4 * band(rng.standard_normal(len(t)), 60, 400) * (0.4 + 0.6 * r)
    x += 0.25 * band(rng.standard_normal(len(t)), 800, 3000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * (3 + 6 * r) * t)))
    return x / np.abs(x).max() * np.minimum(1, t / 0.05)


def fan(d):
    t = T(d); r = np.clip(t / 0.5, 0, 1)
    x = band(rng.standard_normal(len(t)), 200, 1800) * (0.6 + 0.4 * np.sin(2 * np.pi * 1.6 * 4 * t)) * r + 0.3 * np.sin(2 * np.pi * 120 * t)
    return x / np.abs(x).max()


def chirp():
    d = 0.09 + 0.05 * rng.random(); t = T(d); f0 = 3000 + 1500 * rng.random()
    return np.sin(np.cumsum(2 * np.pi * (f0 + 1800 * np.sin(np.pi * t / d)) / SR)) * np.sin(np.pi * t / d) ** 2


def scrape(d):
    t = T(d); x = band(rng.standard_normal(len(t)), 150, 2500) * (0.7 + 0.3 * np.sin(2 * np.pi * 23 * t))
    return x / np.abs(x).max() * env(len(t), 0.02, 0.3)


# ---------------- music: bouncy original pluck/marimba groove in C major ----------------
NOTE = lambda n: 440 * 2 ** ((n - 69) / 12)


def pluck(n, d=0.3):
    t = T(d); f = NOTE(n); x = sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (11 + 5 * k)) for k, a in ((1, 1.0), (2, 0.35), (4, 0.15)))
    return x * np.minimum(1, t / 0.002)


def bass(n, d=0.35):
    t = T(d); return np.sin(2 * np.pi * NOTE(n) * t) * np.exp(-t * 6) * np.minimum(1, t / 0.004)


def tick():
    t = T(0.04); return band(rng.standard_normal(len(t)), 5000, 12000) * np.exp(-t * 120)


BPM = 128; beat = 60 / BPM
MEL = [72, 76, 79, 76, 74, 77, 81, 77, 72, 76, 79, 84, 83, 79, 74, 71]
BAS = [48, 48, 53, 53, 55, 55, 48, 48]


def groove(t0, t1, vol=0.0):
    t = t0; k = 0
    while t < t1:
        put(mus, pluck(MEL[k % 16]), t, vol + (-5 if k % 2 else -1), pan=(-0.25 if k % 2 else 0.25))
        if k % 2 == 0: put(mus, bass(BAS[(k // 2) % 8]), t, vol - 1)
        put(mus, tick(), t, vol - 14)
        t += beat / 2; k += 1


groove(2.62, 12.15)                                 # the recipe
groove(16.4, 20.45, -2)                             # outside
for i, n in enumerate((72, 76, 79, 84)): put(mus, pluck(n, 0.9), 20.6 + i * 0.06, -1)      # button on "Saturday"
put(mus, bass(36, 1.4), 20.6, 1)

# ---------------- cue sheet (beats from comp/scene.py) ----------------
put(sfx, lib('room_bed'), 0.0, -24, dur=16.4, fi=0.3, fo=0.2)
put(sfx, alarm(2.6), 0.0, -8, pan=0.35, fo=0.05)                             # alarm he sleeps through
put(sfx, lib('whoosh2'), 2.62, -12)
put(sfx, scrape(1.0), 2.9, -12, pan=0.4)                                     # treadmill dragged in
put(sfx, lib('thud'), 4.45, -8, dur=0.4, fo=0.2); put(sfx, lib('creak'), 4.5, -16, dur=0.5, fo=0.2)   # mattress up onto the deck
put(sfx, lib('whoosh'), 5.75, -10, dur=0.5, fo=0.15)                         # backpack flies up
put(sfx, lib('snap'), 6.35, -6)                                              # knot
put(sfx, lib('pop'), 7.85, -6, rate=0.8)                                     # toaster appears
for i in range(4): put(sfx, click(1500 + 150 * i), 8.4 + i * 0.07, -6)       # dial to MAX
put(sfx, lib('creak'), 8.9, -18, dur=0.3, fo=0.1)                            # tilt
put(sfx, lib('creak'), 10.6, -8, dur=1.0, fo=0.3, rate=0.9)                  # door creaks open
put(sfx, click(2400), 12.2, -2); put(sfx, beep(1900), 12.22, -6); put(sfx, beep(2400, 0.2), 12.36, -6)   # START
# silent punch 12.6..12.9, then everything at once
put(sfx, fan(3.5), 12.9, -12, fo=0.4)                                        # ceiling fan
put(sfx, lib('whoosh'), 13.5, -8, dur=0.5, fo=0.15)                          # backpack slings off
put(sfx, lib('thud'), 13.9, -6, dur=0.4, fo=0.2)                             # lands on the duvet
put(sfx, lib('ding'), 14.25, -6); put(sfx, lib('pop'), 14.3, -4)             # toast pops
put(sfx, swish(0.25), 14.3, -10)
put(sfx, lib('crunch'), 14.55, -2)                                           # the bite
for tt in (14.85, 15.15, 15.45): put(sfx, lib('crunch'), tt, -14, rate=1.2)  # chewing in his sleep
put(sfx, belt(1.45), 15.0, -4, fo=0.15)                                      # treadmill kicks in
put(sfx, lib('whoosh2'), 15.6, -6)                                           # mattress shoots out
put(sfx, lib('whoosh'), 16.25, -6, dur=0.4, fo=0.1)
# outside
put(sfx, lib('wind_bed'), 16.4, -26, dur=5.6, fi=0.1, fo=0.6)
for tt in np.arange(16.5, 21.9, 0.37): put(sfx, chirp(), tt + 0.2 * rng.random(), -26, pan=rng.uniform(-0.7, 0.7))
put(sfx, scrape(1.6), 16.4, -12, fo=0.2)                                     # mattress on the porch
for i, tt in enumerate((16.8, 17.0, 17.2)): put(sfx, lib('thud'), tt, -8 - i, dur=0.3, fo=0.1)   # down the steps
put(sfx, scrape(0.7), 17.3, -10); put(sfx, lib('brake_squeal'), 17.65, -20, dur=0.35, fo=0.15)   # skids to the stop
put(sfx, lib('thud'), 17.92, -12, dur=0.3, fo=0.1)
put(sfx, lib('paper'), 18.3, -18, dur=0.5, fo=0.2)                           # neighbour's newspaper
for tt in (18.6, 19.3): put(sfx, lib('crunch'), tt, -18, rate=1.2)           # still chewing

# ---------------- mix ----------------
vo = load(f'{R}/vo/vo.mp3'); voice = np.zeros((N, 2)); voice[:min(N, len(vo))] = vo[:N]
venv = np.convolve(np.abs(voice[:, 0]), np.ones(int(0.12 * SR)) / int(0.12 * SR), 'same'); venv = venv / (venv.max() + 1e-9)
duck = 1 - 0.75 * np.clip(venv * 6, 0, 1)
sfx_n = sfx / (np.abs(sfx).max() + 1e-9); mus_n = mus / (np.abs(mus).max() + 1e-9)
vpk = np.abs(voice).max()
mix = voice / vpk * 0.9 + sfx_n * 0.8 * (1 - 0.45 * np.clip(venv * 6, 0, 1))[:, None] + mus_n * db(-21) * duck[:, None]
mix = mix * env(N, 0.0, 0.05)[:, None]
sf.write(f'{R}/audio/mix_raw.wav', mix / np.abs(mix).max() * 0.95, SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{R}/audio/mix_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', str(SR), f'{R}/audio/mix.wav'], check=True)
print('mix ok', DUR)
