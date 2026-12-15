#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c frozen.txt
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
bash build.sh "$w/ii"
"$w/ii" control
/usr/bin/time -f 'import_rss_kib=%M elapsed_s=%e exit=%x' "$w/ii" import ../../experiments/R06-6d/projection.tsv "$w/knowledge.snapshot"
/usr/bin/time -f 'regression_rss_kib=%M elapsed_s=%e exit=%x' python3 check.py "$w/ii" ../../experiments/R06-6d/projection.tsv "$w/knowledge.snapshot"
wc -c "$w/ii" "$w/knowledge.snapshot"
CXXFLAGS='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all' bash build.sh "$w/ii-ubsan"
"$w/ii-ubsan" control
python3 check.py "$w/ii-ubsan" ../../experiments/R06-6d/projection.tsv "$w/knowledge.snapshot"
echo 'UBSan PASS'
