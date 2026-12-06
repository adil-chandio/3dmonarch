"""
SILENCE — score v2. This is the film's subject, not its background.

Design rules taken from the research (film.md "On music", sound.md, the
trailer/impact references):

  * A hit is FIVE layers, each owning one band, attacks aligned to the sample:
    transient (2-12 k), body (80-500), sub (25-70), tail (reverb), air (10 k+).
  * A riser is pitch automation + filter sweep + volume, and it peaks ON the
    frame of the cut, not near it.
  * 120 BPM at 30 fps = exactly 15 frames a beat, so every musical event can be
    written as an integer frame. `FRAME` below is the unit of the whole file.
  * Contrast is the drama: the arrangement is loud, the cut is -inf, and what
    returns is quieter than what left.
  * No synthesisers for the room: the bed is a real convolution of the score
    with a generated impulse response, so the space is one space.

Everything is deterministic (fixed seed) and reproducible.
"""
import json
import math
import os
import wave

import numpy as np

SR = 48000
DUR = 20.0
N = int(SR * DUR)
FPS = 30.0
FRAME = 1.0 / FPS
BPM = 120.0
BEAT = 60.0 / BPM            # 0.5 s
BAR = 4 * BEAT               # 2.0 s

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "assets", "audio")
DATA = os.path.join(HERE, "assets", "data")
SFX = os.path.join(HERE, "assets", "sfx")
os.makedirs(OUT, exist_ok=True)
os.makedirs(DATA, exist_ok=True)

rng = np.random.default_rng(0x51_1E_CE)   # fixed: every render is the same film


# ------------------------------------------------------------------ primitives
def fr(frame):
    """a musical position written in frames, returned in seconds"""
    return round(frame) * FRAME


def tarr(n):
    return np.arange(n) / SR


def sine(f, n, ph=0.0):
    return np.sin(2 * np.pi * f * tarr(n) + ph)


def saw(f, n, h=12):
    x = np.zeros(n)
    for k in range(1, h + 1):
        x += np.sin(2 * np.pi * k * f * tarr(n)) / k
    return x


def noise(n):
    return rng.standard_normal(n)


