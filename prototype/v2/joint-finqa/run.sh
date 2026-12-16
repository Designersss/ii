#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root=$PWD
py="$1";data=$(realpath "$2");old=$(realpath "$3");out=$(realpath -m "$4")
mkdir -p "$out";export OPENBLAS_NUM_THREADS=2
sha256sum -c frozen.txt
(cd "$old";sha256sum -c "$root/inputs.sha256")
bash ../grounded-plan/build.sh "$out/native"
for part in 0 1 2 3; do "$py" joint.py "$data" "$old" "$out" prepare "$part"; done
cat "$out"/pair-{0,1,2,3}.bin > "$out/pair.bin"
"$out/native/fit" "$out/pair.bin" 2 "$out/pair.weights" 6
proj=../../../experiments/R06-6d/projection.tsv
"$py" joint.py "$data" "$old" "$out" evaluate cal "$out/native/execute" "$proj"
"$py" joint.py "$data" "$old" "$out" evaluate test "$out/native/execute" "$proj"
"$py" verify.py "$data" "$out" "$out/index.json"
cmp metrics-index.json "$out/index.json"
(cd "$out";sha256sum -c "$root/artifacts.sha256")
