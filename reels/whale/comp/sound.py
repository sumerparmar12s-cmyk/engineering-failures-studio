"""The Exploding Whale - sound: VO + synced SFX (cue sheet in production_plan.md) + original synthesised festive
music, ducked under the voice, loudnorm -14 LUFS / TP -1.5.   usage: python3 comp/sound.py  -> audio/mix.wav
SFX library: 3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx (own work). Shot times = comp/edit.py SHOTS."""
import os, subprocess, math, numpy as np, soundfile as sf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LIB = os.path.join(R, '../../3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx')
SR = 48000; DUR = float(os.environ.get('DUR', 55.5)); N = int(DUR * SR); rng = np.random.default_rng(1970)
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


# ---------------- synthesised sounds (original) ----------------
def clink(f0=2400):
    t = T(0.5); x = sum(a * np.sin(2 * np.pi * f0 * m * t) * np.exp(-t * d) for m, a, d in ((1, 1, 9), (2.76, 0.5, 14), (5.4, 0.25, 22)))
    return x / np.abs(x).max()


def glass_shatter(d=0.7):
    """many tiny glass ornament fragments: random high inharmonic pings + a bright noise burst"""
    t = T(d); x = band(rng.standard_normal(len(t)), 3000, 12000) * np.exp(-t * 14) * 0.5
    for k in range(60):
        i = int(abs(rng.normal(0, 0.12)) * SR); L = int(0.12 * SR)
        if i + L >= len(t): continue
        tt = np.arange(L) / SR; f = rng.uniform(3500, 9000)
        x[i:i + L] += np.sin(2 * np.pi * f * tt) * np.exp(-tt * rng.uniform(30, 60)) * rng.uniform(0.1, 0.4)
    return x / np.abs(x).max()


def coin_clink():
    t = T(0.6); x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in ((3150, 1, 7), (4870, 0.6, 9), (6900, 0.4, 12), (2210, 0.3, 6)))
    return x / np.abs(x).max()


def rustle(d):
    t = T(d); x = band(rng.standard_normal(len(t)), 2000, 9000) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 3.1 * t))) * np.sin(np.pi * t / d)
    return x / np.abs(x).max()


def murmur(d):
    t = T(d); x = band(rng.standard_normal(len(t)), 250, 1600) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.4 * t + 2 * np.sin(1.3 * t)))
    return x / np.abs(x).max()



def fizz(d):
    t = T(d); x = band(rng.standard_normal(len(t)), 2500, 11000) * (0.6 + 0.4 * rng.random(len(t))) * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * t))
    return x / np.abs(x).max()


def splat():
    t = T(0.35); x = band(rng.standard_normal(len(t)), 120, 2200) * np.exp(-t * 18) + np.sin(2 * np.pi * 90 * t) * np.exp(-t * 30) * 0.8
    return x / np.abs(x).max()


def engine(d, f0=38):
    t = T(d); ph = 2 * np.pi * f0 * t * (1 + 0.15 * np.sin(2 * np.pi * 0.7 * t))
    x = np.sign(np.sin(ph)) * 0.5 + np.sin(2 * ph) * 0.4 + band(rng.standard_normal(len(t)), 80, 600) * 0.6
    x = band(x, 30, 1200); return x / np.abs(x).max()


def buzzer(d=0.55):
    t = T(d); x = np.sign(np.sin(2 * np.pi * 110 * t)) + 0.5 * np.sign(np.sin(2 * np.pi * 117 * t))
    return band(x, 60, 3000) / 1.5 * env(len(t), 0.005, 0.05)


def gull():
    """original gull cry: falling-pitch nasal 'kee-ow'"""
    d = rng.uniform(0.35, 0.55); t = T(d); f = 1500 * (1 - 0.35 * t / d) * rng.uniform(0.85, 1.15)
    ph = 2 * np.pi * np.cumsum(f) / SR; x = np.sin(ph) + 0.6 * np.sin(2 * ph) + 0.35 * np.sin(3 * ph)
    x = x * np.sin(np.pi * t / d) ** 0.6 * (0.7 + 0.3 * np.sin(2 * np.pi * 28 * t)); return x / np.abs(x).max()


def flap(d=0.8):
    t = T(d); x = band(rng.standard_normal(len(t)), 300, 3000) * np.abs(np.sin(2 * np.pi * 6 * t)) ** 3 * np.exp(-t * 2)
    return x / np.abs(x).max()


def scream(d=0.8):
    t = T(d); f = rng.uniform(600, 900) * (1 + 0.08 * np.sin(2 * np.pi * 6 * t)); ph = 2 * np.pi * np.cumsum(f) / SR
    x = band(np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.4 * rng.standard_normal(len(t)), 500, 4000) * np.sin(np.pi * t / d)
    return x / np.abs(x).max()


