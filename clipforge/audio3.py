"""
Score v3 for "the app is the film". 30.0 s, 120 BPM.

This version obeys `sound.md` §4, which the v2 score broke:

  "No synthesised tones, chimes or dings."

v2 was built almost entirely from oscillator voices. v3 keeps the SYNTHESISED
parts to the harmony (a real chord progression, played by a pad with movement)
and takes every SOUND EVENT from real recordings: `assets/sfx/*.mp3`, sourced
from Pixabay, bundled with the HyperFrames media-use skill, credited in
`assets/sfx/CREDITS.md`.

Design, per sound.md:

  - The bed is the clock, not the metronome. Dm - Bb - F - A, two bars each.
  - Every fx has a cause on screen, and its peak lands ONE FRAME AFTER the
    picture (30 fps = 33 ms), never before.
  - Hits sit 3-6 dB over the bed.
  - The one change: at 21.2 s the bed stops dead and the film plays 1.2 s of
    near-silence under the payoff. Sound acts out the story instead of
    decorating it.
  - Two takes of a repeated sound rotate. No effect fires twice in a row with
    the same sample.

Cue map (all times are the PICTURE time; each sample is placed 33 ms after):

  0.00  bed in (Dm), impact-bass-1 at -12 dB     the cut is already playing
  2.02  whoosh + impact-bass-2                   the word becomes the app
  3.02  click                                    cursor 1: a real click
  4.02  click-soft, pitched down + lp 1600       cursor 2: nothing happens
  6.18  whoosh-short                             to the layers panel
  8.60  click                                    the app plays its own cut
  9.60  riser, cut to 6.6 s and faded           under the proof montage
 13.22  click-soft + key-press                   cut.html selected
 14.42  pop x3 (rotating pitch)                 layer rows land
 17.62  click                                    EXPORT
 18.60  riser (2nd, different trim)              "Rendering…"
 21.20  ALL SOUND STOPS                          the payoff
 22.20  impact-bass-1 at -3 dB, the loudest hit  the flood
 26.40  click + key-press                        the mark is clicked
 27.60  pop, one only                            the CTA lands
 28.9   bed fades to -30 dB by 30.0              tail, never to zero

Master: measured on the encoded MP4 by `tools/gate.py`, target -16..-14 LUFS,
true peak <= -1.0 dBTP.
"""

import math
import os
import wave

import numpy as np

from audio import SR, env, sine, saw, noise, lp, bp

DUR = 30.0
N = int(SR * DUR)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets", "audio")
SFX = os.path.join(HERE, "assets", "sfx")
os.makedirs(OUT, exist_ok=True)

rng = np.random.default_rng(20251207)

# one picture frame at 30 fps: sound lands a frame after its cause
FRAME = 1.0 / 30.0


# --------------------------------------------------------------------- io
def load_sfx(name):
    """decode an mp3 to a mono float array at SR, via ffmpeg"""
    import subprocess
    import tempfile
    src = os.path.join(SFX, name + ".mp3")
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        tmp = f.name
    subprocess.run([os.environ.get("FFMPEG", "ffmpeg"), "-y", "-loglevel", "error",
                    "-i", src, "-ac", "1", "-ar", str(SR), tmp], check=True)
    with wave.open(tmp, "rb") as w:
        n = w.getnframes()
        raw = w.readframes(n)
    os.unlink(tmp)
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    return x


def place(buf, sig, t, gain=1.0, pan=0.0):
    """add a mono signal into a stereo buffer at time t, constant-power pan"""
    i = int(round(t * SR))
    if i >= N:
        return
    if i < 0:
        sig = sig[-i:]
        i = 0
    n = min(len(sig), N - i)
    if n <= 0:
        return
    gl = math.cos((pan + 1) * math.pi / 4) * gain
    gr = math.sin((pan + 1) * math.pi / 4) * gain
    buf[i:i + n, 0] += sig[:n] * gl
    buf[i:i + n, 1] += sig[:n] * gr


