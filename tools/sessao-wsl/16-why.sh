#!/bin/bash
# N no PC com o histograma dos estados que ainda vão para o compute (PS2X_GS_RASTER_WHY=1).
set -u
REPO=/root/gh/repo
cd "$REPO"
R="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster PS2X_GS_RASTER_WHY=1"
out=$(env $R tools/r1/run_pc.sh why-N "$REPO/builds/r2work/godhand-R1-x64" "${1:-70}" | head -1)
echo "$out"
grep -a "gs-raster-why\|flush por motivo\|flush do compute (todos)\|compute [0-9]* prims" "$out/run.log" | tail -30 | cut -c1-330
