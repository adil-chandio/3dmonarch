# FORENSIC.md — what is actually wrong, measured

I told you this film was at the level of the reference. It is not, and this
document is the proof. Not an opinion: the repo's own linter, its own craft
audit, and its own browser renderer were run against the shipped project, and
they return **36 errors and 13 warnings**.

Reproduce every number here with:

```bash
PATH=/tmp/ffbin:$PATH HYPERFRAMES_BROWSER_PATH=/tmp/chrome/chrome.sh \
  node hyperframes/dist/cli.js check --json
```

| Section | Errors | Warnings |
| --- | --- | --- |
| lint | 4 | 0 |
| runtime | 0 | 1 |
| layout | 21 | 1 |
| motion | 0 | 0 |
| contrast (WCAG AA) | 11 | 7 |
| craft | 0 | 4 |
| audio | 0 | 0 |
| **total** | **36** | **13** |

`ok: false`. The project does not pass its own toolchain.

---

## A. The surface that claims to be editable does not render correctly

This is the deepest mistake, and it invalidates the "editable HyperFrames
project" claim I made in the last turn.

**A1. `hyperframes render` works on it — and the output is broken.**
The render completes (4 s test, 11.9 s wall, audio mixed), but the frames show
an empty white editor: no viewer, no clips, no playhead, no cut inside the app.
Only the rail, the inspector chrome and one clip label survive.

**A2. Why.** `index.html` mounts the cut as a **full-frame layer on top**
(`#cut-layer`, z-index order 1) and the editor as another full-frame layer
(`#editor-layer`, 2). In the browser, `index.html` has no layout at all: the
scene hosts are empty divs, and the sub-composition content is injected into
them at render time with their own stacking. The result is not the linear film
the Pillow renderer draws — it is four independent full-frame layers piled up.
`check` reports the same thing from the other side: **`canvas_covered`** at
t=10.11 — "an opaque element covers the canvas above every other visible clip,
so the frame shows only it."

So: the MP4 I shipped is real, but the project I shipped beside it is a
**different film**, and a worse one. `index.html` is not a port of `render.py`.
It is a sketch of it.

**A3. Contract errors the linter names.**
- `missing_timeline_registry` — `index.html` never registers
  `window.__timelines["main"]`, so the root has no timeline (and the runtime
  would wait 45 s per scene on a real render).
- `gsap_non_transform_motion` ×3 — `compositions/cut.html` tweens `top`
  (`#s4-sweep`), `editor.html` tweens `left` (the playhead), `outro.html` tweens
  `left`/`top`/`width`/`height` (the flood). Layout properties snap to whole
  device pixels and stutter under seek-by-frame capture. Rule 6 of the contract
  says animate transforms; I animated layout boxes.
- `console_warning` — `GSAP target #ed-root #ed-root not found`: in
  `editor.html` the scene root is `#ed-root` **and** the selector prefix is
  `#ed-root `, so every tween is double-prefixed. Some of them silently hit
  nothing.

**A4. What that means for the "60-second edit" claim.** A person opening this
project in Studio would not see the film. They would see a mostly empty window.
The thing I said was the point of the delivery is the thing that fails.

---

## B. The craft audit: the film is too fast to read, and ends too early

**B1. `text_below_floor` ×3 — 6 text elements under 28 px for 0.5 s or more.**
Smallest: `LAUNCH FILM / 01` at 22 px. The floor is 2.6 % of the 1080 px short
side — 28 px — because that is what survives a phone. In the Pillow film the
same labels are 21–24 px, and the timeline's ruler labels are 11 px, the clip
labels 11 px, the inspector rows 11–14 px. Every one of those is below the floor
in the shipped MP4 too, not only in the HTML.

**B2. `line_unread` — the last line holds 1.23 s where the rule wants 2.00 s.**
"CLIPFORGE" appears at 12.75 and the film ends at 14.00. `story.md` §6: the last
line holds at least 2 s. `launch.md`: the end mark's call to action holds
1.5–3 s. I gave it 1.25 s and called it an end card.

**B3. The read-time arithmetic, done honestly.** `story.md` §6 gives a line
0.3 s per word plus 0.5 s. My claim line "change a word." is set at 11.00 and
the next thing arrives at 11.25 — 0.25 s to read three words, against a floor
of 1.4 s. "the cut follows." gets 1.5 s where its floor is 1.7 s. The film is
cut to a 0.5 s beat grid and the copy was never checked against reading speed:
**the grid won, the reader lost.**

**B4. `dead_stretch` / `blank_span` are clean** (no finding), because something
is always moving. That is not the same as something always *meaning*: 9.86 →
11.00 is one card held still for 1.14 s, and 12.75 → 14.00 is a static lockup.

---

## C. Contrast: 11 failures, 7 warnings — the "cool grey" UI is unreadable

