#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(realpath -m "$1"); mkdir -p "$out"
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
sed '/^int main(/,$d' ../../../experiments/R10-3/acquisition.cpp > "$w/acquisition_frozen.hpp"
sed '/^int main(/,$d' ../../../experiments/R10-4/retention.cpp > "$w/store_embed.hpp"
sed 's/^int main(/int baseline_main(/' ../core/core.cpp > "$w/core_embed.hpp"
rustc --edition=2021 -C opt-level=3 -C panic=abort --crate-type staticlib policy.rs -o "$w/libpolicy.a"
rustc --edition=2021 -C opt-level=3 train.rs -o "$out/train"
rustc --edition=2021 --test policy.rs -o "$out/policy-test"
for mode in main sample; do
 g++ -std=c++20 -Wall -Wextra -Werror -I"$w" -I../../../experiments/R10-3 -I../../../experiments/R07-1 ${CXXFLAGS:--O2} "$mode.cpp" "$w/libpolicy.a" -ldl -lpthread -lm -o "$out/$mode"
done
