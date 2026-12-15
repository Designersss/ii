#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(realpath -m "$1")
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
sed '/^int main(/,$d' ../../../experiments/R10-3/acquisition.cpp > "$w/acquisition_frozen.hpp"
sed '/^int main(/,$d' ../../../experiments/R10-4/retention.cpp > "$w/store_embed.hpp"
g++ -std=c++20 -Wall -Wextra -Werror -I"$w" -I../../../experiments/R10-3 -I../../../experiments/R07-1 ${CXXFLAGS:--O2} core.cpp -o "$out"