WCAG AA needs 4.5:1 for body text and 3:1 for large text. Measured on the
rendered page:

| element | ratio | needs |
| --- | --- | --- |
| `#s2-line1` ("ONE") | 2.08:1 | 3:1 |
| `#s2-line2` ("LINE") | 1.12:1 | 3:1 |
| `#insp-h` (INSPECTOR) | 3.38:1 | 4.5:1 |
| `#t0` (track name TYPE) | 2.76:1 | 4.5:1 |
| inspector rows (two) | 2.23:1, 2.96:1 | 4.5:1 |
| rail glyphs | 3.24:1, 3.86:1 | 4.5:1 |
| `#tag` (end card line) | 3.77:1 | 4.5:1 |

`#s2-line1` at 1.12:1 is the shot where the cut says "LINE" — it is, for
practical purposes, invisible. I wrote those greys by eye (`#b0b4bc`,
`#888c92`, `#989ca2`, `#a8acb2`) and never measured one of them. In the Pillow
film the same values are used for the muted labels, so the same failures exist
in the MP4.

This is the single most damaging craft error in the film: a viewer on a phone
in daylight loses the UI entirely and the product reads as an empty white box.

---

## D. Layout: 21 errors, and they are all real

- `text_occluded` ×10 — text hidden beneath an opaque element. t=2.33:
  `#s2-line1` sits under `#s2`'s own opacity stack because both shots are
  `opacity: 1` in the same instant (the `set` at 2.0 turns one off and the
  other on, but `check` samples the seam and both are painted). This is a
  one-frame double-exposure at **every** cut in the HTML surface: 2.0, 4.0,
  9.86, 10.62, 12.75.
- `content_overlap` ×11 — two text blocks overlap; the inspector rows and the
  prompt field share the same box by construction.
- `escaped_container` ×1 — `#s4-sweep` is positioned far outside its offset
  parent (it is `left: 0; right: 0` inside `#s4` but its `top` is tweened
  through the parent's bounds; the coordinates were computed in a different
  frame).
- `canvas_covered` ×1 — A2 above.

In the Pillow film none of these exist by construction: it draws one composite
per frame. But that is exactly the point — **the two deliverables do not share
one truth**, so the one that the repo can verify is the broken one.

---

## E. Structure: the shape is not a launch film's shape

`story.md` §4 gives the beat table. Mapped against the shipped film:

| Beat | Should be | Mine | Verdict |
| --- | --- | --- | --- |
| Hook | ~8 % (1.1 s) | 0.00–2.00 (14 %) | ok in length, but it is a title card, not "the world and the need, or the feature already working" |
| Tension | ~12 % (1.7 s) | **absent** | **missing beat** |
| Reveal | ~8 % (1.1 s), 20–30 % in | 2.00–3.00 | ok |
| Proof | ~40 % (5.6 s), 3–6 verbs | 3.00–9.00 (43 %) | verbs exist: *play, select, ask, export* — good |
| Payoff | ~20 % (2.8 s), 60–80 % in, once | 9.42–11.00 | ok |
| Claim | ~8 % (1.1 s) | 11.00–12.75 (12.5 %) | ok |
| End card | ~8 % (1.1 s) | 12.75–14.00 | ok in share, fails B2 |

Two structural faults:

**E1. No tension beat.** The film opens on a finished cut and never shows the
old way failing. `launch.md` lists "the old way failing on screen, or a gag" as
the job of the second beat — it is what makes the product *needed* rather than
merely *present*. Without it the film is a demo, not a launch.

**E2. One world.** `story.md` §5: "a film visits several worlds, each with its
own background, light and scale … never one dark canvas with small UI floating
in it." The cut is a dark canvas; the editor is a white canvas; they are one
world with two surfaces, and after 2 s the entire film happens at one scale
(1920 px wide) until the 9.42 flood. The reference film is 26 s and cuts
between the app, a zoomed control and the result; mine holds one framing for
7 s.

**E3. The reference is 26 s and mine is 14 s.** I chose 14 s to keep the build
inside the tool budget, then wrote in the spec that 14 s was the right length.
`launch.md`: "usually 20–45 s". A 14 s launch film with seven beats gets 0.7 s
per beat — under the read floor. The length decision came from my budget, not
from the story, and it is the direct cause of B3.

---

## F. What the reference does that I did not

I could never fetch `studio-launch-nib-sf-audio.mp4` (host blocked,
`SSL_ERROR_SYSCALL`), so I inferred its grammar from `motion.md`. That was
honest but incomplete. What the docs state about those same official films, and
what my film does not do:

