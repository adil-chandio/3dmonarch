"""
Sound design — synthesized, deterministic, no samples, no network.

The bed is a D-minor pedal: a low sine with a fifth and a slow filter-ish tremolo,
plus a heartbeat that starts calm and doubles. Every hit is a shaped noise burst,
so each one lands on a picture change (HyperFrames: SFX on picture changes).
"""

import math
import os
import struct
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
    """simple ADSR over a time array"""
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


def at(arr, start, length):
    """place a signal at an absolute time, zero elsewhere"""
    out = np.zeros(N)
    i0 = int(start * SR)
    i1 = min(N, i0 + len(arr))
    if i0 < N:
        out[i0:i1] = arr[: i1 - i0]
    return out


def lowpass(x, alpha):
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += alpha * (x[i] - acc)
        y[i] = acc
    return y


def lp_fast(x, cutoff):
    """one-pole via FFT-free IIR, vectorised with lfilter-style recursion"""
    a = 1 - math.exp(-2 * math.pi * cutoff / SR)
    y = np.zeros_like(x)
    acc = 0.0
    for i in range(x.size):
        acc += a * (x[i] - acc)
        y[i] = acc
    return y


def noise(n):
    return rng.standard_normal(n)


def fade(x, sec=0.02):
    n = max(1, int(sec * SR))
    w = np.linspace(0, 1, n)
    x[:n] *= w
    x[-n:] *= w[::-1]
    return x


# ---------------------------------------------------------------- the bed
def build_music():
    # drone: D1 + A1 + D2, gently detuned
    d1 = 36.71
    lfo = 0.5 + 0.5 * np.sin(2 * np.pi * 0.13 * t + 0.4)
    drone = (
        0.50 * np.sin(2 * np.pi * d1 * t)
        + 0.24 * np.sin(2 * np.pi * d1 * 1.5 * t + 0.6)
        + 0.16 * np.sin(2 * np.pi * d1 * 2 * t + 1.1)
        + 0.07 * np.sin(2 * np.pi * d1 * 3 * t + 2.2)
    )
    drone *= 0.72 + 0.28 * lfo

    # a slow filter sweep on a riser pad that opens across the film
    pad = np.zeros(N)
    for f in (146.83, 220.0, 293.66, 440.0):
        pad += np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) / 4
    pad *= 0.35 * np.clip((t - 2.0) / 6.0, 0, 1) ** 2.0

    # heartbeat: calm at the start, doubling after 4 s
    beats = []
    b = 0.55
    while b < 9.4:
        beats.append(b)
        beats.append(b + 0.19)
        b += 0.95 if b < 4.4 else 0.62
    heart = np.zeros(N)
    for i, hb in enumerate(beats):
        ln = 0.16
        x = np.arange(int(ln * SR)) / SR
        thump = np.sin(2 * np.pi * 54 * x) * np.exp(-x * 26) * 0.55
        if i % 2 == 0:
            thump *= 0.6
        heart += at(thump, hb, ln)

    # sub swell into the title, then into the blast
    sw1 = np.sin(2 * np.pi * 42 * t) * np.exp(-np.maximum(0, t - 3.6) * 0.0) * np.clip((t - 2.9) / 0.7, 0, 1) ** 2
    sw1 *= (t > 3.6) * 0
    sw2 = (np.sin(2 * np.pi * 31 * t) * np.clip((t - 6.6) / 1.4, 0, 1) ** 3
           * np.clip((9.2 - t) / 0.8, 0, 1))

    mix = drone * 0.26 + pad * 0.30 + heart * 0.40 + sw2 * 0.55
    mix = lp_fast(mix, 2200)
    mix = fade(mix, 0.35)
    # duck under the blast
    duck = np.ones(N)
    i0, i1 = int(7.55 * SR), int(9.3 * SR)
    duck[i0:i1] = np.linspace(0.15, 0.85, i1 - i0) ** 1.5
    mix *= duck
    return mix


# ---------------------------------------------------------------- hits
def boom(length=1.6, f0=78, f1=32, tone=1.0):
    n = int(length * SR)
    x = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-x * 9)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-x * 2.4)
    crack = noise(n) * np.exp(-x * 34) * 0.55
    crack = lp_fast(crack, 5200)
    tail = noise(n) * np.exp(-x * 2.0) * 0.16
    sig = (body * tone + crack + lp_fast(tail, 900)) * env(x, 0.004, 0.05, 0.5, length * 0.55)
    return fade(sig / (np.abs(sig).max() + 1e-9), 0.01)


def whoosh(length=0.85, up=True):
    n = int(length * SR)
    x = np.arange(n) / SR
    src = noise(n)
    # band-pass sweep by mixing two one-poles
    sweep = np.clip(x / length, 0, 1)
    lo = lp_fast(src, 380)
    hi = lp_fast(src, 4200)
    m = sweep if up else 1 - sweep
    sig = (lo * (1 - m) + hi * m) * np.sin(np.pi * sweep) ** 1.6
    return fade(sig / (np.abs(sig).max() + 1e-9) * 0.9, 0.02)


def paper(length=0.75):
    n = int(length * SR)
    x = np.arange(n) / SR
    s = noise(n) * (rng.random(n) < 0.06) * 6
    s = lp_fast(s, 6000) * np.exp(-x * 5.5)
    # a rustle under it
    s += noise(n) * np.exp(-x * 11) * 0.22
    return fade(s / (np.abs(s).max() + 1e-9), 0.01)


def swell(length=2.1):
    n = int(length * SR)
    x = np.arange(n) / SR
    p = x / length
    tone = np.sin(2 * np.pi * (60 + 90 * p**2) * x) * 0.5
    nz = lp_fast(noise(n), 3000) * 1.4
    sig = (tone + nz * 0.8) * (p**2.4)
    return fade(sig / (np.abs(sig).max() + 1e-9), 0.05)


def ko(length=1.05):
    n = int(length * SR)
    x = np.arange(n) / SR
    a = np.sin(2 * np.pi * 58 * x) * np.exp(-x * 3.2)
    b = np.sin(2 * np.pi * 116 * x) * np.exp(-x * 6.0) * 0.35
    c = lp_fast(noise(n), 1400) * np.exp(-x * 9) * 0.22
    return fade((a + b + c) / (np.abs(a + b + c).max() + 1e-9), 0.02)


# ---------------------------------------------------------------- write
def write(name, mono, peak=0.89):
    m = mono / (np.abs(mono).max() + 1e-9) * peak
    # gentle stereo: 4 ms haas on the right, keeps mono compatibility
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


if __name__ == "__main__":
    tracks = {
        "music.wav": (build_music(), 0.52),
        "hit.wav": (boom(1.35, 92, 30, 1.0), 0.95),
        "blast.wav": (np.concatenate([boom(1.1, 120, 26, 1.0), np.zeros(int(1.35 * SR))]), 1.0),
        "whoosh.wav": (whoosh(0.8), 0.62),
        "paper.wav": (paper(0.9), 0.5),
        "swell.wav": (swell(2.1), 0.55),
        "boom.wav": (ko(1.05), 0.85),
    }
    for name, (sig, pk) in tracks.items():
        p = write(name, sig, pk)
        print(name, os.path.getsize(p), "bytes")
