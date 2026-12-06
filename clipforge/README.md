# Clipforge — two films, and the one that ships

**`renders/clipforge-app-is-the-film-v3.mp4`** is the deliverable.

```
30.000 s · 1920×1080 · 30 fps · 900 frames · 13.5 MB
-17.0 LUFS · -1.9 dBTP · hyperframes check: ok (0 errors) · gate 9/9 PASS
```

v3 is a rewrite, not a revision: the score is a real sample library (Pixabay
SFX in `assets/sfx/`) played over an arrangement that rides its own fader, the
camera never stops moving, and the opening is a hook — a film already running
inside the studio's preview, which pulls back to reveal the machine around it.

One file produces it — `index.html`, rendered by `hyperframes render`. There is
no second renderer. The subject is the **running HyperFrames Studio**, screen-
recorded at 3840×2160 and cut into the film: its timeline, its playhead, its
layers panel, and its own render queue printing `Starting frame capture`.

Built against the audit in `docs/FORENSIC.md`; the route out of it is
`docs/ROUTE.md`, the storyboard is `docs/STORY-v2.md`, and the plan with its
gates is `docs/PLAN.md`.

```
index.html                 the whole film: three worlds, one flat composition
footage/p1..p5.mp4         the studio, filmed (3840x2160 -> 1080p)
footage/p6_tl, p7_export   true 2x inserts cut from the 4K master (see ROUTE §7)
audio3.py                  the v3 score: real samples, a fader-ridden bed,
                           silence at 21.2 s, one master hit at 22.2 s
assets/sfx/                10 real recordings (Pixabay, credited in CREDITS.md)
tools/gate.py              the assertions `check` cannot make (cursor on screen,
                           no dead frames, loudness, onsets on the grid)
renders/clipforge-app-is-the-film.mp4
```

### The film, beat by beat

| t | beat |
| --- | --- |
| 0.0 | **hook** — the camera is inside the Studio's preview, on a cut already playing; the counter reads `002 CUTS` |
| 1.6 | the camera pulls back: timeline, inspector, the whole machine around the shot |
| 4.2 | **tension** — the pointer clicks the Studio's own Play. Twice. The preview does not move. |
| 6.2 | `1920 × 1080` — the cut is a file, and the file is open |
| 8.4 | the timeline strip **scrolls** under the camera; the counter runs |
| 12.7 | `cut.html`; the layers panel fills with the real layer rows |
| 17.6 | EXPORT → `MP4 · H.264`, the queue reads `Rendering…`; camera exhales |
| 21.2 | **silence** — the score stops dead, 1.1 s of nothing |
| 22.2 | the master hit: four of the film's own screens, in motion, `100 CUTS` |
| 25.7 | the ember card; a camera settles, the mark lands with weight |
| 27.1 | `One word.` / `A whole film.` rise onto the card |
| 28.2 | `clipforge.studio`, performed, held to the last frame |

---

# The first film — "one word" (14 s, superseded)

Kept for the record. This is the film the audit broke down: it shipped as an
MP4 that its own HTML could not reproduce, it had one world, no tension beat,
and a Pillow twin that rendered different frames. `docs/FORENSIC.md` itemises
all thirty-six findings; `docs/ROUTE.md` §1 says what replaced it.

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