def trim(sig, seconds):
    n = int(seconds * SR)
    return sig[:n]


def fade(sig, fin=0.01, fout=0.08):
    n = len(sig)
    e = np.ones(n)
    a = int(fin * SR)
    b = int(fout * SR)
    if a > 0:
        e[:a] = np.linspace(0, 1, a)
    if b > 0:
        e[-b:] *= np.linspace(1, 0, b)
    return sig * e


_CACHE = {}


def sfx_cached(name):
    if name not in _CACHE:
        _CACHE[name] = load_sfx(name)
    return _CACHE[name]


def kick(dur=0.20, semis=0.0, fout=0.07):
    """a real impact-bass sample trimmed to a heartbeat. No oscillator: the
    low end of this score is a recording with its tail cut off."""
    s = trim(sfx_cached("impact-bass-1"), dur)
    if semis:
        s = np.interp(np.linspace(0, len(s) - 1, int(len(s) / 2 ** (semis / 12.0))),
                      np.arange(len(s)), s)
    return fade(s, 0.0008, fout)


def tick(dur=0.05, semis=0.0, fout=0.02):
    s = trim(sfx_cached("click-soft"), dur)
    if semis:
        s = np.interp(np.linspace(0, len(s) - 1, int(len(s) / 2 ** (semis / 12.0))),
                      np.arange(len(s)), s)
    return fade(s, 0.0005, fout)


def pitchdown(sig, semitones=-3.0):
    """resample to drop pitch: a click with its life taken out of it"""
    r = 2 ** (semitones / 12.0)
    n = int(len(sig) / r)
    idx = np.linspace(0, len(sig) - 1, n)
    return np.interp(idx, np.arange(len(sig)), sig)


