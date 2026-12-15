#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c frozen.txt
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
rustc --version
g++ --version | head -1
bash build.sh "$w/opt"
"$w/opt/policy-test"
"$w/opt/main" control
/usr/bin/time -f 'trace_rss_kib=%M wall_s=%e' "$w/opt/sample" traces > "$w/traces.tsv"
printf '9fb3c3f9e404a70a830f88ea10d672603a5b7d3343087a0c1b827501d8ed4bae  %s\n' "$w/traces.tsv" | sha256sum -c -
/usr/bin/time -f 'train_rss_kib=%M wall_s=%e' "$w/opt/train" < "$w/traces.tsv" > "$w/policy.tsv"
cmp policy.tsv "$w/policy.tsv"
/usr/bin/time -f 'eval_rss_kib=%M wall_s=%e' "$w/opt/sample" eval "$w/policy.tsv"
"$w/opt/main" import ../../../experiments/R06-6d/projection.tsv "$w/snapshot"
python3 real.py "$w/opt/main" "$w/snapshot" "$w/policy.tsv" ../../../experiments/R06-6d/projection.tsv
printf 'calc 128 * 256 2\nexit\n' | /usr/bin/time -f 'hybrid_smoke_rss_kib=%M wall_s=%e' "$w/opt/main" learned "$w/snapshot" "$w/policy.tsv"
printf 'II-ROUTE-2\n' > "$w/invalid.tsv"
if "$w/opt/main" learned "$w/snapshot" "$w/invalid.tsv" </dev/null; then echo 'invalid policy accepted' >&2; exit 1; fi
echo 'invalid policy rejected PASS'
wc -c "$w/opt/main" "$w/snapshot" "$w/policy.tsv"
CXXFLAGS='-O1 -g -fsanitize=undefined -fno-sanitize-recover=all' bash build.sh "$w/ubsan"
"$w/ubsan/main" control
"$w/ubsan/sample" eval "$w/policy.tsv"
python3 real.py "$w/ubsan/main" "$w/snapshot" "$w/policy.tsv" ../../../experiments/R06-6d/projection.tsv
echo 'C++ UBSan PASS (Rust library not UBSan-instrumented)'
