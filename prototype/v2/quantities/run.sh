#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root=$PWD
# Python with numpy==2.5.5, #77 outputs, #78 native candidate enumerator, archive.
py="$1";d=$(realpath "$2");c=$(realpath "$3");a=$(realpath "$4");w=$(realpath -m "$5");stage="$6"
mkdir -p "$w"
export OPENBLAS_NUM_THREADS=2
sha256sum -c frozen.txt
(cd "$d"; printf '%s\n' '61e4c877048a515e9542e9ebf23318f52ed1c6a1a84f58e069605caf37761c4e  combined-fit.tsv' '895e3d8256eb3ebb136053fc3c863894fa76145bfc5172fa01707ed237c141b8  dev.jsonl' '3c1d516858bdca621fde5ff995c064d63922e09cf8759ae6c2b2b0fe886d69da  retrieval.bin' | sha256sum -c -)
case "$stage" in
 graph) "$py" graph.py "$d/combined-fit.tsv" "$w" ;;
 inventory) "$py" inventory.py "$d/combined-fit.tsv" "$w/inventory.npz" ;;
 dev) "$py" assess.py "$w" "$d" dev; "$py" portfolio.py "$w" "$d" "$c" dev ;;
 heldout) "$py" assess.py "$w" "$d" heldout "$a"; "$py" portfolio.py "$w" "$d" "$c" heldout "$a" ;;
 enriched-dev) "$py" enriched.py "$w" "$d" "$c" dev ;;
 enriched-heldout) "$py" enriched.py "$w" "$d" "$c" heldout "$a" ;;
 verify) (cd "$w"; sha256sum -c "$root/models.sha256")
  "$py" verify.py "$w" "$d" "$a" "$w/raw-index.json"
  "$py" diagnose.py "$w" "$d"
  "$py" verify_enriched.py "$w" "$d" "$a" "$w/enriched-index.json"
  for f in selection.json portfolio-selection.json enriched-selection.json raw-index.json enriched-index.json; do cmp "$root/$f" "$w/$f"; done ;;
 *) echo "unknown stage" >&2; exit 1 ;;
esac
