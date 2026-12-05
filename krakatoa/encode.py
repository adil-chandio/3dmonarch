#!/usr/bin/env python3
"""
encode.py — frame sequence + mastered mix -> the deliverable MP4.

The audio path is deliberately boring, because boring is what survives
measurement:

  1. mix the stems into a **float32** bus. Anything else clips silently: eight
     stems summing past 0 dBFS in an integer format lose their peaks, and every
     loudness reading after that is fiction.
  2. measure the bus (EBU R128 integrated + true peak).
  3. master with ONE constant gain + one limiter. No loudnorm in dynamic mode:
     this is a ten-second film, and gain-riding is audible as pumping.
  4. encode AAC, then **measure the encoded audio** and correct. AAC is lossy
     and overshoots the peak of its input, so the only number worth trusting is
     the one taken off the file that ships.
  5. mux video + the calibrated audio and verify the final MP4.

Video: x264 High, BT.709, CRF 14, 1 s keyframe interval so every cut lands on a
frame boundary when the file is scrubbed or re-cut.
"""

import json
import math
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FRAMES = os.path.join(HERE, ".hyperframes", "artifacts", "frames")
AUDIO = os.path.join(HERE, "assets", "audio")
OUT_DIR = os.path.join(HERE, "renders")
OUT = os.path.join(OUT_DIR, "krakatoa-10s.mp4")
MIX = os.path.join(OUT_DIR, "mix.wav")
MASTER = os.path.join(OUT_DIR, "mix-master.wav")
TEMP_AAC = os.path.join(OUT_DIR, "mix.aac.m4a")
VIDEO_ONLY = os.path.join(OUT_DIR, "video-only.mp4")

FPS = 30
DUR = 10.0
TARGET_I = -14.0     # delivery loudness
TARGET_TP = -1.0     # ceiling measured off the encoded file
AAC_OVERSHOOT = 0.8  # measured: ffmpeg's AAC adds this much peak to a limited signal
LIMIT_CEIL = TARGET_TP - AAC_OVERSHOOT - 0.2  # -2.7 dB
LOOKAHEAD_MS = 6.0
RELEASE_MS = 140.0

# stem -> (offset seconds, gain). Every hit lands on a picture change.
STEMS = [
    ("music.wav", 0.00, 0.56),    # bed, already ducked under the blast
    ("boom.wav", 0.00, 0.46),     # 0.00  the number arrives
    ("paper.wav", 1.20, 0.45),    # 1.20  the sheet hits the desk
    ("whoosh.wav", 3.02, 0.22),   # 3.05  the slab wipes
    ("hit.wav", 3.05, 0.52),      # 3.05  the word lands
    ("swell.wav", 5.72, 0.50),    # 6.50  rises into the launch
    ("blast.wav", 6.50, 0.78),    # 6.50  the wave leaves the volcano
    ("toll.wav", 9.00, 0.62),     # 9.00  the toll
]


def ffmpeg():
    try:
        import imageio_ffmpeg  # noqa: PLC0415

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pass
    exe = shutil.which("ffmpeg")
    if not exe:
        sys.exit("ffmpeg not found: pip install imageio-ffmpeg")
    return exe


def run(cmd, out="err"):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit(f"command failed:\n{' '.join(cmd)}\n\n{p.stderr[-4000:]}")
    if out == "both":
        return (p.stdout or "") + (p.stderr or "")
    return p.stderr if out == "err" else p.stdout


def loudness(ff, path):
    """integrated LUFS + true peak of a file, from a full EBU R128 scan"""
    err = run([ff, "-hide_banner", "-nostats", "-i", path, "-vn",
               "-af", "ebur128=peak=true", "-f", "null", "-"])
    i = re.findall(r"Integrated loudness:\s*I:\s*(-?\d+\.\d+) LUFS", err)
    t = re.findall(r"True peak:\s*Peak:\s*(-?\d+\.\d+) dBFS", err)
    l = re.findall(r"Loudness range:\s*LRA:\s*(-?\d+\.\d+) LU", err)
    # the LAST match is the summary; earlier ones are the running display
    return (float(i[-1]) if i else -99.0,
            float(t[-1]) if t else 0.0,
            float(l[-1]) if l else 0.0)


# ---------------------------------------------------------------- mix
def build_mix(ff):
    cmd = [ff, "-hide_banner", "-loglevel", "error", "-y"]
    for name, off, _ in STEMS:
        cmd += ["-itsoffset", f"{off:.3f}", "-i", os.path.join(AUDIO, name)]
    chain = ";".join(
        f"[{i}:a]volume={gain:.2f}[s{i}]" for i, (_, _, gain) in enumerate(STEMS)
    )
    inputs = "".join(f"[s{i}]" for i in range(len(STEMS)))
    # high-pass the sub rumble that only eats headroom, then a gentle glue.
    # Float output: nothing may clip before it has been measured.
    chain += (
        f";{inputs}amix=inputs={len(STEMS)}:duration=longest:normalize=0,"
        f"atrim=0:{DUR},asetpts=N/SR/TB,"
        f"highpass=f=34,"
        f"acompressor=threshold=-20dB:ratio=2.5:attack=8:release=180:knee=6:makeup=1,"
        f"aformat=sample_fmts=flt:sample_rates=48000:channel_layouts=stereo[out]"
    )
    cmd += ["-filter_complex", chain, "-map", "[out]", "-c:a", "pcm_f32le", MIX]
    run(cmd)


