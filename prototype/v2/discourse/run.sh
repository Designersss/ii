#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root=$PWD
py="$1";archive=$(realpath "$2");model=$(realpath "$3");out=$(realpath -m "$4")
mkdir -p "$out"
export OPENBLAS_NUM_THREADS=2
sha256sum -c frozen.txt
(cd "$model"; sha256sum -c "$root/../semantics/models.sha256")
"$py" discourse.py "$archive" "$model" "$out"
cmp vocab.json "$out/vocab.json"
bash build.sh "$out/memory"
"$out/memory" control
python3 assess.py "$out" "$out/memory" "$out/results-final.json"
(cd "$out"; sha256sum -c "$root/raw.sha256")
cmp results.json "$out/results-final.json"
CXXFLAGS='-O1 -fsanitize=undefined -fno-sanitize-recover=all' bash build.sh "$out/memory-ubsan"
"$out/memory-ubsan" control
python3 assess.py "$out" "$out/memory-ubsan" "$out/results-ubsan.json"
cmp results.json "$out/results-ubsan.json"
