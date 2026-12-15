#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c frozen.txt
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
seed=$(cat seed.txt)
python3 ../R10-1/curriculum.py generate "$seed" "$w/data"
PYTHONPYCACHEPREFIX="$w/cache" python3 -m py_compile learner.py
sed '/^int main(int argc,char\*\* argv)/,$d' ../R09-2/compose.cpp > "$w/compose_frozen.hpp"
g++ -std=c++20 -O2 -Wall -Wextra -Werror -I"$w" -I../R09-2 previous.cpp -o "$w/previous"
for mode in empty memorize factorized; do
 echo "mode=$mode"
 /usr/bin/time -f 'fit_rss_kib=%M' python3 learner.py fit "$w/data/train.jsonl" "$w/$mode.json" "$mode"
 for split in dev test; do
  echo "split=$split"
  /usr/bin/time -f 'predict_rss_kib=%M' python3 learner.py predict "$w/$mode.json" "$w/data/$split-inputs.jsonl" "$w/pred.jsonl"
  python3 ../R10-1/curriculum.py score "$w/data/$split-gold.jsonl" "$w/pred.jsonl"
 done
done
python3 learner.py check "$w/factorized.json" "$w/data/train.jsonl"
python3 - "$w/data/test-inputs.jsonl" <<'PY' | "$w/previous"
import sys,json
for line in open(sys.argv[1]): print(json.loads(line)["text"])
PY
echo "acquired_state:"
cat "$w/factorized.json"
echo "dataset_manifest:"
cat "$w/data/manifest.json"
