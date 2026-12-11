"""Molasses Flood sound: VO + synced SFX (cue sheet in production_plan.md) + original synthesised music, ducked, -14 LUFS.
usage: python3 comp/sound.py   -> audio/mix.wav   (SFX library: 3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx, own work)"""
import os, subprocess, json, numpy as np, soundfile as sf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LIB = os.path.join(R, '../../3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx')
SR = 48000; DUR = float(os.environ.get('DUR', 52.5)); N = int(DUR * SR); rng = np.random.default_rng(1919)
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
    e = np.ones(n); A, B = min(n, int(a * SR)), min(n, int(r * SR))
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
def step_cobble(hard=1.0):
    t = T(0.16); n = rng.standard_normal(len(t))
    x = band(n, 1200, 7000) * np.exp(-t * 90) * 0.7 * hard + band(rng.standard_normal(len(t)), 70, 300) * np.exp(-t * 45)
    return x / np.abs(x).max()


def churn(d):
    """the moving mass: deep roar + thick liquid churn (slow amplitude swells) + gloops"""
    t = T(d); r = band(rng.standard_normal(len(t)), 25, 160) * (0.75 + 0.25 * np.sin(2 * np.pi * 0.7 * t))
    c = band(rng.standard_normal(len(t)), 120, 900) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 1.9 * t + np.sin(2 * np.pi * 0.37 * t))))
    g = np.zeros(len(t))
    for k in range(int(d * 9)):
        i = rng.integers(0, max(1, len(t) - 9000)); L = rng.integers(2500, 8000); tt = np.arange(L) / SR
        f = rng.uniform(70, 160) * np.exp(-tt * rng.uniform(3, 8)); g[i:i + L] += np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 18) * rng.uniform(0.3, 1)
    x = r * 1.0 + c * 0.45 + g * 0.6; return x / np.abs(x).max()


def gloop():
    L = int(0.35 * SR); tt = np.arange(L) / SR; f = 140 * np.exp(-tt * 6)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 10) + band(rng.standard_normal(L), 200, 2000) * np.exp(-tt * 25) * 0.4
    return x / np.abs(x).max()


def hooves(d, rate=2.6):
    t = T(d); x = np.zeros(len(t))
    for k in range(int(d * rate * 2)):
        i = int((k // 2) / rate * SR + (k % 2) * 0.09 * SR)
        if i + 3000 < len(x): x[i:i + 3000] += band(rng.standard_normal(3000), 300, 3500) * np.exp(-np.arange(3000) / 300)
    return x / (np.abs(x).max() + 1e-9)


def murmur(d):
    t = T(d); x = band(rng.standard_normal(len(t)), 200, 1400) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.3 * t + 2 * np.sin(t)))
    return x / np.abs(x).max()


# ---------------- SFX cue sheet (t = video seconds; 3D frame / 30) ----------------
FPS = 30
cam_y = lambda f: -4.5 - 4.0 * min(f, 90) / 90                                 # street shot camera dolly (street.py)
front = lambda f: 34.0 - 9.0 * f / 30.0
# edit order (comp/edit.py SHOTS): front A 0-1.45 (front f0-43) | street 1.45-4.0 (street f10-86) | front B 4.0-5.65 (front f40-89)
ST0, SF0 = 1.45, 10                                     # street shot: video start, first source frame
st_t = lambda f: ST0 + (f - SF0) / FPS
# cold open on the close-up: the front is already on top of us
put(sfx, churn(1.5), 0.0, -2, fi=0.01, fo=0.12)
for t0 in (0.25, 0.7, 1.1): put(sfx, gloop(), t0, -10, rng.uniform(-0.5, 0.5))
put(sfx, lib('crunch'), 0.45, -16, -0.3)
# street wide: harbor ambience under the approaching roar; foot strikes from the animation
put(sfx, lib('wind_bed'), ST0, -26, dur=2.6, fo=0.2); put(sfx, lib('ocean_bed'), ST0, -30, dur=2.6, fo=0.3)
put(sfx, murmur(0.8), ST0, -32, 0.3, fo=0.5)
seen = {}
for s_ in json.load(open(f'{R}/work/steps_street.json')):
    f = s_['f']; k = (s_['who'], s_['side'])
    if f < SF0 or f > 86 or (k in seen and f - seen[k] < 10): continue
    seen[k] = f; dist = max(1.5, ((s_['pos'][0] - 2.3) ** 2 + (s_['pos'][1] - cam_y(f)) ** 2) ** 0.5)
    put(sfx, step_cobble(1.0 if s_['who'] != 'clerk' else 1.2), st_t(f), -6 - 20 * np.log10(dist), np.clip((s_['pos'][0] - 2.3) / 6, -0.8, 0.8))
