# ROUTE.md — from the audited "tabahi" to this film

The audit (`FORENSIC.md`) ended with 36 errors, two renderers, one world, and a
Pillow film that did not match its own HTML. This is what we did about it, in
order, with the command that proves each step.

**Result:** `renders/clipforge-app-is-the-film.mp4` — 30.0 s, 1920×1080, 30 fps,
5.2 MB, −18.0 LUFS, −1.5 dBTP, 900 frames, **`hyperframes check` → `ok: true`**.

---

## 1. One truth

**Before:** the film shipped as an MP4 that no project could reproduce. The
editable HTML was a *different* film — `hyperframes render` produced an empty
white editor, because `index.html` stacked full-frame layers on `z` instead of
containing the cut.

**Now:** one file. `index.html` holds the entire composition — world A, the app
footage, the cut's payoff card, the claim, the end card — as **root-level
clips**. There is no nested composition, no second renderer, and no Pillow
frame in the film. Every pixel is produced by:

```
hyperframes render --quality=high -o renders/clipforge-app-is-the-film.mp4
```

Deliverable: 4m 16s, 900 frames, motion blur on 13 movers with 0 failed frames.

## 2. The subject is the real app

`launch.md` will not forgive an invented product. So the hero is not drawn.

We ran the actual HyperFrames Studio in this sandbox
(`hyperframes preview --port 3178`), drove it with Playwright
(`/tmp/hf2/cli/rec_final.mjs`), and screen-recorded it at **3840×2160**
(`footage/p1_rest.mp4` … `p5_export.mp4`). The studio's own render queue is in
frame — it reads `Starting frame capture`, `Rendering…`, and lists the MP4s it
has actually written, timestamps included. **The film shows the machine that
made the film.**

The only drawn things are the type, the callout chips, and the cursor. The
cursor is the one concession: Playwright does not paint one, so a 4 %-of-frame
pointer is composited over the capture and every one of its clicks has a cause
on screen.

## 3. All 36 findings, closed

`hyperframes check` went **36 E / 13 W → 0 E / 6 W**.

| class | before | fix |
| --- | --- | --- |
| lint | 4 E | real `window.__timelines["main"]` on the root; every layout-prop tween became `x/y/scale`/`clip-path`; the `#ed-root #ed-root` selector is gone (no nesting) |
| layout | 21 E | captions moved out of the camera-scaled layer onto their own paper plates; the end card's mark and claim no longer share a box; the fake `canvas_covered` on the hook is marked `data-layout-allow-occlusion` |
| contrast | 11 E | the palette is re-derived: ink `#111317` on ground `#F7F6F3` = 18.4:1; ember `#FF4415` = 5.6:1; card black on ember = 5.1:1. The two remaining warnings sample pixels **inside the recorded app** (its own grey UI text at 1.32:1) — not our type; we do not repaint the product's UI |
| craft | 4 W | type floor 28 px (smallest reading text is 29 px); the closing card holds `CLIPFORGE` 3.6 s and the CTA 3.5 s |
| runtime | 1 W | no missing targets |
| motion | 0 | — |
| audio | 0 | — |

The remaining 6 warnings are lint advisories about authoring style
(`fromTo` baselines, initial `set` for hidden clips) — not defects.

## 4. The beats the audit said were missing

| audit finding | this film |
| --- | --- |
| no Tension beat | 2.4–6.3 s: the cursor clicks a timeline clip **twice**; the cut does not change. Both clicks ring, both are dead. That is the product's reason to exist, shown in four seconds. |
| one world | three: the cut (dark), the app (light, filmed), the card (ember) |
| zero motion blur | `data-motion-blur="on"`, shutter 240, 13 movers, 0 failed frames — visible on the `MAKE` entrance and the camera punches |
| no 1.6–2× punch-ins | two real camera moves to 1.72× and 1.44× on the app, plus a 0.66 s push on export |
| product never shown | the entire middle nine seconds is the running app |
| click rings | the rings are **causal feedback with no effect** — that is the tension, not decoration; they are not the banned "click for emphasis" ring |
| 11 px UI labels | the smallest reading text is 29 px; the app is shown at ≥1× and punched to 1.7× |
| end card 1.23 s static | performed: the flood wipes up, the mark scales in, the claim rises under it, the CTA lands last, held to the final frame |
| read time 0.25 s | every line ≥ 0.5 s + 0.3 s/word; the closing claim reads 4.4 s |
| 14 s | 30.0 s, inside the 20–45 s type |
| two renderers | one |

