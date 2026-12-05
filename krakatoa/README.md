# Krakatoa — a 10-second film

**The loudest sound in recorded history.** Authored as a HyperFrames composition
(HTML + data attributes + paused GSAP timelines) and rendered to MP4.

| | |
|---|---|
| Length | 10.000 s |
| Frame | 1920 × 1080 · 30 fps · H.264 High (CRF 14, BT.709) |
| Audio | 48 kHz stereo AAC 320k · **−14.1 LUFS**, true peak **−1.1 dBFS** |
| File | `renders/krakatoa-10s.mp4` (26.7 MB) |
| Language | English (title cards only — no voiceover) |

---

## The film

Seven beats in ten seconds, on the shape from HyperFrames'
`references/story.md` and `references/types/data.md`:

| # | Time | Shot | Job |
|---|------|------|-----|
| 1 | 0.00 – 1.20 | `4,800` counts up on warm paper, then the distance beam draws: Rodrigues ← Krakatoa, with Wallis's line quoted underneath | **Hook** — the human fact, not the volcano |
| 2 | 1.20 – 3.05 | A tilted 1883 logbook drops in and types out the report, then a red stamp: *they thought it was cannon fire* | **Tension** — the wrong guess |
| 3 | 3.05 – 4.45 | `KRAKATOA` slams in letter by letter through an ember slab | **Reveal** |
| 4 | 4.45 – 6.45 | `172 dB` counts up; an instrument scale runs to 194 and the needle pins at the measurement | **Proof 1** — one number, earned |
| 5 | 6.45 – 8.20 | The pressure wave leaves Krakatoa on a **true azimuthal map**, three fronts wrap the antipode and come back in; `3.5×` | **Proof 2** — scale |
| 6 | 8.20 – 9.00 | "The loudest sound in recorded history" | **Claim** |
| 7 | 9.00 – 10.00 | `36,417` people killed · Krakatoa 1883 | **End card** — the cost, and the source |

### Facts used — and three the first cut got wrong

Everything on screen is sourced. The v3 fact-check changed three things:

| v2 said | Correct | Source |
|---|---|---|
| `180 dB` | **172 dB** at 160 km. The Batavia gasworks gauge read 2.5 inHg = 8.5 kPa; ~180 dB is the estimate at 100 miles. The scale now runs to 194 dB (the limit of sound in air) so the bar has a ceiling to hit. | Bhatia/Discover; Wikipedia |
| `4×` around the globe | **3.5×**. Barographs logged seven passages over five days — four outward to the antipodes, three home. | Royal Society 1888, via Wikipedia |
| a paraphrased logbook line | **"Several times during the night, reports were heard coming from the eastward, like the distant roar of heavy guns."** | J. Wallis, Rodrigues, 1883 |

Also on screen: **4,800 km** (Royal Society Table IX: 4,777 km), **Perth 3,072 km**
(computed from the coordinates on the map), **36,417** official Dutch toll, and
27 August 1883, 10:02 a.m.

Source line on the end card: *Royal Society, Report on Krakatoa, 1888.*

---

## Design decisions

The look is deliberately **not** the default AI-video look. `references/spec.md`
bans "a dark void with small things floating in it", glow and particles, the
cream-paper-serif-mono cliché, everything fading and sliding up, three cards in a
row, and the docked logo. This film obeys that:

- **Two plates only** — warm paper (`#f1ebdf`) and ash (`#161619`). Every scene is
  full-bleed, so nothing floats.
- **One material per plate** — print (paper, ruled lines, stamp, ledger) and
  instrument (barographs, gauges, projected map).
- **The accent is rationed** — ember `#FF3B1F` marks only: the KM badge, the beam,
  the stamp, the 172, the needle, the fronts, the toll. Nothing else.
- **Type is the picture** — Anton at 290–430 px carries the numbers; JetBrains Mono
  carries the instruments; Inter carries the one human sentence per scene.
- **Every cut is motivated** — the sheet *falls*, the slab *wipes*, the word
  *slams*, the numbers *count*, the fronts *expand*. Nothing simply fades in.
- **Nothing at a cut is empty** — every scene opens with something already in
  frame, so no frame is handed to the viewer blank.

