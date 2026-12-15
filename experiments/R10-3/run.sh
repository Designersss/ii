#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c frozen.txt
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
g++ -std=c++20 -O2 -Wall -Wextra -Werror acquisition.cpp -o "$w/acquisition"
g++ -std=c++20 -O1 -g -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all acquisition.cpp -o "$w/ubsan"
/usr/bin/time -f 'rss_kib=%M elapsed_s=%e exit=%x' "$w/acquisition" ../R06-6d/projection.tsv "$w/export.tsv"
"$w/ubsan" ../R06-6d/projection.tsv "$w/ubsan.tsv"
python3 - ../R06-6d/projection.tsv "$w/export.tsv" "$w/ubsan.tsv" <<'PY'
import sys,pathlib
def read(p):
    rows=[tuple(map(int,l.split('\t'))) for l in pathlib.Path(p).read_text().splitlines()]
    assert len(rows)==len(set(r[:3] for r in rows))
    return {r[:3]:r[3] for r in rows}
a,b,c=map(read,sys.argv[1:])
assert a==b==c
assert len(a)==688
print("independent_projection_roundtrip=PASS triples=%d evidence=%d"%(len(a),sum(x.bit_count() for x in a.values())))
print("export_bytes=%d input_bytes=%d"%(pathlib.Path(sys.argv[2]).stat().st_size,pathlib.Path(sys.argv[1]).stat().st_size))
PY
