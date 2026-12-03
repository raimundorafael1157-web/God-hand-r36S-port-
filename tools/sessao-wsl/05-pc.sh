#!/bin/bash
# Validação no PC (llvmpipe): referência do GS de compute e as variantes da bisseção, quadro 4945 de cada uma.
set -u
cd /root/gh/repo
BIN=/root/gh/repo/builds/r2work/godhand-R1-x64
D=/root/gh/repo/analises/pc-2026-11-29
mkdir -p "$D" analises/referencias
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace"
R="$B PS2X_GS_RENDERER=raster PS2X_GS_RASTER_PENDDRAW=1 PS2X_GS_RASTER_COW=0"
roda() { # tag segundos vars...
    local t=$1 s=$2; shift 2
    mkdir -p "$D/dump-$t"
    echo "== $t $(date +%H:%M:%S)"
    out=$(env "$@" PS2X_GS_FIELD_DUMP=4945,4945,"$D/dump-$t" tools/r1/run_pc.sh "$t" "$BIN" "$s" | head -1)
    cp "$out/run.log" "$D/$t.log" 2>/dev/null
    ls -la "$D/dump-$t"
    grep -a "erro GL\|nao compilaram\|link falhou\|State loaded" "$D/$t.log" | head -5
}
roda C 120 $B
roda S0 120 $R PS2X_GS_RASTER_FLUSHMODE=draw PS2X_GS_RASTER_POOLBLOCK=1
roda S 120 $R PS2X_GS_RASTER_FLUSHMODE=draw
roda N 120 $R
roda R 120 $R PS2X_GS_RASTER_TEXSSBO=1
cp "$D/dump-C/gsfield-4945.ppm" analises/referencias/pc-compute-gsfield-4945.ppm 2>/dev/null && echo "referencia gravada"
echo "== fim $(date +%H:%M:%S)"
