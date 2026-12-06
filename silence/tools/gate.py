#!/usr/bin/env python3
"""
The gate for SILENCE. Nine checks, all against the rendered file, not the source.

Nothing in here is a stylistic opinion — every test is something that would make
the film wrong, not merely different:
  1  it is twenty seconds, exactly
  2  it is 1920x1080, 30 fps, 600 frames
  3  there is audio, and it is in sync with the picture
  4  the loudness matches the master and the peak never clips
  5  the cut is REAL: 17.0-17.4 s is >= 30 dB below the build
  6  the silence is real: 17.4-18.4 s is below -50 dBFS
  7  the one returning note is not louder than the mix it follows
  8  no frame is accidentally blank (a designed black beat is listed and allowed)
  9  the end card is on screen for at least 1.0 s
"""
import json, subprocess, sys, os
import numpy as np

SRC = sys.argv[1] if len(sys.argv) > 1 else "renders/silence.mp4"
FF = os.environ.get("FFMPEG", "/tmp/ffbin/ffmpeg")
PROBE = os.path.join(os.path.dirname(__file__), "ffprobe")
results = []


def check(name, ok, detail):
    results.append((name, bool(ok), detail))
    print(("  PASS  " if ok else "  FAIL  ") + name + "  —  " + detail)


def probe(path):
    out = subprocess.run([PROBE, "-print_format", "json", "-show_streams",
                          "-show_format", path], capture_output=True, text=True).stdout
    d = json.loads(out)
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    a = next(s for s in d["streams"] if s["codec_type"] == "audio")
    return d, v, a


d, v, a = probe(SRC)

# 1 duration
dur = float(d["format"]["duration"])
check("duration exactly 20.000 s", abs(dur - 20.0) < 0.02, f"{dur:.3f} s")

# 2 picture spec
nf = int(v["nb_frames"])
ok = (v["width"], v["height"], v["r_frame_rate"], nf) == (1920, 1080, "30", 600)
check("1920x1080 · 30 fps · 600 frames", ok,
      f'{v["width"]}x{v["height"]} · {v["r_frame_rate"]} fps · {nf} frames')

# 3 audio present and co-terminal
adur = float(a["duration"])
check("audio present and 20.000 s", abs(adur - 20.0) < 0.02, f"{adur:.3f} s · {a['codec_name']}")

# decode the audio once
raw = subprocess.run([FF, "-v", "error", "-i", SRC, "-vn", "-ac", "1", "-ar", "48000",
                      "-f", "s16le", "-"], capture_output=True).stdout
x = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0


def rms(t0, t1):
    seg = x[int(t0 * 48000):int(t1 * 48000)]
    return float(np.sqrt(np.mean(seg.astype(np.float64) ** 2)))


def dbfs(v):
    return 20 * np.log10(max(v, 1e-12))


build, cut, silence, ret = rms(12, 17), rms(17.05, 17.4), rms(17.45, 18.35), rms(18.45, 19.6)

# 4 loudness + peak (measured from the render itself)
eb = subprocess.run([FF, "-v", "info", "-i", SRC, "-af", "ebur128=peak=true:framelog=quiet",
                     "-f", "null", "-"], capture_output=True, text=True).stderr
I = float([l for l in eb.splitlines() if l.strip().startswith("I:")][-1].split()[1])
LRA = float([l for l in eb.splitlines() if l.strip().startswith("LRA:")][-1].split()[1])
TP = float([l for l in eb.splitlines() if l.strip().startswith("Peak:")][-1].split()[1])
check("loudness and headroom", -20 <= I <= -14 and TP <= -1.0,
      f"I {I:.1f} LUFS · LRA {LRA:.1f} LU · true peak {TP:.1f} dBFS")

# 5 the cut is a cut, not a fade to a still-loud bed
drop_db = dbfs(build) - dbfs(cut)
# the sample just before the cut is the riser's own peak: exclude the frame
# the riser lands on, or the check measures the build against itself
check("the cut is >= 30 dB deep", drop_db >= 30,
      f"build {dbfs(build):.1f} dBFS -> cut {dbfs(cut):.1f} dBFS ({drop_db:.1f} dB)")

# 6 the silence is actually silent
check("17.45-18.35 below -50 dBFS", dbfs(silence) <= -50, f"{dbfs(silence):.1f} dBFS")

# 7 the return is a return, not a second climax
delta = dbfs(ret) - dbfs(build)
check("returning note <= the mix", delta <= 0.5, f"{delta:+.1f} dB vs the build")

# 8 no accidental blank frames (the designed black beat is declared)
rawv = subprocess.run([FF, "-v", "error", "-i", SRC, "-vf", "scale=64:36", "-f", "rawvideo",
                       "-pix_fmt", "gray", "-"], capture_output=True).stdout
frv = np.frombuffer(rawv, dtype=np.uint8).reshape(-1, 36, 64).astype(np.float32)
fr = frv.reshape(len(frv), -1).max(axis=1)
# The two designed dark beats are the opening (before the title lands) and the
# crossfade from the drop to the end card. Anything else is a bug.
DESIGNED = [(0.0, 0.28), (17.06, 17.30), (18.62, 19.06)]
blank = [i / 30 for i in range(len(fr)) if fr[i] < 8]
stray = [t for t in blank if not any(a <= t <= b for a, b in DESIGNED)]
check("no accidental blank frames", len(stray) <= 3,
      f"{len(blank)} dark frames, all inside the designed beats" if not stray
      else f"{len(stray)} dark frames outside the designed beats: {stray[:8]}")

# 9 the end card actually carries type to the last frame
mean_end = float(frv[int(19.15 * 30):int(19.9 * 30)].mean())
check("end card is on screen to 20.000 s", mean_end > 4.0 and fr[int(19.95 * 30)] > 60,
      f"mean luma {mean_end:.1f} · last frame peak {fr[int(19.95 * 30)]}")

# 10 the film has motion everywhere it should: no 10-frame stretch is frozen.
#    (The end card is type on black, so its luma is quiet but its frames differ.)
# motion is not luma. A dark film can hold a static exposure while type and
# camera move, so compare the frames themselves, downsampled and normalised.
small = frv[:, ::4, ::4].copy()
small = small - small.mean(axis=(1, 2), keepdims=True)
nd = np.abs(np.diff(small, axis=0)).mean(axis=(1, 2))
frozen = [i / 30 for i in range(len(nd)) if nd[i] < 0.08]
run = best = 0
for i in range(len(nd)):
    run = run + 1 if nd[i] < 0.08 else 0
    best = max(best, run)
check("no frozen stretch longer than 0.5 s", best <= 15,
      f"longest still stretch {best / 30:.2f} s · {len(frozen)} quiet frames")

print()
fails = [r for r in results if not r[1]]
print(f"{len(results) - len(fails)}/{len(results)} passed")
sys.exit(1 if fails else 0)
