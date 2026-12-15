#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
# Usage: run.sh PYTHON PROGRAMS_WORK EXTERNAL_DATA MATHQA_ZIP OUTPUT STAGE [OFFSET]
py="$1";d=$(realpath "$2");ext=$(realpath "$3");archive=$(realpath "$4");w=$(realpath -m "$5");stage="$6"
mkdir -p "$w"
sha256sum -c frozen.txt
(cd "$d"; printf '%s\n' '61e4c877048a515e9542e9ebf23318f52ed1c6a1a84f58e069605caf37761c4e  combined-fit.tsv' '895e3d8256eb3ebb136053fc3c863894fa76145bfc5172fa01707ed237c141b8  dev.jsonl' '3c1d516858bdca621fde5ff995c064d63922e09cf8759ae6c2b2b0fe886d69da  retrieval.bin' | sha256sum -c -)
case "$stage" in
 train) "$py" train.py "$d/combined-fit.tsv" "$w/context.pt" 1 ;;
 build) bash build.sh "$w/candidates" ;;
 dev) off="$7"; "$py" evaluate.py "$w/context.pt" "$d" "$ext" dev "$w/dev-$off.jsonl" --offset "$off" --limit 400 ;;
 rank) off="$7"; "$py" rerank.py "$w/context.pt" "$d" "$ext" "$w/candidates" "$d/retrieval.bin" "$w/rank-$off.jsonl" --offset "$off" --limit 400 ;;
 heldout) "$py" heldout.py "$w/context.pt" "$archive" "$d/combined-fit.tsv" "$w/candidates" "$d/retrieval" "$d/retrieval.bin" "$w/mathqa-test.jsonl" ;;
 verify) python3 controls.py "$w" "$d" "$w/raw-index.json" ;;
 *) echo "unknown stage" >&2; exit 1 ;;
esac
