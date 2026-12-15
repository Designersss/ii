#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c frozen.txt
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
sed '/^int main(int argc/,$d' ../R10-3/acquisition.cpp > "$w/acquisition_frozen.hpp"
g++ -std=c++20 -O2 -Wall -Wextra -Werror -I"$w" -I../R10-3 retention.cpp -o "$w/retention"
g++ -std=c++20 -O1 -g -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all -I"$w" -I../R10-3 retention.cpp -o "$w/ubsan"
for mode in retention ubsan; do
 /usr/bin/time -f 'rss_kib=%M exit=%x' "$w/$mode" write ../R06-6d/projection.tsv "$w/$mode.snap" "$w/unused"
 /usr/bin/time -f 'rss_kib=%M exit=%x' "$w/$mode" read ../R06-6d/projection.tsv "$w/$mode.snap" "$w/$mode.copy"
 cmp "$w/$mode.snap" "$w/$mode.copy"
done
cmp "$w/retention.snap" "$w/ubsan.snap"
echo "snapshot_bytes=$(wc -c < "$w/retention.snap") canonical_cmp=PASS"
export PYTHONPYCACHEPREFIX="$w/cache"
python3 ../R10-1/curriculum.py generate "$(cat seed.txt)" "$w/data"
python3 ../R10-2/learner.py fit "$w/data/train.jsonl" "$w/base.json" factorized
python3 retain.py write "$w/base.json" "$w/data" unused "$w/extended.json"
python3 retain.py read "$w/base.json" "$w/data" "$w/extended.json" "$w/pred"
for label in old alias cold; do
 echo "label=$label"
 python3 ../R10-1/curriculum.py score "$w/data/test-gold.jsonl" "$w/pred-$label.jsonl"
done
if [ "$#" -eq 1 ]; then
 test "$(git hash-object "$1")" = a1b43fa194defad85fe8e3bbcfbae2f6d10e56ee
 python3 retain.py external "$w/extended.json" "$w/data" "$1" unused
else
 echo "COGS_dev_raw=NOT_RUN"
fi