# ---------------------------------------------------------------- master
def read_float(ff, path):
    import numpy as np

    p = subprocess.run([ff, "-hide_banner", "-loglevel", "error", "-i", path,
                        "-f", "f32le", "-acodec", "pcm_f32le", "-"],
                       capture_output=True)
    if p.returncode != 0:
        sys.exit(p.stderr.decode()[-2000:])
    return np.frombuffer(p.stdout, dtype="<f4").astype(np.float64).reshape(-1, 2)


def write_wav24(path, a):
    """24-bit PCM: each sample is three little-endian bytes, sign preserved."""
    import numpy as np

    import wave as _w
    pcm = np.clip(np.round(a * 8388607.0), -8388608, 8388607).astype(np.int32)
    raw = np.empty((pcm.size, 3), dtype=np.uint8)
    v = pcm.reshape(-1).astype(np.uint32)
    raw[:, 0] = (v & 0xFF).astype(np.uint8)
    raw[:, 1] = ((v >> 8) & 0xFF).astype(np.uint8)
    raw[:, 2] = ((v >> 16) & 0xFF).astype(np.uint8)
    with _w.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(3)
        w.setframerate(48000)
        w.writeframes(raw.tobytes())


def true_peak_db(a):
    """4x windowed-sinc oversample, then the honest peak of the reconstruction"""
    import numpy as np

    n = len(a)
    up = np.zeros((n * 4, 2))
    up[::4] = a
    taps = 24
    k = np.arange(-taps, taps + 1)
    win = np.hanning(len(k))
    for ph in range(4):
        h = np.sinc(k - ph / 4.0) * win
        h /= h.sum()
        for c in range(2):
            y = np.convolve(up[:, c], h, mode="same")
            up[ph::4, c] = y[ph::4]
    return 20 * np.log10(max(float(np.abs(up).max()), 1e-12))


def _limit_once(a, ceil_db, sr, look_ms, release_ms, np):
    from numpy.lib.stride_tricks import sliding_window_view

    ceil = 10 ** (ceil_db / 20.0)
    pk = np.abs(a).max(axis=1)
    la = max(1, int(sr * look_ms / 1000))
    rel = max(1, int(sr * release_ms / 1000))
    padded = np.pad(pk, (0, la), mode="edge")
    future = sliding_window_view(padded, la + 1).max(axis=1)[: len(pk)]
    need = np.minimum(1.0, ceil / np.maximum(future, 1e-12))
    coef = 1.0 - np.exp(-1.0 / rel)
    env = np.empty_like(need)
    acc = 1.0
    for i in range(len(need)):
        acc = need[i] if need[i] < acc else acc + coef * (need[i] - acc)
        env[i] = acc
    return a * env[:, None]


def limit_audio(a, ceil_db, sr=48000, look_ms=LOOKAHEAD_MS, release_ms=RELEASE_MS):
    """true-peak brickwall.

    ffmpeg's alimiter leaves inter-sample peaks above its own ceiling, so the
    ceiling is enforced here: upsample 4x with a windowed sinc, limit at 4x so
    the reconstructed waveform cannot exceed the ceiling, decimate, then limit
    once more at the native rate so the delivered samples are inside it too.
    Deterministic — same input, byte-identical output.
    """
    import numpy as np

    up = _resample4(a, np)
    up = _limit_once(up, ceil_db, sr * 4, look_ms, release_ms, np)
    dec = up[::4]
    return _limit_once(dec, ceil_db, sr, look_ms * 0.0, release_ms, np)


def _resample4(a, np):
    """4x zero-stuff + windowed-sinc interpolation (polyphase)."""
    taps = 24
    k = np.arange(-taps, taps + 1)
    win = np.hanning(len(k))
    n = len(a)
    up = np.zeros((n * 4, 2))
    for ph in range(4):
        h = np.sinc(k - ph / 4.0) * win
        h /= h.sum()
        for c in range(2):
            z = np.zeros(n * 4)
            z[ph::4] = a[:, c]
            y = np.convolve(z, h, mode="same")
            up[ph::4, c] = y[ph::4]
    return up


