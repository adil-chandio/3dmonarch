"""
Sound for "the app is the film". 30.0 s, 120 BPM, synthesized — no samples, no network.

sound.md: the bed is the clock; every fx has a cause on screen; hits 3-6 dB over
the bed; the mix is measured off the encoded file, not remembered.

Bars are 2.0 s. Every cue below is a beat or half-beat (0.5 s grid).

  0.00  sub + pad (Dm add9), soft          the cut is already playing
  2.00  whoosh + thud (on the bar)         the cut becomes the app
  3.00  click                              cursor 1 lands on the clip
  4.00  click (dead, no reverb)            cursor 2: still nothing changes
  6.20  whoosh-lite + tick                 the eye moves to the layers
  8.60  click                              EXPORT, on the bar-ish
  9.60  riser 1.1 -> hit at 10.60          the film counts its own renders
 11.40  tick                               cursor parks by the project name
 13.20  tick + clack                      the cursor lands on cut.html
 14.40  pop (x3, 8ths)                    layer rows land in the panel
 16.80  whoosh                            to the export panel
 17.60  click                             EXPORT clicked
 18.60  riser -> hit 19.60                "Rendering…"
 22.40  hit (the big one)                 THE FLOOD
 24.80  pop                               the last card lands
 26.40  click + swell                     the mark is clicked, the fill rises
 27.60  tail                              CTA held, bed resolves

Mix: encode2.py masters to -14 LUFS / -1 dBTP measured on the encoded MP4.
"""

import math
import os
import wave

import numpy as np

from audio import (SR, env, sine, saw, noise, lp, bp, tick, whoosh, thud, pop,
                   click, clack, chime, riser, hit)

DUR = 30.0
N = int(SR * DUR)
t = np.arange(N, dtype=np.float64) / SR

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets", "audio")
os.makedirs(OUT, exist_ok=True)

rng = np.random.default_rng(20251206)


def w(path, x):
    """write stereo float -> 24-bit wav, peak-safe"""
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


def at(sig, start, gain=1.0, pan=0.0):
    """place a mono voice into the 30 s bed, with constant-power pan"""
    out = np.zeros((N, 2))
    i = int(round(start * SR))
    if i >= N or i < 0:
        return out
    n = min(len(sig), N - i)
    gl = math.cos((pan + 1) * math.pi / 4) * gain
    gr = math.sin((pan + 1) * math.pi / 4) * gain
    out[i:i + n, 0] += sig[:n] * gl
    out[i:i + n, 1] += sig[:n] * gr
    return out


# ------------------------------------------------------------------ bed
def bed():
    """
    Dm(add9) opening into Bb maj7 under the reveal, then open fifths under the
    flood. The pad is a slow chord stack; the pulse enters at 8.0 and leaves at
    22.4 so the payoff hit has room.
    """
    x = np.zeros((N, 2))

    def pad(t0, t1, freqs, level=0.16, attack=1.2, release=1.0):
        a, b = int(t0 * SR), min(int(t1 * SR), N)
        n = b - a
        if n <= 0:
            return
        i = np.arange(n) / SR
        e = np.minimum(1.0, i / attack) * np.minimum(1.0, (n / SR - i) / release)
        v = np.zeros(n)
        for f in freqs:
            # three slightly detuned voices per note: a warm, moving pad
            for d in (-0.6, 0.0, 0.65):
                v += saw(f + d, n, h=7) * 0.055
            v += sine(f * 2, n) * 0.008
        x[a:b, 0] += v * e * level
        x[a:b, 1] += v * e * level * 0.99
        # a wide copy, 12 ms apart, for the stereo field
        s = int(0.012 * SR)
        x[a + s:b, 1] += (v * e * level)[:max(0, n - s)] * 0.35

    D3, F3, A3, E4, C4, Bb3, G3, D4, A4 = (146.83, 174.61, 220.0, 329.63, 261.63,
                                           233.08, 196.0, 293.66, 440.0)
    # the hook: Dm(add9), thin, so the word owns the frame
    pad(0.0, 6.4, [D3, A3, E4], level=0.10, attack=0.8)
    # tension: the pad thins to a fifth, and the pulse drops out
    pad(2.0, 6.20, [D3, F3, A3], level=0.055, attack=2.0, release=0.8)
    # reveal: Bb maj7 opens the ceiling
    pad(6.20, 14.40, [Bb3, D4, F3, A4], level=0.13, attack=2.2)
    # proof: the cycle is the bed
    pad(8.60, 18.60, [D3, A3, C4, F3], level=0.115, attack=1.6)
    # export
    pad(17.60, 22.40, [Bb3, D4, F3, A4], level=0.145, attack=2.0)
    # payoff: one open fifth, then the sub
    pad(22.40, 27.60, [D3, A3, D4], level=0.10, attack=0.9, release=3.2)
    # tail
    pad(26.40, 30.0, [D3, A3], level=0.075, attack=1.4, release=3.4)

    # the pulse: 4-on-the-floor from 8.0 to 22.4, quietly, so the film breathes
    def pulse(f=58.0, level=0.10):
        n = int(0.16 * SR)
        v = np.sin(2 * np.pi * f * np.arange(n) / SR) * env(n, 0.004, 0.055)
        v += bp(noise(n), 1200, 4200) * env(n, 0.001, 0.012) * 0.10
        return v * level

    k = 0.0
    while k < 22.40:
        if k >= 8.00:
            g = 0.95 if (int(k * 2) % 4 == 0) else 0.55
            x += at(pulse(level=0.115), k, g)
        k += 0.5

    # a bass note on each bar under the proof section
    def bass(f, dur):
        n = int(dur * SR)
        return np.sin(2 * np.pi * f * np.arange(n) / SR) * env(n, 0.02, dur * 0.5) * 0.16

    for (s, f, d) in [(8.60, 73.42, 1.6), (10.60, 87.31, 1.6), (12.40, 73.42, 1.4),
                      (14.40, 87.31, 1.2), (16.40, 98.0, 1.2), (17.60, 73.42, 2.2),
                      (19.60, 87.31, 2.4)]:
        x += at(bass(f, d), s, 0.9)

    return x


