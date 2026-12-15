#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(realpath -m "$1");mkdir -p "$out"
w=$(mktemp -d);trap 'rm -rf "$w"' EXIT
sed '/^int main(/,$d' ../../../experiments/R10-3/acquisition.cpp > "$w/acquisition_frozen.hpp"
sed '/^int main(/,$d' ../../../experiments/R10-4/retention.cpp > "$w/store_embed.hpp"
sed 's/^int main(/int baseline_main(/' ../core/core.cpp > "$w/core_embed.hpp"
sed 's/^int main(/int integrated_main(/' ../integrated/integrated.cpp > "$w/integrated_embed.hpp"
sed '1,3d; /^int main(/,$d' retrieval.cpp > "$w/retrieval_embed.hpp"
flags=( -std=c++20 -Wall -Wextra -Werror )
g++ "${flags[@]}" ${CXXFLAGS:--O3} decoder.cpp -o "$out/decoder"
g++ "${flags[@]}" ${CXXFLAGS:--O3} retrieval.cpp -o "$out/retrieval"
g++ "${flags[@]}" ${CXXFLAGS:--O3} -I. -I"$w" -I../../../experiments/R10-3 -I../../../experiments/R07-1 runtime.cpp -o "$out/ii"
