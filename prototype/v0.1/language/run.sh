#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
py="$1"
sha256sum -c frozen.txt
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
export PYTHONPYCACHEPREFIX="$w/cache"
"$py" -m py_compile chat.py evaluate.py labels.py
"$py" -c 'import spacy,en_core_web_sm; print("spacy",spacy.__version__,"model",en_core_web_sm.__version__)'
bash ../build.sh "$w/ii"
"$w/ii" import ../../../experiments/R06-6d/projection.tsv "$w/knowledge.snapshot"
/usr/bin/time -f 'language_rss_kib=%M elapsed_s=%e exit=%x' "$py" evaluate.py "$w/ii" "$w/knowledge.snapshot" labels.json ../../../experiments/R06-6d/projection.tsv
printf 'Is Potsdam a city?\nWhat is the capital of Sweden?\nexit\n' | "$py" chat.py "$w/ii" "$w/knowledge.snapshot" labels.json
wc -c labels.json "$w/knowledge.snapshot" "$w/ii"