def ratchet(d=0.35):
    t = T(d); x = np.zeros(len(t))
    for k in range(int(d / 0.03)):
        i = int(k * 0.03 * SR); L = int(0.012 * SR)
        if i + L < len(t): x[i:i + L] += band(rng.standard_normal(L), 1500, 7000) * np.exp(-np.arange(L) / 120)
    return x / np.abs(x).max()


def register():
    """cash-register 'ka-ching': drawer clunk + bright bell"""
    t = T(1.2); x = clink(2900)[:len(t)] * 0.0
    bell_ = sum(a * np.sin(2 * np.pi * 3520 * m * t) * np.exp(-t * dd) for m, a, dd in ((1, 1, 3), (2.4, 0.4, 6), (3.9, 0.2, 9)))
    cl = np.zeros(len(t)); L = int(0.08 * SR); cl[:L] = band(rng.standard_normal(L), 100, 1500) * np.exp(-np.arange(L) / 600)
    x = cl * 0.8; i = int(0.09 * SR); x[i:] += bell_[:len(t) - i]
    return x / np.abs(x).max()


# ---------------- SFX cue sheet (shot times = comp/edit.py SHOTS) ----------------
F30 = lambda f: f / 30.0; F15 = lambda t0, f: t0 + f / 15.0
# CRUSH 0-3.5 (30 fps, impact FI = 12 -> 0.40 s)
put(sfx, lib('ocean_bed'), 0.0, -30, dur=3.5, fo=0.3); put(sfx, gull(), 0.05, -26, 0.5)
put(sfx, lib('whoosh'), 0.08, -12, -0.2)
put(sfx, lib('crunch'), 0.40, -2); put(sfx, lib('metal_tear'), 0.40, -6, 0.1, dur=1.2, fo=0.4); put(sfx, lib('hit'), 0.40, -3)
put(sfx, lib('thud'), 0.40, -4); put(sfx, lib('sub_drop'), 0.40, -6); put(sfx, glass_shatter(1.0), 0.42, -4, 0.15)
for k in range(10): put(sfx, clink(rng.uniform(3200, 6000)), 0.55 + k * 0.07 + rng.uniform(0, 0.05), -20 - k, rng.uniform(-0.7, 0.7))
for k in range(9): put(sfx, splat(), 0.7 + k * 0.22 + rng.uniform(0, 0.1), -14 - k * 0.6, rng.uniform(-0.6, 0.6))
put(sfx, scream(0.9), 1.0, -24, -0.5); put(sfx, scream(0.7), 1.6, -27, 0.5)
put(sfx, lib('alarm_beep'), 0.8, -26, 0.3, dur=2.6, fo=0.3)                      # the car alarm sputters
put(sfx, lib('riser'), 2.6, -20, dur=0.9, fi=0.2)
# LOT 3.5-7.8: hiss of the dented roof, tick of cooling metal, then rewind at 7.05
put(sfx, lib('ocean_bed'), 3.5, -30, dur=3.6, fi=0.2, fo=0.3); put(sfx, lib('gas_hiss'), 3.5, -30, dur=2.0, fo=0.8)
for k in range(4): put(sfx, lib('tick'), 4.0 + k * 0.7, -26, 0.3)
put(sfx, lib('rewind'), 7.02, -8); put(sfx, lib('whoosh2'), 7.5, -14)
# MAP 7.8-10.9
put(sfx, lib('whoosh'), 7.82, -12); put(sfx, lib('pop'), 8.35, -10); put(sfx, lib('marker'), 8.4, -20)
put(sfx, lib('stamp'), 9.14, -9); put(sfx, lib('typewriter'), 9.2, -22, dur=0.6, fo=0.2)
# BEACH 10.9-16.25: surf, gulls, counters, stink
put(sfx, lib('ocean_bed'), 10.9, -18, dur=8.6, fi=0.3, fo=0.5); put(sfx, lib('wind_bed'), 10.9, -30, dur=8.6, fi=0.3, fo=0.5)
for t0 in (11.2, 12.4, 14.0, 15.1): put(sfx, gull(), t0, -24, rng.uniform(-0.7, 0.7))
put(sfx, murmur(5.2), 11.0, -28, 0.0, fi=0.4, fo=0.5)
for k in range(9): put(sfx, lib('tick'), 13.06 + k * 0.06, -18)
put(sfx, lib('ding'), 13.62, -14)
for k in range(8): put(sfx, lib('tick'), 14.62 + k * 0.06, -18)
put(sfx, lib('thud'), 15.1, -12)
put(sfx, lib('glitch'), 15.5, -22); put(sfx, lib('swell'), 15.45, -20, dur=0.8, fo=0.4)       # "and it stank"
# TRUCK 16.25-19.5: engine drives in, brakes at f42 (19.05)
put(sfx, engine(3.3), 16.25, -12, -0.4, fi=0.3, fo=0.6); put(sfx, lib('horn'), 16.6, -22, -0.3, dur=0.4, fo=0.1)
put(sfx, lib('brake_squeal'), 18.6, -14, 0.1, dur=0.9, fo=0.3); put(sfx, lib('clank'), 19.1, -18)
# THINK card 19.5-24.45
put(sfx, lib('whoosh2'), 19.52, -12); put(sfx, lib('marker'), 20.1, -18)
put(sfx, buzzer(), 20.96, -10); put(sfx, lib('stamp'), 20.98, -10)
put(sfx, lib('pop'), 21.54, -14); put(sfx, lib('thud'), 22.0, -12)                                  # boulder lands
put(sfx, lib('whoosh'), 22.9, -16); put(sfx, fizz(1.1), 23.34, -16, 0.2, fo=0.3); put(sfx, lib('braam'), 23.34, -10, dur=0.9, fo=0.4)
# CRATES 24.45-27.2: crates thump on the pile, counter
put(sfx, lib('ocean_bed'), 24.45, -26, dur=8.5, fi=0.2, fo=0.3)
for k in range(8): put(sfx, lib('thud'), 24.5 + k * 0.14, -14 - k * 0.5, rng.uniform(-0.5, 0.5)); put(sfx, lib('tick'), 24.52 + k * 0.14, -20)
put(sfx, lib('ding'), 25.62, -12); put(sfx, lib('thud'), F15(24.45, 34), -12)
# WARN 27.2-32.9: murmur, card at 30.0 check / X
put(sfx, murmur(5.7), 27.2, -26, fi=0.3, fo=0.4)
put(sfx, lib('whoosh2'), 29.95, -14); put(sfx, lib('ding'), 30.05, -10); put(sfx, buzzer(0.45), 31.32, -12); put(sfx, lib('stamp'), 31.32, -12)
put(sfx, lib('heartbeat'), 31.6, -16, dur=1.3, fo=0.3)
# PLUNGER 32.9-34.5 (30 fps): handle pushed f6-12, then near silence
put(sfx, ratchet(0.25), 33.10, -8); put(sfx, lib('clank'), 33.32, -10); put(sfx, fizz(0.5), 33.4, -30, fo=0.4)
# BLAST 34.5-38.6: flash f2 (34.63)
put(sfx, lib('explosion_big'), 34.62, 0); put(sfx, lib('boom'), 34.62, -2); put(sfx, lib('sub_drop'), 34.62, -2)
put(sfx, lib('pressure_rumble'), 34.7, -10, dur=3.6, fo=1.2); put(sfx, lib('whoosh'), 35.3, -12, 0.3)
for k in range(5): put(sfx, scream(rng.uniform(0.6, 1.0)), 35.0 + k * 0.35, -22, rng.uniform(-0.7, 0.7))
put(sfx, lib('whoosh2'), 37.5, -10, -0.2); put(sfx, lib('whoosh'), 37.7, -12, 0.3, rate=0.8)        # "came down"
for k in range(10): put(sfx, splat(), 37.9 + k * 0.08 + rng.uniform(0, 0.05), -14, rng.uniform(-0.7, 0.7))
# RAIN 38.6-42.0: chunks rain on the lot, red car crushed at f20 (39.93)
for k in range(26): put(sfx, splat(), 38.62 + k * 0.12 + rng.uniform(0, 0.06), -12 - rng.uniform(0, 8), rng.uniform(-0.8, 0.8))
put(sfx, lib('crunch'), 39.93, -4); put(sfx, lib('hit'), 39.93, -6); put(sfx, glass_shatter(0.8), 39.95, -9, 0.3)
for k in range(3): put(sfx, scream(rng.uniform(0.7, 1.1)), 38.8 + k * 0.6, -18, rng.uniform(-0.6, 0.6))
put(sfx, lib('alarm_beep'), 40.1, -24, 0.4, dur=1.8, fo=0.4); put(sfx, lib('stamp'), 40.26, -14)
# AFTER 42.0-47.0: smoke, surf, gulls flee at about 45
put(sfx, lib('ocean_bed'), 42.0, -20, dur=13.5, fi=0.3, fo=1.0); put(sfx, lib('wind_bed'), 42.0, -30, dur=5.0, fi=0.3, fo=0.4)
put(sfx, lib('fire_bed'), 42.0, -32, dur=4.0, fo=1.0)
for k in range(10): put(sfx, flap(), 44.95 + k * 0.07, -18 - k * 0.4, rng.uniform(-0.7, 0.7))
for k in range(5): put(sfx, gull(), 45.0 + k * 0.25, -16 - k, rng.uniform(-0.7, 0.7))
# END 47.0-55.5
put(sfx, lib('whoosh2'), 47.0, -14); put(sfx, lib('tick'), 48.96, -18)
put(sfx, lib('whoosh'), 51.45, -12); put(sfx, lib('paper'), 51.55, -10); put(sfx, lib('stamp'), 51.62, -12)
put(sfx, lib('marker'), 53.85, -14); put(sfx, register(), 53.95, -8)

