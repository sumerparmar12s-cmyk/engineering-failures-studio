# Sound design for the windlass reel, driven frame-by-frame by work/events.json + work/timeline.json.
# python3 comp/sound.py  ->  audio/sfx.wav (stereo 48k, no VO)  and  audio/mix.wav (with VO, ducked)
import json, subprocess, numpy as np, os, random
from scipy.signal import butter, sosfilt, resample_poly

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000
TL = json.load(open(f'{R}/work/timeline.json')); FPS = TL['fps']; S = TL['S']
EV = json.load(open(f'{R}/work/events.json'))
NFR = len(EV); DUR = NFR / FPS + 1.2
N = int(DUR * SR)
rng = np.random.default_rng(7); random.seed(7)
SRC = f'{R}/audio/src'


def load(f, ss=None, t=None, sr=SR):
    cmd = ['ffmpeg', '-v', 'quiet']
    if ss is not None: cmd += ['-ss', str(ss)]
    if t is not None: cmd += ['-t', str(t)]
    cmd += ['-i', f, '-ac', '1', '-ar', str(sr), '-f', 's16le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.int16).astype(np.float32) / 32768


def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, hi, o=2): return sosfilt(butter(o, hi, 'low', fs=SR, output='sos'), x)
def hp(x, lo, o=2): return sosfilt(butter(o, lo, 'high', fs=SR, output='sos'), x)
def norm(x, peak=1.0): m = np.abs(x).max(); return x * (peak / m) if m > 0 else x
def frame_curve(vals):           # per-frame values -> per-sample (linear interp)
    tf = np.arange(len(vals)) / FPS; ts = np.arange(N) / SR
    return np.interp(ts, tf, vals).astype(np.float32)
def smooth(x, sec):
    a = 1 - np.exp(-1 / (sec * SR)); y = np.empty_like(x); s = x[0]
    for i in range(0, len(x), 64):                     # block-wise one-pole (fast enough)
        blk = x[i:i + 64]; s = s + (blk.mean() - s) * (1 - (1 - a) ** len(blk)); y[i:i + 64] = s
    return y
def add(buf, x, t, g=1.0):
    i = int(t * SR)
    if i >= len(buf) or i + len(x) <= 0: return
    if i < 0: x = x[-i:]; i = 0
    n = min(len(x), len(buf) - i); buf[i:i + n] += x[:n] * g


V = lambda r, k: np.array(r[k], dtype=float)
cam = np.array([r['campos'] for r in EV]); trp = np.array([r['tr'] for r in EV]); pel = np.array([r['pel'] for r in EV])
def dist_gain(src, ref=4.0, lo=0.12, hi=1.5):
    d = np.linalg.norm(src - cam, axis=1); g = np.clip(ref / np.maximum(d, 0.5), lo, hi)
    return smooth(frame_curve(g), 0.05)
G_TR = dist_gain(trp + [0, 1.0, 0.8], ref=5.0)
G_MIKE = dist_gain(pel, ref=3.0, lo=0.08)
t_s = np.arange(N) / SR

# ---------------------------------------------------------------- engine
def engine_state(t):
    if t < S['rain']: return 2
    if t < S['gas']: return 1
    if t < S['no2'] - 0.3: return 2
    return 0
