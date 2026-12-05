"""
Sound for "one word". 14 s, 120 BPM, synthesized — no samples, no network.

The music IS the clock (sound.md): a four-on-the-floor pulse from bar 2, a
Dm(add9) bed that opens under the editor, and a riser that lands on the flood.
Every fx has a cause on screen, and every cause is on the beat grid:

  0.00  sub + pad opening        the cut is already playing: a held chord
  0.94  tick                     the pointer lands on the viewer
  2.04  whoosh + thud            the editor arrives from below
  3.00  pop  (x5, 8ths)          clips land on the timeline
  5.06  click                    PLAY
  6.46  rip                      the word is grabbed
  7.30  tick + clack             return: the prompt submits
  7.46  chime                    the agent answers; the cut changes
  9.18  click                    EXPORT
  9.42  riser -> hit             the flood: the button becomes the film
  11.00 hit  (no riser)          the claim cuts in on paper
  12.75 hit                      the mark lands

Mix is mastered in encode.py: -14 LUFS integrated, -1 dBTP measured off the
encoded file. Nothing here is normalised; levels are set relative to the bed.
"""

import math
import os
import wave

import numpy as np

SR = 48000
DUR = 14.0
N = int(SR * DUR)
t = np.arange(N, dtype=np.float64) / SR

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets", "audio")
os.makedirs(OUT, exist_ok=True)

rng = np.random.default_rng(20251205)
BEAT = 0.5


def w(path, x):
    """write stereo float32 -> 24-bit wav, peak-safe at unity"""
    x = np.asarray(x)
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    peak = np.abs(x).max()
    if peak > 0.92:
        x = x * (0.92 / peak)
    pcm = np.clip(np.round(x * 8388607.0), -8388608, 8388607).astype(np.int32)
    raw = np.empty((pcm.size, 3), dtype=np.uint8)
    v = pcm.reshape(-1).astype(np.uint32)
    raw[:, 0] = (v & 0xFF).astype(np.uint8)
    raw[:, 1] = ((v >> 8) & 0xFF).astype(np.uint8)
    raw[:, 2] = ((v >> 16) & 0xFF).astype(np.uint8)
    with wave.open(os.path.join(OUT, path), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(3)
        f.setframerate(SR)
        f.writeframes(raw.tobytes())


def env(n, a, d, s=0.0, r=0.0, hold=None):
    """attack / decay envelope in seconds over n samples"""
    i = np.arange(n) / SR
    e = np.minimum(1.0, i / max(1e-6, a))
    e *= np.exp(-np.maximum(0.0, i - a) / max(1e-6, d))
    if hold is not None:
        e = np.where(i < hold, 1.0, e)
    if r > 0:
        rel = np.clip((n / SR - i) / r, 0, 1)
        e *= rel
    return e


def at(sig, start):
    """place a mono voice into the 14 s bed"""
    out = np.zeros(N)
    i = int(round(start * SR))
    n = min(len(sig), N - i)
    if n > 0:
        out[i:i + n] += sig[:n]
    return out


def sine(f, n, ph=0.0):
    return np.sin(2 * np.pi * f * np.arange(n) / SR + ph)


def saw(f, n, h=12):
    x = np.zeros(n)
    for k in range(1, h + 1):
        x += np.sin(2 * np.pi * k * f * np.arange(n) / SR) / k
    return x


def noise(n):
    return rng.standard_normal(n)


def lp(x, cutoff, q=0.7):
    """one-pole low pass, twice: cheap, stable, deterministic"""
    a = math.exp(-2 * math.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = a * acc + (1 - a) * x[i]
        y[i] = acc
    return y


def bp(x, lo, hi):
    return lp(x, hi) - lp(x, lo)


# ---------------------------------------------------------------- bed
def music():
    """Dm(add9): a pulse that starts on bar 2, and a pad that opens all the way."""
    x = np.zeros(N)
    # pulse: 4/4, from 2.0 to 11.0. its clock is the film's clock.
    kick_t = np.arange(2.0, 11.0, BEAT)
    for k, tt in enumerate(kick_t):
        i = int(tt * SR)
        n = int(0.34 * SR)
        if i + n > N:
            break
        f = 130.0 * np.exp(-np.arange(n) / SR * 9) + 46.0
        v = sine(1.0, n)
        v = np.sin(2 * np.pi * np.cumsum(f) / SR)
        e = env(n, 0.002, 0.16)
        amp = 0.55 if (k % 4 == 0) else 0.34
        x[i:i + n] += v * e * amp
    # hats on the offbeat, very quiet: the "and" of the beat
    for tt in np.arange(2.25, 11.0, BEAT):
        i = int(tt * SR)
        n = int(0.06 * SR)
        if i + n > N:
            break
        v = bp(noise(n), 5200, 12000) * env(n, 0.001, 0.018)
        x[i:i + n] += v * 0.10
    # pad: D2 A2 D3 F3 A3 (Dm add9 has E over it later), slow, wide
    pad = np.zeros(N)
    for f, g in ((73.42, 0.30), (110.0, 0.18), (146.83, 0.16), (174.61, 0.12), (220.0, 0.10)):
        n = N
        v = np.zeros(n)
        for det in (-0.4, 0.0, 0.4):
            v += saw(f + det, n, 9)
        v /= 3
        pad += v * g
    op = np.clip((t - 0.0) / 2.6, 0, 1) ** 1.6            # opens across the opening
    cl = np.clip((11.4 - t) / 1.1, 0, 1) ** 1.2           # closes under the claim
    pad *= op * cl
    pad = lp(pad, 1400)
    # a gentle stereo spread: the pad is wider than the pulse
    x = x + pad * 0.22
    # a sub under everything until the claim
    sub = sine(36.71, N) * np.clip((t - 0.0) / 0.4, 0, 1) * np.clip((10.9 - t) / 0.6, 0, 1)
    x += sub * 0.16
    return x


# ---------------------------------------------------------------- fx
def tick():
    n = int(0.035 * SR)
    return bp(noise(n), 2400, 9000) * env(n, 0.0005, 0.008) * 0.55


def whoosh():
    n = int(0.62 * SR)
    v = bp(noise(n), 260, 2600)
    e = np.clip(np.arange(n) / (0.10 * SR), 0, 1) ** 2 * np.clip((n - np.arange(n)) / (0.30 * SR), 0, 1)
    return v * e * 0.55


def thud():
    n = int(0.42 * SR)
    f = 90 * np.exp(-np.arange(n) / SR * 7) + 44
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.13) * 0.72


def pop(f0=520.0):
    n = int(0.13 * SR)
    f = f0 * (1 + 0.9 * np.exp(-np.arange(n) / SR * 55))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.035) * 0.42