# ---------------- music: original 70s-style funk (synth bass, clav stabs, drums) ----------------
NOTE = lambda n: 261.63 * 2 ** (n / 12)


def kick():
    t = T(0.3); f = 110 * np.exp(-t * 18) + 45; x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9); return x


def snare():
    t = T(0.22); return (band(rng.standard_normal(len(t)), 1200, 8000) * 0.8 + np.sin(2 * np.pi * 190 * t) * 0.5) * np.exp(-t * 20)


def hat():
    t = T(0.06); return band(rng.standard_normal(len(t)), 7000, 14000) * np.exp(-t * 80)


def bassn(f, d):
    t = T(d); x = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t) + 0.15 * np.sign(np.sin(2 * np.pi * f * t))
    return x * env(len(t), 0.005, 0.04) * np.exp(-t * 3)


def clav(freqs, d=0.16):
    t = T(d); x = sum(np.sign(np.sin(2 * np.pi * f * t)) * 0.4 + np.sin(4 * np.pi * f * t) * 0.3 for f in freqs)
    return band(x, 300, 4000) * np.exp(-t * 18) * env(len(t), 0.002, 0.03)


BPM = 104; B16 = 60 / BPM / 4
BASS = [0, None, None, 0, None, None, 3, None, 5, None, 0, None, 7, 5, 3, None]      # original 1-bar riff (E minor feel)
def funk(t0, t1, vol=0.0, drums=True, bass=True, stabs=True, root=-20):
    k = 0; t = t0
    while t < t1 - 0.02:
        s = k % 16
        if drums:
            if s in (0, 10): put(mus, kick(), t, vol - 2)
            if s in (4, 12): put(mus, snare(), t, vol - 6)
            put(mus, hat(), t, vol - (12 if s % 2 else 8), 0.3)
        if bass and BASS[s] is not None: put(mus, bassn(NOTE(root + BASS[s]), B16 * 1.8), t, vol - 3)
        if stabs and s in (2, 7, 11, 14): put(mus, clav([NOTE(root + 24), NOTE(root + 27), NOTE(root + 31)]), t, vol - 9, (-0.3, 0.3)[s % 2])
        t += B16; k += 1