def onepole_lp(x, cutoff):
    a = math.exp(-2 * math.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = a * acc + (1 - a) * x[i]
        y[i] = acc
    return y


def onepole_hp(x, cutoff):
    return x - onepole_lp(x, cutoff)


def svf_bp(x, lo, hi):
    return onepole_lp(x, hi) - onepole_lp(x, lo)


def sweep_lp(x, cut0, cut1, curve=1.0):
    """a real filter sweep: the cutoff is a function of time, per sample.
    Implemented as a cascade of two one-poles whose coefficient moves, which is
    stable for the ranges used here and cheap enough for 20 s of audio."""
    n = len(x)
    k = (np.linspace(0, 1, n) ** curve)
    cut = cut0 + (cut1 - cut0) * k
    a = np.exp(-2 * np.pi * cut / SR)
    y = np.empty(n)
    acc1 = acc2 = 0.0
    for i in range(n):
        ai = a[i]
        acc1 = ai * acc1 + (1 - ai) * x[i]
        acc2 = ai * acc2 + (1 - ai) * acc1
        y[i] = acc2
    return y


def adsr(n, a=0.002, d=0.2, s=0.0, r=0.05, hold=None):
    i = tarr(n)
    total = n / SR
    e = np.minimum(1.0, i / max(a, 1e-6))
    if hold is None:
        e *= np.exp(-np.maximum(0.0, i - a) / max(d, 1e-6)) * (1 - s) + s
    else:
        rel_start = max(0.0, total - r)
        dec = np.exp(-np.maximum(0.0, i - a) / max(d, 1e-6)) * (1 - s) + s
        e = np.minimum(1.0, i / max(a, 1e-6)) * dec
        tail = i > rel_start
        e[tail] *= np.linspace(1, 0, tail.sum()) if tail.any() else 1
    return e


def place(buf, sig, t, gain=1.0):
    i = int(round(t * SR))
    if i >= len(buf) or i + len(sig) <= 0:
        return
    if i < 0:
        sig = sig[-i:]
        i = 0
    n = min(len(sig), len(buf) - i)
    if n > 0:
        buf[i:i + n] += sig[:n] * gain


def fade(sig, fin=0.004, fout=0.06):
    n = len(sig)
    e = np.ones(n)
    a, b = int(fin * SR), int(fout * SR)
    if a > 0:
        e[:a] = np.linspace(0, 1, a)
    if b > 0 and b < n:
        e[-b:] *= np.linspace(1, 0, b)
    return sig * e


def trim(sig, sec):
    return sig[: int(sec * SR)]


# ------------------------------------------------------------------ impulse response
def make_ir(sec=2.6, decay=3.2, pre=0.018):
    """A hall, generated: decorrelated stereo noise under an exponential, with a
    short pre-delay and a high-frequency roll-off. One space for the whole film,
    so every sound sits in the same room."""
    n = int(sec * SR)
    t = tarr(n)
    env = np.exp(-t / (sec / decay))
    ir = rng.standard_normal((n, 2)) * env[:, None]
    # early reflections: four taps, wide, quiet
    for d, g in ((0.011, 0.5), (0.019, 0.38), (0.031, 0.30), (0.047, 0.22)):
        k = int(d * SR)
        ir[k:k + 40] += rng.standard_normal((40, 2)) * g * 0.3
    ir = np.apply_along_axis(lambda ch: onepole_lp(ch, 6500), 0, ir)
    ir = np.vstack([np.zeros((int(pre * SR), 2)), ir])
    ir /= np.sqrt((ir ** 2).sum(axis=0, keepdims=True)) + 1e-12
    return ir


def convolve(x, ir):
    """FFT convolution, mono in -> stereo out"""
    n = len(x) + len(ir) - 1
    nfft = 1 << (n - 1).bit_length()
    X = np.fft.rfft(x, nfft)
    out = np.empty((len(x), 2))
    for c in range(2):
        Y = np.fft.irfft(X * np.fft.rfft(ir[:, c], nfft), nfft)
        out[:, c] = Y[:len(x)]
    return out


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


def re_pitch(sig, semitones):
    """pitch by resampling the pitch (length stays honest for short hits)"""
    r = 2 ** (semitones / 12)
    n = int(len(sig) / r)
    return np.interp(np.linspace(0, len(sig) - 1, n), np.arange(len(sig)), sig)


def stretch(sig, sec):
    n = int(sec * SR)
    return np.interp(np.linspace(0, len(sig) - 1, n), np.arange(len(sig)), sig)


# ------------------------------------------------------------------ the five-layer hit
def hit(t, sub_gain=1.0, body_gain=1.0, air_gain=1.0, pitch=0.0, length=1.8, tight=False):
    """An impact built to the spec: transient owns 2-12 k, body 80-500, sub 25-70,
    tail is the room. All layers start on the same sample, which is what makes it
    read as one event and not as a pile."""
    n = int(length * SR)
    out = np.zeros(n)
    # 1. sub: a pitch-dropping sine, 55 -> 34 Hz, the chest hit
    i = tarr(n)
    f = 55.0 * (34.0 / 55.0) ** np.minimum(1.0, i / 0.22)
    phase = 2 * np.pi * np.cumsum(f) / SR
    sub = np.sin(phase) * np.exp(-i / (0.075 if tight else 0.55)) * np.minimum(1, i / 0.004)
    out += sub * 0.95 * sub_gain
    # 2. body: a real impact sample, pitched, low-passed so it cannot fight the sub
    s = re_pitch(trim(sfx("impact-bass-1"), 0.28 if tight else 0.9), pitch - 2)
    s = onepole_lp(s, 520)
    s = fade(s, 0.0008, 0.02 if tight else 0.25)
    body = np.zeros(n)
    m = min(n, len(s))
    body[:m] = s[:m]
    out += body * 0.85 * body_gain
    # 3. transient: a click, high-passed, 1.5 ms
    c = trim(sfx("click"), 0.03)
    c = onepole_hp(c, 1800)
    c = c / (np.abs(c).max() + 1e-9)
    tr = np.zeros(n)
    m = min(n, len(c))
    tr[:m] = c[:m] * np.exp(-tarr(m) / 0.008)
    out += tr * 0.30
    # 4. air: a filtered noise breath on top, very short
    na = int(0.05 * SR) if tight else int(0.16 * SR)
    air = svf_bp(noise(na), 5200, 15000) * np.exp(-tarr(na) / 0.035)
    a = np.zeros(n)
    a[:na] = air * 0.20 * air_gain
    out += a
    return out


# ------------------------------------------------------------------ parts
def part_sub():
    """the floor: D1, felt. Sidechained to the kick in the mix, not here."""
    out = np.zeros(np.zeros(0).shape[0] + N)
    for t0, t1, g in ((0.0, 2.0, 0.30), (2.0, 8.0, 0.24), (8.0, 15.0, 0.26),
                      (15.0, 17.0, 0.20)):
        n = int((t1 - t0) * SR)
        i = tarr(n)
        e = np.minimum(1, i / 0.05) * np.minimum(1, (n / SR - i) / 0.3)
        place(out, np.sin(2 * np.pi * 36.71 * i) * e, t0, g)
    return out


def part_kick():
    """kick = the same impact, short and tight. 4-on-the-floor, 15-frame grid."""
    out = np.zeros(N)
    src = fade(trim(hit(0, length=0.30, sub_gain=1.0, body_gain=0.5, air_gain=0.2), 0.30), 0.0008, 0.08)
    src = src / (np.abs(src).max() + 1e-9) * 0.92
    # 60 frames = 2.0 s; one beat = 15 frames. Frame 450..464 (15.0..15.46) is the
    # empty bar: the arrangement drops out for one beat so the riser has a floor.
    for i in range(int((16.94 - 2.0) / BEAT) + 1):
        f = 60 + i * 15
        t = f * FRAME
        if 450 <= f < 465:
            continue
        place(out, src, t, 1.0 if t >= 8.0 else 0.82)
    return out


def part_clap():
    """snare: band-split noise (2 layers) + a real click for the transient"""
    out = np.zeros(N)
    for k in range(20):
        t = fr(180 + k * 30)         # 6.0 s, every 1 s
        if t > 16.9:
            break
        n = int(0.30 * SR)
        v = svf_bp(noise(n), 900, 3600) * np.exp(-tarr(n) / 0.055) * 0.55
        v += svf_bp(noise(n), 200, 900) * np.exp(-tarr(n) / 0.10) * 0.40
        c = onepole_hp(trim(sfx("click"), 0.02), 2500)
        c = np.zeros(n) + np.pad(c / (np.abs(c).max() + 1e-9), (0, max(0, n - len(c))))[:n]
        v += c * 0.18
        place(out, fade(v, 0.0008, 0.05), t + fr(0.25), 0.62 if t >= 15.0 else 0.42)
    return out


def part_hat():
    out = np.zeros(N)
    t = fr(60)
    k = 0
    while t < 16.94:
        n = int(0.05 * SR)
        v = svf_bp(noise(n), 6000, 16000) * np.exp(-tarr(n) / 0.014)
        place(out, fade(v, 0.0004, 0.008), t, 0.10 + 0.035 * (k % 2))
        t = round(t / FRAME + 7.5) * FRAME
        k += 1
    return out


def part_bass():
    """D2 walking. A saw through a low-pass whose cutoff opens across the film."""
    out = np.zeros(N)
    notes = [(5.0, 1.0, 73.42), (6.0, 1.0, 73.42), (7.0, 0.5, 87.31), (7.5, 0.5, 98.0),
             (8.0, 1.0, 73.42), (9.0, 1.0, 73.42), (10.0, 1.0, 87.31), (11.0, 1.0, 73.42),
             (12.0, 1.0, 73.42), (13.0, 1.0, 98.0), (14.0, 1.0, 87.31), (15.0, 1.0, 73.42),
             (16.0, 0.9, 73.42)]
    for t0, dur, f in notes:
        n = int(dur * SR * 0.9)
        i = tarr(n)
        v = saw(f, n, h=8) * 0.5 + sine(f, n) * 0.5
        cutoff = 420 + 900 * (t0 / 17.0) ** 1.6
        v = onepole_lp(v, cutoff)
        e = np.minimum(1, i / 0.008) * np.exp(-np.maximum(0, i - 0.008) / 0.28)
        e *= np.minimum(1, (n / SR - i) / 0.04)
        place(out, v * e, t0, 0.42)
    return out


D3, F3, A3, Bb3, C4, D4, E4, F4, A4 = (146.83, 174.61, 220.0, 233.08, 261.63,
                                      293.66, 329.63, 349.23, 440.0)


def part_chords():
    """the harmony, and the one chord that outlives the arrangement"""
    out = np.zeros(N)
    E = 0.011

    def pad(t0, t1, freqs, w=1.0, attack=0.9, rel=0.7, bright=0.0):
        n = int((t1 - t0) * SR)
        if n <= 0:
            return
        i = tarr(n)
        e = np.minimum(1, i / attack) * np.minimum(1, (n / SR - i) / rel)
        v = np.zeros(n)
        for f, wt in freqs:
            for d, wd in ((-0.55, 1.0), (0.0, 1.0), (0.45, 0.8)):
                v += saw(f + d, n, h=9) * E * 0.34 * wt * wd
            v += sine(f * 2, n) * E * 0.05 * wt
        if bright:
            k = np.linspace(0.2, 1.0, n) ** 1.25
            v *= (1 - bright) + bright * k
        place(out, v * e * w, t0)

    pad(0.0, 2.0, [(D3, 1.0), (A3, 0.85), (E4, 0.6)], w=0.52, attack=1.4, bright=0.2)
    pad(2.0, 8.0, [(D3, 1.0), (A3, 0.9), (E4, 0.7), (F4, 0.45)], w=0.78, bright=0.42)
    pad(8.0, 12.0, [(Bb3, 1.0), (D4, 0.95), (F4, 0.85), (A4, 0.55)], w=1.02, bright=0.68)
    pad(12.0, 15.0, [(F3, 1.0), (C4, 0.95), (E4, 0.85), (A4, 0.7)], w=1.18, bright=0.62)
    pad(15.0, 17.0, [(A3, 1.0), (D4, 0.9), (E4, 0.75)], w=1.34, attack=0.5, bright=0.32)
    # 17.0: the chord that keeps ringing into the hole. It is NOT cut: it decays,
    # which is why the silence after it sounds like a room and not like a mute.
    pad(17.0, 20.0, [(D3, 0.6), (A3, 0.5), (F4, 0.38)], w=0.55, attack=0.02, rel=2.6, bright=0.12)
    return out


def part_build():
    """15.0 -> 17.0: the riser. Pitch automation + filter sweep + volume, and its
    peak lands exactly on frame 510 (17.000 s), which is the cut."""
    out = np.zeros(N)
    t0, t1 = 15.0, 17.0
    n = int((t1 - t0) * SR)
    i = tarr(n)
    k = i / (t1 - t0)
    # noise, opened by a sweep that ends wide
    nr = noise(n)
    v = sweep_lp(nr, 250, 9000, curve=2.0) * (k ** 2.2) * 0.55
    # a tonal riser one octave down, so the build has a pitch and not only noise
    f = 110.0 * (2 ** (2.0 * k ** 1.8))
    ph = 2 * np.pi * np.cumsum(f) / SR
    v += np.sin(ph) * (k ** 2.6) * 0.16
    # a sub swell under it
    v += np.sin(2 * np.pi * 36.71 * i) * (k ** 3.0) * 0.22
    place(out, v, t0)
    return out


def part_end():
    """18.40: the one note that survives. It is the same D, an octave up from the
    sub, played by the same real sample, pitched, and it decays instead of ending."""
    out = np.zeros(N)
    s = re_pitch(trim(sfx("impact-bass-1"), 2.2), 5)
    s = onepole_lp(s, 1400)
    s = fade(s, 0.004, 1.2)
    place(out, s, 18.40, 0.62)
    # a thin high harmonic so it reads on a phone speaker
    n = int(1.6 * SR)
    i = tarr(n)
    place(out, sine(220.0, n) * np.exp(-i / 0.5) * np.minimum(1, i / 0.01), 18.40, 0.085)
    return out


def part_room():
    """the bed. Not a pad: a quiet, filtered noise floor with a slow filter
    movement, so the film has a room from frame 0 and the drop is a real drop."""
    n = N
    x = noise(n)
    x = sweep_lp(x, 400, 900, curve=0.8) * 0.5 + sweep_lp(x, 120, 260, curve=1.2) * 0.5
    k = np.linspace(0, 1, n)
    g = 0.020 * (0.6 + 0.4 * k)
    # 17.0: the room goes with everything else. 12 ms fade, not a ramp: the cut
    # is the point, and a room tone that survives it is mud, not atmosphere.
    cut = int(17.0 * SR)
    if cut < n:
        g[cut:] = 0.0
        g[cut - 6:cut] *= np.linspace(1, 0, 6)
    return x * g


def part_ui():
    """the foley: every cut, every arrival, from real samples, pitched and placed.
    This is the layer that makes the picture feel physical."""
    out = np.zeros(N)

    def whoosh(t, semis=0, g=0.5, sec=0.38):
        s = sfx("whoosh")
        s = stretch(trim(s, 0.7), sec)
        s = re_pitch(s, semis)
        s = onepole_hp(s, 220)
        place(out, fade(s, 0.01, 0.12), t - sec * 0.62, g)

    def click(t, g=0.35, semis=0):
        c = onepole_hp(trim(sfx("click"), 0.05), 1200)
        c = re_pitch(c, semis)
        place(out, c / (np.abs(c).max() + 1e-9) * g, t)

    def tick(t, g=0.14):
        s = onepole_hp(trim(sfx("key-press"), 0.035), 3000)
        place(out, s / (np.abs(s).max() + 1e-9) * g, t)

    def pop(t, g=0.30, semis=0):
        s = re_pitch(trim(sfx("pop"), 0.10), semis)
        place(out, s / (np.abs(s).max() + 1e-9) * g, t)

    # 0.00 title: the film's first sound is the room, then a single hit at 0.60
    whoosh(fr(2), semis=-5, g=0.30, sec=0.30)
    hit_at = fr(4)
    # 2.0 claim: whoosh into the band, then 5 ticks as the number climbs
    whoosh(fr(70), semis=2, g=0.34, sec=0.34)
    for k in range(6):
        tick(fr(76 + k * 2), g=0.10 + 0.02 * k)
    pop(fr(90), g=0.34, semis=3)
    # 6.0 the split: a down-whoosh, then 8 ticks landing one per stem row
    whoosh(fr(176), semis=-8, g=0.42, sec=0.46)
    for r in range(8):
        click(fr(180 + r * 3), g=0.16, semis=-4 + r)
    # 13.0 recombine: an up-whoosh and one clean hit
    whoosh(fr(388), semis=7, g=0.40, sec=0.42)
    # 15.0 the build has no foley: the riser is the sound
    # 17.0 THE CUT: whoosh peaks on 510, the hit lands on 510, then nothing
    whoosh(fr(499), semis=-10, g=0.55, sec=0.42)
    # 18.40 the return: a soft click, no impact, so it reads as a note and not a hit
    click(fr(552), g=0.10, semis=-7)
    # 19.0 the end card: one quiet pop as the line lands, nothing after
    pop(fr(567), g=0.16, semis=-2)
    return out


# ------------------------------------------------------------------ mix
def sidechain(env_src, depth=0.55, release=0.16):
    """duck the bed under each kick: the difference between a mix and a pile"""
    n = len(env_src)
    e = np.abs(env_src)
    # a fast attack, exponential release envelope
    out = np.empty(n)
    acc = 0.0
    a_rel = math.exp(-1.0 / (release * SR))
    for i in range(n):
        x = e[i]
        acc = x if x > acc else acc * a_rel
        out[i] = 1.0 - depth * min(1.0, acc * 6.0)
    return out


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
        "room": part_room(),
        "ui": part_ui(),
    }
    # --- the impacts, placed by hand, because they ARE the film
    imp = np.zeros(N)
    place(imp, hit(0, sub_gain=1.0, body_gain=0.9, air_gain=1.0), 0.60, 0.42)      # the title
    place(imp, hit(0, sub_gain=0.7, body_gain=0.7, air_gain=0.6, length=1.2), 2.00, 0.30)  # claim
    place(imp, hit(0, sub_gain=0.55, body_gain=0.6, air_gain=0.5, length=1.0), 6.00, 0.26)  # split
    place(imp, hit(0, sub_gain=0.7, body_gain=0.75, air_gain=0.6, length=1.4), 13.00, 0.32) # recombine
    # THE CUT: the biggest event in the film, and it is a hole.
    # The hit is 105 ms and hard-gated at 40 ms, because a hit that keeps
    # ringing after its own cut is not a cut. 17.000 is the loudest instant in
    # the film and 17.040 is already gone.
    cut_hit = hit(0, sub_gain=0.9, body_gain=1.0, air_gain=1.0, pitch=-4, length=0.105,
                  tight=True)
    # a 3 ms fade-out at 17.040 so there is no sample click, and then: nothing
    cut_hit = cut_hit * np.minimum(1.0, np.maximum(0.0, (0.040 - tarr(len(cut_hit))) / 0.003))
    place(imp, cut_hit, 17.00, 0.80)

    # --- stems (what the film draws) vs bus (what you hear)
    stems = {k: v for k, v in parts.items()}
    stems["impact"] = imp

    bus = sum(parts[k] * g for k, g in
              dict(sub=0.55, kick=0.95, clap=0.9, hat=0.9, bass=0.85,
                   chords=0.95, build=0.95, end=1.0, room=1.0, ui=0.85).items())
    bus += imp

    # sidechain the tonal bed against the kick
    duck = sidechain(parts["kick"], depth=0.42, release=0.12)
    for k in ("sub", "chords", "room", "bass"):
        bus += (parts[k] * dict(sub=0.55, chords=0.95, room=1.0, bass=0.85)[k]) * (duck - 1.0)

    # the room: one convolution shared by the whole score
    ir = make_ir()
    # The reverb is part of the ARRANGEMENT, so it stops with it. Without this
    # the hall keeps the old chord ringing across the cut and the silence is not
    # silent — the single most important fix in the mix.
    send = parts["chords"] * 0.16 + parts["build"] * 0.08 + imp * 0.20 + parts["end"] * 0.30
    send[int(17.02 * SR):] = 0.0
    send[int(17.00 * SR):int(17.02 * SR)] *= np.linspace(1, 0, int(0.02 * SR))
    wet = convolve(send, ir) * 0.45
    # the tail of everything BEFORE 17.0 must not ring into the hole either
    g = int(17.06 * SR)
    if g < len(wet):
        wet[g:] *= (np.linspace(1, 0, len(wet) - g) ** 0.25)[:, None]
    bus_st = np.stack([bus, bus], axis=1) + wet

    # normalise: peak 0.82, and the last note must not be louder than the mix
    pk = np.abs(bus_st).max()
    bus_st = bus_st / pk * 0.82
    return stems, bus_st, ir


