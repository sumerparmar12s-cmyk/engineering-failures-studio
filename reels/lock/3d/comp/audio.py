"""Light self-made SFX (numpy synthesis, no samples) + VO -> work/audio.wav. No music. SFX at 0.3 gain.
Event times follow the scene timeline in lock3d.py (key insert, green line, plug turn)."""
import os, math, json, subprocess, numpy as np, soundfile as sf
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); SR = 48000; DUR = 30.0
rng = np.random.default_rng(7)
def env(n, a=0.002, d=0.08):
    t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / d)
def click(f=3200, d=0.03, bright=1.0):
    n = int(SR * 0.25); t = np.arange(n) / SR
    s = sum(np.sin(2 * math.pi * f * k * t + k) / k for k in (1, 2.76, 5.4)) * bright + rng.normal(0, 0.6, n) * np.exp(-t / 0.004)
    return s * env(n, 0.0005, d)
def noise_band(n, lo, hi):
    x = rng.normal(0, 1, n); X = np.fft.rfft(x); fr = np.fft.rfftfreq(n, 1 / SR); X[(fr < lo) | (fr > hi)] = 0; y = np.fft.irfft(X, n); return y / (np.abs(y).max() + 1e-9)
def whoosh(d=0.9):
    n = int(SR * d); t = np.arange(n) / SR; y = noise_band(n, 300, 3000); return y * np.sin(math.pi * t / d) ** 2 * 0.5
def chime(f=1320, d=1.2):
    n = int(SR * d); t = np.arange(n) / SR; return sum(np.sin(2 * math.pi * f * m * t) * a for m, a in ((1, 1), (2.0, .35), (3.01, .15))) * env(n, 0.003, 0.35) * 0.5
def scrape(d):
    n = int(SR * d); t = np.arange(n) / SR; y = noise_band(n, 1500, 7000) * (0.5 + 0.5 * np.abs(np.sin(2 * math.pi * 23 * t)))
    return y * np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.15) * 0.35
def clunk():
    n = int(SR * 0.5); t = np.arange(n) / SR
    return (np.sin(2 * math.pi * 110 * t) * env(n, 0.002, 0.09) + np.pad(click(1800, 0.05), (0, n - int(SR * 0.25))) * 0.6 + noise_band(n, 80, 900) * env(n, 0.001, 0.05) * 0.7)
def grind(d):
    n = int(SR * d); t = np.arange(n) / SR; y = noise_band(n, 400, 2500) * (0.6 + 0.4 * np.sin(2 * math.pi * 7 * t))
    return y * np.sin(math.pi * t / d) * 0.3
out = np.zeros(int(SR * DUR))
def put(x, at, g):
    i = int(at * SR); j = min(len(out), i + len(x)); out[i:j] += x[:j - i] * g
# --- timeline (seconds), mirrors lock3d.py ---
put(whoosh(1.0), 5.9, 0.5)                       # X-ray reveal
put(click(2600, 0.04), 6.62, 0.6); put(click(2900, 0.03), 6.85, 0.3)   # springs push the stacks down
# key insert: clicks each time a pin drops off a peak of the blade (same geometry as the scene)
PX = [-1.0, -0.5, 0.0, 0.5, 1.0]; CUT = [0.20, -0.06, 0.28, 0.04, -0.12]; PEAK, XT, XS, INSERT = 0.38, 1.55, -1.78, 3.6
T0, T1 = 14.35, 16.9
def blade_top(x):
    if x < XS - 0.02 or x > XT: return None
    z = PEAK
    for px, h in zip(PX, CUT): z = min(z, h + max(0.0, abs(x - px) - 0.035) * 1.15)
    return min(z, -0.40 + (XT - x) * 1.05)
def ease_out(t): u = min(1, max(0, (t - T0) / (T1 - T0))); return 1 - (1 - u) ** 3
put(scrape(T1 - T0 + 0.1), T0, 0.8)
prev = [None] * 5; rising = [False] * 5
for k in range(int((T1 - T0 + 0.05) * 200)):
    t = T0 + k / 200; d = (1 - ease_out(t)) * INSERT
    for i, px in enumerate(PX):
        z = blade_top(px + d); z = -0.26 if z is None else max(z, -0.26)
        if prev[i] is not None:
            if z > prev[i] + 1e-4: rising[i] = True
            elif z < prev[i] - 1e-4 and rising[i]: put(click(3000 + 400 * i, 0.025), t, 0.35); rising[i] = False
        prev[i] = z
put(clunk(), T1 + 0.02, 0.5)                     # key seated
put(chime(), 23.95, 0.45)                        # every pair on the line
put(grind(1.6), 26.3, 0.7); put(clunk(), 27.9, 0.9)   # plug turns, cam throws the bolt
out = out / (np.abs(out).max() + 1e-9) * 0.3     # SFX at 0.3 gain
sf.write(f'{R}/work/sfx.wav', out.astype(np.float32), SR)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{R}/vo/vo.mp3', '-i', f'{R}/work/sfx.wav', '-filter_complex',
                f'[0:a]aresample={SR},apad=whole_dur={DUR}[v];[1:a]aformat=channel_layouts=mono[s];[v][s]amix=inputs=2:duration=longest:normalize=0,'
                'loudnorm=I=-14:TP=-1.5,alimiter=limit=0.89:level=false', '-t', str(DUR), '-ar', str(SR), '-ac', '2', f'{R}/work/audio.wav'], check=True)
print('audio ok')
