#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c frozen.txt
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
sed '/^int main(int argc/,$d' ../R10-3/acquisition.cpp > "$w/acquisition_frozen.hpp"
sed '/^int main(int argc/,$d' ../R10-4/retention.cpp > "$w/retention_frozen.hpp"
g++ -std=c++20 -O2 -Wall -Wextra -Werror -I"$w" -I../R10-3 scale.cpp -o "$w/scale"
g++ -std=c++20 -O1 -g -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all -I"$w" -I../R10-3 scale.cpp -o "$w/ubsan"
for n in 1000 10000 100000; do
 echo "scale=$n"
 /usr/bin/time -f 'write_rss_kib=%M exit=%x' "$w/scale" write "$n" "$(cat seed.txt)" "$w/snapshot"
 /usr/bin/time -f 'read_rss_kib=%M exit=%x' "$w/scale" read "$n" "$(cat seed.txt)" "$w/snapshot"
 echo "snapshot_bytes=$(wc -c < "$w/snapshot") gzip_bytes=$(gzip -n -c "$w/snapshot" | wc -c)"
done
echo "ubsan_scale=1000"
"$w/ubsan" write 1000 "$(cat seed.txt)" "$w/snapshot"
"$w/ubsan" read 1000 "$(cat seed.txt)" "$w/snapshot"
