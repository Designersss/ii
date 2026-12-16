#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root=$PWD
py="$1";data=$(realpath "$2");out=$(realpath -m "$3")
mkdir -p "$out";export OPENBLAS_NUM_THREADS=2
sha256sum -c frozen.txt
bash ../grounded-plan/build.sh "$out/native"
"$py" solve.py "$data" "$out" prepare
"$out/native/fit" "$out/op.bin" 6 "$out/op.weights" 6
"$out/native/fit" "$out/operand.bin" 2 "$out/operand.weights" 6
proj=../../../experiments/R06-6d/projection.tsv
"$py" solve.py "$data" "$out" cal "$out/native/execute" "$proj"
"$py" solve.py "$data" "$out" dev "$out/native/execute" "$proj"
"$py" verify.py "$data" "$out" "$out/native/execute" "$proj" "$out/metrics-index.json"
cmp metrics-index.json "$out/metrics-index.json"
(cd "$out";sha256sum -c "$root/artifacts.sha256")
CXXFLAGS='-O1 -fsanitize=undefined -fno-sanitize-recover=all' bash ../grounded-plan/build.sh "$out/ubsan"
"$py" solve.py "$data" "$out" dev "$out/ubsan/execute" "$proj"
"$py" verify.py "$data" "$out" "$out/ubsan/execute" "$proj" "$out/ubsan-index.json"
cmp metrics-index.json "$out/ubsan-index.json"