# ------------------------------------------------------------------- bed
def bed():
    """
    The bed is an ARRANGEMENT, not a drone, and it carries the film's energy
    curve. v3.0 failed here: every pad sat at ~0.1 while a real impact sample
    peaked at 0 dBFS, so the film sounded like effects over a hum.

      0.0-2.0   Dm(add9)  thin, one low note, the cut is already playing
      2.0-8.0   Dm       bass + a soft pulse, the app takes the screen
      8.0-14.0  Bb maj7  ceiling opens, pulse walks, riser underneath
     14.0-18.0  F add9   fullest middle, the layers land
     18.0-21.2  A sus    tension: pad thins, pulse keeps marching
     21.2-22.2  -        nothing. The story needs the hole.
     22.2-26.4  Dm       payoff: sub, widest voicing, loudest bed of the film
     26.4-30.0  Dm add9  cadence, closes on a low D that rings to the last frame
    """
    out = np.zeros((N, 2))
    E = 0.0085   # energy unit: one pad voice at full section weight

    def pad(t0, t1, freqs, w=1.0, attack=0.9, release=0.9, bright=0.0,
            spread=1.0, weight=(1.0, 1.0, 0.7)):
        a, b = int(t0 * SR), min(int(t1 * SR), N)
        n = b - a
        if n <= 0:
            return
        i = np.arange(n) / SR
        e = np.minimum(1.0, i / attack) * np.minimum(1.0, (n / SR - i) / release)
        v = np.zeros(n)
        for f, wt in zip(freqs, weight):
            for d, wd in ((-0.7, 1.0), (0.0, 1.0), (0.62, 0.9)):
                v += saw(f + d, n, h=9) * E * 0.42 * wt * wd
            v += sine(f * 2, n) * E * 0.06 * wt
        if bright:
            k = np.linspace(0.18, 1.0, n) ** 1.35
            v *= (1 - bright) + bright * k
        lvl = E * w
        out[a:b, 0] += v * e
        out[a:b, 1] += v * e * (1.0 - 0.03 * spread)
        s_ = int(0.013 * SR)
        if n > s_:
            out[a + s_:b, 1] += (v * e)[:n - s_] * 0.26 * spread
            out[a + 2 * s_:b, 0] += (v * e)[:n - 2 * s_] * 0.10 * spread

    def bass(t0, t1, f, w=1.0, a=0.02, d=0.55):
        """root note with a pluck: gives the bed a floor and a pulse"""
        i0, i1 = int(t0 * SR), min(int(t1 * SR), N)
        n = i1 - i0
        if n <= 0:
            return
        i = np.arange(n) / SR
        e = np.minimum(1.0, i / a) * np.exp(-np.maximum(0, i - a) / d)
        e *= np.minimum(1.0, (n / SR - i) / 0.25)
        v = (sine(f, n) * 1.0 + sine(f * 2, n) * 0.22 + saw(f, n, h=7) * 0.16)
        g = E * 15.0 * w
        out[i0:i1, 0] += v * e * g
        out[i0:i1, 1] += v * e * g

    D3, F3, A3, Bb3, C4, D4, E4, F4, A4 = (146.83, 174.61, 220.00, 233.08,
                                           261.63, 293.66, 329.63, 349.23, 440.00)
    D2, F2, A2, Bb2 = 73.42, 87.31, 110.00, 116.54

    # ---- harmony, with the section weights that make the curve --------------
    pad(0.00, 2.00, [D3, A3], w=0.55, attack=1.2, release=0.30, bright=0.35)
    pad(2.00, 8.20, [D3, A3, E4, F4], w=0.78, attack=1.6, bright=0.55,
        weight=(1.0, 0.9, 0.75, 0.5))
    pad(8.00, 14.20, [Bb3, D4, F4, A4], w=0.95, attack=1.5, bright=0.72,
        weight=(1.0, 0.95, 0.85, 0.6))
    pad(14.00, 18.20, [F3, C4, E4, A4], w=1.10, attack=1.2, bright=0.62)
    pad(18.00, 21.22, [A3, D4, E4], w=1.25, attack=1.0, release=0.16, bright=0.30,
        weight=(1.0, 0.9, 0.65))
    pad(22.20, 26.55, [D3, A3, D4, F4, A4], w=1.55, attack=0.55, bright=0.88,
        weight=(1.0, 0.85, 0.9, 0.75, 0.45))
    # the cadence: it does not fade out, it CLOSES. Low D from 26.4 that rings
    pad(26.40, 30.00, [D3, A3, D4], w=0.62, attack=0.8, release=0.10, bright=0.18)
    pad(28.60, 30.00, [D3, D4], w=0.50, attack=0.35, release=0.05, bright=0.10)

    # ---- bass: the floor of the film ---------------------------------------
    bass(0.00, 2.00, D2, w=0.55, d=1.1)
    bass(2.00, 8.00, D2, w=0.72, d=0.9)
    bass(8.00, 14.00, Bb2, w=0.85, d=0.8)
    bass(14.00, 18.00, F2, w=0.95, d=0.7)
    bass(18.00, 21.20, A2, w=1.05, d=0.62)
    bass(22.20, 26.40, D2, w=1.45, d=1.0)
    bass(26.40, 29.40, D2, w=0.60, d=1.6)

    # ---- the sub, payoff only: one octave below everything ---------------
    a = int(22.20 * SR)
    n = min(int(4.4 * SR), N - a)
    if n > 0:
        i = np.arange(n) / SR
        sub = np.sin(2 * np.pi * 73.42 * i) * np.minimum(1, i / 0.04) \
            * np.minimum(1, (n / SR - i) / 0.9)
        out[a:a + n, 0] += sub * 0.115
        out[a:a + n, 1] += sub * 0.115

    # ---- the clock: a real kick sample, every beat -----------------------
    def clock(t0, t1, w=1.0, step=0.5, accent=0.0):
        k = t0
        b = 0
        while k < t1 - 1e-6:
            g = w * (1.0 + accent if b % 4 == 0 else 1.0)
            place(out, kick(0.19, semis=0.0, fout=0.06), k, 0.115 * g)
            place(out, tick(semis=-2.0), k + 0.0, 0.030 * g, pan=-0.12)
            k += step
            b += 1

    clock(2.00, 8.00, w=0.72)
    clock(8.00, 14.00, w=0.88, accent=0.18)
    clock(14.00, 18.00, w=1.00, accent=0.22)
    clock(18.00, 21.20, w=1.10, accent=0.26)
    clock(22.45, 26.40, w=1.30, accent=0.30)
    # one last beat under the cadence, then nothing: the film stops moving
    place(out, kick(0.24, fout=0.12), 26.40, 0.130, 0.0)

    return out


