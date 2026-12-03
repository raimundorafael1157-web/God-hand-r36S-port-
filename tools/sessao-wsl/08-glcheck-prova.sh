#!/bin/bash
# Aplica o verificador de GL, gera o patch, compila no PC e prova: S0 (bloco SSBO sem buffer) deve acusar; S não.
set -euo pipefail
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
G=runtime/ps2xRuntime/src/lib/gs/gpu
O=/root/gh/glcheck-orig
rm -rf "$O"; mkdir -p "$O/r1tree/$G" "$O/novo/r1tree/$G"
for f in gs_gl.h gs_gl.cpp gs_gpu_raster.inc; do cp "$T/$G/$f" "$O/r1tree/$G/"; done
python3 -I "$1" "$T"
for f in gs_gl.h gs_gl.cpp gs_gpu_raster.inc; do cp "$T/$G/$f" "$O/novo/r1tree/$G/"; done
(cd "$O" && diff -ru r1tree novo/r1tree | sed 's#^+++ novo/r1tree#+++ r1tree#') > "$REPO/patches/R2-glcheck.patch" || true
echo "patch: $(wc -l < "$REPO/patches/R2-glcheck.patch") linhas"
cd "$REPO"
./scripts/r2/r2.sh build-pc 2>&1 | tail -2
BIN=$REPO/builds/r2work/godhand-R1-x64
R="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster PS2X_GS_RASTER_PENDDRAW=1 PS2X_GS_RASTER_COW=0 PS2X_GS_GLCHECK=1"
for t in S0 S; do
    extra="PS2X_GS_RASTER_FLUSHMODE=draw"
    [ "$t" = S0 ] && extra="$extra PS2X_GS_RASTER_POOLBLOCK=1"
    out=$(env $R $extra tools/r1/run_pc.sh "glcheck-$t" "$BIN" 60 | head -1)
    echo "== $t"
    grep -a "gs-glcheck" "$out/run.log" | head -4
    echo "   linhas [gs-glcheck]: $(grep -ac 'gs-glcheck' "$out/run.log")"
done