st = np.array([engine_state(t) for t in t_s[::480]]); st = np.repeat(st, 480)[:N].astype(np.float32)
thr = smooth((st == 2).astype(np.float32), 0.25)                     # throttle 0..1
on = smooth((st > 0).astype(np.float32), 0.45)
OFF_T = S['no2'] - 0.3
rate = 1.0 + 0.72 * thr
k = t_s > OFF_T; rate[k] = np.maximum(0.3, 1.0 - (t_s[k] - OFF_T) * 0.7)    # run-down after key-off
idle = load(f'{SRC}/aporee_31424_36111_tractor.mp3', 112, 20)
idle = np.tile(idle, 4)
pos = np.cumsum(rate) ; pos = pos - pos[0]
pos = np.minimum(pos, len(idle) - 2)
eng_lo = np.interp(pos, np.arange(len(idle)), idle).astype(np.float32)
hi_seg = load(f'{SRC}/aporee_31424_36111_tractor.mp3', 20, 28); hi_seg = np.tile(hi_seg, 3)[:N]
if len(hi_seg) < N: hi_seg = np.pad(hi_seg, (0, N - len(hi_seg)))
amp_off = np.clip(1 - (t_s - OFF_T) / 1.1, 0, 1); amp_off[t_s < OFF_T] = 1
eng = (eng_lo * (1 - 0.65 * thr) + hi_seg * 0.85 * thr) * amp_off
# body: a low firing thump the field mic misses (rate-following)
fire = 107 * rate / 2; ph = np.cumsum(2 * np.pi * fire / SR)
body = (np.sin(ph) + 0.5 * np.sin(2 * ph + 0.3) + 0.25 * np.sin(3 * ph)) * (0.5 + 0.5 * np.sign(np.sin(ph * 0.5)) * 0.3)
eng = norm(hp(eng, 45)) * 0.9 + lp(body, 220) * 0.10 * amp_off * (0.6 + 0.6 * thr)
# engine kept LOW (user: hook voice must be crystal clear): very soft under the hook, gentle elsewhere
eng_lvl = np.where(t_s < S['rain'], 0.12, 0.30).astype(np.float32); eng_lvl = smooth(eng_lvl, 0.4)
sfx = eng * np.minimum(G_TR, 1.0) * eng_lvl
# key-off clunk + last cough
add(sfx, lp(rng.standard_normal(int(0.25 * SR)) * np.exp(-np.linspace(0, 9, int(0.25 * SR))), 400) * 0.5, OFF_T + 0.95)

# ---------------------------------------------------------------- wheel spin in mud
spin = smooth((st == 2).astype(np.float32) * (t_s < OFF_T), 0.3)
slurry = bp(rng.standard_normal(N).astype(np.float32), 140, 900)
mod = np.zeros(N, np.float32)
t = 0.0
while t < DUR:
    t += rng.uniform(0.05, 0.11); i = int(t * SR); L = int(rng.uniform(0.04, 0.12) * SR)
    if i + L < N: mod[i:i + L] += np.hanning(L) * rng.uniform(0.4, 1.0)
slurp = slurry * mod * spin
# splats of thrown clods
splat_t = []
t = 0.2
while t < OFF_T:
    if engine_state(t) == 2: splat_t.append(t)
    t += rng.uniform(0.15, 0.45)
def splat(d=0.18):
    L = int(d * SR); e = np.exp(-np.linspace(0, 7, L)); x = bp(rng.standard_normal(L), rng.uniform(250, 500), rng.uniform(1200, 2500)) * e
    return x.astype(np.float32)
sp = np.zeros(N, np.float32)
for tt in splat_t: add(sp, splat(), tt, rng.uniform(0.3, 0.8))
sfx += (norm(slurp) * 0.18 + norm(sp) * 0.14) * np.minimum(G_TR, 1.0) * np.where(t_s < S['rain'], 0.5, 1.0)

# ---------------------------------------------------------------- squelch (wet mud suction) synth
def squelch(d=0.35, f0=300, f1=900, gain=1.0):
    L = int(d * SR); x = rng.standard_normal(L).astype(np.float32); out = np.zeros(L, np.float32)
    nb = 6; seg = L // nb
    for b in range(nb):                             # resonant bubbly sweep
        f = f0 + (f1 - f0) * b / nb
        y = bp(x[b * seg:(b + 1) * seg], f * 0.7, f * 1.4, 2) * np.hanning(seg) * rng.uniform(0.5, 1.0)
        out[b * seg:(b + 1) * seg] += y
    out = lp(out, 2200) * np.exp(-np.linspace(0, 2.5, L))
    return norm(out) * gain

# ---------------------------------------------------------------- footsteps from the animated feet
steps = load(f'{SRC}/aporee_29321_33742_Footsteps2.wav')
ONS = [4.6, 5.8, 9.5, 13.22, 15.5, 16.5, 16.76, 17.33, 17.92, 18.19, 19.29, 19.87, 21.31, 21.64, 22.58, 23.42, 23.93, 24.22, 24.49, 25.21,
       25.78, 27.33, 28.17, 28.97, 29.33, 30.97, 31.81, 32.25, 33.55, 34.11, 36.48, 39.06, 40.09, 40.62, 41.02, 41.46, 42.32, 43.65,
       44.92, 45.27, 45.57, 46.23, 47.09, 49.93, 51.57, 53.71, 54.15, 55.64, 57.01, 58.75, 59.39, 61.36, 62.37, 63.5]
