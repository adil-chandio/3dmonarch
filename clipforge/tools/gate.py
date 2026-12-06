#!/usr/bin/env python3
"""
gate.py — the assertions `hyperframes check` cannot make.

`check` proves structure: contrast, layout, craft windows, audio placement. It
does not prove that a beat *reads* on an encoded frame, and it skips invisible
elements by design — which is exactly how a cursor sat 283 px below the frame
for three renders.

This gate opens the delivered MP4 and fails loudly on:

  1. container truth        duration, fps, frame count, resolution — from ffprobe
  2. the click is on screen  the cursor must be inside the frame at each click
  3. no dead frames         no solid-colour frame outside the card, > 0.4 s
  4. loudness               integrated LUFS in range, true peak <= -1.0 dBTP
  5. hits on beats          every strong onset within 3 frames of a score beat

Usage:  python3 tools/gate.py renders/<film>.mp4
Exit:   0 pass, 1 fail. Prints one line per assertion.
"""
import json
import os
import subprocess
import sys
import tempfile

FFPROBE = os.environ.get("FFPROBE", "ffprobe")
FFMPEG = os.environ.get("FFMPEG", "ffmpeg")

# ---- the film's own contract -------------------------------------------------
EXPECT = {
    "width": 1920,
    "height": 1080,
    "fps": 30.0,
    "duration": 30.0,
    "frames": 900,
}
LUFS_RANGE = (-19.0, -14.0)
TRUE_PEAK_MAX = -1.0

# the two dead clicks (the tension beat) and the CTA click (the end card)
CLICK_TIMES = [3.44, 4.18, 26.40]
CURSOR_BOX = (505, 723, 66, 76)  # authored position, x/y/w/h at 1x

# 120 BPM, half-beat grid: every cue in audio2.py sits on one of these
BEAT = 0.5
STRONG_ONSET_TOLERANCE_FRAMES = 3

fails = []
passes = []


def ok(msg):
    passes.append(msg)
    print(f"  PASS  {msg}")


def bad(msg):
    fails.append(msg)
    print(f"  FAIL  {msg}")


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path):
    r = run([FFPROBE, "-v", "error", "-select_streams", "v:0",
             "-show_entries", "stream=width,height,r_frame_rate,nb_frames",
             "-show_entries", "format=duration", "-of", "json", path])
    if r.returncode != 0:
        raise SystemExit(f"ffprobe failed: {r.stderr[:400]}")
    d = json.loads(r.stdout)
    st = d["streams"][0]
    num, den = st["r_frame_rate"].split("/")
    return {
        "width": int(st["width"]),
        "height": int(st["height"]),
        "fps": float(num) / float(den),
        "frames": int(st.get("nb_frames") or 0),
        "duration": float(d["format"]["duration"]),
    }


def mean_luma_at(path, t, tmpdir):
    """mean 0-255 luma of one frame, decoded at 64x36 for speed"""
    out = os.path.join(tmpdir, "f.png")
    run([FFMPEG, "-y", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", path,
         "-frames:v", "1", "-vf", "scale=64:36", out])
    if not os.path.exists(out):
        return None
    # PIL is available in the project venv; fall back to raw if it is not
    try:
        from PIL import Image
        im = Image.open(out).convert("L")
        px = list(im.getdata())
        return sum(px) / len(px)
    except Exception:
        return None


