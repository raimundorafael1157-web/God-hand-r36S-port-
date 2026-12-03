#!/bin/bash
set -u
W=${WIN_SCRATCH}/wsl
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
grep -q "native4dfeFast" $T/runtime/ps2xRuntime/src/lib/vu/vu1_native_4dfe.inl || python3 -I $W/81-rapida.py $T || exit 1
cd $REPO
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -12
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
out=$(env $B PS2X_VU1_FASTCHECK=1 tools/r1/run_pc.sh rapida-check "$REPO/builds/r2work/godhand-R1-x64" 45 | head -1)
grep -a "vu1-rapida" "$out/run.log" | tail -2
