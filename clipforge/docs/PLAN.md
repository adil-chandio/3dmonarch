# PLAN.md — how we get to the reference's level, and what "done" means

No adjectives. Each step has a gate: a command whose output decides pass/fail.
A step is not "done" because it looks good; it is done when the gate is green.

---

## Step 0 — the foundation (this turn)

**Gate 0:** `hyperframes check` reaches `ok: true` on a project that is one
truth: `index.html` + scenes is the film, and there is no second renderer.

That means, in this order:

1. **One surface, no twin.** Delete the Pillow film as a *deliverable*. It can
   stay in the repo as history, but nothing ships that it renders. Every frame
   of the film comes from `hyperframes render`.
2. **The subject is real.** The hero is the actual HyperFrames Studio in this
   sandbox, captured from the running server (`stage/*.png`, real captures at
   2×): the app at rest, the preview playing, the editor, the Export dialog. Not
   drawn, not a mock. This satisfies the one rule `launch.md` will not forgive.
3. **Fix all 36 findings**, by class:
   - registry: a real `window.__timelines["main"]` on the root, and every scene
     keyed by its own `data-composition-id`;
   - layout-property tweens → transform tweens (`x/y/scale`, `clip-path`);
   - the `#ed-root #ed-root` double prefix;
   - contrast: greys re-derived from measured ratios, then re-measured;
   - text floor: no reading text under 28 px, no UI text under 26 px *after*
     its punch-in;
   - read times from `story.md` §6 (0.5 s + 0.3 s a word), last line ≥ 2 s.
4. **A checker of our own** that fails the build on: missing readable-time,
   a move longer than 0.6 s, a title that keeps moving after it lands, a click
   with no cause, a colour below AA. `tools/gate.py`.

**Sample the proof:** `hyperframes check --json` prints
`"ok": true`. That is the only accepted evidence.

---

## Step 1 — the story (24–30 s, seven beats)

The current film has no tension beat and one world. The rewrite:

| Beat | Job | Time |
| --- | --- | --- |
| Hook | the finished cut, full frame, already moving | 0–3.0 |
| Tension | **the old way failing**: the cut on screen, and a hand/frame that cannot change it — the frame sits still, a cursor drags over the word, nothing happens | 3.0–6.0 |
| Reveal | the app is named: the real Studio, full frame, the project loading | 6.0–8.5 |
| Proof | 3 verbs in the real UI: *open the project, play the cut, click the clip* | 8.5–17 |
| Proof 2 | *ask for the word, watch the cut change* — the agent panel and the timeline relabel | 17–21 |
| Payoff | export renders, the flood, the cut's last card, once | 21–25 |
| Claim + mark | one line, then the mark performed, CTA held 2–3 s | 25–30 |

Three worlds, each entered through an object: the cut (dark) → the studio
(light) → the rendered card (ember). One home stage (the studio).

---

## Step 2 — the craft that is missing

1. **Motion blur on every fast move.** `data-motion-blur="on"` on the root, and
   in the Pillow twin (if it survives) a real 6–12 px smear on text moves, 15–20
   px full-frame.
2. **Punch-ins to 1.6–2×** for the inspector, the clip, the export — the UI is
   unreadable at 1:1 and `launch.md` says so explicitly.
3. **A performed end card**: the cursor clicks the mark, a fill rises through
   it, the wordmark wipes in, then a real CTA held 1.5–3 s.
4. **The cursor enters from off-screen** and is 4–7 % of frame height.
5. **Delete the click rings** (`motion.md` bans them by name).
6. **No title that keeps moving.** Land, then dead still.

**Gate 2:** `check` still `ok: true`, plus `snapshot --at` on every seam with no
jump, and a side-by-side against the reference film if it ever becomes
fetchable (`snapshot --against`).

---

## Step 3 — the sound

`sound.md`: the bed is the clock; every fx has an on-screen cause; hits 3–6 dB
over the bed; rotate the takes so the same whoosh never repeats; −16…−14 LUFS
and ≤ −1 dBTP measured **off the encoded file**.

**Gate 3:** `npx hyperframes audio <file> --json` reports loudness in range and
every hit within 1 frame of its picture.

---

## Step 4 — proof

**Gate 4:** deliver three things that agree with each other:
1. `renders/*.mp4` from `hyperframes render`;
2. the same project openable in Studio (a `preview --background` link);
3. `docs/REVIEW.md` whose numbers were read off the file, not remembered.

Then, and only then, the film gets called done.

---

## What we do *not* do

- No second renderer. If a frame cannot be produced by `hyperframes render`, it
  is not in the film.
- No invented product. If a beat needs a screen we cannot capture, the beat
  changes, not the screen.
- No "looks good" without a number. Every claim in a reply must name the
  command that produced it.
