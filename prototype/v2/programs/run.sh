#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root=$PWD
ext=$(realpath "$1"); archive=$(realpath "$2"); out=$(realpath -m "$3");mkdir -p "$out"
sha256sum -c frozen.txt
python3 extract.py "$ext/gsm-train.jsonl" "$out"
python3 prepare.py "$ext/gsm-train.jsonl" "$out"
python3 mathqa.py "$archive" "$out/mathqa-fit.tsv"
cat "$out/fit.tsv" "$out/mathqa-fit.tsv" > "$out/combined-fit.tsv"
bash build.sh "$out"
/usr/bin/time -f 'gsm_train_rss_kib=%M wall_s=%e' "$out/decoder" train "$out/fit.tsv" "$out/gsm-only-weights.bin" 8
"$out/retrieval" fit "$out/fit.tsv" "$out/gsm-only-retrieval.bin"
/usr/bin/time -f 'mixed_train_rss_kib=%M wall_s=%e' "$out/decoder" train "$out/combined-fit.tsv" "$out/weights.bin" 8
"$out/retrieval" fit "$out/combined-fit.tsv" "$out/retrieval.bin"
(cd "$out"; sha256sum -c "$root/models.sha256")
python3 portfolio.py "$out" "$ext" dev
python3 portfolio.py "$out" "$ext" gsm
python3 portfolio.py "$out" "$ext" svamp
(cd "$out"; sha256sum -c "$root/selection.sha256")
python3 verify.py "$out" "$ext" "$root/gate.tsv" "$(realpath ../integrated)"
printf 'A shop has 3 items for 5 dollars each. How much does it cost?\nexit\n' | /usr/bin/time -f 'research_native_rss_kib=%M wall_s=%e' "$out/ii" research-word-problem "$out/retrieval.bin" gate.tsv
wc -c "$out/ii" "$out/weights.bin" "$out/retrieval.bin" "$out/gsm-only-weights.bin" "$out/gsm-only-retrieval.bin"
