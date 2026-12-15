#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root=$PWD
py="$1";w=$(realpath "$2");stage="$3"
export OPENBLAS_NUM_THREADS=2
sha256sum -c frozen.txt
case "$stage" in
 prepare) "$py" docqa.py "$w" prepare "$4" ;;
 fit) "$py" docqa.py "$w" fit ;;
 evaluate) "$py" docqa.py "$w" evaluate; python3 verify.py "$w" "$w/metrics.json" ;;
 verify) (cd "$w";sha256sum -c "$root/artifacts.sha256") ;;
 *) echo "unknown stage" >&2;exit 1 ;;
esac