def calibrate(ff):
    """master -> AAC -> measure the encoded file -> correct, until it spec's.

    AAC reframes the signal and can overshoot the peak of its input, so the
    only number worth trusting is the one taken off the compressed file. The
    limiter is also given a true-peak ceiling rather than a sample ceiling:
    it oversamples 4x, limits, and decimates, which is what stops inter-sample
    overshoot rather than merely hiding it.
    """
    import numpy as np

    bus = read_float(ff, MIX)
    bi, btp, _ = loudness(ff, MIX)
    print(f"  bus     {bi:6.2f} LUFS   {btp:6.2f} dBTP   ceiling {LIMIT_CEIL:.2f}")

    gain = TARGET_I - bi
    hist = []
    for attempt in range(6):
        sig = limit_audio(bus * 10 ** (gain / 20.0), LIMIT_CEIL)
        write_wav24(MASTER, sig)
        run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", MASTER,
             "-c:a", "aac", "-b:a", "320k", "-ar", "48000", TEMP_AAC])
        ai, atp, alra = loudness(ff, TEMP_AAC)
        hist.append((abs(ai - TARGET_I), ai, atp, gain))
        print(f"  try {attempt}   gain {gain:+6.2f} dB  -> {ai:6.2f} LUFS  "
              f"{atp:5.2f} dBTP  LRA {alra:4.1f}")
        if abs(ai - TARGET_I) <= 0.15 and atp <= TARGET_TP:
            return gain, ai, atp
        # loudness is linear in gain unless the limiter is working; when the
        # peak is the binding constraint, lift the ceiling a hair instead
        if atp <= TARGET_TP - 0.5:
            gain += TARGET_I - ai
        else:
            gain += (TARGET_I - ai) * 0.5
    hist.sort()
    _, ai, atp, gain = hist[0]
    sig = limit_audio(bus * 10 ** (gain / 20.0), LIMIT_CEIL)
    write_wav24(MASTER, sig)
    run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", MASTER,
         "-c:a", "aac", "-b:a", "320k", "-ar", "48000", TEMP_AAC])
    print(f"  settle  gain {gain:+6.2f} dB  -> {ai:6.2f} LUFS {atp:5.2f} dBTP")
    return gain, ai, atp


# ---------------------------------------------------------------- picture
def encode_video(ff):
    run([ff, "-hide_banner", "-loglevel", "error", "-y",
         "-framerate", str(FPS), "-i", os.path.join(FRAMES, "f%04d.png"),
         "-c:v", "libx264", "-profile:v", "high", "-level", "4.2",
         "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p",
         "-x264-params", f"keyint={FPS}:min-keyint={FPS}:scenecut=0",
         "-color_primaries", "bt709", "-color_trc", "bt709",
         "-colorspace", "bt709", "-color_range", "tv",
         "-movflags", "+faststart", VIDEO_ONLY])


def mux(ff):
    run([ff, "-hide_banner", "-loglevel", "error", "-y",
         "-i", VIDEO_ONLY, "-i", TEMP_AAC,
         "-map", "0:v", "-map", "1:a", "-c", "copy",
         "-shortest", "-t", f"{DUR}", OUT])


def verify(ff):
    i, tp, lra = loudness(ff, OUT)
    err = run([ff, "-hide_banner", "-i", OUT, "-f", "null", "-"], out="both")
    dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", err)
    secs = int(dur.group(1)) * 3600 + int(dur.group(2)) * 60 + float(dur.group(3)) if dur else 0.0
    vid = re.search(r"Video:\s*h264\s*\(([^)]+)\)[^,]*,\s*(\w+),\s*(\d+)x(\d+)", err)
    aud = re.search(r"Audio:\s*([\w-]+)[^,]*,\s*(\d+) Hz,\s*(\w+)", err)
    print(f"out       {OUT}")
    print(f"size      {os.path.getsize(OUT) / 1e6:.1f} MB")
    print(f"duration  {secs:.2f} s")
    print(f"video     {'h264 ' + vid.group(1) if vid else '?'} "
          f"{vid.group(3) + 'x' + vid.group(4) if vid else '?'}")
    print(f"audio     {(aud.group(1) if aud else '?')} "
          f"{(aud.group(2) + ' Hz ' + aud.group(3)) if aud else ''}")
    print(f"loudness  {i:.1f} LUFS  (target {TARGET_I})")
    print(f"truepeak  {tp:.1f} dBFS  (ceiling {TARGET_TP})")
    print(f"lra       {lra:.1f} LU")
    ok = abs(i - TARGET_I) <= 0.4 and tp <= TARGET_TP + 0.05 and abs(secs - DUR) < 0.02
    print("status    " + ("PASS" if ok else "CHECK"))
    return ok


if __name__ == "__main__":
    if not os.path.isdir(FRAMES):
        sys.exit(f"no frames in {FRAMES} — run render.py first")
    os.makedirs(OUT_DIR, exist_ok=True)
    f = ffmpeg()
    print("mixing…", flush=True)
    build_mix(f)
    print("mastering…", flush=True)
    calibrate(f)
    print("encoding video…", flush=True)
    encode_video(f)
    print("muxing…", flush=True)
    mux(f)
    verify(f)
    for tmp in (MIX, MASTER, TEMP_AAC, VIDEO_ONLY):
        if os.path.exists(tmp):
            os.remove(tmp)
