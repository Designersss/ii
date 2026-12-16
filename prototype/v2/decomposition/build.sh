#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
out=$(realpath -m "$1");mkdir -p "$out"
g++ -std=c++20 -Wall -Wextra -Werror ${CXXFLAGS:--O2} ../semantics/fit.cpp -o "$out/fit"
g++ -std=c++20 -Wall -Wextra -Werror ${CXXFLAGS:--O2} schedule.cpp -o "$out/schedule"
