#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root=$PWD
py="$1";data=$(realpath "$2");out=$(realpath -m "$3");stage="$4"
mkdir -p "$out"
export OPENBLAS_NUM_THREADS=2
sha256sum -c frozen.txt
case "$stage" in
 prepare) for s in train dev test; do "$py" corpus.py "$data" "$out" "$s"; done ;;
 features) "$py" features.py "$out" ;;
 fit) bash build.sh "$out/native"
  "$out/native/fit" "$out/pred.bin" 2 "$out/pred.weights" 4
  "$out/native/fit" "$out/roles.bin" 35 "$out/role.weights" 4
  (cd "$out"; sha256sum -c "$root/models.sha256") ;;
 dev) "$py" evaluate.py "$out" dev; cmp selection.json "$out/selection.json" ;;
 test) "$py" evaluate.py "$out" test; cmp test-results.json "$out/test-results.json" ;;
 bridge) bash build.sh "$out/native"; "$out/native/bridge" control
  "$py" bridge_check.py "$out" "$out/native/bridge" "$out/bridge-results.json"
  cmp bridge-results.json "$out/bridge-results.json" ;;
 ubsan) CXXFLAGS='-O1 -fsanitize=undefined -fno-sanitize-recover=all' bash build.sh "$out/ubsan"
  "$out/ubsan/bridge" control
  "$py" bridge_check.py "$out" "$out/ubsan/bridge" "$out/bridge-ubsan.json"
  cmp bridge-results.json "$out/bridge-ubsan.json" ;;
 *) echo "unknown stage" >&2; exit 1 ;;
esac
