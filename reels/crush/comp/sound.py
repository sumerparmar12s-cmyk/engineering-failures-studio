"""Crash at Crush - sound: VO + synced SFX (cue sheet in production_plan.md) + original synthesised ragtime-style piano
music, ducked under the voice, loudnorm -14 LUFS / TP -1.5.   usage: python3 comp/sound.py  -> audio/mix.wav
SFX library: 3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx (own work). Shot times = comp/edit.py SHOTS."""
import os, subprocess, math, numpy as np, soundfile as sf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LIB = os.path.join(R, '../../3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx')
SR = 48000; DUR = float(os.environ.get('DUR', 62.0)); N = int(DUR * SR); rng = np.random.default_rng(1896)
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


def whistle(d=1.2, base=520):
    """steam whistle: three-chime chord with breathy noise, pitch sag at the end"""
    t = T(d); x = np.zeros(len(t))
    for r, a in ((1.0, 1.0), (1.26, 0.8), (1.5, 0.7)):
        f = base * r * (1 - 0.04 * np.clip((t - d + 0.25) / 0.25, 0, 1)); ph = 2 * np.pi * np.cumsum(f) / SR
        x += a * (np.sin(ph) + 0.3 * np.sin(2 * ph))
    x = x + band(rng.standard_normal(len(t)), 800, 6000) * 0.6
    return x * env(len(t), 0.06, 0.2) / np.abs(x).max()


def chuff(d=0.22):
    t = T(d); return band(rng.standard_normal(len(t)), 150, 3500) * np.exp(-t * 14) * env(len(t), 0.01, 0.05)


def chuffs(t0, t1, r0, r1, vol):
    t = t0
    while t < t1:
        u = (t - t0) / max(1e-3, t1 - t0); r = r0 + (r1 - r0) * u
        put(sfx, chuff(min(0.3, 0.9 / r)), t, vol + rng.uniform(-2, 0), rng.uniform(-0.3, 0.3)); t += 1.0 / r


def clank_iron(f0=None):
    f0 = f0 or rng.uniform(300, 900); t = T(0.6)
    x = sum(a * np.sin(2 * np.pi * f0 * m * t) * np.exp(-t * dd) for m, a, dd in ((1, 1, 8), (2.3, 0.6, 12), (3.7, 0.4, 16), (5.1, 0.2, 22)))
    x += band(rng.standard_normal(len(t)), 500, 6000) * np.exp(-t * 40) * 0.8
    return x / np.abs(x).max()


def cheer(d):
    """crowd cheering: many voices (band noise with formant-ish wobble) + swells"""
    t = T(d); x = np.zeros(len(t))
    for k in range(6):
        lo, hi = rng.uniform(300, 700), rng.uniform(1500, 3500)
        x += band(rng.standard_normal(len(t)), lo, hi) * (0.5 + 0.5 * np.sin(2 * np.pi * rng.uniform(0.3, 1.2) * t + rng.uniform(0, 6)))
    return x / np.abs(x).max()


