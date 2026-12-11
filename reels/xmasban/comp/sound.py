"""America Once Banned Christmas - sound: VO + synced SFX (cue sheet in production_plan.md) + original synthesised festive
music, ducked under the voice, loudnorm -14 LUFS / TP -1.5.   usage: python3 comp/sound.py  -> audio/mix.wav
SFX library: 3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx (own work). Shot times = comp/edit.py SHOTS."""
import os, subprocess, math, numpy as np, soundfile as sf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); LIB = os.path.join(R, '../../3D_DOCUMENTARY_STUDIO/AUDIO_LIBRARY/sfx')
SR = 48000; DUR = float(os.environ.get('DUR', 55.6)); N = int(DUR * SR); rng = np.random.default_rng(1659)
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


def snow_step(hard=1.0):
    t = T(0.22); x = band(rng.standard_normal(len(t)), 400, 4000) * np.exp(-t * 22) * (0.6 + 0.4 * np.sin(np.pi * t / 0.22))
    x += band(rng.standard_normal(len(t)), 60, 250) * np.exp(-t * 40) * 0.6 * hard
    return x / np.abs(x).max()


def boot_wood():
    t = T(0.18); x = band(rng.standard_normal(len(t)), 80, 600) * np.exp(-t * 45) + band(rng.standard_normal(len(t)), 1500, 5000) * np.exp(-t * 90) * 0.35
    return x / np.abs(x).max()


def knock():
    t = T(0.2); x = band(rng.standard_normal(len(t)), 150, 1400) * np.exp(-t * 60) + np.sin(2 * np.pi * 180 * t) * np.exp(-t * 40) * 0.6
    return x / np.abs(x).max()


def rustle(d):
    t = T(d); x = band(rng.standard_normal(len(t)), 2000, 9000) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 3.1 * t))) * np.sin(np.pi * t / d)
    return x / np.abs(x).max()


def murmur(d):
    t = T(d); x = band(rng.standard_normal(len(t)), 250, 1600) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.4 * t + 2 * np.sin(1.3 * t)))
    return x / np.abs(x).max()


def laugh(d=0.9):
    """synthetic hearty 'ha-ha-ha': formant-ish bursts"""
    t = T(d); x = np.zeros(len(t)); f0 = rng.uniform(120, 170)
    for k in range(int(d / 0.16)):
        i = int(k * 0.16 * SR); L = int(0.11 * SR)
        if i + L >= len(t): break
        tt = np.arange(L) / SR; g = np.sin(2 * np.pi * f0 * (1 - 0.1 * k / 6) * tt)
        burst = band(g + 0.3 * rng.standard_normal(L), 300, 2500) * np.sin(np.pi * tt / tt[-1])
        x[i:i + L] += burst * (1 - k * 0.1)
    return x / (np.abs(x).max() + 1e-9)


def chalk(d):
    t = T(d); x = band(rng.standard_normal(len(t)), 2500, 7000) * (np.abs(np.sin(2 * np.pi * 1.45 * t)) > 0.4)
    return x / (np.abs(x).max() + 1e-9)


def crackle(d):
    t = T(d); x = band(rng.standard_normal(len(t)), 100, 900) * 0.15
    for k in range(int(d * 14)):
        i = rng.integers(0, len(t) - 600); x[i:i + 600] += band(rng.standard_normal(600), 1000, 8000) * np.exp(-np.arange(600) / 80) * rng.uniform(0.2, 1)
    return x / np.abs(x).max()


