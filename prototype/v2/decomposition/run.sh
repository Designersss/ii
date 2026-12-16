#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root=$PWD
py="$1";data=$(realpath "$2");out=$(realpath -m "$3")
mkdir -p "$out";export OPENBLAS_NUM_THREADS=2
sha256sum -c frozen.txt
bash build.sh "$out/native"
python3 plan.py "$data" "$out" prepare
c=$(python3 -c 'import json,sys;print(len(json.load(open(sys.argv[1]))["plans"]))' "$out/meta.json")
"$out/native/fit" "$out/fit.bin" "$c" "$out/weights.bin" 6
"$py" plan.py "$data" "$out" cal
"$py" plan.py "$data" "$out" dev
"$out/native/schedule" control
python3 verify.py "$data" "$out" "$out/native/schedule" "$out/index.json"
(cd "$out";sha256sum -c "$root/artifacts.sha256")
CXXFLAGS='-O1 -fsanitize=undefined -fno-sanitize-recover=all' bash build.sh "$out/ubsan"
"$out/ubsan/schedule" control
python3 verify.py "$data" "$out" "$out/ubsan/schedule" "$out/ubsan-index.json"
cmp "$out/index.json" "$out/ubsan-index.json"
