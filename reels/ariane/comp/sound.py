"""Ariane 5 reel - VO + synced SFX + original synth music, ducked; loudnorm -14 LUFS / TP -1.5.
usage: python3 comp/sound.py -> audio/mix.wav. SFX library: 3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx (own work)."""
import os, subprocess, math, numpy as np, soundfile as sf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LIB = os.path.join(R, '../../3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx')
SR = 48000; DUR = float(os.environ.get('DUR', 17.5)); N = int(DUR * SR); rng = np.random.default_rng(1996)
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
def roar(d, lo=30, hi=900, rumble=1.0):
    """rocket motor roar: band noise with slow crackle"""
    t = T(d); n = band(rng.standard_normal(len(t)), lo, hi)
    crack = band(rng.standard_normal(len(t)), 800, 5000) * (rng.random(len(t)) < 0.004).astype(float) * 6
    x = n * (1 + 0.25 * np.sin(2 * np.pi * 7 * t)) * rumble + crack * 0.4
    return x / np.abs(x).max()


def beep(f=1800, d=0.09):
    t = T(d); return np.sign(np.sin(2 * np.pi * f * t)) * 0.5 * env(len(t), 0.002, 0.01)


def digits_tick(d=0.04):
    t = T(d); x = band(rng.standard_normal(len(t)), 2000, 9000) * np.exp(-t * 120); return x / np.abs(x).max()


def error_buzz(d=0.6):
    t = T(d); x = np.sign(np.sin(2 * np.pi * 110 * t)) * 0.6 + np.sign(np.sin(2 * np.pi * 116 * t)) * 0.4
    return band(x, 60, 4000) * env(len(t), 0.005, 0.08)


# ---------------- original music: tense synth pulse in D minor, 128 bpm ----------------
BPM = 128; B16 = 60 / BPM / 4
NOTE = lambda n: 440 * 2 ** ((n - 69) / 12)


def pluck(f, d=0.22, bright=1.0):
    t = T(d); x = sum(np.sin(2 * np.pi * f * k * t) / k ** (1.6 - 0.4 * bright) for k in range(1, 7)) * np.exp(-t * 14)
    return x * env(len(t), 0.003, 0.03)


def sub(f, d):
    t = T(d); return np.sin(2 * np.pi * f * t) * env(len(t), 0.01, 0.05)


def kick():
    t = T(0.3); f = 50 + 90 * np.exp(-t * 30); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def pulse(t0, t1, vol=0.0, prog=((62, 65, 69), (58, 62, 65), (60, 64, 67), (57, 61, 64))):
    i = 0; t = t0
    while t < t1:
        bar = int(i // 16) % len(prog); ch = prog[bar]; step = i % 16
        put(mus, pluck(NOTE(ch[step % 3] + (12 if step % 8 == 7 else 0)), 0.2, 0.8), t, vol - 6, pan=(0.25 if step % 2 else -0.25))
        if step % 4 == 0: put(mus, kick(), t, vol - 3)
        if step == 0: put(mus, sub(NOTE(ch[0] - 24), 16 * B16), t, vol - 7)
        i += 1; t += B16



# ---------------- cue sheet (times = final edit, see comp/edit.py) ----------------
# 0.00 HOOK boom: already exploding
put(sfx, lib('explosion_big'), 0.0, 0, 0.0)
put(sfx, lib('boom'), 0.02, -2)
put(sfx, lib('metal_tear'), 0.1, -5, -0.3)
put(sfx, lib('sub_drop'), 0.0, -3)
put(sfx, roar(4.8, 40, 1200), 0.0, -9, fo=1.5)                 # boosters still firing as they tumble away
put(sfx, lib('pressure_rumble'), 0.4, -8, dur=4.2, fo=1.0)
for k, tt in enumerate((0.35, 0.62, 0.9, 1.3, 1.8)):            # skin panels whizz past the lens
    put(sfx, lib('whoosh2'), tt, -10, pan=(-0.6 if k % 2 else 0.6), rate=1.3)
for tt in (0.7, 1.15, 1.6, 2.2, 2.9): put(sfx, lib('clank'), tt, -14, pan=rng.uniform(-0.6, 0.6), rate=rng.uniform(0.8, 1.2))
put(sfx, lib('glitch'), 3.9, -6)                                 # "one number" pops up
put(sfx, lib('stamp'), 4.12, -6)
# 4.85 rewind
put(sfx, lib('rewind'), 4.8, -4, dur=0.7, fo=0.1)
# 5.35 launch
put(sfx, roar(1.3, 25, 600, 1.4), 5.35, -2, fi=0.05, fo=0.2)
put(sfx, lib('jet_roll'), 5.35, -8, dur=1.2, fo=0.3)
put(sfx, lib('pop'), 5.5, -9)                                    # date card
# 6.35 climb + overflow gauge
put(sfx, roar(3.7, 60, 1500, 0.8), 6.35, -10, fi=0.1, fo=0.3)
put(sfx, lib('wind_bed'), 6.35, -12, dur=3.6, fi=0.2, fo=0.3)
put(sfx, lib('whoosh'), 7.6, -8)                                  # box slides in
tt = 7.9
while tt < 9.55: put(sfx, digits_tick(), tt, -16, rate=1.0); tt += 0.055
put(sfx, lib('alarm_beep'), 9.3, -12, dur=0.3)
put(sfx, error_buzz(0.55), 9.6, -6)                               # "didn't fit"
put(sfx, lib('glitch'), 9.62, -5)
# 10.0 NOPE card
put(sfx, lib('whoosh'), 9.98, -8)
put(sfx, lib('braam'), 11.6, -6, dur=1.2, fo=0.4)
put(sfx, lib('stamp'), 11.64, -3)
put(sfx, error_buzz(0.35), 11.98, -9)
# 12.9 swerve + breakup (fireball at swerve frame 19 -> 13.53)
put(sfx, roar(0.8, 30, 700), 12.9, -7, fo=0.2)
put(sfx, lib('riser'), 12.3, -10, dur=1.2, fo=0.05)
put(sfx, lib('explosion_big'), 13.53, 0)
put(sfx, lib('boom'), 13.55, -1)
put(sfx, lib('sub_drop'), 13.53, -2)
put(sfx, lib('pressure_rumble'), 13.7, -7, dur=3.0, fo=1.2)
for tt in (14.2, 14.7, 15.3): put(sfx, lib('whoosh2'), tt, -15, pan=rng.uniform(-0.5, 0.5), rate=0.8)
# 15.84 "NOT NEEDED" stamp
put(sfx, lib('stamp'), 15.84, -4)
put(sfx, lib('ding'), 15.86, -12)
# 16.95 loop bridge into the hook explosion
put(sfx, lib('riser'), 16.2, -10, dur=0.75, fo=0.02)
put(sfx, lib('explosion_big'), 16.95, -3, dur=0.55, fo=0.1)

# music: pulse under the story, out for the breakup hit, back for the twist
pulse(4.9, 12.9, 0)
put(mus, lib('drone'), 12.9, -8, dur=1.2, fi=0.3, fo=0.3)
pulse(14.4, 17.5, -2)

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
