#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c frozen.txt
cogs=$(realpath "$1"); archive=$(realpath "$2")
test "$(git -C "$cogs" rev-parse HEAD)" = 165a7b669eade971fa47bf568a2e51925360fed8
test "$(sha256sum "$archive" | cut -d' ' -f1)" = 84f5296ab9a1ad0dc9464e08c491d65cd08830fca3acae9ab86f75e0fb81573c
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
export PYTHONPYCACHEPREFIX="$w/cache"
sed '/^int main(/,$d' ../BABI-native-memory/native.cpp > "$w/native_embed.hpp"
g++ -std=c++20 -O2 -Wall -Wextra -Werror -I. -I"$w" -I../R04-1 snapshot.cpp -o "$w/snapshot"
g++ -std=c++20 -O1 -g -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all -I. -I"$w" -I../R04-1 snapshot.cpp -o "$w/snapshot-ubsan"
"$w/snapshot" control
git -C "$cogs" show HEAD:data/train.tsv > "$w/cogs.tsv"
test "$(git hash-object "$w/cogs.tsv")" = eb101d5755415c4eea7071fb37d32ed56e610ef8
for split in train test; do tar -xOzf "$archive" tasks_1-20_v1-2/en/qa5_three-arg-relations_${split}.txt > "$w/$split.txt"; done
sha256sum "$w/train.txt" "$w/test.txt"
python3 ../BABI-event-memory/bridge.py fit "$w/cogs.tsv" "$w/train.txt" "$w/model.json"
python3 ../BABI-event-memory/bridge.py inputs "$w/test.txt" "$w/input.json"
python3 ../BABI-native-memory/adapter.py export "$w/model.json" "$w/input.json" "$w/frames.tsv" "$w/reference.json"
for mode in write read; do
 /usr/bin/time -f "$mode rss_kib=%M elapsed_s=%e exit=%x" "$w/snapshot" "$mode" "$w/events.snapshot" < "$w/frames.tsv" > "$w/$mode.tsv"
done
cmp "$w/write.tsv" "$w/read.tsv"
python3 ../BABI-native-memory/adapter.py score "$w/test.txt" "$w/read.tsv" "$w/reference.json"
"$w/snapshot" rewrite "$w/events.snapshot" "$w/rewrite.snapshot"
cmp "$w/events.snapshot" "$w/rewrite.snapshot"
wc -c "$w/events.snapshot" "$w/model.json" "$w/snapshot"
sha256sum "$w/events.snapshot"
"$w/snapshot" seed "$w/revision-before.snapshot"
"$w/snapshot" revise "$w/revision-before.snapshot" "$w/revision-after.snapshot"
"$w/snapshot" inspect "$w/revision-after.snapshot"
"$w/snapshot-ubsan" control
"$w/snapshot-ubsan" read "$w/events.snapshot" < "$w/frames.tsv" > "$w/ubsan.tsv"
cmp "$w/ubsan.tsv" "$w/read.tsv"
"$w/snapshot-ubsan" inspect "$w/revision-after.snapshot"
echo 'canonical roundtrip, restart parity, revision, UBSan PASS'
