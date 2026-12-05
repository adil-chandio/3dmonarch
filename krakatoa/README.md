# Krakatoa — a 10-second film

**The loudest sound in recorded history.** Built as a HyperFrames composition
(HTML + data attributes + a paused GSAP timeline) and rendered to MP4.

| | |
|---|---|
| Length | 10.000 s |
| Frame | 1920 × 1080 · 30 fps · H.264 High · BT.709 |
| Audio | 48 kHz stereo AAC · **-14.4 LUFS**, true peak -0.5 dBFS (YouTube target) |
| File | `renders/krakatoa-10s.mp4` (20 MB, CRF 14) |
| Language | English (title cards only — no voiceover) |

---

## The film

Seven beats in ten seconds, on the shape from HyperFrames'
`references/story.md` and `references/types/data.md`:

| # | Time | Shot | Job |
|---|------|------|-----|
| 1 | 0.00 – 1.15 | `4,800` counts up on warm paper, then the distance beam draws | **Hook** — the human fact, not the volcano |
| 2 | 1.15 – 3.10 | A tilted 1883 logbook types out "like the distant roar of heavy guns", then a red stamp: *they thought it was cannon fire* | **Tension** — the wrong guess |
| 3 | 3.10 – 4.45 | `KRAKATOA` slams in letter by letter through an ember field | **Reveal** |
| 4 | 4.45 – 6.40 | `180 dB` counts up; an instrument scale fills to the needle | **Proof 1** — one number, earned |
| 5 | 6.40 – 8.20 | The pressure wave rings out of Krakatoa and wraps a wireframe Earth; `4×` | **Proof 2** — scale |
| 6 | 8.20 – 8.95 | "The loudest sound in recorded history" | **Claim** |
| 7 | 8.95 – 10.00 | `36,417` people killed · Krakatoa 1883 | **End card** — the cost, and the source |

### Facts used (sourced, not invented)

- The third explosion, **27 August 1883, 10:02 a.m.** local time.
- Heard **3,110 km** away in Perth; **~4,800 km** away on Rodrigues (the Royal
  Society's 1888 report puts Table IX at 4,777 km), where chief of police
  **James Wallis** logged "reports… like the distant roar of heavy guns".
- **~180 dB** measured ~160 km away at the Batavia (Jakarta) gasworks.
- The pressure wave was recorded on barographs worldwide, circling the globe
  **three to four times**, still measurable **five days** later.
- Official Dutch death toll: **36,417**.

Source line on the end card: *Royal Society, Report on Krakatoa, 1888.*

---

## Design decisions

The look is deliberately **not** the default AI-video look. `references/spec.md`
bans "a dark void with small things floating in it", glow and particles, the
cream-paper-serif-mono cliché, everything fading and sliding up, three cards in
a row, and the docked logo. This film obeys that:

- **Two plates only** — warm paper (`#f1ebdf`) and ash (`#161619`). Every scene is
  full-bleed, so nothing floats.
- **One material per plate** — print (paper, ruled lines, stamp, ledger) and
  instrument (barographs, dials, wireframe globe).
- **The accent is rationed** — ember `#FF3B1F` marks only: the KM unit, the
  distance beam, the stamp, the 180, the rings, the death toll. Nothing else.
- **Type is the picture** — Anton at 342/430 px carries the numbers; JetBrains Mono
  carries the instruments; Inter carries the one human sentence per scene.
- **Every cut is motivated** — the logbook *falls in*, the title *slams*, the
  numbers *count*, the rings *expand*. No element simply fades in.

---

## Sound

All synthesized in `audio.py` — no samples, no licensing, deterministic:

- **Bed:** D1 drone (root + fifth + detuned octave) with a slow tremolo, a pad that
  opens across the film, and a **heartbeat that doubles** after 4 s.
- **Hits:** sub-bass boom + filtered noise crack, each landing on a picture change
  (0.05 slam, 1.35 paper, 3.30 title whoosh, 4.55 swell, 7.55 blast, 8.95 end).
- The music **ducks to 15%** under the blast at 7.55 s.
- Mastered to **-14 LUFS / -1 dBTP** for YouTube delivery.

---

## Rendering

```bash
pip install pillow numpy imageio-ffmpeg fonttools   # ffmpeg arrives with imageio-ffmpeg
python audio.py            # synthesize the mix stems
python render.py           # 300 frames -> .hyperframes/artifacts/frames/
python encode.py           # frame sequence + mastered mix -> renders/krakatoa-10s.mp4
python render.py --sheet=1.0,2.7,4.0,5.4,7.2,9.7   # contact sheet for review
```

`render.py` follows the HyperFrames render contract:

| Rule | How it is met |
|---|---|
| §1 `class="clip"` + start + duration | every scene is a window in `SCENES`; elements are drawn only inside their window |
| §2 length = root `data-duration` | `DUR = 10.0`, `N = 300`, asserted scene sum |
| §3 one paused timeline, never played | `seek(t)` resolves absolute time to a composed frame; nothing is played |
| §4 deterministic | no wall clock, no unseeded randomness (`rng = default_rng(20250827)`), no network |
| §5 presence from the timeline | elements never animate a display flag; they enter and leave by time |
| §12 scene files are self-contained | `compositions/*.html` mirror the Python scenes one-to-one |

**Backend note:** this sandbox has no headless Chrome and no ffmpeg on PATH, so the
capture backend is Pillow and the encoder is the static FFmpeg from
`imageio-ffmpeg`. The *timing model* is identical to HyperFrames' (frame N =
seek(N/fps)); swapping in `hyperframes render` on a machine with Chrome would
reproduce the same cuts at the same frames.

---

## Files

```
index.html                  the composition: scene hosts, media, audio, window.__timelines
compositions/*.html         seven scene files, one per beat
assets/css/type.css         type system, one accent, @font-face for the shipped fonts
assets/css/stage.css        plates, grain, hairlines, text roles
assets/fonts/*.ttf          Anton, Inter, JetBrains Mono, Bebas Neue (subsetted, OFL)
assets/audio/*.wav          seven stems, synthesized
audio.py                    the sound design
render.py                   the timeline and the frame renderer
encode.py                   two-pass loudnorm + x264
renders/krakatoa-10s.mp4    the deliverable
renders/poster.png          the hook frame, for a thumbnail
```