# ---------------- SFX cue sheet (shot times = comp/edit.py SHOTS) ----------------
IMP1 = 3 / 30.0; IMP2 = 41.34 + 10 / 30.0
# SMASH 0-3.8: whistles + rumble, impact, boilers burst, iron rain, ticket at 2.46
put(sfx, lib('train_rumble'), 0.0, -10, dur=IMP1 + 0.05, fo=0.03); put(sfx, whistle(0.3, 560), 0.0, -12, -0.4); put(sfx, whistle(0.3, 470), 0.02, -12, 0.4)
put(sfx, lib('derail_crash'), IMP1, 0); put(sfx, lib('crunch'), IMP1, -3); put(sfx, lib('metal_tear'), IMP1, -5, dur=1.4, fo=0.5); put(sfx, lib('sub_drop'), IMP1, -2)
put(sfx, lib('explosion_big'), IMP1 + 0.1, -1); put(sfx, lib('boom'), IMP1 + 0.1, -3); put(sfx, lib('geyser'), IMP1 + 0.15, -10, dur=3.3, fo=1.0)
for k in range(22): put(sfx, clank_iron(), IMP1 + 0.5 + k * 0.1 + rng.uniform(0, 0.06), -14 - rng.uniform(0, 8), rng.uniform(-0.8, 0.8))
for k in range(8): put(sfx, lib('thud'), IMP1 + 0.9 + k * 0.2 + rng.uniform(0, 0.1), -14 - k, rng.uniform(-0.7, 0.7))
put(sfx, lib('whoosh'), 2.42, -12); put(sfx, lib('paper'), 2.5, -10); put(sfx, lib('stamp'), 2.72, -10)
# CROWD 3.8-8.68
put(sfx, cheer(4.4), 3.8, -14, fi=0.2, fo=0.6); put(sfx, murmur(4.9), 3.8, -22, fo=0.4)
for k in range(12): put(sfx, lib('tick'), 3.8 + k * 0.09, -18)
put(sfx, lib('ding'), 4.9, -12)
put(sfx, lib('braam'), 7.2, -10, dur=1.0, fo=0.4); put(sfx, lib('rewind'), 7.95, -8)
# MAP 8.68-11.0
put(sfx, lib('whoosh'), 8.7, -12); put(sfx, lib('stamp'), 9.14, -9); put(sfx, lib('pop'), 9.75, -10); put(sfx, lib('marker'), 9.8, -20)
# CRUSHMAN 11.0-14.44 / PLAN 14.44-19.22: prairie wind, idling engines (steam hiss), bell, arrows
put(sfx, lib('wind_bed'), 11.0, -28, dur=15.3, fi=0.4, fo=0.6); put(sfx, murmur(15.3), 11.0, -30, fi=0.5, fo=0.5)
put(sfx, lib('gas_hiss'), 11.0, -30, dur=8.2, fi=0.5, fo=0.5); put(sfx, lib('pop'), 11.85, -14)
put(sfx, lib('bell'), 15.68, -16, -0.4); put(sfx, lib('bell'), 15.95, -18, 0.4)
put(sfx, lib('whoosh2'), 17.12, -12); put(sfx, lib('thud'), 17.5, -12)
# TOWN 19.22-26.26
put(sfx, cheer(7.0), 19.22, -28, fi=0.6, fo=0.6)
put(sfx, lib('splash'), 21.7, -20); put(sfx, clink(2600), 22.3, -18); put(sfx, clink(3100), 22.4, -20, 0.3)
put(sfx, lib('creak'), 23.56, -14); put(sfx, lib('clank'), 23.8, -16)
put(sfx, lib('whoosh'), 24.78, -14); put(sfx, lib('stamp'), 25.0, -10)
# THINK 26.26-29.5
put(sfx, lib('whoosh2'), 26.28, -12); put(sfx, lib('marker'), 27.5, -18)
put(sfx, buzzer(), 28.98, -10); put(sfx, lib('stamp'), 29.0, -10)
# WARN 29.5-32.62
put(sfx, lib('gas_hiss'), 29.5, -26, dur=3.1, fi=0.3, fo=0.3); put(sfx, lib('heartbeat'), 31.3, -14, dur=1.3, fo=0.3); put(sfx, lib('stamp'), 31.36, -14)
# WAVE 32.62-35.0
put(sfx, lib('clock'), 32.62, -16, dur=1.2, fo=0.3); put(sfx, lib('bell'), 32.7, -14)
put(sfx, cheer(2.4), 33.7, -10, fi=0.2, fo=0.4)
# JUMP 35.0-37.6: throttle opens, chuffing starts, whistle, the engineer lands ~37.05
put(sfx, lib('gas_hiss'), 35.2, -12, dur=1.0, fo=0.4); put(sfx, whistle(0.9, 520), 35.3, -12, -0.3)
chuffs(35.4, 37.6, 2.0, 5.0, -10); put(sfx, lib('thud'), 37.05, -10, -0.2)
# CHARGE 37.6-41.34
put(sfx, lib('train_rumble'), 37.6, -6, dur=3.8, fi=0.2); chuffs(37.6, 41.34, 7, 9, -12)
for k in range(14): put(sfx, lib('tick'), 37.8 + k * 0.1, -18)
put(sfx, whistle(1.0, 560), 38.0, -10, -0.5); put(sfx, whistle(1.0, 470), 39.5, -10, 0.5)
put(sfx, lib('riser'), 40.2, -12, dur=1.14, fi=0.3)
# BOOM 41.34-43.18
put(sfx, lib('derail_crash'), IMP2, 0); put(sfx, lib('sub_drop'), IMP2, -1); put(sfx, lib('crunch'), IMP2, -4)
put(sfx, lib('explosion_big'), IMP2 + 0.1, 0); put(sfx, lib('boom'), IMP2 + 0.1, -2); put(sfx, lib('pressure_rumble'), IMP2 + 0.2, -8, dur=5.0, fo=1.5)
put(sfx, lib('geyser'), IMP2 + 0.2, -12, dur=6.0, fo=2.0)
for k in range(5): put(sfx, scream(rng.uniform(0.6, 1.0)), 42.0 + k * 0.3, -20, rng.uniform(-0.7, 0.7))
# RAIN 43.18-48.38: iron + wood landing; half wheel f62 (47.31)
for k in range(40): put(sfx, clank_iron() if k % 2 else lib('thud'), 43.25 + k * 0.12 + rng.uniform(0, 0.08), -12 - rng.uniform(0, 9), rng.uniform(-0.8, 0.8))
for k in range(4): put(sfx, scream(rng.uniform(0.7, 1.1)), 43.4 + k * 0.7, -18, rng.uniform(-0.6, 0.6))
put(sfx, lib('whoosh'), 46.9, -10, 0.2); put(sfx, lib('crunch'), 47.31, -3); put(sfx, lib('hit'), 47.31, -4); put(sfx, lib('sub_drop'), 47.31, -6)
put(sfx, lib('pop'), 46.0, -14); put(sfx, lib('pop'), 47.35, -14)
# PHOTO 48.38-52.72: quiet, steam hiss; bolt whizz + hit on the camera at f32 (50.51)
put(sfx, lib('geyser'), 48.38, -28, dur=4.3, fi=0.3, fo=0.5); put(sfx, lib('drone'), 48.38, -22, dur=4.3, fi=0.5, fo=0.5)
put(sfx, lib('whoosh'), 50.25, -14, 0.4, rate=1.6); put(sfx, lib('snap'), 50.51, -8); put(sfx, clank_iron(1200), 50.51, -10); put(sfx, glass_shatter(0.5), 50.52, -14)
put(sfx, lib('thud'), 50.9, -14)
# END 52.72-62.0
put(sfx, lib('wind_bed'), 52.72, -26, dur=9.0, fi=0.4, fo=1.0); put(sfx, lib('gas_hiss'), 52.72, -32, dur=4.0, fo=1.0)
put(sfx, lib('whoosh'), 53.3, -12); put(sfx, lib('paper'), 53.4, -10); put(sfx, lib('stamp'), 53.55, -8); put(sfx, buzzer(0.35), 53.6, -16)
put(sfx, lib('whoosh'), 54.8, -12); put(sfx, lib('paper'), 54.9, -10); put(sfx, lib('stamp'), 55.05, -8); put(sfx, lib('ding'), 55.1, -12)
for t0 in (57.3, 57.75, 58.2): put(sfx, lib('whoosh2'), t0, -14); put(sfx, lib('paper'), t0 + 0.12, -12)
put(sfx, lib('whoosh'), 59.5, -12); put(sfx, lib('paper'), 59.62, -10); put(sfx, lib('stamp'), 60.85, -6); put(sfx, register(), 60.95, -8)