def click():
    n = int(0.05 * SR)
    return (bp(noise(n), 1800, 7000) * env(n, 0.0003, 0.006) * 0.6
            + np.sin(2 * np.pi * 1700 * np.arange(n) / SR) * env(n, 0.0004, 0.012) * 0.22)


def rip():
    n = int(0.26 * SR)
    v = bp(noise(n), 900, 5200)
    e = np.linspace(0, 1, n) ** 0.5 * np.clip((n - np.arange(n)) / (0.06 * SR), 0, 1)
    return v * e * 0.30


def clack():
    n = int(0.09 * SR)
    return (bp(noise(n), 700, 4200) * env(n, 0.0005, 0.020) * 0.65
            + np.sin(2 * np.pi * 220 * np.arange(n) / SR) * env(n, 0.001, 0.030) * 0.25)


def chime():
    """two notes, a fifth apart: an answer, not a notification"""
    n = int(0.85 * SR)
    i = np.arange(n) / SR
    v = (np.sin(2 * np.pi * 880 * i) * 0.5 + np.sin(2 * np.pi * 1318.5 * i) * 0.35
         + np.sin(2 * np.pi * 1760 * i) * 0.14)
    e = np.minimum(1, i / 0.004) * np.exp(-i / 0.24)
    # the second note arrives 80 ms later, a beat-ish delay, not a chord stab
    d = int(0.08 * SR)
    v[d:] += 0.6 * v[:n - d]
    return v * e * 0.30


def riser(seconds=1.1):
    n = int(seconds * SR)
    i = np.arange(n) / SR
    f = 180 * (2 ** (i / seconds * 2.6))
    v = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.30
    v += bp(noise(n), 600, 9000) * 0.22
    e = (i / seconds) ** 2.2
    return v * e


def hit(level=0.9):
    n = int(1.30 * SR)
    i = np.arange(n) / SR
    f = 120 * np.exp(-i * 6) + 40
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-i / 0.30)
    body = bp(noise(n), 120, 3800) * np.exp(-i / 0.09)
    air = bp(noise(n), 5000, 12000) * np.exp(-i / 0.05)
    return (sub * 0.85 + body * 0.30 + air * 0.10) * level


def stamp():
    """the mark: a low, dry, closed hit. it ends the film, it does not ring."""
    n = int(0.75 * SR)
    i = np.arange(n) / SR
    f = 76 * np.exp(-i * 8) + 42
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-i / 0.22)
    body = bp(noise(n), 90, 2400) * np.exp(-i / 0.05)
    return (sub * 0.95 + body * 0.22) * 0.8


if __name__ == "__main__":
    w("music.wav", music())

    fx = np.zeros(N)
    fx += at(tick(), 0.94) * 0.9
    fx += at(whoosh(), 2.04) * 0.85
    fx += at(thud(), 2.10) * 0.9
    for k in range(5):
        fx += at(pop(440 + 70 * k), 3.00 + k * 0.25) * 0.8
    fx += at(click(), 5.06) * 1.0
    fx += at(rip(), 6.46) * 0.9
    fx += at(tick(), 7.28) * 0.8
    fx += at(clack(), 7.30) * 1.0
    fx += at(chime(), 7.46) * 0.85
    fx += at(click(), 9.18) * 1.0
    fx += at(riser(0.44), 9.42) * 0.55
    fx += at(hit(1.0), 9.86) * 1.0
    fx += at(hit(0.55), 11.00) * 0.8      # the claim cuts in; smaller than the flood
    fx += at(stamp(), 12.75) * 1.0
    w("fx.wav", fx)
    print("music.wav + fx.wav written")
