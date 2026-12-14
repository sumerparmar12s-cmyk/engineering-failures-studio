"""Sound for Spotlight. Café ambience = public-domain field recordings (radio aporee, see audio/CREDITS_audio.md);
everything else (steps, slip squeak, tray, ceramic crash, thuds, spotlight clunk, ticks, pops, whooshes) is synthesised here.
Event times come from work/timeline.json (story events) and work/feet.json (lead foot heights per frame, from the bake).
usage: python3 sound.py  ->  work/audio.wav (VO + SFX + bed)
then: ffmpeg -i work/audio.wav -af volume=XdB work/audio14.wav  (X = gain to -14 LUFS; edit.py reads audio14.wav)"""
import json, os, subprocess, numpy as np
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SR = 48000
TL = json.load(open(f'{R}/work/timeline.json')); S = TL['S']; FPS = TL['fps']; DUR = TL['frames'] / FPS
N = int(DUR * SR) + SR; rng = np.random.default_rng(7)
sfx = np.zeros((2, N)); bed = np.zeros((2, N))


def load(path, a, b):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a), '-t', str(b - a), '-i', path, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2).T.astype(float)


def put(buf, x, t, g=1.0, pan=0.0):
    x = np.atleast_2d(x)
    if x.shape[0] == 1: x = np.vstack([x[0] * (1 - pan) ** 0.5 / 0.707 * 0.707, x[0] * (1 + pan) ** 0.5 / 0.707 * 0.707])
    i = int(t * SR); n = min(x.shape[1], N - i)
    if n > 0 and i >= 0: buf[:, i:i + n] += g * x[:, :n]


def env(n, a, d):
    t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def lp(x, fc):        # one-pole low-pass
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); s = 0.0
    for i in range(len(x)): s = (1 - a) * x[i] + a * s; y[i] = s
    return y


def bp(x, f, q):      # biquad band-pass
    w = 2 * np.pi * f / SR; al = np.sin(w) / (2 * q); b0, b2 = al, -al; a0, a1, a2 = 1 + al, -2 * np.cos(w), 1 - al
    y = np.zeros_like(x); x1 = x2 = y1 = y2 = 0.0
    for i in range(len(x)):
        y[i] = (b0 * x[i] + b2 * x2 - a1 * y1 - a2 * y2) / a0; x2, x1 = x1, x[i]; y2, y1 = y1, y[i]
    return y


def modal(freqs, decays, amps, dur):
    t = np.arange(int(dur * SR)) / SR; y = np.zeros_like(t)
    for f, d, a in zip(freqs, decays, amps): y += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t / d)
    return y * np.minimum(1, t / 0.0008)


def step(heel=1.0):   # shoe heel + sole on wooden floor
    n = int(0.16 * SR); x = rng.normal(0, 1, n) * env(n, 0.0015, 0.018)
    y = bp(x, 2300, 1.2) * 0.35 + bp(x, 450, 2.0) * 0.9 + modal([95, 160], [0.03, 0.02], [0.6, 0.3], 0.16)
    return y * heel


def thud(f0=60, dur=0.5, g=1.0):
    t = np.arange(int(dur * SR)) / SR; y = np.sin(2 * np.pi * (f0 * t + 25 * (1 - np.exp(-t / 0.04)) * 0.04)) * np.exp(-t / 0.12)
    n = rng.normal(0, 1, len(t)) * env(len(t), 0.001, 0.03); return g * (y + 0.6 * bp(n, 300, 1.0))


def ceramic(n_hits=1, dur=1.2):
    out = np.zeros(int(dur * SR))
    for k in range(n_hits):
        f0 = rng.uniform(1800, 3400); fr = [f0 * r for r in (1, 1.73, 2.41, 3.1, 4.3)]
        h = modal(fr, [rng.uniform(0.02, 0.09) for _ in fr], [1, .6, .45, .3, .2], 0.5)
        h += bp(rng.normal(0, 1, len(h)) * env(len(h), 0.0005, 0.012), 5000, 0.7) * 0.8
        i = int(rng.uniform(0, 0.03 if k < 3 else 0.6) * SR) if k else 0; m = min(len(h), len(out) - i)
        out[i:i + m] += h[:m] * (1.0 if k < 3 else rng.uniform(0.15, 0.45))
    return out