funk(0.0, 0.40, -2, stabs=False)                                         # beat starts, cut dead by the impact
funk(3.6, 7.0, -6, drums=False, stabs=False)                             # suspicious bass only in the lot
funk(7.8, 19.5, 0)                                                       # the story groove
funk(19.5, 24.45, -2, drums=False)                                       # card: bass + stabs
funk(24.45, 32.9, 0, root=-18)                                           # tension up a tone
put(mus, lib('drone'), 31.3, -14, dur=1.6, fi=0.6, fo=0.1)               # music stops at the plunger (32.9-34.6 silence)
funk(38.6, 42.0, -4, stabs=False, root=-18)
funk(47.0, 55.0, 0)                                                      # the groove returns for the twist
put(mus, clav([NOTE(4), NOTE(7), NOTE(11)], 0.6), 54.9, -4)              # final stab

# ---------------- mix ----------------
vo = load(f'{R}/vo/vo.mp3'); voice = np.zeros((N, 2)); voice[:min(N, len(vo))] = vo[:N]
venv = np.convolve(np.abs(voice[:, 0]), np.ones(int(0.12 * SR)) / int(0.12 * SR), 'same'); venv = venv / (venv.max() + 1e-9)
duck = 1 - 0.75 * np.clip(venv * 6, 0, 1)
mus_n = mus / (np.abs(mus).max() + 1e-9); sfx_n = sfx / (np.abs(sfx).max() + 1e-9)
vpk = np.abs(voice).max()
mix = voice / vpk * 0.9 + sfx_n * 0.6 * (1 - 0.45 * np.clip(venv * 6, 0, 1))[:, None] + mus_n * db(-20) * duck[:, None]
fade = np.ones(N); i0 = int(55.0 * SR); fade[i0:] = np.linspace(1, 0, N - i0); mix *= fade[:, None]
sf.write(f'{R}/audio/mix_raw.wav', (mix / np.abs(mix).max() * 0.9).astype(np.float32), SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{R}/audio/mix_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', str(SR), f'{R}/audio/mix.wav'], check=True)
os.remove(f'{R}/audio/_tmp.wav'); print('ok audio/mix.wav')
