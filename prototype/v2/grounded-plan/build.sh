#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(realpath -m "$1");mkdir -p "$out"
w=$(mktemp -d);trap 'rm -rf "$w"' EXIT
sed '/^int main(/,$d' ../../../experiments/R10-3/acquisition.cpp > "$w/acquisition_frozen.hpp"
sed '/^int main(/,$d' ../../../experiments/R10-4/retention.cpp > "$w/store_embed.hpp"
sed '/^int main(/,$d' ../core/core.cpp > "$w/core_embed.hpp"
g++ -std=c++20 -Wall -Wextra -Werror -I"$w" -I../../../experiments/R10-3 -I../../../experiments/R07-1 ${CXXFLAGS:--O2} execute.cpp -o "$out/execute"
g++ -std=c++20 -Wall -Wextra -Werror ${CXXFLAGS:--O2} ../semantics/fit.cpp -o "$out/fit"