# ---------------- SFX cue sheet ----------------
F30 = lambda f: f / 30.0
# HOOK 0-3.0 (room.py, 30 fps)
put(sfx, lib('room_bed'), 0.0, -30, dur=3.0, fo=0.2); put(sfx, crackle(3.0), 0.0, -30, 0.5)
put(sfx, clink(2600), F30(15), -16, -0.2); put(sfx, clink(2200), F30(16), -18, 0.1); put(sfx, clink(3000), F30(17), -20, 0.0)   # the toast
put(sfx, lib('boom'), F30(27), -9); put(sfx, lib('hit'), F30(27), -5, 0.2); put(sfx, lib('creak'), F30(28), -14, 0.3)     # DOOR BURSTS (0.9 s)
put(sfx, lib('whoosh'), F30(26), -10, 0.3); put(sfx, lib('wind_bed'), F30(27), -18, 0.3, dur=2.1, fi=0.05, fo=0.4)
for f in (31, 39, 47): put(sfx, boot_wood(), F30(f), -10, 0.35)                                                      # boots on the parquet
put(sfx, lib('whoosh2'), F30(48), -13, 0.4); put(sfx, rustle(0.9), F30(46), -16, 0.4)                                 # the shove
put(sfx, lib('creak'), F30(53), -12, 0.4); put(sfx, lib('whoosh'), F30(64), -10, 0.2)                                 # tree tips
put(sfx, lib('crunch'), F30(74), -3, 0.2); put(sfx, lib('hit'), F30(74), -4); put(sfx, lib('sub_drop'), F30(74), -7)  # CRASH on "shillings"
put(sfx, glass_shatter(0.9), F30(74), -5, 0.2); put(sfx, rustle(0.5), F30(74), -12, 0.2)
for k in range(9): put(sfx, clink(rng.uniform(3000, 5200)), F30(76) + k * 0.06 + rng.uniform(0, 0.05), -20 - k, rng.uniform(-0.6, 0.7))  # bounces
# NOTICE 3.0-7.5: slam (notice f8 = 3.27), BANNED stamp, 1659
put(sfx, lib('hit'), 3.27, -4); put(sfx, lib('thud'), 3.27, -8); put(sfx, lib('paper'), 3.2, -12)
for k in range(5): put(sfx, clink(rng.uniform(1500, 2600)), 3.29 + k * 0.035, -24)                                   # mugs and cookies rattle
put(sfx, lib('stamp'), 3.32, -6); put(sfx, lib('braam'), 3.34, -12, dur=0.7, fo=0.3)
put(sfx, lib('whoosh2'), 4.18, -18); put(sfx, lib('riser'), 6.4, -18, dur=1.15, fi=0.3, fo=0.05)
# WREATH 7.5-12.25 (village 15 fps): snow steps until f18, wreath pulled f36-46
put(sfx, lib('wind_bed'), 7.5, -24, dur=4.75, fi=0.15, fo=0.3)
for k in range(5): put(sfx, snow_step(), 7.5 + k * 0.36, -14 + k, -0.3 + 0.1 * k)
put(sfx, lib('bell'), 8.0, -30, 0.5, dur=1.8, fo=0.8)                                                                 # distant meeting-house bell
put(sfx, rustle(0.8), 7.5 + 36 / 15, -14, 0.1); put(sfx, lib('thud'), 7.5 + 40 / 15, -24)
put(sfx, lib('sub_drop'), 9.72, -18)                                                                                  # "and the people who banned it?"
# MAP 12.25-15.75
put(sfx, lib('whoosh2'), 12.28, -12); put(sfx, lib('whoosh'), 13.3, -20)
put(sfx, lib('marker'), 14.55, -14); put(sfx, lib('stamp'), 14.02, -12)
# PURITANS 15.75-21.9: four walkers on snow, wind; YOU'D THINK card, NOPE slam
put(sfx, lib('wind_bed'), 15.75, -26, dur=6.15, fi=0.2, fo=0.4)
for k in range(28): put(sfx, snow_step(0.7), 15.8 + k * 0.215 + rng.uniform(0, 0.04), -24, rng.uniform(-0.5, 0.5))
put(sfx, lib('hit'), 15.82, -16); put(sfx, lib('whoosh'), 17.5, -18)
put(sfx, lib('braam'), 17.64, -7, dur=0.6, fo=0.25); put(sfx, lib('sub_drop'), 17.64, -10); put(sfx, lib('glitch'), 17.6, -18)
# BIBLE 21.9-27.15
put(sfx, lib('paper'), 21.95, -10); put(sfx, lib('room_bed'), 21.9, -32, dur=5.2, fo=0.3)
put(sfx, lib('stamp'), 23.9, -7); put(sfx, lib('stamp'), 24.64, -7); put(sfx, lib('pop'), 26.12, -14)
# WASSAIL 27.15-33.65: rowdy crowd, tankard clinks, knocks on the door, door opens (f52 = 3.47 s)
put(sfx, murmur(6.5), 27.15, -20, 0.0, fi=0.1, fo=0.4)
for k, t0 in enumerate((27.4, 28.9, 30.9, 32.3)): put(sfx, laugh(rng.uniform(0.6, 1.0)), t0, -20, rng.uniform(-0.6, 0.6), rate=rng.uniform(0.9, 1.1))
for t0 in (27.6, 29.2, 31.3, 32.7): put(sfx, clink(rng.uniform(1100, 1500)), t0, -18, rng.uniform(-0.5, 0.5))         # pewter / wood tankards
for k in range(2, 10): put(sfx, knock(), 27.15 + k * math.pi / 9, -9, 0.3)                                            # knuckles meet the door
put(sfx, lib('creak'), 27.15 + 52 / 15, -10, 0.3)
put(sfx, lib('wind_bed'), 27.15, -30, dur=6.5, fo=0.3)
# RULE 33.65-39.0: stamps on the three crosses, coins drop and bounce
put(sfx, lib('whoosh2'), 33.68, -14)
for t0 in (34.98, 35.94, 36.68): put(sfx, lib('stamp'), t0, -7); put(sfx, lib('marker'), t0 - 0.1, -22)
put(sfx, lib('hit'), 37.4, -12)
for k in range(5):
    tl = 37.6 + k * 0.1 + 0.447
    put(sfx, coin_clink(), tl, -10, -0.5 + 0.25 * k); put(sfx, coin_clink(), tl + 0.12, -20, -0.5 + 0.25 * k, rate=1.06)
