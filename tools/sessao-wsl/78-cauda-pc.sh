#!/bin/bash
set -u
W=${WIN_SCRATCH}/wsl
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
V=$T/runtime/ps2xRuntime/src/lib/vu
if [ ! -d /root/gh/antes-cauda ]; then mkdir -p /root/gh/antes-cauda; cp $V/vu1_native_4dfe.inl $V/ps2_vu1_core.cpp /root/gh/antes-cauda/; fi
grep -q "uint32_t skip;" $V/vu1_native_4dfe.inl || python3 -I $W/77-cauda.py $T || exit 1
cd $REPO
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -8
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
for k in 2 3 5; do
  out=$(env $B PS2X_VU1_TAILCHECK=$k tools/r1/run_pc.sh cauda-$k "$REPO/builds/r2work/godhand-R1-x64" 50 | head -1)
  echo "== K=$k"; grep -a "vu1-cauda" "$out/run.log" | tail -1
done
