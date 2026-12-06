# STORY v2 — 27 s, three worlds, one home stage

**The one-line premise:** a film that shows its own making. The first frame is
the cut; the last frame is the mark that cut ends on. Everything between is the
real app that produced it, filmed live, plus one thing the app has never shown
anyone: *you can render the cut from the same file the agent edits.*

**Subject:** the actual HyperFrames Studio running in this sandbox, driven by
Playwright and screen-recorded at 2× (3840×2160). Not a mock. The frames in
`stage/` and `footage/` are captures; nothing here is drawn.

**Worlds**
1. **The cut** — dark, 232 px type, ember accent. The film's own output.
2. **The studio** — light, real chrome, the timeline.
3. **The card** — ember, the mark, the CTA. Home again, but earned.

---

## Beat sheet (27.0 s, 30 fps)

| # | t (s) | len | beat | world | picture | sound |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 0.00–2.20 | 2.2 | **Hook** | cut | `MAKE` already mid-move, rule snaps under it, `LAUNCH FILM / 01` types on | bed in, low hit on 0 |
| 2 | 2.20–3.20 | 1.0 | **Transition** | → studio | the word `MAKE` becomes the app: cut pushes back, the app fills the frame | whoosh, 0.45 s |
| 3 | 3.20–6.20 | 3.0 | **Tension** | studio | the real app, the timeline, the cut playing in the viewer. **A click lands on a clip. Nothing about the cut changes.** A second click, same nothing. The cursor stops. | bed drops, a flat dead click ×2 |
| 4 | 6.20–8.40 | 2.2 | **Reveal** | studio | the cursor opens **Code**. The real `index.html` scrolls. The camera punishes in 1.6× on `data-composition-id="main"` | rising tone, one hit on open |
| 5 | 8.40–12.40 | 4.0 | **Proof A** | studio | cursor selects the word in the source, types a new one. The viewer's `MAKE` becomes `SOLD`. The timeline relabels. **Real cause, real effect.** | keystroke ticks, hit when the word changes |
| 6 | 12.40–16.40 | 4.0 | **Proof B** | studio | play. The cut runs **inside** the app at 1.6–2× camera: the ember clip under the playhead, the audio waveform moving | music opens up |
| 7 | 16.40–19.00 | 2.6 | **Proof C** | studio | Export. The real dialog. `render` starts. The progress bar is the app's, not ours. | one hit on click, bed holds |
| 8 | 19.00–22.00 | 3.0 | **Payoff** | → cut | the render lands: full-frame ember flood, the cut's last card `THAT SELLS`, once | the hit of the film |
| 9 | 22.00–24.40 | 2.4 | **Claim** | cut | `ONE LINE.` sets, then `A whole film.` — two lines, 2.4 s, no motion after landing | bed resolves |
| 10 | 24.40–27.00 | 2.6 | **End card** | card | the mark is **performed**: cursor arrives off-screen, clicks it, fill rises, wordmark wipes, CTA `clipforge.studio` held 2.6 s | click + swell, tail out |

---

## Why this fixes the audit

| FORENSIC finding | fix |
| --- | --- |
| no Tension beat | beat 3 — the old way visibly fails, 3.0 s (≈11 %) |
| one world | three, each entered by an object (word → app → card) |
| zero motion blur | `data-motion-blur="on"`, shutter 240, on every fast move |
| no punch-ins | 3 real 1.6–2× camera moves (Code, the word, the waveform) |
| mock product | the app **is** the footage; the only drawn thing is type |
| click rings | deleted |
| 11 px UI labels | smallest on-screen reading text is ≥ 28 px after camera scale |
| end card 1.23 s static | performed mark + CTA held 2.6 s |
| 14 s | 27 s, inside the 20–45 s type |
| read time 0.25 s | every line gets 0.5 s + 0.3 s/word; last line 2.4 s |
| two renderers | one: `hyperframes render` on this composition. The MP4 is the only deliverable. |

## What is *not* in this film

- No fake dashboard, no invented panel, no drawn cursor path over a screenshot.
- No click without a cause on screen.
- No line that keeps moving after it lands.
- No CTA that is not readable at arm's length: `clipforge.studio`, 44 px, 2.6 s.
