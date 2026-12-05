# SPEC.md — "one line → cut"

The film as a director's brief to myself. Every adjective is a number. Written
before the build, checked against the frames afterwards.

```
GOAL     The viewer sees a sentence typed into a prompt and, sixty seconds later
         of screen time compressed to ten, a real cut, and thinks: I could ship
         a launch film from a bullet list.
OUTPUT   HyperFrames composition, 1920 x 1080, 30 fps, 10.000 s = 300 frames
TIME     120 BPM · 2 bars per 5 s · 1 beat = 15 frames = 0.500 s
         0.00 0.50 1.00 1.50 2.00 2.50 3.00 3.50 4.00 4.50
         5.00 5.50 6.00 6.50 7.00 8.00 8.50 9.00 9.50 10.00
         every cut, every landing, every hit sits on one of these

LOOK     ground      #F4F3F0 paper-white, one very soft radial (top-left, 4% lift)
         panel       #FFFFFF, radius 20 px, shadow 0 2px 0 #E2E0DA + 0 24px 60px 6% ink
         ink         #14161A · muted #6E7278 · hairline #E4E2DC
         accent      #FF4A1C, rationed to four places only:
                     the run button, the PLAYHEAD, the one highlighted word, the end card
         display     Archivo 900, -3.5% tracking, 84 px (timeline) / 120 px (claim)
         body        Archivo 500, -1% tracking, 28 px
         instrument  JetBrains Mono 400/600, 20 px, +6% tracking
         shadows     one contact shadow, offset 2 px, blur 0, 1 px hairline; never a glow
         grain       0 % — a UI needs to be clean; texture comes from hairlines and shadow
OBJECTS  the prompt box (a real input: placeholder, caret, return key)
         the timeline: a ruler, three tracks, clips with real names and durations
         the playhead: a 2 px ember rule with a 10 px head, the film's only moving vertical
         the viewer: a white frame with a contact shadow, playing
         the transport: play, timecode, and the export button
MOTION   enter     power4.out, 0.28-0.34 s
         move      power2.inOut, 0.30-0.50 s
         exit      power3.in, 0.16-0.22 s (40-50% shorter than its entrance)
         morph     power3.out, 0.20 s
         stagger   letters 1 frame, words 2 frames, rows 25 ms
         hero      one move per shot; secondary moves 50-70% as far, +100 ms

SHOTS
 0.00-1.50  HOOK      a prompt box sits centre; the cursor lands and types
                      "a launch film for our new product" at a typing rate that
                      finishes on the beat at 1.35; return key. sound: key ticks,
                      one soft tick per character group, a low thump on return.
 0.50-2.00  MORPH     the box widens 560 -> 1180 px, radius 14 -> 20, and becomes
                      the editor. the line stays as the first text clip. cursor
                      rides the morph. sound: one whoosh, no cut.
 2.00-3.20  BUILD     the timeline fills: three tracks, six clips land left to right
                      on the 8th grid, each with a name and a duration. the right
                      panel shows 8.0 s and 30 fps. sound: 6 pops, one per clip.
 3.20-4.60  PLAY      cursor hits PLAY; the playhead runs; the viewer fades up at
                      3.60 and plays the finished cut (real frames inside it).
                      sound: transport click, then the music opens.
 4.60-6.80  PROOF     two punch-ins on the timeline: the beat grid (rulers), then a
                      clip resizing 1.4 -> 3.0 s by drag. numbers update. this is the
                      product doing the work, not a screenshot sliding.
 6.80-8.20  PAYOFF    export: the button fills, a progress rule runs, the viewer
                      expands to fill the frame and plays the finished cut.
                      sound: riser into the hit on 8.20.
 8.20-9.30  CLAIM     "a launch film. from one line." two lines, one accent word.
 9.30-10.00 END       the mark: a playhead rule becomes the wordmark CLIPFORGE.
                      sound: oneshot, tail.

BANNED   cream paper with serif display and mono caps labels (the last film's look);
         a dark void with small UI floating in it; glow, particles, neon;
         three cards in a row; a title over a dimmed screenshot; a docked logo;
         every element fading and sliding up; a cursor that clicks without a cause;
         a made-up dashboard; an invented button
QA       frame 0 (never black), 0.45 (typing visible), 1.50 (morph has started),
         2.10 (first clips landed), 3.55 (playhead moving, viewer up),
         5.10 (punch-in on the grid, type >= 26 px), 6.60 (drag in progress),
         8.15 (export filling), 8.45 (claim legible), 9.95 (mark landed)
```

## Why this film and not the volcano

The last film was a fact-film on a paper plate. `references/spec.md` bans
"a cream or off-white paper ground with a serif display, italic accent words,
numbered 01 / 02 labels, small monospace caps labels" — which is nearly a
description of it. The reference film the person sent is the opposite: a
**product launch**, real UI, a cursor with a cause, morphs, beat-locked cuts.

So this is the other half of the tool: the film that shows what the software
does, made with the same twelve contract rules.
