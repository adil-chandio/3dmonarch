# ROUTE — how SILENCE was made

## The idea

The brief was "a different topic, twenty seconds, the ClipForge v3 level or
better". The strongest subject a waveform-native renderer can have is a mix
itself, because the drawing is not a metaphor for the audio — it is a
measurement of it. The payoff is the one thing a waveform film can show that
nothing else can: **a cut to nothing**, followed by a full frame of black where
the sound used to be.

## Data first

`audio.py` renders the score from `numpy`, writes eight stems, then measures the
sum. `waveform.json` carries:

- `peak` — 1200 buckets of true peak, the master's shape
- `bands` — 8 octave-band envelopes
- `stems` — 8 per-stem envelopes, **each normalised to its own peak** so its
  shape is visible, with the true level carried separately in `stem_db` (dBFS)

That split matters: the first build normalised every stem against the master
peak and every row came out at 0.001 — eight flat lines. A hat envelope drawn
at master scale *is* a flat line. Shape and level are now separate fields, and
the on-screen label prints the measured dBFS, so the drawing is honest twice.

## The five bugs that changed the film

1. **A `fromTo` at an absolute position collapses its target from frame 0.**
   The recombine at 13.34 s was a `fromTo`, so the waveform spent the whole
   first act at `scaleY: 0.02` — a dotted line. Fixed with `set + to`.
2. **`#mirror` painted over `#wave`.** Both were `.b` divs with no z-index; the
   mirror came first in the DOM and won. The waveform was invisible under its
   own reflection. Fixed with explicit stacking, and the flip moved from CSS to
   GSAP so the check's transform-conflict rule stayed clean.
3. **The wave drew itself against the playhead.** A bar appeared only as the
   playhead reached it, so every early frame showed a quarter of a shape. The
   bars are now all present from frame 0 at full height; the beam is a
   *brightness* pass, and the un-lit bars stay at 0.03 alpha so the cut is not
   spoiled on first viewing but the frame is never half-empty.
4. **Two fades fought over `#drop`.** The end dissolve started at 18.30 while a
   second tween faded the same element from 18.40, so the end card's window was
   consumed and 18.6–20.0 s rendered as black. One owner per element: the drop
   fades from 18.16, the end rises from 18.34, and they cross.
5. **The render was 3 dB louder than the master.** hyperframes' mux applies
   gain; the raw render measured −15.3 LUFS against the master's −18.3. The
   deliverable is re-muxed with the video stream copied.

## Audio staging

A D1 sine has a crest factor of ~1.4, so `part_sub()` at peak 0.95 dominated a
straight sum and made the **returning note louder than the entire build**
(+3.1 dB). The sub bus is trimmed to 0.45 and the return sits at −0.2 dB against
the build. Loudness range rose from 2.7 to 4.9 LU as a result — the cut finally
has something to contrast with.

## Verified

`tools/gate.py` 9/9: 20.000 s · 1920×1080 · 30 fps · 600 frames · −18.3 LUFS ·
LRA 4.9 · −1.7 dBTP · cut 39.5 dB deep · silence −59.2 dBFS · return −0.2 dB ·
no stray blank frames · end card carries type to the final frame.
