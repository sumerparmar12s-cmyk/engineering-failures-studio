import numpy as np, sys, wave
from scipy import signal
SR = 44100
DUR = 16.5
N = int(SR * DUR)
rng = np.random.default_rng(7)
L = np.zeros(N); R = np.zeros(N)
FX = np.zeros((2, N))   # sfx bus (gets small room reverb)
MU = np.zeros((2, N))   # music bus (bigger reverb)

def tt(d): return np.arange(int(SR * d)) / SR
def env_ad(d, a=0.005, decay=None, curve=4.0):
    t = tt(d); e = np.minimum(1, t / max(a, 1e-4))
    e *= np.exp(-curve * t / d) if decay is None else np.exp(-t / decay)
    return e
def put(bus, t0, x, gain=1.0, pan=0.0):
    i = int(t0 * SR)
    if i >= N: return
    x = x[:N - i] * gain
    lg = np.sqrt(0.5 * (1 - pan)); rg = np.sqrt(0.5 * (1 + pan))
    bus[0, i:i + len(x)] += x * lg * 1.414
    bus[1, i:i + len(x)] += x * rg * 1.414
def bp(x, lo, hi, order=2):
    b, a = signal.butter(order, [lo / (SR / 2), min(hi / (SR / 2), 0.99)], 'band'); return signal.lfilter(b, a, x)
def lp(x, f, order=2):
    b, a = signal.butter(order, min(f / (SR / 2), 0.99), 'low'); return signal.lfilter(b, a, x)
def hp(x, f, order=2):
    b, a = signal.butter(order, f / (SR / 2), 'high'); return signal.lfilter(b, a, x)
def noise(d): return rng.standard_normal(int(SR * d))
def sweep_phase(f0, f1, d, curve='exp'):
    t = tt(d)
    f = f0 * (f1 / f0) ** (t / d) if curve == 'exp' else f0 + (f1 - f0) * t / d
    return 2 * np.pi * np.cumsum(f) / SR, f
def norm(x): return x / (np.max(np.abs(x)) + 1e-9)
def mtof(m): return 440 * 2 ** ((m - 69) / 12)

# ------------------------------------------------ instruments
def pluck(freq, d=0.5, bright=0.5):
    n = int(SR * d); p = max(2, int(SR / freq))
    buf = rng.uniform(-1, 1, p); buf = lp(buf, 1500 + 6000 * bright, 1)
    out = np.zeros(n); idx = 0
    b = buf.copy()
    for i in range(n):
        out[i] = b[idx]
        nxt = (idx + 1) % p
        b[idx] = 0.996 * 0.5 * (b[idx] + b[nxt])
        idx = nxt
    out *= env_ad(d, 0.002, curve=3.0)
    return norm(out)

def pizz(freq, d=0.35):
    x = pluck(freq, d, 0.35)
    body = bp(x, 150, 2500)
    return norm(body) * env_ad(d, 0.003, curve=6)

def saw(freq, d, vib=0.0, vibf=5.5):
    t = tt(d)
    f = freq * (1 + vib * np.sin(2 * np.pi * vibf * t))
    ph = np.cumsum(f) / SR
    return 2 * (ph % 1.0) - 1

def brass(freqs, d, cutoff=1800, att=0.02, rel=0.4, vib=0.0):
    x = sum(saw(f * (1 + 0.003 * k), d, vib) for f in freqs for k in (-1, 1))
    t = tt(d)
    env = np.minimum(1, t / att) * np.where(t > d - rel, np.clip((d - t) / rel, 0, 1), 1)
    # filter sweep "brassy"
    y = np.zeros_like(x)
    seg = 512
    for i in range(0, len(x), seg):
        k = i / len(x)
        fc = cutoff * (0.5 + 1.2 * np.exp(-6 * k))
        b, a = signal.butter(2, min(fc / (SR / 2), 0.99), 'low')
        y[i:i + seg] = signal.lfilter(b, a, x[i:i + seg])
    return norm(y * env) * env