### The map is real

Scene 5's world is an **azimuthal equidistant projection centred on Krakatoa**,
built from Natural Earth 1:110m coastlines by `bake_map.py`. Radius from the
centre *is* great-circle distance, which is why the wavefronts are true circles
and why Rodrigues lands at the right fraction of the disc (4,781 km of a
20,015 km antipodal distance). It is the same construction the Royal Society used
for the pressure plates in their 1888 report.

The fronts are drawn as `radius = angle` while `angle ≤ 180°`, then as
`360 − angle` coming back — on this projection that is geometrically correct:
the wave leaves the volcano, arrives at the antipodes, and re-enters from the far
side. That is the 3.5 circuits, not an animation loop.

---

## Sound

All synthesized in `audio.py` — no samples, no licensing, deterministic:

- **Bed:** D2 drone (root + fifth + octave, a little D1 for weight) with a slow
  tremolo, a D-minor pad that opens across the film, and a **heartbeat** in the
  tension beat that stops the moment the sheet hits the desk.
- **Clock:** a gated 8th-note pulse arrives with the title (4.50 s) and ducks
  under the claim, so the second half has a tick in it.
- **Hits:** each lands on a picture change — boom 0.00, paper 1.20, whoosh 3.02,
  hit 3.05, swell 5.72, blast 6.50, toll 9.00. The claim is *silent* by design:
  the blast cuts to nothing.
- **Master:** −14 LUFS / −1 dBTP, measured off the shipped file.

The low end was re-voiced in v3. A 36 Hz fundamental is inaudible on a laptop
and eats peak headroom that K-weighted loudness never counts, so the bed sits at
D2 and the sub is only there for weight.

---

## Rendering

```bash
pip install pillow numpy imageio-ffmpeg fonttools
python audio.py                 # synthesize the mix stems
python bake_map.py              # projection rasters (needs assets/map/*.geojson)
python render.py                # 300 frames -> .hyperframes/artifacts/frames/
python encode.py                # mix -> master -> x264 -> mux -> verify
python build_compositions.py    # regenerate the HyperFrames version, checks sync
python render.py --sheet=1.0,2.7,4.0,5.4,7.2,9.7   # contact sheet for review
```

`encode.py` prints a PASS/CHECK line. It measures the **encoded** file, not the
master, because AAC changes the peak:

```
out       .../renders/krakatoa-10s.mp4
size      26.7 MB
duration  10.00 s
loudness  -14.1 LUFS  (target -14.0)
truepeak  -1.1 dBFS  (ceiling -1.0)
lra       1.9 LU
status    PASS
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

`build_compositions.py` writes both the scene files and the root, and its
`check_sync()` fails the build if the HTML edit and `render.py`'s `SCENES` drift
apart. One edit, two backends.

**Backend note:** this sandbox has no working headless Chrome, so the capture
backend is Pillow and the encoder is the static FFmpeg from `imageio-ffmpeg`.
The timing model is identical to HyperFrames' (frame N = seek(N/fps)); on a
machine with Chrome, `npx hyperframes render` runs the HTML version and
reproduces the same cuts at the same frames.

---

## Files

```
index.html                  the composition: scene hosts, media, audio, window.__timelines
compositions/*.html         seven scene files, one per beat
build_compositions.py       writes the above, checks sync against render.py
assets/css/type.css         type system, one accent, @font-face for the shipped fonts
assets/css/stage.css        plates, grain, hairlines, text roles
assets/js/gsap.min.js       GSAP 3.12.5, self-hosted (no CDN at render time)
assets/fonts/*.ttf          Anton, Inter, JetBrains Mono, Bebas Neue (OFL)
assets/map/*                Natural Earth 110m land (public domain) + baked layers
assets/audio/*.wav          eight stems, synthesized
audio.py                    the sound design
bake_map.py                 azimuthal-equidistant projection bake
render.py                   the timeline and the frame renderer
encode.py                   mix, true-peak limiter, x264, mux, verify
renders/krakatoa-10s.mp4    the deliverable
renders/poster.png          hook frame, full size
renders/endcard.png         end card, full size
renders/thumbnail.png       1280×720
```
