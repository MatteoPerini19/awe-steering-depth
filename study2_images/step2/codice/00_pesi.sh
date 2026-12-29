#!/bin/bash
# 0. Downloads Qwen3-VL-4B-Instruct at a fixed revision, resuming from where it was if the network fails. Then it checks the SHA-256 of the weights.
REV=ebb281ec70b05090aa6165b016eac8ec08e71b17
D="$(cd "$(dirname "$0")/../.." && pwd)/locale.nosync/pesi/Qwen3-VL-4B-Instruct"; mkdir -p "$D"; cd "$D" || exit 1
while read -r f n h; do
  until [ "$(stat -f %z "$f" 2>/dev/null || echo 0)" = "$n" ]; do
    s=$(stat -f %z "$f" 2>/dev/null || echo 0); [ "$s" -gt "$n" ] && { echo "troppo grande: $f"; exit 2; }
    curl -sSfL -C - --connect-timeout 20 --speed-limit 20000 --speed-time 40 -o "$f" "https://huggingface.co/Qwen/Qwen3-VL-4B-Instruct/resolve/$REV/$f" || sleep 8
  done
  if [ "$h" != - ]; then [ "$(shasum -a 256 "$f" | cut -d' ' -f1)" = "$h" ] || { echo "SHA-256 diverso: $f"; exit 3; }; fi
  echo "$(date +%T) $f ok"
done <<'L'
config.json 1505 -
generation_config.json 269 -
chat_template.json 5502 -
merges.txt 1671839 -
model.safetensors.index.json 64742 -
preprocessor_config.json 390 -
video_preprocessor_config.json 385 -
tokenizer.json 7032403 -
tokenizer_config.json 10868 -
vocab.json 2776833 -
README.md 7133 -
model-00002-of-00002.safetensors 3908490048 046296a2a387efb43b0c997d5833c789604d168834f6e0d3064bf7bb13d002a6
model-00001-of-00002.safetensors 4967229296 30a01a0556622645a3cce87b655bbbbbc1f170c196099f1b666c93202c3339a9
L
echo COMPLETO