def timpani(freq=55, d=1.2):
    t = tt(d)
    x = np.sin(2 * np.pi * freq * t * (1 + 0.15 * np.exp(-t * 20))) * np.exp(-t * 3.2)
    x += 0.4 * np.sin(2 * np.pi * freq * 1.5 * t) * np.exp(-t * 5)
    x += 0.3 * lp(noise(d), 600) * np.exp(-t * 25)
    return norm(x)

def kick(d=0.5, f0=140, f1=38):
    ph, _ = sweep_phase(f0, f1, d)
    t = tt(d)
    return np.sin(ph) * np.exp(-t * 7) + 0.4 * lp(noise(d), 3000) * np.exp(-t * 60)

def click(d=0.012, f=4000, q=1.0):
    x = bp(noise(d), f * 0.7, f * 1.4) * env_ad(d, 0.0005, curve=8)
    return norm(x)

def whoosh(d, f0=300, f1=3000, shape='bell'):
    x = noise(d); y = np.zeros_like(x); seg = 256
    for i in range(0, len(x), seg):
        k = i / len(x)
        fc = f0 * (f1 / f0) ** k
        b, a = signal.butter(2, [max(30, fc * 0.6) / (SR / 2), min(fc * 1.6, SR / 2 * 0.95) / (SR / 2)], 'band')
        y[i:i + seg] = signal.lfilter(b, a, x[i:i + seg])
    t = tt(d)
    e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.5 if shape == 'bell' else (t / d) ** 2
    return norm(y * e) * e

def bell(freq, d=1.2):
    t = tt(d)
    parts = [(1, 1, 1.6), (2.76, 0.5, 2.5), (5.4, 0.25, 4), (8.93, 0.12, 6)]
    x = sum(a * np.sin(2 * np.pi * freq * r * t) * np.exp(-t * dc) for r, a, dc in parts)
    return norm(x) * np.minimum(1, t / 0.002)

def slide_whistle(f0, f1, d, vib=0.0):
    t = tt(d)
    f = f0 * (f1 / f0) ** (t / d) * (1 + vib * np.sin(2 * np.pi * 6 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.08 * np.sin(2 * ph) + 0.01 * noise(d)
    e = np.minimum(1, t / 0.04) * np.minimum(1, (d - t) / 0.06)
    return x * e

def creak(d=0.8):
    # stick-slip impulse train through wood resonances
    n = int(SR * d); out = np.zeros(n)
    t = 0.0; i = 0
    while True:
        k = t / d
        rate = 35 + 90 * np.sin(np.pi * k) ** 0.7 + 25 * np.sin(k * 23)
        t += 1 / rate * (1 + 0.15 * rng.standard_normal())
        i = int(t * SR)
        if i >= n - 1: break
        out[i] += (0.6 + 0.4 * rng.random()) * np.sin(np.pi * k) ** 0.4
    y = 0
    for f, q, g in [(420, 18, 1.0), (980, 22, 0.8), (1650, 25, 0.5), (2700, 30, 0.3)]:
        b, a = signal.iirpeak(f / (SR / 2), q); y = y + g * signal.lfilter(b, a, out)
    return norm(y)

def footstep(soft=True, d=0.18):
    t = tt(d)
    x = lp(noise(d), 900 if soft else 1800) * np.exp(-t * 40)
    x += (0.8 if soft else 1.6) * np.sin(2 * np.pi * 90 * t) * np.exp(-t * 30)
    return norm(x)

def clap():
    d = 0.15; t = tt(d)
    return norm(bp(noise(d), 800, 3500) * np.exp(-t * 45))

def pop():
    d = 0.08; ph, _ = sweep_phase(300, 1400, d); t = tt(d)
    return np.sin(ph) * np.exp(-t * 50)

def gulp():
    d = 0.32; ph, f = sweep_phase(520, 160, d); t = tt(d)
    x = np.sin(ph) * np.sin(np.pi * t / d) ** 0.5
    x = bp(x, 120, 1400)
    return norm(x)

def phone_tap():
    d = 0.03; t = tt(d)
    return norm(bp(noise(d), 2000, 7000) * np.exp(-t * 300)) * 0.7 + 0.3 * np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 200)

def record_scratch(d=0.45):
    t = tt(d)
    f = 600 + 900 * np.sin(2 * np.pi * 5 * t) * np.exp(-t * 2)
    x = noise(d); y = np.zeros_like(x); seg = 128
    for i in range(0, len(x), seg):
        fc = abs(f[min(i, len(f) - 1)]) + 200
        b, a = signal.butter(2, [fc * 0.7 / (SR / 2), fc * 2 / (SR / 2)], 'band')
        y[i:i + seg] = signal.lfilter(b, a, x[i:i + seg])
    return norm(y) * np.exp(-t * 3) * np.minimum(1, t / 0.005)

def clatter():
    d = 0.9; out = np.zeros(int(SR * d))
    for k, tb in enumerate([0.0, 0.11, 0.19, 0.26, 0.33, 0.38]):
        seg = int(SR * 0.12); t = tt(0.12)
        hit = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * 40) for f in (1250, 2840, 4100, 6200)) * 0.3
        hit += bp(noise(0.12), 2000, 9000) * np.exp(-t * 80)
        hit += 0.6 * np.sin(2 * np.pi * 180 * t) * np.exp(-t * 50)
        i = int(tb * SR)
        out[i:i + seg] += hit[:len(out) - i] * (0.9 ** k) * (1.0 if k == 0 else 0.6)
    return norm(out)