# COUNTER 39.0-41.0: one tick per year, 22 YEARS
yrs = [39.06 + 0.94 * (1 - (1 - (y / 22)) ** (1 / 3)) for y in range(1, 23)]
for t0 in yrs: put(sfx, lib('tick'), t0, -16)
put(sfx, lib('ding'), 39.98, -10); put(sfx, lib('whoosh'), 39.0, -18)
# SCHOOL 41.0-47.3: school bell, room tone, clock, chalk on the board
put(sfx, lib('bell'), 41.02, -14, -0.3, dur=1.6, fo=0.6)
put(sfx, lib('room_bed'), 41.0, -28, dur=6.3, fi=0.1, fo=0.3); put(sfx, lib('tick_bed'), 41.0, -30, dur=6.3, fi=0.3, fo=0.3)
put(sfx, chalk(5.8), 41.4, -26, 0.15)
put(sfx, lib('stamp'), 45.88, -10)
# PAPER 47.3-51.4
put(sfx, lib('whoosh2'), 47.3, -12); put(sfx, lib('paper'), 47.35, -9); put(sfx, lib('shutter'), 47.7, -18)
# END 51.4-55.6: warm room, fire, cheer
put(sfx, lib('room_bed'), 51.4, -30, dur=4.2, fi=0.2, fo=0.6); put(sfx, crackle(4.2), 51.4, -28, 0.5, fo=0.6)
put(sfx, lib('swell'), 51.2, -14, dur=2.5, fo=1.0)
for t0 in (51.6, 52.1): put(sfx, laugh(0.8), t0, -26, rng.uniform(-0.4, 0.4), rate=1.25)
put(sfx, clink(2500), 52.9, -20); put(sfx, clink(2900), 52.95, -22, 0.2)

# ---------------- music (original synthesis: bells, celesta-like melody, pizzicato, pads, sleigh shaker) ----------------
def tone(f, d, kind='bell'):
    t = T(d)
    if kind == 'bell': x = sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * dd) for m, a, dd in ((1, 1, 3), (2, 0.4, 5), (3.01, 0.25, 7), (4.2, 0.12, 9)))
    elif kind == 'pizz': x = (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 14)
    else: x = np.sin(2 * np.pi * f * t) * np.exp(-t * 2)
    return x * env(len(t), 0.004, 0.05)


def shaker(d, bpm):
    t = T(d); x = np.zeros(len(t)); step = 60 / bpm / 2
    for k in range(int(d / step)):
        i = int(k * step * SR); L = int(0.09 * SR)
        if i + L < len(t): x[i:i + L] += band(rng.standard_normal(L), 5000, 12000) * np.exp(-np.arange(L) / (0.02 * SR)) * (1.0 if k % 2 else 0.6)
    return x / (np.abs(x).max() + 1e-9)


def pad(freqs, d, a=1.0, r=1.5, bright=0.3):
    t = T(d); x = np.zeros(len(t))
    for f in freqs:
        for k, amp in ((1, 1.0), (2, bright), (3, bright * 0.4)):
            x += amp * np.sin(2 * np.pi * f * k * t + rng.uniform(0, 6)) * (1 + 0.003 * np.sin(2 * np.pi * 0.2 * t))
    return x / np.abs(x).max() * env(len(t), a, r)


