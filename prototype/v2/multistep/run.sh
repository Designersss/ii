#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root=$PWD
py="$1";data=$(realpath "$2");old=$(realpath "$3");out=$(realpath -m "$4");stage="$5"
mkdir -p "$out";export OPENBLAS_NUM_THREADS=2
sha256sum -c frozen.txt
(cd "$data/work";sha256sum -c "$root/finqa-inputs.sha256")
(cd "$old";sha256sum -c "$root/pair-input.sha256")
case "$stage" in
 build) g++ -std=c++20 -O2 -Wall -Wextra -Werror rational.cpp -o "$out/rational"
  g++ -std=c++20 -O1 -Wall -Wextra -Werror -fsanitize=undefined -fno-sanitize-recover=all rational.cpp -o "$out/rational-ubsan"
  g++ -std=c++20 -O3 -Wall -Wextra -Werror ../semantics/fit.cpp -o "$out/fit" ;;
 prepare) "$py" learn.py "$data" "$old" "$out" prepare "$6" ;;
 fit) for k in shape bind; do cat "$out"/$k-{0,1,2,3}.bin > "$out/$k.bin"; done
  n=$(python3 -c 'import json,sys; print(len(json.load(open(sys.argv[1]))))' "$out/plans.json")
  "$out/fit" "$out/shape.bin" "$n" "$out/shape.weights" 6
  "$out/fit" "$out/bind.bin" 2 "$out/bind.weights" 6 ;;
 cal|tatqa) "$py" learn.py "$data" "$old" "$out" evaluate "$stage" "$out/rational" "$out/tatqa-dev.json" "$6" 200 ;;
 verify) "$py" verify.py "$data" "$out" "$out/rational" "$out/index.json"
  cmp index.json "$out/index.json"
  (cd "$out";sha256sum -c "$root/artifacts.sha256")
  "$py" verify.py "$data" "$out" "$out/rational-ubsan" "$out/ubsan-index.json"
  cmp "$out/index.json" "$out/ubsan-index.json" ;;
 *) echo "unknown stage" >&2;exit 1 ;;
esac
