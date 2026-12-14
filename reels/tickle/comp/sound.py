"""Tickle-machine reel - VO + synced SFX + original music, ducked; loudnorm -14 LUFS / TP -1.5.
usage: python3 comp/sound.py -> audio/mix.wav. SFX library: 3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx (own work).
Laugh: vo/laugh.wav = Kokoro TTS (Apache-2.0) am_puck, "Hahaha! Ha ha ha ha! Nooo! Hahahaha! Stop! Ha ha ha!" speed 1.25. Everything else synthesised here."""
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


# ---------------- music: light pizzicato-ish plucks in F major (original) ----------------
NOTE = lambda n: 440 * 2 ** ((n - 69) / 12)


def pluck(n, d=0.35):
    t = T(d); f = NOTE(n); x = sum(a * np.sin(2 * np.pi * f * k * t) * np.exp(-t * (9 + 4 * k)) for k, a in ((1, 1.0), (2, 0.5), (3, 0.25), (4, 0.12)))
    return x * np.minimum(1, t / 0.003)


def bass(n, d=0.4):
    t = T(d); return np.sin(2 * np.pi * NOTE(n) * t) * np.exp(-t * 5) * np.minimum(1, t / 0.005)


BPM = 124; beat = 60 / BPM
MEL = [65, 69, 72, 69, 70, 74, 72, 70, 69, 72, 77, 72, 70, 67, 69, 72]
BAS = [41, 41, 46, 46, 41, 41, 48, 48]
t = 2.42; k = 0
while t < 16.45:
    put(mus, pluck(MEL[k % 16]), t, -4 if k % 2 else -1, pan=(-0.25 if k % 2 else 0.25))
    if k % 2 == 0: put(mus, bass(BAS[(k // 2) % 8]), t, -2)
    t += beat / 2; k += 1
for i, n in enumerate((65, 69, 72, 77)): put(mus, pluck(n, 0.9), 20.22 + i * 0.07, -2)      # little button at the twist
put(mus, bass(41, 1.2), 20.22, 0)

# ---------------- cue sheet (times = edit time; machine beats from comp/scene.py) ----------------
put(sfx, lib('room_bed'), 0.0, -24, dur=22.0, fi=0.3, fo=0.5)
put(sfx, alarm(2.6), 0.0, -6, pan=0.35, fo=0.05)                              # ignored alarm
put(sfx, bed_creak(), 0.95, -16)
put(sfx, lib('whoosh2'), 2.40, -12)                                           # into the recipe
put(sfx, lib('snap'), 3.93, -6); put(sfx, lib('clank'), 4.05, -12, pan=-0.3)   # cage pops off
put(sfx, click(1800), 5.2, -4); put(sfx, lib('clank'), 5.22, -10)               # pinion on
put(sfx, lib('clank'), 6.6, -6, rate=0.85); put(sfx, click(1300), 6.62, -6)     # crown gear
put(sfx, lib('whoosh2'), 7.95, -10); put(sfx, lib('thud'), 8.12, -12, dur=0.4, fo=0.2)   # handle in the can
put(sfx, lib('whoosh'), 9.35, -14, dur=0.4, fo=0.1); put(sfx, lib('snap'), 9.52, -9)      # cross
put(sfx, tape_rip(0.55), 10.25, -6, pan=0.2)                                  # duct tape
for i, tt in enumerate((11.25, 11.55, 11.85, 12.15)): put(sfx, lib('pop'), tt, -6, pan=(-0.4, 0.4, -0.2, 0.2)[i], rate=1.0 + 0.08 * i)
put(sfx, lib('whoosh'), 13.05, -8, pan=0.4)                                   # machine two slides in
put(sfx, lib('thud'), 13.45, -14, dur=0.3, fo=0.1)
put(sfx, click(2600), 15.95, 0); put(sfx, click(1900), 15.99, -6)            # the switch
# the punch: alarm again, he ignores it, then the machines
put(sfx, alarm(0.8), 16.6, -6, pan=0.35, fo=0.05)
put(sfx, motor(2.85), 16.98, -5, pan=-0.3, fo=0.12)
put(sfx, motor(2.85), 17.02, -7, pan=0.3, fo=0.12)
k = 0
for tt in np.arange(17.25, 19.75, 0.2):
    put(sfx, swish(), tt, -9, pan=(-0.6 if k % 2 else 0.6), rate=0.9 + 0.2 * rng.random()); k += 1
for tt in (17.4, 17.85, 18.3, 18.75): put(sfx, bed_creak(0.3), tt, -14)
lf = load(f'{R}/vo/laugh.wav')
put(sfx, lf, 17.25, -3, dur=1.95, fo=0.15, rate=0.96)                         # muffled laugh under the duvet
put(sfx, lf[int(1.0 * SR):], 18.6, 0, dur=1.25, fi=0.02, fo=0.2, rate=0.94)  # full laugh once the duvet flies
put(sfx, lib('whoosh'), 18.5, -6, dur=0.5, fo=0.15)                           # duvet thrown
put(sfx, lib('creak'), 19.0, -14, dur=0.8, fo=0.3)                            # sits up
# switch off / motors wind down at 19.8
put(sfx, click(2400), 19.8, -6)
put(sfx, alarm(0.4), 20.30, -6, pan=0.35, fo=0.03)                            # alarm rings... slapped
put(sfx, lib('thud'), 20.55, -4, dur=0.5, fo=0.2)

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