# ---------------- music: original ragtime-style piano (oom-pah left hand, syncopated right hand) ----------------
NOTE = lambda n: 261.63 * 2 ** (n / 12)


def piano(f, d=0.5, vel=1.0):
    t = T(d); x = sum(a * np.sin(2 * np.pi * f * m * t * (1 + 0.0004 * m * m)) * np.exp(-t * (3 + 2.5 * m)) for m, a in ((1, 1), (2, 0.5), (3, 0.28), (4, 0.15), (5, 0.08)))
    return x * env(len(t), 0.003, 0.06) * vel


BPM = 108; B8 = 60 / BPM / 2
# original progression (C major): I  I  IV  IV  I  V7  I  V7  (2 beats per chord)
PROG = [(0, (0, 4, 7)), (0, (0, 4, 7)), (5, (5, 9, 12)), (5, (5, 9, 12)), (0, (0, 4, 7)), (7, (7, 11, 14, 17)), (0, (0, 4, 7)), (7, (7, 11, 14, 17))]
MEL = [12, None, 16, 19, None, 16, 21, 19, 17, None, 21, 24, None, 21, 17, 16, 12, None, 16, 19, 23, None, 19, 17, 16, None, 14, 12, None, 11, 14, None]
def rag(t0, t1, vol=0.0, key=0, mel=True, minor=False):
    k = 0; t = t0
    while t < t1 - 0.02:
        bar = (k // 4) % 8; beat = k % 4; root, ch = PROG[bar]
        sh = (-1 if minor else 0)
        if beat % 2 == 0: put(mus, piano(NOTE(key + root - 24), 0.45, 0.9), t, vol - 2)               # oom
        else: [put(mus, piano(NOTE(key + n - 12 + (sh if n % 12 == 4 else 0)), 0.3, 0.55), t, vol - 6) for n in ch[:3]]   # pah
        if mel:
            for h in (0, 1):
                m = MEL[(k * 2 + h) % len(MEL)]
                if m is not None: put(mus, piano(NOTE(key + m + (sh if m % 12 == 4 else 0)), 0.35, 0.7), t + h * B8, vol - 4, 0.2)
        t += 2 * B8; k += 1


rag(0.0, IMP1, -2)                                                       # a jaunty tune, cut dead by the impact
rag(3.8, 7.9, -2)                                                        # crowd: festive
rag(8.68, 26.26, 0)                                                      # the story
rag(26.26, 29.5, -4, mel=False)                                          # card: left hand only
rag(29.5, 32.62, -2, minor=True, mel=False, key=-3)                      # warning: minor
rag(32.62, 37.6, 0, key=2)                                               # the start, a tone up
put(mus, lib('drone'), 37.6, -12, dur=3.8, fi=0.5, fo=0.2)               # music drops out before the impact
rag(52.72, 61.2, -2)                                                     # the twist
put(mus, piano(NOTE(-12), 1.6), 61.25, 0); [put(mus, piano(NOTE(n), 1.6), 61.25, -3) for n in (0, 4, 7, 12)]

# ---------------- mix ----------------
vo = load(f'{R}/vo/vo.mp3'); voice = np.zeros((N, 2)); voice[:min(N, len(vo))] = vo[:N]
venv = np.convolve(np.abs(voice[:, 0]), np.ones(int(0.12 * SR)) / int(0.12 * SR), 'same'); venv = venv / (venv.max() + 1e-9)
duck = 1 - 0.75 * np.clip(venv * 6, 0, 1)
mus_n = mus / (np.abs(mus).max() + 1e-9); sfx_n = sfx / (np.abs(sfx).max() + 1e-9)
vpk = np.abs(voice).max()
mix = voice / vpk * 0.9 + sfx_n * 0.6 * (1 - 0.45 * np.clip(venv * 6, 0, 1))[:, None] + mus_n * db(-21) * duck[:, None]
fade = np.ones(N); i0 = int(61.5 * SR); fade[i0:] = np.linspace(1, 0, N - i0); mix *= fade[:, None]
sf.write(f'{R}/audio/mix_raw.wav', (mix / np.abs(mix).max() * 0.9).astype(np.float32), SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{R}/audio/mix_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', str(SR), f'{R}/audio/mix.wav'], check=True)
os.remove(f'{R}/audio/_tmp.wav'); print('ok audio/mix.wav')
