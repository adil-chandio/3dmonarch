# REVIEW.md — the harsh pass, and what is still weak

Run the way `references/review.md` asks: as a motion director who has seen the
film once, at speed, on a phone. Not as its author.

## What was measured

| number | value | target |
| --- | --- | --- |
| duration | 14.000 s / 420 frames | 14.000 |
| frame size | 1920 × 1080, 30 fps, CRF 14, 1 s keyint | — |
| integrated loudness | −14.2 LUFS | −14.0 ± 0.4 |
| true peak (off the AAC) | −1.5 dBTP | ≤ −1.0 |
| loudness range | 2.4 LU | — |
| file | 17.4 MB | — |

Audio was measured, not heard: EBU R128 off the encoded mux, `fx` peak +? dB
over the bed at each hit by construction (each stem is placed on the frame of
its cause). Nobody listened to it in this sandbox — the mix is verified by
instrument, and the stems are deterministic, so a fault would be a level or a
placement fault, not a taste fault.

## The cut windows (renders/seams.png, ±6 frames each)

| t | what changed | verdict |
| --- | --- | --- |
| 2.00 | the cut keeps playing, the editor arrives from below | clean: same frame, no jump |
| 2.54 | viewer recedes to its box, dock and inspector land | clean |
| 4.00 | the cut cuts to `THE CUT` | clean, hard, on the beat |
| 5.00 | PLAY: the playhead starts | clean; playhead is the cut's own clock |
| 6.50 | selection starts on `CUT` | clean |
| 7.30 | `CUT → FILM` | clean: word, clip label and inspector change on one frame |
| 9.86 | the flood lands on the cut's ember card | clean *after the fix*: the flood now overshoots 2 px and lands on the same frame the card begins |
| 11.00 | paper wipe over the film | clean: no word is ever printed on the ember card |
| 12.75 | claim → mark | clean hard cut |

Two seams were P0 in the first pass and are fixed:

1. **Torn ember edge at 9.86** — the export rect reached the frame one frame
   after the cut's card, leaving a 768 px sliver of dark for 1 frame. Cause:
   the flood and the cut's shot boundary were 2 frames apart. Fix: one boundary
   (9.86) for both, and the flood overshoots by 2 px while moving.
2. **Black type on the ember card at 11.0** — the claim's first line was being
   set while the film's last card was still on screen, so "change" printed over
   orange. Fix: the paper wipe now starts at 10.62 and lands exactly on 11.00,
   the frame the first word is set.

## What the contact sheet caught

- **`ONE LINE` (shot 2) was invisible in the *first* version of the sheet**,
  because that version was cropped by a bad resize. Re-rendered at 480 px and
  re-read: the shot is there, it is a real second beat, and it fixed the
  previous problem — the viewer held one card for 8 s, which `film.md` calls a
  tell ("any single treatment goes stale after about 6 s").
- **The pointer only exists from 2.00.** In the first build it had a decorative
  click at 0.94 on a viewer that had no control to click; `launch.md` requires
  the click to cause the next thing, so the click and its 0.6 s of drift were
  removed. Three clicks remain in fourteen seconds, each one a cause.
- **The inspector listed clip values before a clip was selected.** Now it is an
  empty inspector with hairlines until 6.92, then it fills, then it writes the
  diff at 7.46. A real editor behaves this way; a mockup does not.

## What is still weak (honest)

1. **The cut's own footage is type, not photography.** It is deliberate (we have
   no product photography and `spec.md` bans inventing a real place), but it
   means the "B-ROLL" track shows labelled clips with no picture behind them.
   With a real capture pass (`npx hyperframes capture`) those three lanes would
   carry thumbnails and the editor would read as a *footage* editor, not a type
   editor. That is the single biggest available upgrade.
2. **The claim is static for 1.4 s.** `motion.md` allows a hold, and a title
   that lands dead still is the rule, but with more time I would give the
   word `follows.` one word-level move at 11.75 (a 1 px rise, 2 frames) so the
   eye has somewhere to go without the line drifting.
3. **9.86–11.00 is one card for 1.14 s.** It is the payoff hold, and it is
   exactly where a viewer needs a rest after five moves in five seconds. Kept
   on purpose.
4. **`hyperframes check` could not be run** (no working headless Chrome in this
   sandbox), so the HTML surface is verified structurally — parse, JS syntax,
   `window.__timelines` registration, contract rules 1–12 read line by line —
   but not by the official linter. The Pillow renderer is the ground truth for
   the shipped file.

## Creative calls

- **Built storyline A ("one word")** from `docs/STORYLINES.md`; B ("the
  render") and C ("cut from html") were written and not built — B shows the
  factory instead of the product, C has no cause and no click.
- **Rejected the previous film's world entirely.** `spec.md` bans cream paper +
  serif display + mono caps labels by name, which is a fair description of the
  Krakatoa build. This film is the opposite surface: cool white app, one ember
  accent, Archivo 900, real UI.
- **The ember is rationed to four places**: the cut's rule, the playhead, the
  changed word, and the end mark. Everything else is ink on paper.
- **No voiceover.** The reference's promise is said by the pointer doing it,
  and `story.md` bans a voiceover that describes what the frame already shows.