grains = []
for o in ONS:
    g = steps[int((o - 0.03) * SR):int((o + 0.32) * SR)].copy(); g *= np.r_[np.linspace(0, 1, 120), np.ones(len(g) - 120 - 2400), np.linspace(1, 0, 2400)]
    grains.append(norm(lp(hp(g, 60), 2600)))
def contacts(key):
    p = np.array([r[key] for r in EV]); sp = np.linalg.norm(np.gradient(p[:, :2], axis=0), axis=1) * FPS
    z = p[:, 2]; out = []
    for f in range(4, NFR - 1):
        if EV[f]['hidden']: continue
        if max(np.linalg.norm(p[g, :2] - p[g - 1, :2]) for g in range(max(1, f - 9), f + 1)) > 0.3: continue   # cut / teleport
        moving = sp[max(0, f - 8):f - 1].max() > 0.6
        if moving and sp[f] < 0.45 and sp[f - 1] >= 0.45:
            if not out or f - out[-1] > 6: out.append(f)
    return out
stp = np.zeros(N, np.float32); STEPS = []
for key in ('fl', 'fr'):
    cs = contacts(key); print(key, len(cs))
    for f in cs:
        t0 = f / FPS; STEPS.append(t0)
        add(stp, grains[rng.integers(len(grains))], t0, rng.uniform(0.55, 0.85))
        add(stp, squelch(rng.uniform(0.22, 0.32), rng.uniform(250, 380), rng.uniform(600, 900)), t0 + 0.02, rng.uniform(0.25, 0.45))
sfx += stp * G_MIKE * 0.5

# ---------------------------------------------------------------- post jam, bar slide, rope creak
postz = np.array([r['postz'] for r in EV]); vzp = np.gradient(postz) * FPS
for f in range(2, NFR - 1):
    if vzp[f - 1] < -0.4 and vzp[f] > vzp[f - 1] * 0.4:
        t0 = f / FPS
        thud = lp(rng.standard_normal(int(0.3 * SR)) * np.exp(-np.linspace(0, 10, int(0.3 * SR))), 260)
        add(sfx, norm(thud) * 0.5 * G_MIKE[int(t0 * SR)], t0)
        add(sfx, squelch(0.4, 200, 500, 0.35) * G_MIKE[int(t0 * SR)], t0 + 0.03)
slide = np.array([r['slide'] for r in EV]); vs = np.abs(np.gradient(slide) * FPS)
scrape_env = smooth(frame_curve(np.clip(vs / 1.2, 0, 1)), 0.03)
scrape = bp(rng.standard_normal(N).astype(np.float32), 500, 3500) * (1 + 0.6 * np.sin(2 * np.pi * 23 * t_s) * rng.uniform(0.5, 1))
sfx += norm(scrape * scrape_env) * 0.18 * G_MIKE * (scrape_env.max() > 0)

rot = np.unwrap(np.array([r['postrot'] for r in EV])); w = np.abs(np.gradient(rot) * FPS)      # rad/s of the windlass
coil = np.array([r['coil'] for r in EV]); ten = np.clip((coil - 0.08) / 0.92, 0, 1)
w_s = frame_curve(w); ten_s = frame_curve(ten)
cr = np.zeros(N, np.float32); t = 0.0
while t < DUR - 0.2:
    i = int(t * SR); ww = w_s[i]; tt = ten_s[i]
    if ww > 0.05:
        f0 = 380 + 520 * tt + rng.uniform(-60, 60); L = int(rng.uniform(0.025, 0.06) * SR)
        g = bp(rng.standard_normal(L), f0 * 0.85, f0 * 1.2, 3) * np.exp(-np.linspace(0, 5, L))
        add(cr, g.astype(np.float32), t, (0.3 + 0.7 * tt) * min(1, ww / 0.6))
        t += max(0.012, 0.09 / (0.4 + ww * (1 + 2 * tt)))
    else: t += 0.02