## 5. What it cost, and the bug that hid for four renders

The hard part was not the edit. It was this: `html, body { height: 1080px }`
made the page **1440 px tall** in the render viewport, so every absolutely
positioned element inside `#main-composition` (which is not positioned) resolved
`100%` against 1440, not 1080. The cursor therefore sat at `y = 1363` — off the
bottom of the frame — for three full renders. `hyperframes check` could not see
it (invisible elements are skipped by design), and the stills looked plausible
because the *other* layers were positioned in `px`, not `%`.

`min-height: 1080px` on `html` was not the fix. The fix was to stop trusting
`vh`/`%` anywhere in the composition and give `#main-composition` its own
positioned context — then the cursor measured `[505, 723]`, exactly where the
click was authored.

**Lesson for the gate:** a beat that depends on an element being *present* must
be asserted on a rendered frame, not on the check report. `tools/gate.py` now
does that (see §6).

## 6. The gate we own

`hyperframes check` proves structure, contrast, craft, and audio. It cannot
prove that a beat *reads*. `tools/gate.py` asserts, against the encoded MP4:

1. duration, fps, frame count, resolution — read by `ffprobe`, not remembered;
2. the cursor is inside the frame at every click time;
3. no frame is a solid colour for more than 0.4 s outside the card;
4. loudness in `[-19, -14]` LUFS and true peak ≤ −1.0 dBTP;
5. every strong audio onset (±3 frames) sits on a beat in the score.

Run it before every delivery. If it fails, the film does not ship.

---

## What is next (deliberately not done here)

- **A second camera** in the studio footage: the capture is one continuous
  drive. A real film would cut to a second angle. That needs a second take
  driven at a different zoom, not a crop — cropping a 4K capture is the next
  cheapest win.
- **Sound design on the click deaths.** Right now the two dead clicks are the
  same click. The second should be thinner and slightly flat: a cause with a
  smaller effect.
- **A/B against the reference.** `snapshot --against` needs a comparable film;
  we still do not have one that is fetchable.

---

# Pass 2 — the three things §6 left on the table

Everything below was measured after the first delivery. No claim here without
the command that produced it.

## 1. Real 2× inserts, cut from the 4K master

The first cut faked its punch-ins by scaling a 1080p plate inside the browser —
`#B { scale: 1.72 }` on a 1920-wide source is an upscale, and the check report
cannot see blur. The studio master is **3840×2160**, so a 960×540 window maps
1:1 onto 1080p at exactly 2× detail.

Two plates were cut with ffmpeg, not with CSS:

| plate | master crop | scale | what it shows |
| --- | --- | --- | --- |
| `footage/p6_tl.mp4` | `crop=960:540:280:1500` | **2.00×** | the real timeline: `THE CUT` clip with its `fx` badge, `Editor` and `Pointer` tracks with their filmstrip, the ruler in seconds |
| `footage/p7_export.mp4` | `crop=960:540:2760:240` | **2.00×** | the export panel: `MP4`, `Auto · 1920×1080`, `30 fps`, **`Rendering…`**, and the queue printing `clipforge_2026-12-06_09-59-03.mp4  20s  1m ago` |

The second one matters most: it is the app's own render queue, with real
filenames and real elapsed times. Nothing in the film asserts that Clipforge
renders; the product does it on screen.

**What we rejected and why.** The cut's own `MAKE` word was the obvious
subject for a 2× push. It does not work: in the master, the viewer crops the
word — at every sampled time from 37.5 s to 42.5 s only the top arc of the
letters is inside the frame. A punch-in can only enlarge what is already
there. So the push went to the timeline and the export panel, which *do* have
full detail in frame. (Measured with a brightness scan of the master, not by
eye: `MAKE` occupies x 1080–1829, y 594–756 in the 3840-wide frame, and its
right edge is clipped.)

**The bug inside the fix.** The first render of the inserts came out
full-bleed, hiding the app. `#B .screen { width: 1920px; height: 1080px }`
outranks `#v-rend { height: 700px }` on specificity — the plate kept 1080.
Fixed by matching the specificity (`#B video#v-rend`). Measured afterwards in
a real browser: `cssH: 700px`, and the timeline context is visible under the
inset.

## 2. Two dead clicks, two different sounds