def tray_clang():
    y = modal([310, 742, 1190, 1730, 2650], [0.25, 0.18, 0.12, 0.09, 0.05], [0.7, 0.5, 0.4, 0.25, 0.15], 1.0); h = thud(90, 0.3, 0.4); y[:len(h)] += h; return y


def squeak():         # rubber sole slipping on wet floor
    d = 0.22; t = np.arange(int(d * SR)) / SR; f = 950 + 700 * t / d + 60 * np.sin(2 * np.pi * 31 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR; y = sum(np.sin(k * ph) / k for k in (1, 2, 3, 4)) * np.sin(np.pi * t / d) ** 0.6
    return 0.4 * y * (1 + 0.5 * rng.normal(0, 1, len(t)) * 0.1)


def whoosh(d=0.7, f0=300, f1=2400):
    n = int(d * SR); x = rng.normal(0, 1, n); y = np.zeros(n); seg = 2048
    for i in range(0, n, seg):
        fc = f0 + (f1 - f0) * np.sin(np.pi * i / n) ** 2; y[i:i + seg] = bp(x[i:i + seg], fc, 1.4)
    return y * np.sin(np.pi * np.arange(n) / n) ** 2


def clunk():          # big theatre spotlight switching on
    return thud(48, 0.9, 1.0) + 0.5 * modal([180, 420, 860], [0.2, 0.1, 0.05], [0.4, 0.3, 0.2], 0.9) + 0.25 * bp(rng.normal(0, 1, int(0.9 * SR)) * env(int(0.9 * SR), 0.02, 0.35), 120, 0.7)


def tick(): return modal([3200, 5100], [0.004, 0.003], [1, 0.5], 0.03) + bp(rng.normal(0, 1, int(0.03 * SR)) * env(int(0.03 * SR), 0.0003, 0.002), 4000, 1.0)
def pop(): t = np.arange(int(0.12 * SR)) / SR; return np.sin(2 * np.pi * (500 * t + 1800 * t * t)) * env(len(t), 0.002, 0.03)


# ---------------- ambience bed (real recording) with dropouts that follow the story
cafe = load(f'{R}/audio/src/aporee_61883_71198.mp3', 60, 60 + DUR + 1)[:, :N]
cafe2 = load(f'{R}/audio/src/aporee_23295_27057.mp3', 30, 30 + DUR + 1)[:, :N]
m = min(cafe.shape[1], cafe2.shape[1]); bed[:, :m] = 0.6 * cafe[:, :m] / np.abs(cafe).max() + 0.5 * cafe2[:, :m] / np.abs(cafe2).max()
tt = np.arange(N) / SR


def sm(t, a, b): x = np.clip((t - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)


g = np.full(N, 1.0)
g *= 0.25 + 0.75 * sm(tt, 4.6, 5.2)                                        # cold open (slow-mo + flash-forward): muffled room
g *= 1 - 0.9 * sm(tt, S['crash'] + 0.3, S['crash'] + 1.0) * (1 - sm(tt, S['truth'] - 0.3, S['truth'] + 1.2))   # everybody goes quiet
g *= 1 - 0.55 * sm(tt, S['spot2'], S['spot2'] + 0.3) * (1 - sm(tt, S['spot2e'], S['spot2e'] + 0.8))
bed *= g * 0.5
# barista grinder once in the background
put(bed, load(f'{R}/audio/src/aporee_47702_54212.mp3', 20, 26), 41.0, 0.12)

# ---------------- cold open: slowed slip (low squeak) + low whoosh into the stare flash-forward
put(sfx, lp(squeak().repeat(4)[:int(1.2 * SR)], 1200) * 1.8, 0.35, 0.5)
put(sfx, whoosh(1.4, 120, 900), 2.2, 0.35)
put(sfx, clunk(), 3.22, 0.55)
put(sfx, whoosh(0.8), 4.6, 0.25)

# ---------------- footsteps from the baked feet (contact = foot comes down to the floor)
FT = json.load(open(f'{R}/work/feet.json')) if os.path.exists(f'{R}/work/feet.json') else {}
fr = sorted(int(k) for k in FT)
for side in (0, 1):
    down = False
    for f in fr:
        z = min(FT[str(f)][side], FT[str(f)][side + 2]); t = (f - 1) / FPS
        if t < 4.92: continue
        walking = S['walk'] <= t < S['slip'] or S['walk2'] <= t < TL['T_ARR'] + 0.3
        if z < 0.075 and not down and walking: put(sfx, step(rng.uniform(0.8, 1.0)), t, 0.5, pan=-0.15 if side == 0 else 0.15)
        down = z < 0.075 if walking else False
if not FT:   # fallback cadence when feet.json is missing (test bakes)
    for t in np.arange(S['walk'], S['slip'], 0.53): put(sfx, step(), t, 0.5)
    for t in np.arange(S['walk2'], TL['T_ARR'], 0.53): put(sfx, step(), t, 0.5)

# ---------------- the fall
put(sfx, squeak(), S['slip'], 0.5)
put(sfx, thud(55, 0.6, 1.0), S['butt'], 0.8)                               # lands on his backside
put(sfx, tray_clang(), S['crash'], 0.6)
put(sfx, ceramic(14, 1.6), S['crash'] + 0.04, 0.55)                         # plate + mug break
put(sfx, bp(rng.normal(0, 1, int(0.5 * SR)) * env(int(0.5 * SR), 0.01, 0.12), 900, 0.8), S['crash'] + 0.05, 0.25)  # coffee splash
for k in range(5): put(sfx, ceramic(1, 0.4), S['crash'] + 0.5 + k * rng.uniform(0.15, 0.35), 0.12)   # shards settling

# ---------------- stares / spotlight
put(sfx, clunk(), S['stare'], 0.45)
put(sfx, whoosh(0.6, 2400, 400), S['truth'] - 0.25, 0.25)
put(sfx, pop(), 21.5, 0.35); put(sfx, pop(), 24.0, 0.35); put(sfx, pop(), 28.2, 0.35)   # thought bubbles
for k in range(3): put(sfx, tick(), 33.34 + 0.5 * k, 0.45)                              # "two seconds"
put(sfx, clunk(), S['spot2'], 0.6)
put(sfx, whoosh(0.7), 45.0, 0.25)
# ---------------- getting up, new cup
put(sfx, bp(rng.normal(0, 1, int(0.25 * SR)) * env(int(0.25 * SR), 0.02, 0.06), 1800, 1.0), S['stand'] + 0.4, 0.2)   # dusting off jeans
put(sfx, bp(rng.normal(0, 1, int(0.25 * SR)) * env(int(0.25 * SR), 0.02, 0.06), 1800, 1.0), S['stand'] + 0.75, 0.2)
put(sfx, bp(rng.normal(0, 1, int(0.5 * SR)) * env(int(0.5 * SR), 0.05, 0.2), 700, 1.5), S['cup'] - 0.5, 0.25)        # cup slides on counter
put(sfx, ceramic(1, 0.3), S['cup'], 0.18)

for name, x in (('sfx', sfx), ('bed', bed)):
    x = x / max(1e-9, np.abs(x).max()) * 0.9
    p = f'{R}/work/{name}.f32'; x.T.astype(np.float32).tofile(p)
VO = f'{R}/vo/vo.mp3'
fc = ("[0:a]apad=whole_dur={d},asplit=2[vo][sc];[sc]asplit=2[sc1][sc2];"
      "[1:a]volume=0.55[s];[s][sc1]sidechaincompress=threshold=0.04:ratio=3:attack=5:release=300[sd];"
      "[2:a]volume=0.32[b];[b][sc2]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=500[bd];"
      "[vo][sd][bd]amix=inputs=3:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.5,alimiter=limit=0.84:level=false[a]").format(d=DUR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', VO, '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', f'{R}/work/sfx.f32',
                '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', f'{R}/work/bed.f32', '-filter_complex', fc, '-map', '[a]', '-t', str(DUR),
                '-ar', '48000', '-ac', '2', f'{R}/work/audio.wav'], check=True)
print('audio ok', DUR)
