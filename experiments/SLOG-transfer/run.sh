#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c frozen.txt
cogs=$(realpath "$1")
slog=$(realpath "$2")
test "$(git -C "$cogs" rev-parse HEAD)" = 165a7b669eade971fa47bf568a2e51925360fed8
test "$(git -C "$slog" rev-parse HEAD)" = 1c55df85006d58b842520c79dcb8e1b43df2836f
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT
export PYTHONPYCACHEPREFIX="$w/cache"
python3 -m py_compile transfer.py
python3 transfer.py control
git -C "$cogs" show HEAD:data/train.tsv > "$w/train.tsv"
test "$(git hash-object "$w/train.tsv")" = eb101d5755415c4eea7071fb37d32ed56e610ef8
/usr/bin/time -f 'fit_rss_kib=%M exit=%x' python3 transfer.py fit "$w/train.tsv" "$w/model.json"
git -C "$slog" show HEAD:data/cogs_LF/test.tsv > "$w/test.tsv"
test "$(git hash-object "$w/test.tsv")" = c1f761d8298bb78c052c97a9470552d02698d591
git -C "$slog" show HEAD:data/generalization_sets.zip > "$w/gen.zip"
test "$(git hash-object "$w/gen.zip")" = 3ad76c5ad2a1662aee7eb0bb46a7bf5fbabbde1f
# Published password in SLOG README; evaluation only, never training.
unzip -p -P SLOG "$w/gen.zip" generalization_sets/gen_cogsLF.tsv > "$w/gen.tsv"
sha256sum "$w/test.tsv" "$w/gen.tsv"
for split in test gen; do
 echo "split=$split"
 python3 transfer.py inputs "$w/$split.tsv" "$w/input.json"
 /usr/bin/time -f 'predict_rss_kib=%M exit=%x' python3 transfer.py predict "$w/model.json" "$w/input.json" "$w/pred.json"
 python3 transfer.py score "$w/$split.tsv" "$w/pred.json" "$w/train.tsv"
done
