#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root=$PWD
py="$1";d=$(realpath "$2");w=$(realpath -m "$3")
mkdir -p "$w";export OPENBLAS_NUM_THREADS=2
sha256sum -c frozen.txt
(cd "$d";sha256sum -c "$root/inputs.sha256")
bash build.sh "$w/native"
python3 ground.py "$d" "$d" "$w" prepare
"$w/native/fit" "$w/anchor-fit.bin" 2 "$w/anchor.weights" 4
"$py" ground.py "$d" "$d" "$w" cal
"$py" ground.py "$d" "$d" "$w" dev
"$w/native/execute" control
python3 verify.py ../../../experiments/R06-6d/projection.tsv "$w/native/execute" "$w/exec-results.json"
(cd "$w";sha256sum -c "$root/artifacts.sha256")
CXXFLAGS='-O1 -fsanitize=undefined -fno-sanitize-recover=all' bash build.sh "$w/ubsan"
"$w/ubsan/execute" control
python3 verify.py ../../../experiments/R06-6d/projection.tsv "$w/ubsan/execute" "$w/exec-ubsan.json"
cmp "$w/exec-results.json" "$w/exec-ubsan.json"