d = 2.6; base = churn(d)
g = np.array([1.0 / max(4.0, front(SF0 + i / SR * FPS) - cam_y(SF0 + i / SR * FPS)) for i in range(len(base))])
put(sfx, base * (g / g.max())[:, None] if base.ndim == 2 else base * g / g.max(), ST0, -4, fi=0.05)
put(sfx, lib('pressure_rumble'), ST0, -12, dur=2.6, fi=0.2)
put(sfx, lib('crunch'), st_t(33), -20, 0.3); put(sfx, lib('crunch'), st_t(60), -16, -0.2)   # barrels / timber smashed in the wave
put(sfx, lib('thud'), st_t(20), -26, 0.4)                                                  # parcel hits the cobbles (~f20)
# close-up again: the front rolls over the parcel and the cap, right at us
put(sfx, churn(1.75), 4.0, -1, fi=0.03, fo=0.1)
for t0 in (4.15, 4.55, 4.95, 5.3): put(sfx, gloop(), t0, -9, rng.uniform(-0.5, 0.5))
put(sfx, lib('crunch'), 4.6, -17, 0.25)
for k in range(12): put(sfx, lib('tick'), 3.6 + k * 0.095, -20)                          # gallon counter
put(sfx, lib('sub_drop'), 5.45, -10)                                                     # front reaches the camera -> cut
# map
put(sfx, lib('whoosh2'), 5.55, -12); put(sfx, lib('whoosh'), 6.6, -20)
put(sfx, lib('stamp'), 6.15, -14)                                                     # date card
put(sfx, lib('marker'), 7.85, -16)                                                    # Boston pin
put(sfx, lib('clock'), 8.15, -18, dur=0.9, fo=0.3)                                    # 12:30 PM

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


C2, G2, Eb2, Ab2, Bb2, C3, Eb3 = 65.41, 98.0, 77.78, 103.83, 116.54, 130.81, 155.56
put(mus, pulse(C2, 5.7, 96), 0.0, -4, fi=0.05); put(mus, pad([C2, G2], 5.7, 0.2, 0.3, 0.25), 0.0, -8)    # immediate tension
put(mus, pad([Eb2, Bb2, Eb3], 3.6, 0.15, 0.8, 0.3), 5.6, -8)                                            # discovery (map)

# ---------------- mix ----------------
vo = load(f'{R}/vo/vo.mp3'); voice = np.zeros((N, 2)); voice[:min(N, len(vo))] = vo[:N]
venv = np.convolve(np.abs(voice[:, 0]), np.ones(int(0.12 * SR)) / int(0.12 * SR), 'same'); venv = venv / (venv.max() + 1e-9)
duck = 1 - 0.75 * np.clip(venv * 6, 0, 1)                                              # -12 dB under speech
mus_n = mus / (np.abs(mus).max() + 1e-9); sfx_n = sfx / (np.abs(sfx).max() + 1e-9)
vpk = np.abs(voice).max()
mix = voice / vpk * 0.9 + sfx_n * 0.55 * (1 - 0.45 * np.clip(venv * 6, 0, 1))[:, None] + mus_n * db(-21) * duck[:, None]
sf.write(f'{R}/audio/mix_raw.wav', (mix / np.abs(mix).max() * 0.9).astype(np.float32), SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{R}/audio/mix_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', str(SR), f'{R}/audio/mix.wav'], check=True)
os.remove(f'{R}/audio/_tmp.wav'); print('ok audio/mix.wav')
