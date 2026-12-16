#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root=$PWD
py="$1";d=$(realpath "$2");w=$(realpath -m "$3");stage="$4"
mkdir -p "$w";export OPENBLAS_NUM_THREADS=2
sha256sum -c frozen.txt
(cd "$d";printf '%s\n' '3f70df008956816a8cecf3523f1126a009cdfc267ca7aface58070350f0a7d32  rank.npz' | sha256sum -c -)
case "$stage" in
 prepare) "$py" reason.py "$d" "$w" prepare "$5" ;;
 train) "$py" reason.py "$d" "$w" train ;;
 dev) "$py" reason.py "$d" "$w" evaluate 1000;cmp selection.json "$w/selection.json" ;;
 heldout) "$py" reason.py "$d" "$w" evaluate 1200 ;;
 verify) "$py" verify.py "$d" "$w" "$w/metrics-index.json";cmp metrics-index.json "$w/metrics-index.json";(cd "$w";sha256sum -c "$root/artifacts.sha256") ;;
 *) exit 1 ;;
esac
