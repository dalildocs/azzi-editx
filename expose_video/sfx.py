import numpy as np, sys
from scipy.io import wavfile
import render2 as R
SR = 44100
N = int(91 * SR)
L = np.zeros(N); Rr = np.zeros(N)
rng = np.random.default_rng(3)
def put(t, snd, gain=1.0, pan=0.0):
    i = int(max(0, t) * SR)
    if i >= N: return
    snd = snd[:N - i] * gain
    L[i:i + len(snd)] += snd * (1 - max(0, pan)); Rr[i:i + len(snd)] += snd * (1 + min(0, pan))
def env(n, a=0.005, d=0.1):
    t = np.arange(n) / SR; e = np.minimum(t / a, 1) * np.exp(-t / d); return e
def lp(x, k):
    from scipy.ndimage import uniform_filter1d
    return uniform_filter1d(x, k)
def whoosh(dur=0.42):
    n = int(dur * SR); t = np.arange(n) / SR
    nz = rng.standard_normal(n)
    # sweeping band: smooth noise with moving low-pass
    out = np.zeros(n); b = 0.0
    for i in range(0, n, 256):
        f = 0.02 + 0.5 * np.sin(np.pi * i / n) ** 2
        seg = nz[i:i + 256]
        for j, v in enumerate(seg): b += f * (v - b); out[i + j] = v - b if False else b
    out = out - out.mean(); e = np.sin(np.pi * t / dur) ** 2
    return out / (np.abs(out).max() + 1e-9) * e
def pop(f=520, dur=0.16):
    n = int(dur * SR); t = np.arange(n) / SR
    fr = f * (1 + 0.8 * np.exp(-t / 0.02))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    return np.sin(ph) * env(n, 0.002, 0.045)
def ding(f=1318.5, dur=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.15) + 0.3 * np.sin(2 * np.pi * f * 1.5 * t)
    return x * env(n, 0.003, 0.32) * 0.6
def tick(f=1900, dur=0.04):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) + 0.4 * rng.standard_normal(n)) * env(n, 0.0008, 0.008)
def flip(dur=0.35):
    n = int(dur * SR); nz = rng.standard_normal(n); t = np.arange(n) / SR
    hp = nz - lp(nz, 20)
    return hp * (np.minimum(t / 0.01, 1) * np.exp(-t / 0.09)) * 0.8
def chime():
    return sum(ding(f, 2.2) * g for f, g in ((659.3, 1), (987.8, .7), (1318.5, .5)))
ev = []
B = R.BEATS
for k, b in enumerate(B):
    name = b['fn'].__name__; s = b['start']; P = b['P']
    if k > 0: put(s - 0.12, whoosh(), 0.30, pan=(-0.3 if k % 2 else 0.3))
    if name == 'beat_name': put(s + 0.25, pop(440), 0.35); put(s + 0.55, ding(1174.7, 0.9), 0.22)
    elif name == 'beat_title': put(0.4, pop(330), 0.4); put(0.55, ding(880, 1.4), 0.25)
    elif name == 'beat_play': put(s + 0.3, pop(500), 0.35)
    elif name == 'beat_kin': put(s + 0.3, pop(500), 0.35)
    elif name == 'beat_counter':
        for j in range(14): put(s + 0.15 + j * 0.095, tick(1500 + 40 * j), 0.30)
        put(s + 1.65, ding(1568, 1.0), 0.28)
    elif name == 'beat_scroll':
        put(s + 0.2, pop(400), 0.3)
        for kk in range(3): put(s + 0.55 + kk * 0.38 + 0.05, pop(700 + 120 * kk, 0.12), 0.35); put(s + 0.55 + kk * 0.38 + 0.12, tick(2600), 0.3)
    elif name == 'beat_cover': put(s + 0.3, pop(380), 0.3)
    elif name == 'beat_book':
        put(s + 0.3, pop(380), 0.3)
        ce = P['cover_end']; put(s + ce, flip(), 0.55)
        base = s + ce + 0.55
        for (a, bb, box) in P.get('focus', []):
            put(base + a, pop(900, 0.12), 0.35); put(base + a + 0.05, ding(1760, 0.7), 0.18)
        if P.get('pip'): put(base + P['pip'][0], pop(600), 0.3)
    elif name == 'beat_photo': put(s + 0.3, pop(420), 0.3)
    elif name == 'beat_person': put(s + 0.3, pop(480), 0.4); put(s + 0.45, ding(1046.5, 1.2), 0.25)
    elif name == 'beat_quote':
        for j in range(int((b['end'] - s - 0.8) / 0.055)): put(s + 0.6 + j * 0.055, tick(1700 + rng.integers(-150, 150)), 0.22)
    elif name == 'beat_close': put(s + 0.3, pop(420), 0.3)
    elif name == 'beat_ameen': put(s + 0.1, chime(), 0.35)
y = np.stack([L, Rr], 1); y = y / max(1.0, np.abs(y).max() * 1.05)
wavfile.write('sfx.wav', SR, (y * 32767).astype(np.int16))
print('sfx ok', len(B))
