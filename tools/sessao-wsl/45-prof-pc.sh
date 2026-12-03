#!/bin/bash
# O perfil por seções funciona com o GS raster e janela? (PS2X_BENCH=1 PS2X_PROF=1), 40 s no PC.
REPO=/root/gh/repo
cd "$REPO"
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
out=$(env $B PS2X_BENCH=1 PS2X_PROF=1 tools/r1/run_pc.sh prof "$REPO/builds/r2work/godhand-R1-x64" 40 | head -1)
grep -a "bench-sections\|bench-summary\|\[bench\] t=3[0-9]\|State loaded\|gs-raster\] raster" "$out/run.log" | tail -8 | cut -c1-260
