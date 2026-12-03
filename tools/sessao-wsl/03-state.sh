#!/bin/bash
# Recompila o jogo do PC com o VU1 já compilado (generated/vu1) e refaz o save state; depois segue com sysroot e build ARM.
set -euo pipefail
GH=/root/gh
cd "$GH/repo/source/godhand-recomp"
echo "== rebuild build-x64 com VU1: $(date +%H:%M:%S)"
cmake -S . -B build-x64 >/dev/null
ninja -C build-x64 -j 12 godhand | tail -3
echo "== rebuild fim: $(date +%H:%M:%S)"
bash "$GH/02-base.sh"
