#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c frozen.txt
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
/usr/bin/time -f 'lab_train_rss_kib=%M wall_s=%e' python3 learn.py "$w/models"
for p in semantic.tsv labels.tsv skills.tsv skills-revised.tsv world.tsv; do cmp "models/$p" "$w/models/$p"; done
bash build.sh "$w/ii"
"$w/ii" control
"$w/ii" import ../../../experiments/R06-6d/projection.tsv "$w/snapshot"
python3 controls.py "$w/ii" "$w/snapshot" "$w/models"
/usr/bin/time -f 'regression_wrapper_rss_kib=%M wall_s=%e' python3 evaluate.py "$w/ii" "$w/snapshot" "$w/models" test.jsonl "$w/regression-raw.jsonl" > "$w/regression.log"
head -7 "$w/regression.log"; tail -2 "$w/regression.log"
/usr/bin/time -f 'fresh_wrapper_rss_kib=%M wall_s=%e' python3 evaluate.py "$w/ii" "$w/snapshot" "$w/models" fresh.jsonl "$w/fresh-raw.jsonl" > "$w/fresh.log"
head -7 "$w/fresh.log"; tail -1 "$w/fresh.log"
python3 world_check.py "$w/ii" "$w/models"
if [ "$#" -gt 0 ]; then
 python3 external.py "$w/ii" "$w/snapshot" "$w/models" "$1" "$w/external-raw.json"
fi
printf 'what is 128 plus 256 ?\nIs Palace Bridge an instance of metal bridge ?\nfind twice the sum of 2 and 3\nat 12 , 14 predict moving east on free ground\nexit\n' | /usr/bin/time -f 'native_smoke_rss_kib=%M wall_s=%e' "$w/ii" chat "$w/snapshot" "$w/models"
wc -c "$w/ii" "$w/snapshot" "$w/models/"*.tsv
sha256sum "$w/regression-raw.jsonl" "$w/fresh-raw.jsonl"
CXXFLAGS='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all' bash build.sh "$w/ii-ubsan"
"$w/ii-ubsan" control
python3 controls.py "$w/ii-ubsan" "$w/snapshot" "$w/models"
python3 evaluate.py "$w/ii-ubsan" "$w/snapshot" "$w/models" test.jsonl "$w/ubsan-regression.jsonl" > "$w/ubsan-regression.log"
python3 evaluate.py "$w/ii-ubsan" "$w/snapshot" "$w/models" fresh.jsonl "$w/ubsan-fresh.jsonl" > "$w/ubsan-fresh.log"
cmp "$w/regression-raw.jsonl" "$w/ubsan-regression.jsonl"
cmp "$w/fresh-raw.jsonl" "$w/ubsan-fresh.jsonl"
python3 world_check.py "$w/ii-ubsan" "$w/models"
echo 'UBSan PASS, optimized/sanitized raw classifications match'
