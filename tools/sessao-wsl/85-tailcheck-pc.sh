#!/bin/bash
set -u
W=${WIN_SCRATCH}/wsl
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
grep -q "semeada" $T/runtime/ps2xRuntime/src/lib/vu/ps2_vu1_core.cpp || python3 -I $W/84-tailcheck-semeado.py $T || exit 1
cd $REPO
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -12
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
for k in 1 2 3; do
  out=$(env $B PS2X_VU1_TAILCHECK=$k tools/r1/run_pc.sh tsem-$k "$REPO/builds/r2work/godhand-R1-x64" 40 | head -1)
  echo "== K=$k"; grep -a "vu1-cauda\]\|vu1-cauda-det" "$out/run.log" | tail -2; grep -a "vu1-cauda-mem" "$out/run.log" | head -3
done