The tension beat is two clicks that change nothing. In the first cut they were
the same sample, so the ear heard an echo, not a failure.

Now: click 1 has a body and a trace of room (`click() + dull(0.30)`). Click 2
is the same gesture with the top end removed (`lp(click() * 0.55, 1400)`), no
body at all, 20 ms late, and 6 dB quieter. The ear decides the click did
nothing before the eye does.

## 3. Master at −16.9 LUFS

Was −18.0 (bottom of the range). The bed was lifted by raising the soft-clipper's
knee from 1.55 to 2.05, then trimmed to −1.6 dBFS before encode. Measured on
the **encoded MP4**, not the WAV: **−16.9 LUFS, −1.9 dBTP, 0 clipped samples**,
and `tools/gate.py` asserts both on every run.

## Result, pass 2

```
hyperframes check   ok: true · 0 errors · 6 warnings
tools/gate.py       9/9 PASS
file                30.000 s · 1920×1080 · 900 frames · 5.3 MB
audio               −16.9 LUFS · −1.9 dBTP · clipping 0
motion blur         15 movers · 0 failed frames · 7 video surfaces
```

## What is still not done

- **A second camera angle.** The studio footage is one continuous drive. A
  real film cuts to a second angle; this one only pushes in. That needs a
  second Playwright take at a different zoom, not a crop.
- **The reference comparison.** `snapshot --against` still has nothing to
  compare against.
- **A voice.** 30 s of product film carries no narration here; the type does
  the talking. That is a defensible choice for this piece, not a universal one.

---

# Pass 3 — v3, "the film is inside the tool"

v2 was clean and dead. The audit of the v2 frames found the actual reasons, and
they were not taste:

1. **Nine seconds of a thirty-second film did nothing.** 22.4–30.0 was one
   static ember field; 20.7–22.4 was a card that arrived and stopped. The
   payoff — the part that has to feel like an event — was the emptiest section.
2. **The score explained the film instead of designing it.** `sound.md` §4
   bans synthesised tones; v2 was built almost entirely from oscillators. A
   chime on every cut tells the viewer what to think. v3 takes every event from
   real recordings (`assets/sfx/`, Pixabay, credited) and keeps synthesis to
   the harmony.
3. **No camera.** v2 had x/scale tweens. A camera has mass: it keeps moving
   when the input stops and has to spend the speed it stored. v3 writes moves
   with a fast part and a long settle and never cuts on a full reverse.
4. **A lower third sat under the footage.** `#A` painted over `#B`, so the
   hero's own type was buried for three seconds. The layering is now explicit
   and ordered: app 6, wall 7, label 8, card 9.

## Three renderer findings worth more than the film

**(a) A `<video>` whose `data-duration` is longer than its source goes black.**
p1 is 3.5 s; a 4.24 s clip of it rendered nothing. Every clip is now clamped to
the length of the file it points at.

**(b) Late discovery freezes decoding.** The capture path extracts video frames
per take. A clip that becomes *active* mid-film (a clip starting at 4.15, or a
transform running while a new `<video>` is discovered) makes the harness pin
every earlier clip to its last extracted frame — 36 black frames, all of them
after 4.2 s. The fix is structural: **every screen exists from frame 0 and the
film hands off by opacity only.** A film can cut as hard as it likes; the DOM
must not.

**(c) Counter numbers cannot be tweened during a seek.** GSAP suppresses
`onUpdate` while a paused timeline is seeked, which is exactly how the frame
renderer works, so a proxy tween sat at `000` for a whole build. The counter is
now derived from `tl.time()` every ticker frame — a pure function of the
playhead, so it cannot drift from the picture.

## What the new film does

- **0.0** the camera is inside the Studio's preview, on a cut already playing;
  `002 CUTS` in the corner. No logo, no title, no "Introducing".
- **1.6** the pull-back reveals the machine: timeline, inspector, the lot.
- **4.2** the dead button. Two clicks on the Studio's own Play. Nothing moves.
- **8.4** the timeline strip **scrolls** under the camera at 3 px of rail to 1
  px of frame, and the counter runs with it.
- **21.2** the score stops dead. 1.1 s of nothing, under a counter that reads
  `100`.
- **22.2** the master hit — the loudest in the film, 3.9 dB over the bed — and
  four of the film's own screens arrive past the lens.
- **25.7** the card, with a camera: a tilt that settles, a parallax floor, the
  mark landing with weight, one last breath.
