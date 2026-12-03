#!/bin/bash
# Compila no PC e roda S0 e S com o verificador ligado; mostra as linhas [gs-glcheck].
set -u
REPO=/root/gh/repo
cd "$REPO"
./scripts/r2/r2.sh build-pc 2>&1 | tail -1
BIN=$REPO/builds/r2work/godhand-R1-x64
R="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster PS2X_GS_RASTER_PENDDRAW=1 PS2X_GS_RASTER_COW=0 PS2X_GS_GLCHECK=1 PS2X_GS_RASTER_FLUSHMODE=draw"
for t in S0 S; do
    extra=""
    [ "$t" = S0 ] && extra="PS2X_GS_RASTER_POOLBLOCK=1"
    out=$(env $R $extra tools/r1/run_pc.sh "glcheck-$t" "$BIN" "${SECS:-45}" | head -1)
    echo "== $t"
    grep -a "gs-glcheck" "$out/run.log" | head -8
done