# ------------------------------------------------------------------ output
def write_wav24(path, x):
    """24-bit, and stereo only if the signal is stereo"""
    x = np.asarray(x)
    if x.ndim == 1:
        x = x[:, None]
    ch = x.shape[1]
    pcm = np.clip(np.round(x * 8388607.0), -8388608, 8388607).astype(np.int32)
    u = pcm.astype(np.uint32).reshape(-1)
    raw = np.empty((u.size, 3), dtype=np.uint8)
    raw[:, 0] = (u & 0xFF).astype(np.uint8)
    raw[:, 1] = ((u >> 8) & 0xFF).astype(np.uint8)
    raw[:, 2] = ((u >> 16) & 0xFF).astype(np.uint8)
    with wave.open(path, "wb") as f:
        f.setnchannels(ch)
        f.setsampwidth(3)
        f.setframerate(SR)
        f.writeframes(raw.tobytes())


def waveform_json(path, mono, stems):
    """The film draws 1200 real buckets of the master, 8 octave bands, and a
    per-stem envelope for each of the ten parts (shape normalised, level in dBFS
    carried separately, so the drawing is honest twice)."""
    buckets = 1200
    per = len(mono) // buckets
    pk = np.array([np.abs(mono[i * per:(i + 1) * per]).max() for i in range(buckets)])
    bands = []
    for lo, hi in ((20, 60), (60, 120), (120, 250), (250, 500),
                   (500, 1000), (1000, 2500), (2500, 6000), (6000, 16000)):
        b = svf_bp(mono, lo, hi)
        env = np.array([np.abs(b[i * per:(i + 1) * per]).mean() for i in range(buckets)])
        bands.append((env / max(env.max(), 1e-9)).round(4).tolist())

    stem_env, stem_db = {}, {}
    for k, v in stems.items():
        e = np.array([np.abs(v[i * per:(i + 1) * per]).max() for i in range(buckets)])
        stem_env[k] = (e / max(e.max(), 1e-9)).round(4).tolist()
        rms = float(np.sqrt(np.mean(np.asarray(v, dtype=np.float64) ** 2)))
        stem_db[k] = round(20 * np.log10(max(rms, 1e-9)), 1)

    # energy curve for the camera: how loud the film is at each frame
    energy = []
    for i in range(buckets):
        seg = mono[i * per:(i + 1) * per]
        energy.append(round(float(np.sqrt(np.mean(seg.astype(np.float64) ** 2))), 5))

    json.dump({"dur": DUR, "sr": SR, "fps": FPS, "bpm": BPM,
               "buckets": buckets, "peak": pk.round(4).tolist(), "bands": bands,
               "stems": stem_env, "stem_db": stem_db, "energy": energy},
              open(path, "w"))
    print("wrote", path, "buckets", buckets, "stems", len(stems))


def main():
    import time
    t0 = time.time()
    stems, bus, ir = build()
    print("built in %.1f s" % (time.time() - t0))
    mono = bus.mean(axis=1)
    peak = float(np.abs(bus).max())
    rms = float(np.sqrt(np.mean(mono.astype(np.float64) ** 2)))
    print("peak %.3f  rms %.4f" % (peak, rms))
    write_wav24(os.path.join(OUT, "master.wav"), bus)
    for k, v in stems.items():
        write_wav24(os.path.join(OUT, "stem_%s.wav" % k), v)
    waveform_json(os.path.join(DATA, "waveform.json"), mono, stems)
    # a little verification the film can trust
    def r(a, b):
        seg = mono[int(a * SR):int(b * SR)]
        return float(np.sqrt(np.mean(seg.astype(np.float64) ** 2)))
    print("build 12-17 %.4f   cut 17.05-17.4 %.5f   silence 17.5-18.3 %.5f" %
          (r(12, 17), r(17.05, 17.4), r(17.5, 18.3)))
    b, rt = r(12, 17), r(18.45, 19.6)
    print("return vs build: %+.2f dB" % (20 * math.log10(max(rt, 1e-9) / max(b, 1e-9))))


if __name__ == "__main__":
    main()
