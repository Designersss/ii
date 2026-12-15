#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c frozen.txt
archive=$(realpath "$1")
test "$(sha256sum "$archive" | cut -d' ' -f1)" = 84f5296ab9a1ad0dc9464e08c491d65cd08830fca3acae9ab86f75e0fb81573c
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
export PYTHONPYCACHEPREFIX="$w/cache"
python3 -m py_compile ground.py
g++ -std=c++20 -O2 -Wall -Wextra -Werror -I../R04-1 reason.cpp -o "$w/reason"
g++ -std=c++20 -O1 -g -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all -I../R04-1 reason.cpp -o "$w/ubsan"
tar -xOzf "$archive" tasks_1-20_v1-2/en/qa2_two-supporting-facts_train.txt > "$w/train.txt"
sha256sum "$w/train.txt"
python3 ground.py fit "$w/train.txt" "$w/vocab.json"
tar -xOzf "$archive" tasks_1-20_v1-2/en/qa2_two-supporting-facts_test.txt > "$w/test.txt"
sha256sum "$w/test.txt"
python3 ground.py export "$w/test.txt" "$w/vocab.json" "$w/frames.tsv"
 /usr/bin/time -f 'baseline_rss_kib=%M elapsed_s=%e exit=%x' python3 ground.py baseline "$w/frames.tsv" "$w/base.tsv"
 /usr/bin/time -f 'native_rss_kib=%M elapsed_s=%e exit=%x' "$w/reason" < "$w/frames.tsv" > "$w/native.tsv"
python3 ground.py score "$w/test.txt" "$w/native.tsv" "$w/base.tsv"
"$w/ubsan" < "$w/frames.tsv" > "$w/ubsan.tsv"
cmp "$w/native.tsv" "$w/ubsan.tsv"
wc -c "$w/vocab.json" "$w/reason"
echo 'UBSan PASS'
