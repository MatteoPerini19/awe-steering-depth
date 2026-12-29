#!/bin/bash
# Downloads the weights of Qwen2.5-Omni-3B (without the speech part: file 3) to locale.nosync/. It resumes from where it stopped.
cd "$(dirname "$0")/.." && mkdir -p locale.nosync/pesi/Qwen2.5-Omni-3B && cd locale.nosync || exit 1
R=f75b40e3da2003cdd6e1829b1f420ca70797c34e; U=https://huggingface.co/Qwen/Qwen2.5-Omni-3B/resolve/$R; D=pesi/Qwen2.5-Omni-3B
prendi() { for i in $(seq 1 40); do curl -sSfL -C - --retry 5 --retry-delay 5 --connect-timeout 20 --speed-limit 2000 --speed-time 60 "$1" -o "$2" && return 0; [ $? = 33 ] && return 0; sleep 10; done; return 1; }
for f in LICENSE README.md added_tokens.json chat_template.json config.json generation_config.json merges.txt model.safetensors.index.json preprocessor_config.json special_tokens_map.json tokenizer.json tokenizer_config.json vocab.json; do prendi $U/$f $D/$f || echo "manca $f"; done
for k in 1 2; do prendi $U/model-0000$k-of-00003.safetensors $D/model-0000$k-of-00003.safetensors && echo "$(date +%T) pesi $k scaricati"; done
shasum -a 256 $D/*.safetensors
echo FINITO