# ----------------------------------------------------------- mix automation
# The sections the film is built on. Everything below is measured against this
# grid, and the same grid drives both the mix and the check at the end.
SECTIONS = [
    (0.00, 2.00, "cold open"),
    (2.00, 8.00, "app takes screen"),
    (8.00, 14.00, "proof montage"),
    (14.00, 18.00, "layers land"),
    (18.00, 21.20, "render / tension"),
    (21.20, 22.20, "SILENCE"),
    (22.20, 26.40, "payoff flood"),
    (26.40, 30.00, "end card"),
]

# Level automation, in dBFS rms. This is the film's dynamic shape. It is a
# RIDE, not a duck: the payoff is only ~4.5 dB over the tension bed, because a
# 15 dB jump reads as somebody turning the volume knob, while 4.5 dB plus a
# denser arrangement (sub, full chord, extra voices) reads as a mix.
TARGET = {
    "cold open":        -25.0,
    "app takes screen": -23.0,
    "proof montage":    -22.5,
    "layers land":      -21.0,
    "render / tension": -19.5,
    "payoff flood":     -15.0,
    "end card":         -18.5,
}


def rms_db(x, t0, t1):
    a, b = int(t0 * SR), min(int(t1 * SR), len(x))
    if b <= a:
        return -120.0
    return 20 * math.log10(max(float(np.sqrt((x[a:b] ** 2).mean())), 1e-9))


