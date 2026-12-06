# SILENCE — a film about a mix

**20.000 s · 1920 × 1080 · 30 fps · 600 frames · stereo-free, mono master**

A short film whose subject is a mix and whose payoff is that the mix stops.
The waveform on screen is not a graphic of the audio — it **is** the audio,
measured from `assets/audio/master.wav` in 1200 buckets and drawn as 240 bars.

## The film, beat by beat

| time | what happens |
|---|---|
| 0.0–2.4 | **Title.** The room is dark; the film names itself. |
| 2.4–5.7 | **The claim.** `THIRTY TWO TRACKS` / **1,284** — clips and takes behind the twenty seconds. |
| 5.9 | **The split.** The single waveform collapses and becomes the eight parts it is made of — sub, chords, bass, kick, clap, hat, build, tail — each drawn from its own real stem envelope, each labelled with its measured RMS. |
| 13.3 | **The recombine.** The eight rows fold back into one waveform, built up from the floor. |
| 15.0–17.0 | **The build.** The waveform reaches its real maximum (1.000) and turns ember. |
| **17.0** | **The cut.** The arrangement stops dead. The waveform is gone in 0.22 s. The word **SILENCE** arrives over an empty frame. |
| 17.4–18.4 | **Nothing.** −59.2 dBFS. The film's actual subject. |
| 18.4 | **The return.** One note, alone, quieter than the mix it follows. |
| 18.9–20.0 | **The end card.** *The best part of the track is the part you can't hear.* |

## Why the cut is a cut, not a fade

`master.wav` measures **−13.7 dBFS RMS** through the build and **−53.2 dBFS**
across the cut — a **39.5 dB** drop in one frame, with the longest near-silent
run at 17.4–18.4 s measured at **−59.2 dBFS**. The one returning note measures
**−0.2 dB** against the build, i.e. the same loudness and falling, so it reads as
a return and not as a second climax. None of these numbers were drawn; they are
read back out of the rendered file by `tools/gate.py`.

## Files

```
index.html            the film — one file, no network, no runtime data
audio.py              builds master.wav, the 8 stems, and waveform.json
assets/audio/         master.wav (48 kHz · 24-bit) + stem_*.wav
assets/data/          waveform.json — 1200 real buckets, 8 bands, 8 stem envelopes
renders/silence.mp4   the deliverable
tools/gate.py         nine checks against the rendered file, not the source
tools/index.tpl.html  source template; index.html is built from it
tools/ffprobe         a PyAV ffprobe shim, so the pipeline has no system dependency
docs/ROUTE.md         how it was made, including the bugs that mattered
```

## Rebuild

```bash
PATH=/tmp/ffbin:$PATH python3 audio.py                      # score + data
python3 -c "import json;d=json.load(open('assets/data/waveform.json'));\
open('index.html','w').write(open('tools/index.tpl.html').read().replace('__WAVE__',json.dumps(d)))"
npx --prefix /tmp/hf hyperframes render --quality=high -o renders/raw.mp4
ffmpeg -i renders/raw.mp4 -i assets/audio/master.wav -map 0:v -map 1:a \
       -c:v copy -c:a aac -b:a 256k -shortest -movflags +faststart renders/silence.mp4
python3 tools/gate.py renders/silence.mp4
```

The last step exists because hyperframes' mux stage applies **+3 dB** to the
audio it wraps. Re-muxing the picture against the master is what keeps the
deliverable at the master's **−18.3 LUFS / −1.7 dBTP**; the raw hyperframes
render measures −15.3 LUFS. The picture stream is copied, never re-encoded.
