#!/bin/bash
# Compila com as nativas e roda o teste diferencial no PC.
set -u
REPO=/root/gh/repo
cd $REPO
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|warning: unused\|PC:" | head -20
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
out=$(env $B PS2X_DIFFTEST=all PS2X_DIFFTEST_ALLREGS=1 tools/r1/run_pc.sh difftest "$REPO/builds/r2work/godhand-R1-x64" 60 | head -1)
echo "log: $out"
grep -a "\[nativas\]" "$out/run.log" | head -5
echo "..."
grep -a "\[nativas\]" "$out/run.log" | tail -3
grep -ac "DIFERENTE" "$out/run.log"
