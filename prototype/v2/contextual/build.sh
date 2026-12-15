#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(realpath -m "$1")
w=$(mktemp -d);trap 'rm -rf "$w"' EXIT
sed '1,3d; /^int main(/,$d' ../programs/retrieval.cpp > "$w/retrieval_embed.hpp"
g++ -std=c++20 -O3 -Wall -Wextra -Werror -I"$w" candidates.cpp -o "$out"
