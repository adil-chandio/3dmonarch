#!/usr/bin/env python3
"""
encode.py — frame sequence + mastered mix -> the deliverable MP4.

Two-pass loudness normalisation (target -14 LUFS integrated, -1.2 dBTP),
then x264 High / BT.709 at CRF 14 with a fixed 1 s keyframe interval so the
cuts land on frame boundaries when the file is scrubbed or re-cut.
"""

import json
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

FPS = 30
DUR = 10.0
TARGET_I, TARGET_TP, TARGET_LRA = -14.0, -1.2, 9.0

# stem -> (offset seconds, gain). Every hit lands on a picture change.
STEMS = [
    ("music.wav", 0.00, 0.30),   # bed, ducked in the mix chain
    ("hit.wav", 0.05, 0.80),     # hook slam
    ("paper.wav", 1.35, 0.30),   # the logbook falls in
    ("whoosh.wav", 3.30, 0.50),  # title slams
    ("swell.wav", 4.55, 0.55),   # the number counts
    ("blast.wav", 7.55, 1.00),   # the globe / blast
    ("boom.wav", 8.95, 0.70),    # end card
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


def run(cmd, capture_stderr=True):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit(f"command failed:\n{' '.join(cmd)}\n\n{p.stderr[-4000:]}")
    return p.stderr if capture_stderr else p.stdout


def build_mix(ff):
    cmd = [ff, "-hide_banner", "-loglevel", "error", "-y"]
    for name, off, _ in STEMS:
        cmd += ["-itsoffset", f"{off:.3f}", "-i", os.path.join(AUDIO, name)]
    chain = ";".join(
        f"[{i}:a]volume={gain:.2f}[s{i}]" for i, (_, _, gain) in enumerate(STEMS)
    )
    inputs = "".join(f"[s{i}]" for i in range(len(STEMS)))
    chain += (
        f";{inputs}amix=inputs={len(STEMS)}:duration=longest:normalize=0,"
        f"atrim=0:{DUR},asetpts=N/SR/TB,"
        f"aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[out]"
    )
    cmd += ["-filter_complex", chain, "-map", "[out]", "-c:a", "pcm_s24le", MIX]
    run(cmd)


def measure(ff):
    err = run(
        [
            ff, "-hide_banner", "-nostats", "-i", MIX,
            "-af", f"loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}:print_format=json",
            "-f", "null", "-",
        ]
    )
    blob = err[err.rfind("{") : err.rfind("}") + 1]
    return json.loads(blob)


def master(ff, m):
    af = (
        f"loudnorm=I={TARGET_I}:TP={TARGET_TP}:LRA={TARGET_LRA}"
        f":measured_I={m['input_i']}:measured_TP={m['input_tp']}"
        f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}"
        f":offset={m['target_offset']}:linear=true,"
        f"alimiter=limit=0.945,aresample=48000"
    )
    run([ff, "-hide_banner", "-loglevel", "error", "-y", "-i", MIX, "-af", af,
         "-c:a", "pcm_s24le", MASTER])


def encode(ff):
    run(
        [
            ff, "-hide_banner", "-loglevel", "error", "-y",
            "-framerate", str(FPS), "-i", os.path.join(FRAMES, "f%04d.png"),
            "-i", MASTER,
            "-map", "0:v", "-map", "1:a",
            "-c:v", "libx264", "-profile:v", "high", "-level", "4.2",
            "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p",
            "-x264-params", f"keyint={FPS}:min-keyint={FPS}:scenecut=0",
            "-color_primaries", "bt709", "-color_trc", "bt709",
            "-colorspace", "bt709", "-color_range", "tv",
            "-movflags", "+faststart",
            "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
            "-shortest", "-t", f"{DUR}", OUT,
        ]
    )


def verify(ff):
    err = run([ff, "-hide_banner", "-nostats", "-i", OUT,
               "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"])
    fmt = lambda m: m.group(1) if m else "?"  # noqa: E731
    loud = re.search(r"Integrated loudness:\s*I:\s*(-?\d+\.\d+) LUFS", err) or \
           re.search(r"I:\s*(-?\d+\.\d+) LUFS", err)
    peak = re.search(r"True peak:\s*Peak:\s*(-?\d+\.\d+) dBFS", err) or \
           re.search(r"Peak:\s*(-?\d+\.\d+) dBFS", err)
    print(f"out      {OUT}")
    print(f"size     {os.path.getsize(OUT) / 1e6:.1f} MB")
    print(f"loudness {fmt(loud)} LUFS  (target {TARGET_I})")
    print(f"truepeak {fmt(peak)} dBFS  (target <= {TARGET_TP})")


if __name__ == "__main__":
    if not os.path.isdir(FRAMES):
        sys.exit(f"no frames in {FRAMES} — run render.py first")
    os.makedirs(OUT_DIR, exist_ok=True)
    f = ffmpeg()
    print("mixing…", flush=True)
    build_mix(f)
    print("measuring…", flush=True)
    m = measure(f)
    print(f"  input {m['input_i']} LUFS / {m['input_tp']} dBTP / LRA {m['input_lra']}")
    master(f, m)
    print("encoding…", flush=True)
    encode(f)
    verify(f)
    for tmp in (MIX, MASTER):
        if os.path.exists(tmp):
            os.remove(tmp)
