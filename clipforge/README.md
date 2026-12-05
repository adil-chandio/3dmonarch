# Clipforge — "one word"

A 14-second product film in the class of the HyperFrames Studio launch film:
real UI, a pointer whose clicks cause the next thing, containers that become
other containers, cuts on the beat, and one promise — **change a word, the cut
follows.**

```
renders/clipforge-one-word.mp4   1920×1080 · 30 fps · 14.000 s · 17.2 MB
                                 −14.2 LUFS · −1.5 dBTP · LRA 2.4 · PASS
renders/contact.png              24-frame contact sheet, whole film
renders/seams.png               10 cut windows, ±6 frames each
docs/SPEC.md                    the brief: every adjective as a number
docs/STORYLINES.md              three storylines, which one was built and why
docs/REVIEW.md                  the harsh pass: what was measured, what was looked at
index.html                      HyperFrames root composition (editable surface)
compositions/{cut,editor,outro,pointer}.html
```

## What it is

We open on a finished cut, already playing — no logo, no "Introducing", no
prompt box. The editor slides in around it. A pointer starts the playhead,
drags a word, types one instruction, and the cut changes underneath it: `THE
CUT` becomes `THE FILM` on the same frame the clip relabels and the inspector
writes the diff. Then EXPORT fills, the button floods the frame in ember, and
the film's own last card takes over. Paper wipes in; the claim is set; the
playhead becomes the wordmark.

The pointer never clicks decoratively: **three clicks in fourteen seconds**, and
each one is a cause.

## Why the surface is real

`references/types/launch.md` bans an invented dashboard as a named tell. So the
surface is the pipeline that made this file: a timeline with the four real
shots of the cut (`MAKE` 0–2, `ONE LINE` 2–4, `THE CUT` 4–9.86, `THAT SELLS`
9.86–14), a playhead on the film's own clock, an inspector showing the values
`render.py` actually uses, and an export button that fills exactly when
`encode.py` would finish. Nothing on screen is a feature we do not have.

## One clock

The cut inside the viewer is not a loop and not a stand-in: `inner_time(t) == t`.
The playhead's position, the viewer's content and the frame you are looking at
are the same number, so the film reads as *operated*, not played back. It also
means the cut's ember card begins at 9.86, exactly where the export flood lands
— the swap underneath the flood is invisible because both sides are the same
ember.

## Build

```bash
python audio.py     # 2 stems: 14 s bed (120 BPM, Dm add9) + 14 caused fx
python render.py    # 420 frames -> .hyperframes/artifacts/frames/
python encode.py    # mix -> float32 bus -> true-peak limiter -> AAC 320k -> mux
python render.py --sheet=2.5,7.5,9.9     # any frames, one sheet
python render.py --frame=300             # one frame, full size
```

Pillow is the capture backend (no headless Chrome in this sandbox); the timing
model is the same one the HTML composition uses: frame *N* = `seek(N/30)`.
`index.html` + `compositions/` are the editable surface for HyperFrames / the
desktop app: paused GSAP timelines registered on `window.__timelines`, one
composition per layer, no clock, no unseeded random, no network.

## The craft rules this follows

From the repo's own skill docs, not from taste:

- **story.md** — no "Introducing", no logo open, ≤6 words a line, banned words
  (`unlock`, `seamless`, `supercharge`, `game-changer`, `revolutionize`,
  `effortless`) appear nowhere.
- **motion.md** — moves 0.30–0.60 s, exits 40–50 % shorter than entrances,
  stagger on the 8th grid, **titles land dead still**, one hero move per bar.
- **launch.md** — real UI, a cursor 4–7 % of frame height, click → next thing in
  the same frame, container morphs into another container, end mark in the last
  5–10 % of the runtime.
- **spec.md** — every adjective a number (`docs/SPEC.md`), and the banned
  defaults stay off: no cream paper + serif + mono caps (that was the old
  Krakatoa build), no dark void with floating UI, no glow, no three cards, no
  docked logo, no fade-and-slide-up everywhere.
- **sound.md** — the music is the clock; every fx has an on-screen cause and
  lands on the frame of its cause; hits 3–6 dB over the bed; −14 LUFS, ≤−1 dBTP
  measured **off the encoded file**, closed-loop.

## Files

| path | what |
| --- | --- |
| `render.py` | the film: timeline, easing, the cut, the editor, the pointer, the mark |
| `audio.py` | synthesized bed + fx, deterministic, no samples |
| `encode.py` | float32 bus, own true-peak limiter, AAC 320k, closed-loop calibration, verify |
| `assets/fonts/` | Archivo 500/700/900 + JetBrains Mono 500/600 (woff2, subset latin) |
| `assets/audio/` | `music.wav`, `fx.wav` (48 kHz, 24-bit) |
