"""
Sound design — synthesized, deterministic, no samples, no network.

The bed is a D-minor pedal: a low sine with a fifth, a bowed pad that opens
across the film, and a gated pulse that arrives with the title (4.50 s) so the
second half has a clock in it. The heartbeat is the tension beat's pulse, and
it stops the moment the sheet hits the desk.

Every hit is a shaped noise burst that lands on a picture change, at the same
sample as the cut:

  0.00  boom       the number arrives on a low strike
  1.20  paper      the sheet drops onto the desk
  3.05  whoosh+hit the slab wipes, the word lands
  4.50  pulse      the clock starts
  6.50  swell->blast   the wave leaves the volcano
  8.20  none       the claim is silent by design: the blast cuts to nothing
  9.00  boom       the toll arrives

Mix is mastered separately (encode.py): -14 LUFS integrated, -1.2 dBTP.
"""

import math
import os
import wave

import numpy as np

SR = 48000
DUR = 10.0
N = int(SR * DUR)
t = np.arange(N, dtype=np.float64) / SR

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets", "audio")
os.makedirs(OUT, exist_ok=True)

rng = np.random.default_rng(20250827)


def env(x, a=0.01, d=0.3, s=0.0, r=0.2, dur=None):
    dur = dur if dur is not None else x[-1]
    e = np.zeros_like(x)
    ai = x < a
    e[ai] = x[ai] / max(a, 1e-6)
    di = (x >= a) & (x < a + d)
    e[di] = 1 - (1 - s) * (x[di] - a) / max(d, 1e-6)
    e[(x >= a + d) & (x < dur - r)] = s
    ri = x >= dur - r
    e[ri] = s * np.clip((dur - x[ri]) / max(r, 1e-6), 0, 1)
    return e


def at(arr, start):
    out = np.zeros(N)
    i0 = int(start * SR)
    i1 = min(N, i0 + len(arr))
    if i0 < N:
        out[i0:i1] = arr[: i1 - i0]
    return out


def lp_fast(x, cutoff):
    a = 1 - math.exp(-2 * math.pi * cutoff / SR)
    y = np.zeros_like(x)
    acc = 0.0
    for i in range(x.size):
        acc += a * (x[i] - acc)
        y[i] = acc
    return y


def hp_fast(x, cutoff):
    return x - lp_fast(x, cutoff)


def noise(n):
    return rng.standard_normal(n)


def fade(x, sec=0.02):
    n = max(1, int(sec * SR))
    w = np.linspace(0, 1, n)
    x[:n] *= w
    x[-n:] *= w[::-1]
    return x


# ---------------------------------------------------------------- the bed
D1 = 36.71          # D1
FIFTH = D1 * 1.5
OCT = D1 * 2


