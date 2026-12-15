#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c frozen.txt
cogs=$(realpath "$1"); archive=$(realpath "$2")
test "$(git -C "$cogs" rev-parse HEAD)" = 165a7b669eade971fa47bf568a2e51925360fed8
test "$(sha256sum "$archive" | cut -d' ' -f1)" = 84f5296ab9a1ad0dc9464e08c491d65cd08830fca3acae9ab86f75e0fb81573c
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
export PYTHONPYCACHEPREFIX="$w/cache"
python3 -m py_compile adapter.py
g++ -std=c++20 -O2 -Wall -Wextra -Werror -I../R04-1 native.cpp -o "$w/native"
g++ -std=c++20 -O1 -g -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all -I../R04-1 native.cpp -o "$w/native-ubsan"
git -C "$cogs" show HEAD:data/train.tsv > "$w/cogs.tsv"
test "$(git hash-object "$w/cogs.tsv")" = eb101d5755415c4eea7071fb37d32ed56e610ef8
for split in train test; do tar -xOzf "$archive" tasks_1-20_v1-2/en/qa5_three-arg-relations_${split}.txt > "$w/$split.txt"; done
sha256sum "$w/train.txt" "$w/test.txt"
/usr/bin/time -f 'fit_rss_kib=%M exit=%x' python3 ../BABI-event-memory/bridge.py fit "$w/cogs.tsv" "$w/train.txt" "$w/model.json"
python3 ../BABI-event-memory/bridge.py inputs "$w/test.txt" "$w/input.json"
/usr/bin/time -f 'adapter_rss_kib=%M elapsed_s=%e exit=%x' python3 adapter.py export "$w/model.json" "$w/input.json" "$w/frames.tsv" "$w/reference.json"
wc -c "$w/model.json" "$w/frames.tsv" "$w/native"
/usr/bin/time -f 'native_rss_kib=%M elapsed_s=%e exit=%x' "$w/native" < "$w/frames.tsv" > "$w/native.tsv"
python3 adapter.py score "$w/test.txt" "$w/native.tsv" "$w/reference.json"
"$w/native-ubsan" < "$w/frames.tsv" > "$w/ubsan.tsv"
cmp "$w/native.tsv" "$w/ubsan.tsv"
echo 'UBSan PASS, outputs identical'