NOTE = lambda n: 261.63 * 2 ** (n / 12)                        # semitones from middle C
def melody(t0, d, bpm, seq, kind, vol, oct_=12):
    beat = 60 / bpm; k = 0; t = t0
    while t < t0 + d - 0.05:
        n = seq[k % len(seq)]
        if n is not None: put(mus, tone(NOTE(n + oct_), beat * 1.6, kind), t, vol, (-0.3, 0.3)[k % 2])
        t += beat / 2; k += 1


MOTIF = [4, 7, 9, 7, 4, None, 2, 4, 5, 4, 2, None, 0, 2, 4, 7]          # original 2-bar figure in C major
CURIOUS = [0, None, 3, None, 7, 5, 3, None, 2, None, 5, 3, 2, None, -1, None]   # playful minor pizzicato
# festive intro: cut dead by the door at 0.9 s
melody(0.0, 0.92, 132, MOTIF, 'bell', -8); put(mus, shaker(0.92, 132), 0.0, -14); put(mus, pad([NOTE(-12), NOTE(-5), NOTE(4)], 0.95, 0.02, 0.03), 0.0, -12)
put(sfx, lib('rewind'), 0.86, -16, dur=0.3, fo=0.1)                                                              # record-stop feel
# 3.0-21.9 curious pizzicato pulse (story of the ban)
melody(3.2, 18.6, 112, CURIOUS, 'pizz', -10, 0); put(mus, pad([NOTE(-24), NOTE(-17), NOTE(-9)], 18.7, 0.8, 1.0, 0.2), 3.2, -14)
# 21.9-33.65 rowdy, merry: bells + shaker, faster
melody(21.9, 11.7, 140, [0, 4, 7, 12, 7, 4, 5, 9, 12, 9, 5, 2, 7, 11, 14, 11], 'bell', -12); put(mus, shaker(11.7, 140), 21.9, -18, fi=0.3, fo=0.3)
put(mus, pad([NOTE(-24), NOTE(-12), NOTE(-5)], 11.75, 0.4, 0.6), 21.9, -16)
# 33.65-41 rule + counter: sparse ticking pizz
melody(33.65, 7.3, 112, [0, None, None, None, -5, None, None, None], 'pizz', -10, 0); put(mus, pad([NOTE(-21), NOTE(-14), NOTE(-9)], 7.4, 0.5, 0.6, 0.2), 33.65, -14)
# 41-51.4 warm, hopeful
put(mus, pad([NOTE(-24), NOTE(-17), NOTE(-8), NOTE(-5)], 10.4, 0.8, 0.8, 0.25), 41.0, -11)
melody(44.0, 7.3, 96, [7, None, 4, None, 5, None, 2, None, 4, None, 0, None, 2, 4, 7, None], 'bell', -14)
# 51.4-end festive reprise (mirrors the open)
melody(51.4, 4.0, 132, MOTIF, 'bell', -8); put(mus, shaker(4.0, 132), 51.4, -14, fo=0.6)
put(mus, pad([NOTE(-12), NOTE(-5), NOTE(4)], 4.2, 0.2, 1.4, 0.3), 51.4, -10)

# ---------------- mix ----------------
vo = load(f'{R}/vo/vo.mp3'); voice = np.zeros((N, 2)); voice[:min(N, len(vo))] = vo[:N]
venv = np.convolve(np.abs(voice[:, 0]), np.ones(int(0.12 * SR)) / int(0.12 * SR), 'same'); venv = venv / (venv.max() + 1e-9)
duck = 1 - 0.75 * np.clip(venv * 6, 0, 1)                                              # about -12 dB more under speech
mus_n = mus / (np.abs(mus).max() + 1e-9); sfx_n = sfx / (np.abs(sfx).max() + 1e-9)
vpk = np.abs(voice).max()
mix = voice / vpk * 0.9 + sfx_n * 0.55 * (1 - 0.45 * np.clip(venv * 6, 0, 1))[:, None] + mus_n * db(-21) * duck[:, None]
sf.write(f'{R}/audio/mix_raw.wav', (mix / np.abs(mix).max() * 0.9).astype(np.float32), SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{R}/audio/mix_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=9', '-ar', str(SR), f'{R}/audio/mix.wav'], check=True)
os.remove(f'{R}/audio/_tmp.wav'); print('ok audio/mix.wav')