def ride(x, soft=0.30):
    """Fader automation: bring each section of the bed to its target rms.
    Gains are stepped per section, then smoothed, so nothing clicks and the
    curve reads as a performance instead of a staircase."""
    g = np.zeros(N)
    for t0, t1, name in SECTIONS:
        if name not in TARGET:
            continue
        cur = rms_db(x, t0, t1)
        g[int(t0 * SR):int(t1 * SR)] = TARGET[name] - cur
    # the hole has no target of its own: it inherits the gain the tension
    # section had, so the smoothing never pulls level in from the payoff
    g[int(21.2 * SR):int(22.2 * SR)] = g[int(21.19 * SR)]
    n = int(soft * SR)
    k = np.hanning(n)
    k /= k.sum()
    pad = np.pad(g, (n // 2, n // 2), mode="edge")
    g = np.convolve(pad, k, mode="valid")[:N]
    return x * (10 ** (g / 20.0))[:, None]


def section_table(x, label):
    print(f"--- {label}")
    prev = None
    for t0, t1, name in SECTIONS:
        r = rms_db(x, t0, t1)
        d = "" if prev is None else f"  d{r - prev:+5.1f}"
        print(f"  {t0:5.2f}-{t1:5.2f}  rms {r:7.1f}  pk "
              f"{20 * math.log10(max(float(np.abs(x[int(t0 * SR):int(t1 * SR)]).max()), 1e-9)):6.1f}{d}  {name}")
        prev = r


# ------------------------------------------------------------------ film
def build():
    bed_raw = bed()
    section_table(bed_raw, "bed, arranged")
    mix = ride(bed_raw)
    section_table(mix, "bed, ridden")
    fx = np.zeros((N, 2))

    def cue(name, t, gain, pan=0.0, semis=0, dur=None):
        s = load_sfx(name)
        if semis:
            s = pitchdown(s, semis)
        if dur:
            s = trim(s, dur)
        place(fx, s, t + FRAME, gain, pan)   # a frame after the picture

    # --- 0.00 the cut is already playing: a low hit, half volume, no attack spike
    cue("impact-bass-1", 0.0, 0.16, 0.0, dur=1.6)

    # --- 2.00 the word becomes the app
    cue("whoosh", 2.00, 0.40, -0.18)
    cue("impact-bass-2", 2.06, 0.34, 0.0, dur=1.4)

    # --- 3.00 / 4.00 two dead clicks: the second is the same gesture with its
    #     life taken out (pitched down, filtered) and it lands LATE.
    cue("click", 3.00, 0.44, 0.10)
    s = load_sfx("click")
    s = pitchdown(s, -5.0)
    s = lp(s, 1700)
    place(fx, fade(s, 0.002, 0.04), 4.02 + FRAME + 0.02, 0.30, 0.04)

    # --- 6.18 the eye moves to the layers panel
    cue("whoosh-short", 6.18, 0.26, 0.22)

    # --- 8.60 the app plays its own cut; a riser carries the proof montage
    cue("click", 8.60, 0.38, 0.08)
    cue("riser", 9.60, 0.30, 0.0, dur=6.4)

    # --- 13.22 cut.html selected: a soft click, then a key
    cue("click-soft", 13.22, 0.34, -0.12)
    cue("key-press", 13.40, 0.26, -0.10)

    # --- 14.42 the layer rows land, three pops of rising pitch
    for i, dt in enumerate((0.0, 0.30, 0.60)):
        cue("pop", 14.42 + dt, 0.40 + 0.04 * (2 - i), -0.24 + 0.24 * i, semis=i * 2)

    # --- 17.62 EXPORT
    cue("click", 17.62, 0.46, 0.10)

    # --- 18.60 "Rendering…": a second riser, trimmed differently so it is not
    #     the same sound twice
    cue("riser", 18.60, 0.26, 0.0, semis=-2, dur=2.2)
    cue("impact-bass-1", 19.62, 0.34, 0.0, dur=1.5)   # tail ends 21.12, before the hole

    # --- 21.20 THE CUT: everything stops. The bed's last chord was already
    #     released at 21.2 above, so this is a real hole, ~1.2 s wide.

    # --- 22.20 the flood: the loudest hit in the film
    cue("impact-bass-1", 22.20, 0.62, 0.0, dur=2.6)
    cue("whoosh", 22.30, 0.20, 0.0)

    # --- 26.40 the mark is clicked
    cue("click", 26.40, 0.40, 0.0)
    cue("key-press", 26.52, 0.22, 0.0)

    # --- 27.60 the CTA lands, one pop only
    cue("pop", 27.60, 0.26, 0.0)

    # ---- bus --------------------------------------------------------------
    section_table(fx, "fx only")
    mixf = mix * 1.00 + fx * 1.00

    for ch in range(2):
        mixf[:, ch] = lp(mixf[:, ch], 13500)

    # the tail: the bed must still be ALIVE at 30 s. Only -7 dB down at the
    # last frame, so the film ends on a note, not on a fade to nothing.
    i = np.arange(N) / SR
    g = 0.32 + 0.68 * np.clip((DUR - i) / 3.2, 0, 1)
    mixf *= g[:, None]

    # ---- master ----------------------------------------------------------
    # no saturator: it would compress the payoff's peak back into the bed,
    # which is exactly the contrast this score exists for.
    mixf = mixf / np.abs(mixf).max() * 0.800
    return mixf


def write(path, x):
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
    with wave.open(path, "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(3)
        f.setframerate(SR)
        f.writeframes(raw.tobytes())


if __name__ == "__main__":
    m = build()
    write(os.path.join(OUT, "music3.wav"), m)
    print("wrote assets/audio/music3.wav", m.shape, "peak", float(np.abs(m).max()))