def build_music():
    # ---- drone: D1 + fifth + octave, slowly detuned so nothing sits still
    lfo = 0.5 + 0.5 * np.sin(2 * np.pi * 0.13 * t + 0.4)
    # D2 body, fifth and octave above it, a little D1 underneath for weight.
    # Sub-bass alone is inaudible on the devices this will be watched on, and
    # it consumes peak headroom that loudness never gives back.
    drone = (
        0.42 * np.sin(2 * np.pi * OCT * t)
        + 0.30 * np.sin(2 * np.pi * OCT * 1.5 * t + 0.6)          # A2
        + 0.22 * np.sin(2 * np.pi * OCT * 2 * t + 1.1)            # D3
        + 0.10 * np.sin(2 * np.pi * OCT * 3 * t + 2.2)            # A3
        + 0.16 * np.sin(2 * np.pi * D1 * t + 0.3)                 # sub, for weight
    ) * (0.72 + 0.28 * lfo)

    # ---- pad: a D-minor triad that opens across the film, not a riser
    pad = np.zeros(N)
    for f, w in ((146.83, 1.00), (174.61, 0.55), (220.00, 0.80), (293.66, 0.42),
                 (440.0, 0.26), (587.33, 0.14)):
        det = rng.uniform(-0.25, 0.25)
        pad += w * np.sin(2 * np.pi * (f + det) * t + rng.uniform(0, 6.28))
    pad *= 0.30 * np.clip((t - 1.6) / 6.6, 0, 1) ** 1.6

    # ---- heartbeat: the tension beat. it stops when the sheet lands.
    heart = np.zeros(N)
    beats = []
    b = 0.30
    while b < 3.02:
        beats.append(b)
        beats.append(b + 0.17)
        b += 0.68 if b < 2.2 else 0.52
    for i, hb in enumerate(beats):
        ln = 0.15
        x = np.arange(int(ln * SR)) / SR
        th = np.sin(2 * np.pi * 54 * x) * np.exp(-x * 27) * (0.62 if i % 2 == 0 else 0.42)
        heart += at(th, hb)

    # ---- gated pulse: arrives with the title, 8ths at 120, filter-gated
    pulse = np.zeros(N)
    step = 0.25
    k = 0
    tt = 4.50
    while tt < 9.0:
        ln = 0.20
        x = np.arange(int(ln * SR)) / SR
        amp = 0.55 + 0.45 * (k % 4 == 0)          # downbeat accent
        if 8.18 <= tt < 8.95:
            amp *= 0.35                            # duck for the claim
        body = np.sin(2 * np.pi * 146.83 * x) * np.exp(-x * 15)
        click = hp_fast(noise(len(x)), 2400) * np.exp(-x * 90) * 0.28
        pulse += at((body * 0.8 + click) * amp, tt)
        tt += step
        k += 1

    # ---- sub swell into the blast, resolved on the cut
    sw = np.sin(2 * np.pi * 31 * t) * np.clip((t - 6.0) / 0.7, 0, 1) ** 3 * np.clip((7.05 - t) / 0.45, 0, 1)

    mix = drone * 0.24 + pad * 0.34 + heart * 0.30 + pulse * 0.20 + sw * 0.42
    mix = lp_fast(mix, 2400)
    mix = fade(mix, 0.30)

    # duck the bed under the blast, then bring it back for the toll
    duck = np.ones(N)
    i0, i1 = int(7.45 * SR), int(9.05 * SR)
    duck[i0:i1] = np.linspace(0.10, 0.90, i1 - i0) ** 1.4
    mix *= duck
    return mix


# ---------------------------------------------------------------- hits
def boom(length=1.8, f0=86, f1=30, tail=0.55):
    n = int(length * SR)
    x = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-x * 8)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-x * 2.1)
    crack = lp_fast(noise(n), 5200) * np.exp(-x * 38) * 0.50
    rumble = lp_fast(noise(n), 320) * np.exp(-x * 1.6) * 0.30
    sig = (body + crack + rumble) * env(x, 0.003, 0.04, tail, length * 0.5)
    return fade(sig / (np.abs(sig).max() + 1e-9), 0.008)


def blast(length=2.1):
    """the eruption: a crack, a body that falls in pitch, and a long rumble"""
    n = int(length * SR)
    x = np.arange(n) / SR
    f = 34 + 150 * np.exp(-x * 2.6)
    ph = 2 * np.pi * np.cumsum(f) / SR
    sub = np.sin(ph) * np.exp(-x * 0.85) * 0.55
    body = np.sin(2 * np.pi * 146.8 * x) * np.exp(-x * 1.9) * 0.35
    crack = hp_fast(noise(n), 900) * np.exp(-x * 12) * 0.60
    roar = lp_fast(noise(n), 2200) * np.exp(-x * 1.1) * 0.55
    # a second, softer arrival: the wave coming back
    echo_n = int(0.9 * SR)
    ex = np.arange(echo_n) / SR
    echo = lp_fast(noise(echo_n), 700) * np.exp(-ex * 2.2) * 0.20
    sig = sub + body + crack + roar
    i0 = int(0.62 * SR)
    sig[i0:i0 + echo_n] += echo[: max(0, min(echo_n, n - i0))]
    sig *= env(x, 0.002, 0.03, 0.85, 1.2)
    return fade(sig / (np.abs(sig).max() + 1e-9), 0.01)


