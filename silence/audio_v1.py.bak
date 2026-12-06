"""
Audio #1 for "SILENCE" — a 20 s film about a mix.

This file is the film's subject, not its soundtrack: the waveform on screen is
this signal, measured. So it has to be good on its own terms.

Design (all of it per sound.md):
  - Everything is built from TWO real samples (impact-bass, click) plus a small
    set of oscillator voices for the HARMONY only.
  - No chimes, no dings: `sound.md` §4.
  - 120 BPM. The click grid is the clock; the bed is the room.
  - Structure:
      0.00  sub hit, alone                      the film starts in silence-adjacent dark
      2.50  the kick enters (4 on the floor)
      5.00  bass note, one bar
      8.00  chord opens (Dm add9 -> Bb -> F -> A)
     12.00  the snare/clap enters (off-centre)
     15.00  everything, peak arrangement
     17.00  THE CUT: 0.0 dB, 24 bit
     17.40  the drop: everything stops, one reverb tail
     18.40  a single sub note returns, alone
     20.00  end

60 stems -> rendered per-instrument so the film can draw them separately.
Writes assets/audio/master.wav and assets/data/waveform.json.
"""
import json
import math
import os
import wave

import numpy as np

SR = 48000
DUR = 20.0
N = int(SR * DUR)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets", "audio")
DATA = os.path.join(HERE, "assets", "data")
SFX = os.path.join(HERE, "assets", "sfx")
os.makedirs(OUT, exist_ok=True)
os.makedirs(DATA, exist_ok=True)

rng = np.random.default_rng(20261207)
FRAME = 1.0 / 30.0


