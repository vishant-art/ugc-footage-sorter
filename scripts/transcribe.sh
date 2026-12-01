#!/usr/bin/env bash
# Transcribe every clip in a folder to <clip>.txt for match_clips.py.
# Needs ffmpeg and the openai-whisper command line tool (pip install openai-whisper).
# Usage: transcribe.sh <clips_folder> <out_folder> [model]
#   model defaults to "small". Use "medium" for mixed-language speech.
set -euo pipefail
if [[ "${1:-}" == "-h" || "${1:-}" == "--help" || $# -lt 2 ]]; then
  sed -n '2,5p' "$0" | sed 's/^# \{0,1\}//'
  exit 0
fi
SRC="$1"; OUT="$2"; MODEL="${3:-small}"
command -v ffmpeg >/dev/null || { echo "ffmpeg not found"; exit 1; }
command -v whisper >/dev/null || { echo "whisper not found: pip install openai-whisper"; exit 1; }
mkdir -p "$OUT/wav"
shopt -s nullglob nocaseglob
for f in "$SRC"/*.{mp4,mov,m4v,mxf,mts}; do
  base="$(basename "${f%.*}")"
  [[ -s "$OUT/${base}.txt" ]] && continue
  if ! ffmpeg -nostdin -loglevel error -y -i "$f" -vn -ac 1 -ar 16000 "$OUT/wav/${base}.wav"; then
    echo "${base}: no audio track (proxy files often have none); empty transcript written"
    : > "$OUT/${base}.txt"; continue
  fi
  whisper "$OUT/wav/${base}.wav" --model "$MODEL" --output_format txt --output_dir "$OUT" >/dev/null 2>&1 || : > "$OUT/${base}.txt"
  echo "${base}: $(wc -w < "$OUT/${base}.txt" | tr -d ' ') words"
done
