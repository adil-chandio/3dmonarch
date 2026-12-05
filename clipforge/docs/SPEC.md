# SPEC.md — "one word"

Every adjective as a number; the defaults banned by name; the shots by frame.

```
GOAL     A stranger watches 14 seconds and understands, without reading a
         word of copy, that a cut can be changed by asking for one word.
OUTPUT   HyperFrames-compatible composition · 1920 x 1080 · 30 fps · 14.000 s
         = 420 frames · 120 BPM · 1 beat = 15 frames · 4/4
TIME     28 beats = 7 bars of 2.000 s. Every cut, landing and hit sits on one.
         0.00  2.00  4.00  6.00  8.00  10.00  12.00  14.00   (bar lines)
LOOK     ground    #F5F6F7, one radial lift 5/255 from the top-left
         panel     #FFFFFF · r 20 · 1 px #E0E1DD · shadow 0 12px 24px @ 10 %
         ink       #111317 · muted #6C7179 · hairline #E0E1DD
         accent    #FF4A1C, four places only: the cut's rule, the playhead,
                   the changed word, the end mark
         display   Archivo 900, -3.5 % tracking, 118 px (claim) / 232 px (cut)
         body      Archivo 500, 20-24 px
         instrument JetBrains Mono 400/600, 10-15 px, +1.2 to +3 px tracking
         shadow    one contact shadow, offset down, blur <= 24; never a glow
         grain     4.5 %; it keeps the ember flood from banding under H.264
OBJECTS  the cut (4 shots, 3.2 s average), the editor window, the tool rail,
         the viewer, the inspector, the prompt field with its return key, the
         timeline with 3 tracks and 8 clips, the playhead, the export button,
         the pointer (34 px arrow + ring), the mark
MOTION   enter  power3.out 0.24-0.44 s · move power2.inOut 0.30-0.50 s
         exit   power4.in, ~40 % shorter than its entrance
         morph  power4.out 0.40-0.54 s (the flood is the long one)
         stagger clips 0.25 s on the 8th grid
         hard   type is SET, never faded: cut shots 2-4 and every title land at
                full ink on the beat and then hold dead still (motion.md)
         hero   one move per bar; secondary motion 50-70 % as far

SHOTS (the cut the viewer plays)
  0.00-2.00   MAKE          8 letters, ember rule draws under
  2.00-4.00   ONE LINE      smaller type: the film cuts, it is not one still
  4.00-9.86   THE CUT       the shot the prompt changes
  9.86-14.00  THAT SELLS    ember ground, the payoff card

SHOTS (the film around it)
  0.00-2.00   HOOK      the cut, full frame. frame 0 is already the card.
  2.00-2.54   ARRIVE    the editor slides up 86 px and closes around the cut
  2.54-2.96   DOCK      the cut recedes to a viewer; rail, inspector, dock in
  2.96-4.00   BUILD     8th-note clips land left to right, one per beat
  5.00-5.06   PLAY      pointer clicks PLAY; the playhead starts. One clock:
                        the viewer's time, the playhead and our time are the
                        same number, so the film is operated, not played back.
  6.44-6.92   SELECT    drag-selection grows across the word CUT
  7.02-7.30   ASK       the prompt types "just that word"; return, on the beat
  7.46        ANSWER    the cut cuts: CUT -> FILM, the clip relabels, the
                        inspector writes the diff
  8.00-9.42   RENDER    the export button becomes a meter, ember fills it
  9.42-9.86   FLOOD     the button becomes the film: ember floods the frame,
                        landing exactly on the cut's ember card
  9.86-11.00  FILM      the last card, full frame, watermark gone
  11.02-11.30 WIPE      paper wipes in from the left over the film
  11.00-12.75 CLAIM     three hard sets: "change a word." / "the cut follows." /
                        support line. no fades.
  12.75-14.00 MARK      the playhead becomes the wordmark CLIPFORGE

BANNED   cream paper with serif display and mono caps labels (the old build);
         a dark void with small UI floating in it; glow, neon, particles;
         purple/blue mesh gradients; glass cards; three cards in a row; a title
         over a dimmed screenshot; a docked corner logo; every element fading
         and sliding up; a mock-up of a feature the software does not have;
         a cursor that clicks without a cause; drifting or breathing titles;
         a voiceover that describes what the frame already shows; a score out
         of ten
QA       f000 (not empty) f060 f072 f090 f120 f150 f165 f192 f210 f219 f225
         f246 f258 f264 f282 f288 f300 f330 f360 f383 f420
         measured: -14.2 LUFS / -1.5 dBTP / LRA 2.4 · 14.00 s · 17.7 MB
         looked: every frame above at full size, plus a 360 px phone sheet
```

## What the reference gave, and what it did not

The reference (`hyperframes-oss/site/studio-launch-nib-sf-audio.mp4`) could not be
fetched from this sandbox (`SSL_ERROR_SYSCALL` on `static.heygen.ai`), so its
grammar comes from the repo's own measured notes — `motion.md` states its moves
(0.3-0.6 s with motion blur, exits 40-50 % shorter, stagger by one frame per
letter), and the README states its story ("ask for a launch video, get an
editable project, mark one word, the agent changes just that"). What is copied
is the *grammar*: real UI, a pointer with a cause, a container that becomes
another container, cuts on the beat. Not one pixel of its content is reused.