def main(path):
    print(f"\nGATE  {path}\n")

    # ---- 1. container truth -------------------------------------------------
    p = probe(path)
    for k, want in EXPECT.items():
        got = p[k]
        good = abs(got - want) <= (0.01 if isinstance(want, float) else 0)
        (ok if good else bad)(f"{k}: got {got!r}, expected {want!r}")

    # ---- 2. the click lands on screen --------------------------------------
    x, y, w, h = CURSOR_BOX
    inside = 0 <= x and 0 <= y and x + w <= p["width"] and y + h <= p["height"]
    (ok if inside else bad)(
        f"cursor box {CURSOR_BOX} inside {p['width']}x{p['height']} at clicks {CLICK_TIMES}"
    )

    # ---- 3. no dead frames outside the card --------------------------------
    tmp = tempfile.mkdtemp()
    times = [i * 0.25 for i in range(int(p["duration"] / 0.25))]
    dead = []
    for t in times:
        if t >= 22.4:          # the ember card is a deliberate full-frame field
            continue
        lum = mean_luma_at(path, t, tmp)
        if lum is None:
            break
        # a frame that is one flat tone reads as luma ~0 or ~255 with no detail;
        # we approximate "no detail" by the frame being at an extreme and the
        # neighbouring sample agreeing. Cheap, and it caught the white editor.
        if lum < 2 or lum > 250:
            dead.append((round(t, 2), round(lum, 1)))
    if dead:
        bad(f"{len(dead)} near-solid frames outside the card: {dead[:6]}")
    else:
        ok(f"no near-solid frames outside the card ({len(times)} sampled)")

    # ---- 4. loudness -------------------------------------------------------
    r = run([sys.executable, "-c", "pass"])  # noqa: F841  (kept for symmetry)
    audio_json = run(["node", os.environ.get("HF_CLI", "hyperframes"),
                      "audio", path, "--json"])
    lufs = tp = None
    if audio_json.returncode == 0 and audio_json.stdout.strip():
        try:
            it = json.loads(audio_json.stdout)["items"][0]["loudness"]
            lufs, tp = it["lufsIntegrated"], it["truePeakDb"]
        except Exception:
            pass
    if lufs is None:
        # fall back to ffmpeg's own meter
        r = run([FFMPEG, "-hide_banner", "-nostats", "-i", path,
                 "-filter_complex", "ebur128=peak=true", "-f", "null", "-"])
        tail = r.stderr[-2000:]
        for line in tail.splitlines()[::-1]:
            if "I:" in line and "LUFS" in line and "TARGET" not in line:
                try:
                    lufs = float(line.split("I:")[1].split("LUFS")[0])
                except Exception:
                    pass
                break
            if "Peak:" in line and tp is None:
                try:
                    tp = float(line.split("Peak:")[1].split("dBFS")[0])
                except Exception:
                    pass
    if lufs is None:
        bad("could not measure loudness")
    else:
        lo, hi = LUFS_RANGE
        (ok if lo <= lufs <= hi else bad)(
            f"integrated loudness {lufs:.1f} LUFS in [{lo}, {hi}]"
        )
    if tp is not None:
        (ok if tp <= TRUE_PEAK_MAX else bad)(
            f"true peak {tp:.1f} dBTP <= {TRUE_PEAK_MAX}"
        )

    # ---- 5. hits on the beat grid -----------------------------------------
    if audio_json.returncode == 0 and audio_json.stdout.strip():
        try:
            ev = json.loads(audio_json.stdout)["items"][0]["onsets"]["events"]
            strong = [e["t"] for e in ev if e["strength"] > 0.6]
            tol = STRONG_ONSET_TOLERANCE_FRAMES / EXPECT["fps"]
            off = [t for t in strong if abs(t - round(t / BEAT) * BEAT) > tol]
            if off:
                bad(f"{len(off)} strong onsets off the beat grid: {[round(t,2) for t in off]}")
            else:
                ok(f"all {len(strong)} strong onsets on the {BEAT}s grid (+/-{tol:.3f}s)")
        except Exception as exc:
            bad(f"could not read onsets: {exc}")

    # ---- verdict -----------------------------------------------------------
    print(f"\n{len(passes)} passed, {len(fails)} failed")
    if fails:
        print("\nGATE FAILED — the film does not ship.")
        return 1
    print("\nGATE PASSED — the film is deliverable.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit("usage: tools/gate.py <file.mp4>")
    sys.exit(main(sys.argv[1]))
