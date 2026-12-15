#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c frozen.txt
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
bash build.sh "$w/ii-v2"
"$w/ii-v2" control
"$w/ii-v2" import ../../../experiments/R06-6d/projection.tsv "$w/knowledge.snapshot"
/usr/bin/time -f 'evaluation_rss_kib=%M elapsed_s=%e exit=%x' python3 evaluate.py "$w/ii-v2" "$w/knowledge.snapshot" ../../../experiments/R06-6d/projection.tsv
printf 'calc 128 * 256 2\nexit\n' | /usr/bin/time -f 'native_rss_kib=%M elapsed_s=%e exit=%x' "$w/ii-v2" adaptive "$w/knowledge.snapshot"
wc -c "$w/ii-v2" "$w/knowledge.snapshot"
CXXFLAGS='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all' bash build.sh "$w/ii-v2-ubsan"
"$w/ii-v2-ubsan" control
python3 evaluate.py "$w/ii-v2-ubsan" "$w/knowledge.snapshot" ../../../experiments/R06-6d/projection.tsv
echo 'UBSan PASS'
