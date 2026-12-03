#!/bin/bash
set -u
W=${WIN_SCRATCH}/wsl
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
grep -q "vu1-cauda-det" $T/runtime/ps2xRuntime/src/lib/vu/ps2_vu1_core.cpp || python3 -I $W/79-cauda-det.py $T || exit 1
cd $REPO
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -8
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
out=$(env $B PS2X_VU1_TAILCHECK=5 tools/r1/run_pc.sh cauda-det "$REPO/builds/r2work/godhand-R1-x64" 40 | head -1)
grep -a "vu1-cauda" "$out/run.log" | grep -v "cauda-mem" | tail -2
grep -a "vu1-cauda-mem" "$out/run.log" | head -16
