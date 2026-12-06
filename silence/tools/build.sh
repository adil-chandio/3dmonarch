#!/bin/sh
# rebuild the film from the score up
set -e
cd "$(dirname "$0")/.."
export PATH=/tmp/ffbin:$PATH
export HYPERFRAMES_FFMPEG_PATH=/tmp/ffbin/ffmpeg
export HYPERFRAMES_FFPROBE_PATH="$PWD/tools/ffprobe"
export HYPERFRAMES_BROWSER_PATH=/tmp/chrome/chrome.sh
python3=/tmp/venv/bin/python3
$python3 audio.py
$python3 - <<'PY'
import json
d = json.load(open('assets/data/waveform.json'))
open('index.html', 'w').write(open('tools/index.tpl.html').read().replace('__WAVE__', json.dumps(d)))
PY
npx --prefix /tmp/hf hyperframes check
npx --prefix /tmp/hf hyperframes render --quality=high -o renders/raw.mp4
ffmpeg -v error -i renders/raw.mp4 -i assets/audio/master.wav -map 0:v -map 1:a \
       -c:v copy -c:a aac -b:a 256k -ar 48000 -shortest -movflags +faststart \
       renders/silence.mp4 -y
$python3 tools/gate.py renders/silence.mp4