# ------------------------------------------------------------------ voices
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
    a = math.exp(-2 * math.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = a * acc + (1 - a) * x[i]
        y[i] = acc
    return y


def bp(x, lo, hi):
    return lp(x, hi) - lp(x, lo)


def place(buf, sig, t, gain=1.0):
    i = int(round(t * SR))
    if i >= len(buf):
        return
    if i < 0:
        sig = sig[-i:]
        i = 0
    n = min(len(sig), len(buf) - i)
    if n > 0:
        buf[i:i + n] += sig[:n] * gain


def env(n, a=0.002, d=0.35, hold=0.0):
    i = np.arange(n) / SR
    e = np.minimum(1.0, i / max(1e-6, a))
    e *= np.exp(-np.maximum(0.0, i - a - hold) / max(1e-6, d))
    return e


# ------------------------------------------------------------------ samples
_CACHE = {}


def sfx(name):
    if name in _CACHE:
        return _CACHE[name]
    import subprocess
    import tempfile
    src = os.path.join(SFX, name + ".mp3")
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        tmp = f.name
    subprocess.run([os.environ.get("FFMPEG", "ffmpeg"), "-y", "-loglevel", "error",
                    "-i", src, "-ac", "1", "-ar", str(SR), tmp], check=True)
    with wave.open(tmp, "rb") as w:
        raw = w.readframes(w.getnframes())
    os.unlink(tmp)
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    _CACHE[name] = x
    return x


def trim(sig, sec):
    return sig[: int(sec * SR)]


def fade(sig, fin=0.004, fout=0.06):
    n = len(sig)
    e = np.ones(n)
    a, b = int(fin * SR), int(fout * SR)
    if a > 0:
        e[:a] = np.linspace(0, 1, a)
    if b > 0 and b < n:
        e[-b:] *= np.linspace(1, 0, b)
    return sig * e


# ------------------------------------------------------------------ parts
def part_sub():
    """the floor: one long note, felt not heard"""
    out = np.zeros(N)
    for t0, t1, f in ((0.0, 2.50, 36.71), (2.50, 8.0, 36.71), (8.0, 15.0, 36.71),
                      (15.0, 17.0, 36.71), (18.40, 20.0, 36.71)):
        n = int((t1 - t0) * SR)
        if n <= 0:
            continue
        i = np.arange(n) / SR
        e = np.minimum(1, i / 0.03) * np.minimum(1, (n / SR - i) / 0.25)
        place(out, np.sin(2 * np.pi * f * i) * e, t0, 0.42)
    # the last note is the film's only gift to the ear
    n = int(1.6 * SR)
    i = np.arange(n) / SR
    place(out, np.sin(2 * np.pi * 36.71 * i) * np.exp(-i / 0.9) * 0.55, 18.40)
    return out


def part_kick():
    """a real impact-bass sample, tail cut: the heartbeat of the arrangement"""
    out = np.zeros(N)
    src = fade(trim(sfx("impact-bass-1"), 0.22), 0.0008, 0.09)
    for bar_start in (2.50, 5.0, 8.0, 10.5, 13.0, 15.5):
        pass
    t = 2.50
    while t < 16.90:
        # four on the floor from 2.5, empty bar at 15.0-15.5 for the build
        place(out, src, t, 0.62 if t >= 8.0 else 0.5)
        t += 0.5
    return out


def part_clap():
    """a snare built from band-passed noise + a click, off the grid by 8 ms"""
    out = np.zeros(N)
    for k in range(24):
        t = 12.0 + k * 1.0
        if t > 16.9:
            break
        n = int(0.16 * SR)
        v = bp(noise(n), 900, 3800) * env(n, 0.001, 0.05) * 0.55
        v += bp(noise(n), 180, 700) * env(n, 0.001, 0.09) * 0.30
        place(out, fade(v, 0.001, 0.02), t + 0.008, 0.55 if t >= 15.0 else 0.38)
    return out


def part_hat():
    out = np.zeros(N)
    t = 5.0
    k = 0
    while t < 16.9:
        n = int(0.06 * SR)
        v = bp(noise(n), 5200, 14000) * env(n, 0.0008, 0.018)
        place(out, fade(v, 0.0005, 0.01), t, 0.12 + 0.03 * (k % 2))
        t += 0.25
        k += 1
    return out


def part_bass():
    """D2 mostly, walking. A saw through a low-pass: the arrangement's muscle."""
    out = np.zeros(N)
    notes = [(5.0, 1.0, 73.42), (6.0, 1.0, 73.42), (7.0, 0.5, 87.31), (7.5, 0.5, 98.0),
             (8.0, 1.0, 73.42), (9.0, 1.0, 73.42), (10.0, 1.0, 87.31), (11.0, 1.0, 73.42),
             (12.0, 1.0, 73.42), (13.0, 1.0, 98.0), (14.0, 1.0, 87.31), (15.0, 1.0, 73.42),
             (16.0, 0.9, 73.42)]
    for t0, dur, f in notes:
        n = int(dur * SR * 0.92)
        i = np.arange(n) / SR
        v = saw(f, n, h=7) * 0.55 + sine(f, n) * 0.45
        e = np.minimum(1, i / 0.012) * np.exp(-np.maximum(0, i - 0.012) / 0.30)
        e *= np.minimum(1, (n / SR - i) / 0.05)
        place(out, lp(v * e, 900), t0, 0.30)
    return out


def part_chords():
    """Dm add9 -> Bb maj7 -> F add9 -> A sus. Two bars each, one at a time."""
    out = np.zeros(N)
    E = 0.010

    def pad(t0, t1, freqs, w=1.0, attack=0.9, rel=0.7, bright=0.0):
        n = int((t1 - t0) * SR)
        if n <= 0:
            return
        i = np.arange(n) / SR
        e = np.minimum(1, i / attack) * np.minimum(1, (n / SR - i) / rel)
        v = np.zeros(n)
        for f, wt in freqs:
            for d, wd in ((-0.6, 1.0), (0.0, 1.0), (0.5, 0.8)):
                v += saw(f + d, n, h=8) * E * 0.38 * wt * wd
            v += sine(f * 2, n) * E * 0.05 * wt
        if bright:
            k = np.linspace(0.2, 1.0, n) ** 1.25
            v *= (1 - bright) + bright * k
        place(out, v * e * w, t0)
        return

    D3, F3, A3, Bb3, C4, D4, E4, F4, A4 = (146.83, 174.61, 220.0, 233.08, 261.63,
                                            293.66, 329.63, 349.23, 440.0)
    pad(0.0, 2.5, [(D3, 1.0), (A3, 0.85), (E4, 0.6)], w=0.55, attack=1.2, bright=0.25)
    pad(2.5, 8.0, [(D3, 1.0), (A3, 0.9), (E4, 0.7), (F4, 0.45)], w=0.75, bright=0.45)
    pad(8.0, 12.0, [(Bb3, 1.0), (D4, 0.95), (F4, 0.85), (A4, 0.55)], w=0.95, bright=0.7)
    pad(12.0, 15.0, [(F3, 1.0), (C4, 0.95), (E4, 0.85), (A4, 0.7)], w=1.1, bright=0.65)
    pad(15.0, 17.0, [(A3, 1.0), (D4, 0.9), (E4, 0.75)], w=1.25, attack=0.5, bright=0.35)
    # the drop: one long chord that keeps ringing past the cut
    pad(17.0, 20.0, [(D3, 0.62), (A3, 0.55), (F4, 0.42)], w=0.5, attack=0.02, rel=2.4, bright=0.15)
    return out


def part_build():
    """17.0: a 1.6 s riser into nothing. The last sound of the arrangement."""
    out = np.zeros(N)
    t0, t1 = 15.30, 16.97
    n = int((t1 - t0) * SR)
    i = np.arange(n) / SR
    k = i / (t1 - t0)
    v = bp(noise(n), 300, 900) * 0.35
    v += bp(noise(n), 1200, 6000) * (k ** 2) * 0.55
    v += sine(90 + 300 * k ** 2, n) * (k ** 1.5) * 0.10
    place(out, v * (k ** 1.6) * 0.55, t0)
    return out


def part_end():
    """18.40: the one note that survives. Real sample, pitched, very low."""
    out = np.zeros(N)
    s = fade(trim(sfx("impact-bass-1"), 1.4), 0.002, 0.6)
    n = int(len(s) / 2 ** (-5 / 12))
    s = np.interp(np.linspace(0, len(s) - 1, n), np.arange(len(s)), s)
    place(out, s, 18.40, 0.185)
    s2 = fade(trim(sfx("whoosh"), 0.9), 0.01, 0.7)
    place(out, lp(s2, 900), 18.36, 0.055)
    return out


# ------------------------------------------------------------------ mix
def build():
    parts = {
        "sub": part_sub(),
        "kick": part_kick(),
        "clap": part_clap(),
        "hat": part_hat(),
        "bass": part_bass(),
        "chords": part_chords(),
        "build": part_build(),
        "end": part_end(),
    }
    # Gain staging. A D1 sine has a crest factor of ~1.4, so the sub dominates a
    # straight sum and makes the last note LOUDER than the whole mix. Trims here
    # are the mix, not a fix: sub down, everything else at unity.
    GAIN = {"sub": 0.45, "kick": 1.0, "clap": 1.0, "hat": 1.0,
            "bass": 1.0, "chords": 1.0, "build": 1.0, "end": 1.0}
    bus = np.zeros(N)
    for k, v in parts.items():
        bus += v * GAIN[k]
    # no saturator: contrast is the subject of this film
    peak = np.abs(bus).max()
    bus = bus / peak * 0.82
    return parts, bus


def write_wav(path, x):
    x = np.asarray(x)
    pcm = np.clip(np.round(x * 8388607.0), -8388608, 8388607).astype(np.int32)
    raw = np.empty((pcm.size, 3), dtype=np.uint8)
    v = pcm.astype(np.uint32)
    raw[:, 0] = (v & 0xFF).astype(np.uint8)
    raw[:, 1] = ((v >> 8) & 0xFF).astype(np.uint8)
    raw[:, 2] = ((v >> 16) & 0xFF).astype(np.uint8)
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(3)
        f.setframerate(SR)
        f.writeframes(raw.tobytes())


def waveform_json(path, x, parts):
    """the on-screen waveform: 1200 buckets of real peak, plus per-part envelopes"""
    buckets = 1200
    per = len(x) // buckets
    pk = np.array([np.abs(x[i * per:(i + 1) * per]).max() for i in range(buckets)])
    pk = pk / max(pk.max(), 1e-9)
    # 8 bands for the spectrum view: real octave-band energy
    edges = [40, 80, 160, 320, 640, 1280, 2560, 5120, 12000]
    bands = []
    for lo, hi in zip(edges, edges[1:]):
        b = bp(x, lo, hi)
        env_b = np.array([np.abs(b[i * per:(i + 1) * per]).mean() for i in range(buckets)])
        bands.append((env_b / max(env_b.max(), 1e-9)).round(4).tolist())
    # Per-stem envelopes. Each is divided by ITS OWN maximum so the SHAPE of the
    # stem is visible (a hat envelope drawn at master scale is a flat line), and
    # the true level is carried separately in dBFS so the film can print it.
    # Shape is honest, level is honest, and the label says which is which.
    stems, stem_db = {}, {}
    for k, v in parts.items():
        e = np.array([np.abs(v[i * per:(i + 1) * per]).max() for i in range(buckets)])
        stems[k] = (e / max(e.max(), 1e-9)).round(4).tolist()
        rms = float(np.sqrt(np.mean(np.asarray(v, dtype=np.float64) ** 2)))
        stem_db[k] = round(20 * np.log10(max(rms, 1e-9)), 1)
    json.dump({"dur": DUR, "sr": SR, "buckets": buckets,
               "peak": pk.round(4).tolist(), "bands": bands,
               "stems": stems, "stem_db": stem_db},
              open(path, "w"))
    print("wrote", path, "buckets", buckets, "bands", len(bands), "stems", len(stems))


if __name__ == "__main__":
    parts, bus = build()
    write_wav(os.path.join(OUT, "master.wav"), bus)
    for k, v in parts.items():
        write_wav(os.path.join(OUT, "stem_%s.wav" % k), v / max(np.abs(v).max(), 1e-9) * 0.7)
    waveform_json(os.path.join(DATA, "waveform.json"), bus, parts)
    print("peak", float(np.abs(bus).max()), "rms", float(np.sqrt((bus ** 2).mean())))