# ------------------------------------------------------------------ the film
def dull(level=0.3):
    """the sound of a click that did nothing: a low body, no snap, no room"""
    n = int(0.10 * SR)
    i = np.arange(n) / SR
    v = np.sin(2 * np.pi * 150 * i) * np.exp(-i / 0.028)
    v += bp(noise(n), 200, 900) * np.exp(-i / 0.012) * 0.35
    return v * level


def build():
    bed_sig = bed()
    fx = np.zeros((N, 2))

    # 0.00 — the cut is already playing: a low hit, soft, no transient spike
    fx += at(hit(0.42), 0.0, 0.5)
    # 2.00 — the cut becomes the app
    fx += at(whoosh(), 1.98, 0.55, pan=-0.15)
    fx += at(thud(), 2.10, 0.5)
    # 3.00 / 4.00 — two dead clicks. The first is a real click: body, a trace of
    # room. The second is the same gesture with the top taken off and no body at
    # all — quieter, duller, and it lands on the wrong beat by 20 ms. The ear
    # hears "that did nothing" before the eye admits it.
    c1 = click()
    fx += at(c1, 3.00, 0.46, pan=0.10)
    fx += at(dull(0.30), 3.004, 0.22, pan=-0.10)      # a little room, so click 1 has weight
    c2 = click() * 0.55
    c2 = lp(c2, 1400)                                  # no top end
    fx += at(c2, 4.02, 0.40, pan=0.04)
    # 6.20 — the eye moves to the layers panel
    fx += at(whoosh(), 6.18, 0.22, pan=0.2)
    fx += at(tick(), 6.34, 0.5, pan=0.25)
    # 8.60 — EXPORT (the film counts its own renders)
    fx += at(click(), 8.60, 0.55)
    fx += at(riser(1.10), 9.55, 0.42)
    fx += at(hit(0.72), 10.60, 0.85)
    # 11.40 — cursor parks by the project name
    fx += at(tick(), 11.40, 0.42, pan=-0.2)
    # 13.20 — the cursor lands on cut.html
    fx += at(tick(), 13.20, 0.55, pan=-0.1)
    fx += at(clack(), 13.34, 0.42, pan=-0.1)
    # 14.40 / 15.00 / 15.60 — the layer rows land
    for i, s in enumerate([14.40, 15.00, 15.60]):
        fx += at(pop(480.0 + 30 * i), s, 0.40 + 0.04 * (2 - i), pan=-0.25 + 0.22 * i)
    # 16.80 — to the export panel
    fx += at(whoosh(), 16.78, 0.30, pan=0.18)
    # 17.60 — EXPORT clicked
    fx += at(click(), 17.60, 0.55)
    # 18.60 — "Rendering…"
    fx += at(riser(0.95), 18.65, 0.36)
    fx += at(hit(0.62), 19.60, 0.72)
    # 22.40 — THE FLOOD
    fx += at(hit(1.0), 22.40, 1.0)
    fx += at(whoosh(), 22.34, 0.34, pan=0.0)
    # 24.80 — the last card lands
    fx += at(pop(300.0), 24.80, 0.55)
    # 26.40 — the mark is clicked, the fill rises: a swell, not a stab
    fx += at(click(), 26.40, 0.55, pan=0.0)
    n = int(1.5 * SR)
    i = np.arange(n) / SR
    f = 110 * (2 ** (i / 1.5))
    swell = np.sin(2 * np.pi * np.cumsum(f) / SR) * (i / 1.5) ** 2.0 * 0.26
    swell += bp(noise(n), 700, 6000) * (i / 1.5) ** 2.4 * 0.12
    fx += at(swell, 26.40, 0.9)
    # 27.60 — the CTA: one clean chime, the only "melodic" event in the film
    fx += at(chime(), 27.60, 0.30)

    # the bed carries the film; the fx sit 4-6 dB over it on their onsets
    mix = bed_sig * 2.35 + fx * 1.55

    # a gentle bus shelf: tame the 2-5k so the pad does not hiss under the hits
    for ch in range(2):
        mix[:, ch] = lp(mix[:, ch], 12500)

    # the tail: the bed decays to -46 dB by 30.0 but never to digital zero
    # (a film that ends on dead air reads as a file that stopped)
    i = np.arange(N) / SR
    gate = np.ones(N)
    gate *= np.clip((DUR - i) / 3.2, 0, 1) ** 1.0
    gate = 0.045 + 0.955 * gate          # -27 dB floor: still audible at the last frame
    mix *= gate[:, None]

    # ---- master: measure the body, not the transients -------------------
    # 1) normalise the peak so the soft limiter sees a known input
    peak = np.abs(mix).max()
    mix = mix / peak
    # 2) soft-knee saturation: lifts the quiet bed toward the hits by ~3 dB,
    #    and rounds the sharpest transients instead of clipping them
    k = 2.05
    mix = np.tanh(mix * k) / np.tanh(k)
    # 3) final trim to -1.6 dBFS peak (headroom for AAC true peak)
    mix = mix / np.abs(mix).max() * 0.832
    return mix


if __name__ == "__main__":
    mix = build()
    w("music2.wav", mix)
    # a second pass: the fx-only stem, for checking that every hit has a cause
    print("wrote assets/audio/music2.wav", mix.shape, "peak", float(np.abs(mix).max()))