def whoosh(length=0.62, up=True):
    n = int(length * SR)
    x = np.arange(n) / SR
    src = noise(n)
    sweep = np.clip(x / length, 0, 1)
    lo = lp_fast(src, 380)
    hi = lp_fast(src, 4600)
    m = sweep if up else 1 - sweep
    sig = (lo * (1 - m) + hi * m) * np.sin(np.pi * sweep) ** 1.5
    return fade(sig / (np.abs(sig).max() + 1e-9) * 0.9, 0.012)


def paper(length=0.85):
    n = int(length * SR)
    x = np.arange(n) / SR
    s = noise(n) * (rng.random(n) < 0.06) * 6
    s = lp_fast(s, 6200) * np.exp(-x * 5.0)
    s += noise(n) * np.exp(-x * 12) * 0.20
    return fade(s / (np.abs(s).max() + 1e-9), 0.008)


def swell(length=0.9):
    n = int(length * SR)
    x = np.arange(n) / SR
    p = x / length
    tone = np.sin(2 * np.pi * (48 + 120 * p ** 2) * x) * 0.5
    nz = lp_fast(noise(n), 2600) * 1.3
    sig = (tone + nz * 0.75) * (p ** 2.6)
    return fade(sig / (np.abs(sig).max() + 1e-9), 0.02)


def toll(length=1.4):
    """end card: a struck bell, D, with a long tail. grief, not a boom."""
    n = int(length * SR)
    x = np.arange(n) / SR
    sig = np.zeros(n)
    for i, (f, a, d) in enumerate(((146.83, 1.00, 2.2), (220.00, 0.45, 3.0),
                                   (293.66, 0.30, 3.6), (587.33, 0.12, 5.5),
                                   (880.0, 0.06, 7.0))):
        sig += a * np.sin(2 * np.pi * f * x + i * 0.4) * np.exp(-x * d)
    # strike transient
    sig += hp_fast(noise(n), 1800) * np.exp(-x * 60) * 0.25
    sig *= env(x, 0.002, 0.02, 0.95, 0.25)
    return fade(sig / (np.abs(sig).max() + 1e-9), 0.01)


# ---------------------------------------------------------------- write
def write(name, mono, peak=0.89):
    m = mono / (np.abs(mono).max() + 1e-9) * peak
    d = int(0.004 * SR)
    right = np.concatenate([np.zeros(d), m[:-d]])
    st = np.stack([m, right * 0.96], axis=1)
    st = np.clip(st, -1, 1)
    pcm = (st * 32767).astype(np.int16)
    path = os.path.join(OUT, name)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return path


import struct  # noqa: E402  (kept for the wav header helpers above)


def stats(name, sig):
    rms = np.sqrt(np.mean(sig ** 2))
    db = 20 * math.log10(max(rms, 1e-9))
    crest = 20 * math.log10(max(np.abs(sig).max(), 1e-9) / max(rms, 1e-9))
    print(f"  {name:12s} rms {db:6.1f} dBFS   crest {crest:4.1f} dB")


if __name__ == "__main__":
    tracks = {
        "music.wav": (build_music(), 0.78),
        "boom.wav": (boom(1.7, 88, 46), 0.80),      # 0.00 and 9.00
        "paper.wav": (paper(0.9), 0.48),            # 1.20
        "whoosh.wav": (whoosh(0.55), 0.34),         # 3.05
        "hit.wav": (boom(0.9, 150, 60), 0.72),      # 3.05, the word lands
        "swell.wav": (swell(0.9), 0.50),            # into 6.50
        "blast.wav": (blast(2.1), 0.74),            # 6.50
        "toll.wav": (toll(1.6), 0.72),              # 9.00
    }
    for name, (sig, pk) in tracks.items():
        p = write(name, sig, pk)
        stats(name, sig)
        print(f"  -> {os.path.basename(p)} {os.path.getsize(p) / 1024:.0f} KB")
