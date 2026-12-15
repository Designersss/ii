#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c frozen.txt
cogs=$(realpath "$1")
test "$(git -C "$cogs" rev-parse HEAD)" = 165a7b669eade971fa47bf568a2e51925360fed8
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
export PYTHONPYCACHEPREFIX="$w/cache"
python3 -m py_compile compose.py
python3 compose.py control "$w/toy.tsv" unused
for pair in train:eb101d5755415c4eea7071fb37d32ed56e610ef8 dev:a1b43fa194defad85fe8e3bbcfbae2f6d10e56ee test:0a954e9bde5089a186241f5cbf627bb7b2faef7b gen:a54a3c9b5f46464daf9b10fc6df7133796f1f293; do
 split=${pair%:*}; sha=${pair#*:}
 git -C "$cogs" show HEAD:data/"$split".tsv > "$w/$split.tsv"
 test "$(git hash-object "$w/$split.tsv")" = "$sha"
done
/usr/bin/time -f 'fit_rss_kib=%M exit=%x' python3 compose.py fit "$w/train.tsv" "$w/model.json"
for split in dev test gen; do
 cut -f1 "$w/$split.tsv" > "$w/input.txt"
 for mode in primitive compose; do
  echo "split=$split mode=$mode"
  /usr/bin/time -f 'predict_rss_kib=%M exit=%x' python3 compose.py predict "$w/model.json" "$w/input.txt" "$w/pred.json" "$mode"
  python3 ../COGS-pilot/pilot.py score "$w/$split.tsv" "$w/pred.json"
 done
done