def hiss(d):
    t = tt(d)
    x = hp(noise(d), 3500) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.7 * t))
    return norm(x) * np.minimum(1, t / 0.2)

def tweet(d=0.12, f0=3200, f1=4200):
    ph, _ = sweep_phase(f0, f1, d); t = tt(d)
    return np.sin(ph) * np.sin(np.pi * t / d)

def snare(d=0.25):
    t = tt(d)
    return norm(bp(noise(d), 1500, 8000) * np.exp(-t * 18) + 0.5 * np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30))

def cymbal(d=1.2):
    t = tt(d)
    return norm(hp(noise(d), 6000) * np.exp(-t * 3.5))

def tape_stop(x, d):
    """pitch down to stop"""
    n = len(x); m = int(SR * d)
    t = np.arange(m) / SR
    speed = np.clip(1 - t / d, 0, 1) ** 1.2
    pos = np.cumsum(speed); pos = pos[pos < n - 1]
    return np.interp(pos, np.arange(n), x) * np.linspace(1, 0.2, len(pos))

# ------------------------------------------------ music: sneaky pizzicato
def sneaky(start, end, gain=1.0, pan_mel=0.25):
    bpm = 138; e8 = 60 / bpm / 2
    bass = [40, None, 43, None, 45, None, 46, 47, 40, None, 43, None, 45, None, 43, 42]
    mel = [None, 64, None, 67, 71, None, 70, None, None, 64, None, 67, 70, 69, 67, None]
    buf = np.zeros((2, int(SR * (end - start + 1.0))))
    t = 0.0; i = 0
    while start + t < end:
        b = bass[i % 16]; m = mel[i % 16]
        if b: put(buf, t, pizz(mtof(b), 0.3), 0.55, -0.15)
        if m: put(buf, t, pizz(mtof(m + (12 if (i // 16) % 2 else 0)), 0.25), 0.28, pan_mel)
        # brush shaker on offbeats
        if i % 2 == 1: put(buf, t, bp(noise(0.05), 5000, 12000) * env_ad(0.05, 0.002, curve=10), 0.05, 0.4)
        if i % 4 == 0: put(buf, t, footstep(True, 0.12), 0.12, 0)
        t += e8; i += 1
    return buf

def place_music(buf, t0, gain, cut=None, tapestop=None):
    if cut is not None:
        n = int((cut - t0) * SR)
        if tapestop:
            tail = np.stack([tape_stop(buf[c, n - int(SR * 0.1):], tapestop) for c in range(2)])
            buf = np.concatenate([buf[:, :n - int(SR * 0.1)], tail], axis=1)
        else:
            buf = buf[:, :n].copy(); fade = int(SR * 0.02); buf[:, -fade:] *= np.linspace(1, 0, fade)
    i = int(t0 * SR); m = min(buf.shape[1], N - i)
    MU[:, i:i + m] += buf[:, :m] * gain

m1 = sneaky(0.35, 4.3)
place_music(m1, 0.35, 1.7, cut=4.05, tapestop=0.45)
m2 = sneaky(8.42, 9.4)
place_music(m2, 8.42, 1.4, cut=9.15)

# ------------------------------------------------ ambience
d = DUR
amb = lp(noise(d), 400) * 0.02
L += amb; R += lp(noise(d), 400) * 0.02
# crickets
for side, off, fr in [(-0.7, 0.0, 4300), (0.6, 0.37, 4700)]:
    t = tt(d)
    chirp_env = (np.sin(2 * np.pi * 28 * t) > 0.3).astype(float)
    gate = ((t + off) % 1.1 < 0.35).astype(float)
    x = np.sin(2 * np.pi * fr * t) * lp(chirp_env * gate, 300)
    x *= 0.012
    duck = np.ones(N)
    duck[int(12.6 * SR):] = 0.5
    put(FX, 0, x * duck, 1.0, side)
# clock ticks
for k in range(17):
    tk = 0.5 + k
    g = 0.11 if 10.4 < tk < 12.1 else 0.045
    put(FX, tk, click(0.01, 3500), g, 0.7)

# ------------------------------------------------ SFX timeline
# Scene 1
put(FX, 1.0, phone_tap(), 0.0)
for tp in np.arange(1.85, 4.35, 0.27) + rng.uniform(-0.04, 0.04, 10)[:len(np.arange(1.85, 4.35, 0.27))]:
    put(FX, tp, phone_tap(), 0.22, 0.35)
for tp in [2.3, 2.42, 2.54]:
    pass
# playful giggle trill (xylophone-ish)
for j, n_ in enumerate([76, 79, 76, 81, 79]):
    put(MU, 2.3 + j * 0.07, bell(mtof(n_ + 12), 0.4), 0.12, 0.3)
# Scene 2
put(FX, 3.98, click(0.02, 1500), 0.3, -0.6)                  # latch
put(FX, 4.0, creak(0.75), 0.55, -0.6)                        # door creak
put(FX, 4.44, whoosh(0.16, 400, 4000, 'rise'), 0.35, 0)      # snap zoom
put(FX, 4.5, brass([mtof(62), mtof(65), mtof(68)], 0.35, 2500, 0.005, 0.25), 0.4, 0)   # shock stab
put(FX, 4.5, kick(0.4), 0.45, 0)
put(FX, 4.5, cymbal(0.8), 0.08, 0.2)
put(FX, 4.76, click(0.015, 2500), 0.4, 0.3); put(FX, 4.80, click(0.012, 3200), 0.3, 0.3)   # lock click
put(FX, 4.76, whoosh(0.22, 200, 1500), 0.22, 0.2)            # hide phone
put(FX, 4.85, lp(noise(0.35), 2500) * env_ad(0.35, 0.03, curve=5), 0.12, 0.1)  # blanket rustle
# fake snore: cartoon slide whistle
for st in [5.2, 6.45]:
    put(FX, st, slide_whistle(700, 1300, 0.55), 0.12, 0.25)
    put(FX, st + 0.6, slide_whistle(1300, 650, 0.6, 0.01), 0.12, 0.25)
# Scene 3
put(FX, 6.15, pizz(mtof(72), 0.3), 0.3, -0.4); put(FX, 6.3, pizz(mtof(79), 0.3), 0.3, -0.4)   # "?"
put(FX, 6.88, whoosh(0.18, 300, 900), 0.12, -0.5)            # shrug
for k, ts in enumerate([7.35, 7.62, 7.88]):
    put(FX, ts, footstep(True), 0.28 * (0.85 ** k), -0.6 - 0.1 * k)
put(FX, 7.5, slide_whistle(1800, 2600, 0.18), 0.05, 0.1)       # eye open squeak
for ts in [7.78, 7.97, 8.08, 8.22]:
    put(FX, ts, whoosh(0.07, 1500, 5000), 0.06, 0)             # pupil darts
put(FX, 8.2, bell(mtof(96), 1.2), 0.2, 0.1)                  # glint ding
put(FX, 8.2, bell(mtof(103), 0.9), 0.1, 0.2)
put(FX, 8.36, bell(mtof(84), 0.4), 0.15, 0.3); put(FX, 8.44, bell(mtof(91), 0.5), 0.15, 0.3)  # unlock chime
for tp in np.arange(8.65, 9.1, 0.25):
    put(FX, tp, phone_tap(), 0.2, 0.35)
for j, n_ in enumerate([76, 79, 81]):
    put(MU, 8.75 + j * 0.07, bell(mtof(n_ + 12), 0.4), 0.1, 0.3)
# Scene 4
put(FX, 9.06, whoosh(0.22, 250, 3500), 0.45, -0.4)           # whip turn
put(FX, 9.14, record_scratch(0.45), 0.4, 0)
put(FX, 9.22, brass([mtof(50), mtof(57), mtof(62)], 0.3, 2000, 0.005, 0.2), 0.45)        # dun
put(FX, 9.22, timpani(73, 0.7), 0.5)
put(FX, 9.36, whoosh(0.08, 800, 6000, 'rise'), 0.25)
put(FX, 9.42, brass([mtof(50), mtof(57), mtof(62)], 0.3, 2000, 0.005, 0.2), 0.45)        # dun
put(FX, 9.42, timpani(73, 0.7), 0.5)
put(FX, 9.88, brass([mtof(49), mtof(56), mtof(61)], 0.4, 2200, 0.005, 0.2), 0.5)         # dun
put(FX, 9.88, timpani(69, 0.8), 0.55)
put(FX, 10.0, slide_whistle(1600, 1600, 0.25), 0.0)
long_dun = brass([mtof(45), mtof(52), mtof(57), mtof(48)], 1.05, 1600, 0.01, 0.6, vib=0.006)
put(FX, 10.45, long_dun, 0.55)
roll = np.concatenate([timpani(55, 0.09)[:int(SR * 0.07)] * (0.6 + 0.4 * np.random.rand()) for _ in range(18)])
put(FX, 10.45, roll * np.linspace(1, 0.2, len(roll)), 0.35)
put(FX, 10.6, kick(0.6, 120, 35), 0.8)                       # BUSTED stamp
put(FX, 10.6, snare(0.3), 0.35, 0)
put(FX, 10.6, clap(), 0.3, 0)
put(FX, 11.4, gulp(), 0.25, 0.3)
# Scene 5
for k, ts in enumerate([12.04, 12.16, 12.28, 12.40]):
    put(FX, ts, footstep(False), 0.5 + 0.08 * k, -0.4 + 0.12 * k)
put(FX, 12.0, whoosh(0.62, 200, 2500, 'rise'), 0.25, 0)       # tension riser
put(FX, 12.2, whoosh(0.28, 300, 1200), 0.25, -0.2)            # pillow raise
put(FX, 12.58, whoosh(0.14, 500, 5000, 'rise'), 0.6, 0.1)     # swing
put(FX, 12.70, kick(0.55, 160, 40), 1.0, 0.05)                # THWACK body
put(FX, 12.70, norm(lp(noise(0.25), 1800) * env_ad(0.25, 0.002, curve=12)), 0.7, 0.05)   # pillow fwump
put(FX, 12.70, snare(0.2), 0.45, 0.1)
put(FX, 12.70, clap(), 0.4, 0.05)
put(FX, 12.70, cymbal(1.0), 0.1, 0.1)
bo = slide_whistle(220, 520, 0.35, 0.08) * np.exp(-tt(0.35) * 3)    # bump boing
put(FX, 12.76, norm(bo), 0.3, 0)
put(FX, 12.74, slide_whistle(900, 2400, 0.55), 0.14, 0.6)    # phone flies
put(FX, 13.42, clatter(), 0.4, 0.85)
for k in range(5):
    put(FX, 12.82 + k * 0.11, tweet(0.08, 3000 + 300 * (k % 2), 4200), 0.06, -0.3 + 0.15 * k)  # dizzy
put(FX, 13.28, clap(), 0.35, 0.1)                              # palms together
put(FX, 13.55, pop(), 0.3, 0.2)                                # bubble pop
# sad trombone
tb_notes = [(13.62, 55, 0.36), (13.98, 54, 0.36), (14.34, 53, 0.36), (14.70, 52, 1.05)]
for t0, n_, dd in tb_notes:
    vib = 0.018 if dd > 1 else 0.004
    x = brass([mtof(n_)], dd, 900, 0.03, 0.25 if dd < 1 else 0.6, vib=vib)
    # wah
    tw = tt(dd); wah = 0.6 + 0.4 * np.sin(np.pi * np.clip(tw / 0.3, 0, 1))
    put(MU, t0, x * wah, 0.5, 0.15)
put(FX, 13.35, hiss(3.1), 0.035, -0.3)                         # steam
for k in range(60):
    tp = (2 * k + 1) * np.pi / 16
    if 13.4 < tp < 16.2: put(FX, tp, footstep(True, 0.1), 0.13, -0.4)
    tp = (2 * k + 1) * np.pi / 14
    if 10.6 < tp < 12.0: put(FX, tp, footstep(True, 0.1), 0.09, -0.6)
put(FX, 14.42, whoosh(0.35, 300, 4000), 0.3, 0)               # split wipe
put(FX, 14.8, kick(0.4), 0.4); put(FX, 14.8, cymbal(0.6), 0.08)   # VS hit
put(FX, 15.05, whoosh(0.3, 600, 3000), 0.12)
# rimshot "ba-dum-tss"
put(FX, 15.85, snare(0.15), 0.35); put(FX, 15.85, kick(0.3), 0.35)
put(FX, 16.05, snare(0.15), 0.35); put(FX, 16.05, kick(0.3), 0.35)
put(FX, 16.25, cymbal(0.6), 0.25)

# ------------------------------------------------ reverb + mix
def reverb(bus, length=1.2, decay=3.5, wet=0.2, hpf=200):
    t = tt(length)
    ir = rng.standard_normal((2, len(t))) * np.exp(-decay * t)
    ir = np.stack([lp(ir[c], 6000) for c in range(2)])
    ir[:, :int(0.012 * SR)] = 0
    out = np.stack([signal.fftconvolve(hp(bus[c], hpf), ir[c])[:N] for c in range(2)])
    out /= np.max(np.abs(out)) + 1e-9
    out *= np.max(np.abs(bus)) * wet
    return bus + out
FXr = reverb(FX, 0.6, 7, 0.18)
MUr = reverb(MU, 1.4, 3.2, 0.28)
mix = FXr + MUr
mix[0] += L; mix[1] += R
# gentle bus compression via soft clip
mix /= np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix * 1.6) / np.tanh(1.6)
mix *= 0.89
fade = int(0.2 * SR); mix[:, -fade:] *= np.linspace(1, 0, fade)
pcm = (mix.T * 32767).astype(np.int16)
with wave.open(sys.argv[1], 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("ok")
