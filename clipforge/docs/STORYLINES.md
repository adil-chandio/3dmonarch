# STORYLINES.md — three films, in words only

Written before the build, per `references/story.md`: three different films with
their own world, their own device, their own form. One was made.

## A — "one word" (built)

**World:** a paper-white editor. Not a mockup of a product we do not have: the
surfaces are the ones this pipeline actually runs — a timeline with clips, a
playhead, an inspector, an export button, a prompt field.
**Device:** a single continuous take. The cut is playing when we arrive; the
editor slides in *around* it; a pointer starts the playhead, drags a word,
submits a prompt, and the cut changes underneath it; the export button floods
the frame and becomes the film's last card.
**Form:** 14 s, 120 BPM, 28 beats. Four shots inside the cut, ten moves outside
it, every single one on the grid.
**The claim:** change a word, the cut follows. That is the reference film's
promise ("mark one word and the agent changes just that") said in our own
surface, with the pointer doing the work instead of a voiceover.

Why this one: it is the only storyline where the *product's own output* is the
hero image, and it is the only one that can be built without inventing a
feature. `references/types/launch.md` bans an invented dashboard outright; this
film shows a timeline, a viewer, an inspector and an export, and all four exist
in `render.py` / `build_compositions.py` / `encode.py`.

## B — "the render" (not built)

A single frame of a film, quartered, and each quarter is a different stage of the
same pipeline: a number in a map, a clip on a timeline, a waveform, an encode
log. No pointer at all; the camera does the moving, and the four panels converge
into the finished frame. Strong, but it is an explainer, not a launch: it shows
the *factory*, not the *thing the viewer gets*.

## C — "cut from html" (not built)

A browser window, real HTML, and the same doc rendered as a film beside it: two
columns, one source. The right column moves, the left one does not. It is the most
honest film about the tech and the least emotional: no cause, no click, no
consequence. It also drifts toward a code-typing cliché that `spec.md` bans.

## The one that was rejected before these

A fact-film on cream paper (the Krakatoa build). `spec.md` bans that look by
name — cream paper, serif display, italic accent words, mono caps labels, pill
chips — and the reference the person sent is a product launch, not an essay.
That direction is closed.