groan_f = 95 + 70 * ten_s; ph = np.cumsum(2 * np.pi * groan_f / SR)
groan = bp(np.sign(np.sin(ph)) * (1 + 0.3 * rng.standard_normal(N)), 80, 700) * smooth(np.clip(w_s / 0.5, 0, 1), 0.15) * ten_s ** 1.5
sfx += (norm(cr) * 0.32 + norm(groan) * 0.10) * np.maximum(G_MIKE, 0.35)

# ---------------------------------------------------------------- rope handling rustles
def rustle(d):
    L = int(d * SR); x = hp(rng.standard_normal(L), 900) * np.hanning(L) * (0.6 + 0.4 * np.sin(np.linspace(0, 30, L)))
    return norm(x.astype(np.float32)) * 0.25
for t0 in [S['rope'] + 0.2, S['rope'] + 1.1, S['tree'] + 0.4, S['tree'] + 1.2, S['tree'] + 2.0, S['bar'] + 0.3]:
    add(sfx, rustle(rng.uniform(0.35, 0.6)) * G_MIKE[int(t0 * SR)], t0)

# ---------------------------------------------------------------- tractor breaks free and is dragged
trv = np.abs(np.gradient(trp[:, 1]) * FPS); trv_s = frame_curve(trv)
mv = S['move']
add(sfx, squelch(0.9, 160, 420, 0.5) * min(1.0, G_TR[int(mv * SR)]), mv - 0.05)         # big suction release
add(sfx, squelch(0.6, 140, 300, 0.55) * G_TR[int(mv * SR)], mv + 0.35)
chassis = bp(np.sign(np.sin(np.cumsum(2 * np.pi * (60 + 25 * np.sin(t_s * 1.3)) / SR))) * 1.0, 60, 900)
roll = np.zeros(N, np.float32); t = mv
while t < DUR - 0.5:
    i = int(t * SR); v = trv_s[i]
    if v > 0.03:
        add(roll, squelch(rng.uniform(0.25, 0.45), rng.uniform(150, 260), rng.uniform(380, 650)), t, min(1, v / 0.4) * rng.uniform(0.3, 0.6))
        t += max(0.12, 0.35 / (v / 0.3 + 0.3))
    else: t += 0.05
sfx += roll * np.minimum(G_TR, 1.0) * 0.3 + norm(chassis) * 0.02 * smooth(np.clip(trv_s / 0.3, 0, 1), 0.2) * G_TR

# ---------------------------------------------------------------- ambience: meadow + birds + breeze
amb = load(f'{SRC}/aporee_53604_61263_meadow20210604093124.mp3', 30, DUR + 1)[:N]
amb = np.pad(amb, (0, max(0, N - len(amb))))
amb2 = load(f'{SRC}/aporee_19076_22125_path.mp3', 10, DUR + 1)[:N]; amb2 = np.pad(amb2, (0, max(0, N - len(amb2))))
ambL = norm(hp(amb, 120)) * 0.10 + norm(hp(amb2, 150)) * 0.05
ambR = np.roll(ambL, int(0.013 * SR))

# ---------------------------------------------------------------- stereo + VO
sfx = np.nan_to_num(sfx); sfx = sfx / max(1e-6, np.percentile(np.abs(sfx), 99.9)) * 0.42
L = sfx + ambL; Rr = sfx + ambR
st2 = np.stack([L, Rr], 1)
def wr(path, x):
    x = np.clip(x, -1, 1); p = subprocess.Popen(['ffmpeg', '-v', 'quiet', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', path], stdin=subprocess.PIPE)
    p.communicate(x.astype(np.float32).tobytes())
wr(f'{R}/audio/sfx.wav', st2 * 0.9)
vo = load(f'{R}/vo/vo.mp3'); vo = np.pad(vo, (0, max(0, N - len(vo))))[:N]
env = smooth((np.abs(vo) > 0.02).astype(np.float32), 0.12); env = np.clip(env * 3, 0, 1)
duck = 1 - 0.72 * env
mix = st2 * duck[:, None] * 0.7 + vo[:, None] * 1.0
wr(f'{R}/audio/mix_raw.wav', mix)
subprocess.run(['ffmpeg', '-v', 'quiet', '-y', '-i', f'{R}/audio/mix_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', f'{R}/audio/mix.wav'])
json.dump(dict(steps=sorted(STEPS)), open(f'{R}/work/sound_events.json', 'w'))
print('SOUND OK', round(DUR, 2), 's, steps', len(STEPS))