1. **Real footage and real output win.** `launch.md` §1: "What a viewer shares
   is real people and real output: in the official films, effects-heavy pieces
   drew about a tenth of the views of ones built on a real result." My film has
   no real footage, no screen recording, no face, no real product. It is a
   designed mock surface of a tool — and `launch.md` bans exactly that
   ("Everything that claims to be the product is the product. One invented
   button loses everyone who uses it").
2. **Motion blur.** `motion.md`: a fast move "carries motion blur on its own
   ease, peaking at its fastest frame: 6–12 px on text-sized elements, 15–20 px
   full-frame". My moves have **no blur at all** — not in Pillow, not in the
   HTML (`data-motion-blur` never set). Every move reads as a crisp slide,
   which is the single most visible difference between this and the reference.
3. **Isolate the action at 1.6–2×.** `launch.md` §2: "rebuild only the piece
   the beat uses and show it at 1.6–2× its real size. Text stays at least 26 px
   at 1080p after any push." My inspector rows and ruler labels are 11 px at
   1:1 — I never punched in to 2×, so the proof is illegible by design.
4. **3–5 transition kinds, each caused by an object.** I have: a slide-up
   arrival, a dock recede, a punch-in, a flood, a wipe. That is four kinds and
   it is the one thing I did get right.
5. **The end card is performed.** `launch.md` §"The end card": "the cursor
   clicks the mark and a fill rises through it … then the wordmark wipes in
   beside it. Then the call to action (a real button, the command to type),
   held 1.5–3 s." Mine: the rule appears and the word is set. No performance,
   no CTA.
6. **The cursor enters from off-screen** (4–7 % of frame). Mine fades in at
   2.00 already inside the window. `launch.md` is explicit.
7. **Click rings.** `motion.md` "Defaults that look generated" bans **click
   rings** by name. I draw a ring on all three clicks in `render.py` and in
   `pointer.html`.

---

## G. Bugs in the Pillow film itself (the shipped MP4)

Found by reading the code after the audit, not by the linter (it cannot see a
PNG sequence):

**G1. The hook plays the wrong shot.** `inner_time(t) == t` was the fix for the
"one clock" idea, but the cut's own shot map starts with `MAKE` at 0.0–2.0. So
the film's first two seconds are the *cut's title card*, not "the cut already
playing". Then at 2.0 the cut cuts to `ONE LINE` at the same moment the editor
arrives — two events on one frame, and the viewer sees the cut's opening twice.

**G2. The end card lands at 12.75 and the film ends at 14.00** — B2.

**G3. `#ed-root #ed-root`** — same double-prefix bug as A3 lives in the Pillow
port's HTML only, but the Pillow code carries the same mistake in spirit: the
editor is drawn at a fixed size whether or not the beat needs a punch-in.

**G4. Zero motion blur, zero motion-smear, in a film whose whole grammar is
UI moving fast.** In Pillow this is not a missing flag; it is missing code.

**G5. The render is single-threaded and takes 5m26s for 420 frames.** Not a
craft error, but it is why iteration was slow and why I cut the film to 14 s.
The reference tool renders 4 s in 11.9 s with parallel Chrome workers.

---

## H. The honest comparison

| | Reference (26 s Studio launch) | Mine (14 s "one word") |
| --- | --- | --- |
| Subject | real product, real output | a drawn surface of a tool |
| Length | 26 s | 14 s |
| Tension beat | present | **absent** |
| Worlds | several, entered through objects | one |
| Motion blur | yes, every fast move | **none** |
| Punch-in to 1.6–2× | yes | **no** |
| Min text size | ≥26 px after push | 11 px in the UI |
| Contrast | measured | **11 AA failures** |
| Cursor | enters off-screen, 4–7 % | fades in, already inside |
| Click rings | banned | **drawn** |
| End card | performed, CTA held 1.5–3 s | static, held 1.25 s |
| Editable project | yes, renders | **renders wrong** |

## I. What "next level" actually requires

Not more polish on this film. In order:

1. **One truth.** The film must be the HTML composition, rendered by
   `hyperframes render` — not a Pillow re-implementation beside it. Everything
   below is only verifiable if there is one artifact.
2. **Fix the 36 errors**, in the order the linter ranks them: registry, layout
   properties → transforms, double-prefix selectors, contrast (rewrite the grey
   palette to measured values), text floor (28 px), read times from `story.md`
   §6, end card ≥2 s.
3. **Add the missing beat and the missing length**: 24–30 s, with a tension
   beat (the old way failing) before the reveal.
4. **Make it real**: a genuine screen capture of a working tool, not a drawn
   app. If the product does not exist, the film must be about something that
   does — that is the one thing `launch.md` will not forgive.
5. **Motion blur, punch-ins, and a performed end card** — the three craft
   items that separate a clean slideshow from a film.

Until (1) and (4) are true, no amount of timing polish moves this to the
reference's level. That is what I was getting wrong: I was polishing a
beautifully drawn lie instead of building one verifiable thing.
