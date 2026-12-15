#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(realpath -m "$1")
w=$(mktemp -d);trap 'rm -rf "$w"' EXIT
sed '/^int main(/,$d' ../../../experiments/R07-1/evidence.cpp > "$w/evidence_embed.hpp"
g++ -std=c++20 -Wall -Wextra -Werror -I"$w" ${CXXFLAGS:--O2} memory.cpp -o "$out"
