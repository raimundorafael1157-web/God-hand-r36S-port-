#!/bin/bash
# Captura e dump da RAM da MESMA rodada (mesmo state, mesmo momento), depois decodifica um lote de cd8f e um de 2cfd.
set -u
REPO=/root/gh/repo
cd "$REPO"
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
# o dump da RAM sai 30 fields depois do state; a captura começa logo e cobre esse momento
out=$(env $B PS2X_RAMDUMP=30 PS2X_VU1_TRACE=$REPO/analises/fase1/vu1trace-lote.txt PS2X_VU1_TRACE_AFTER_S=0 \
      PS2X_VU1_TRACE_MAX=1500000 tools/r1/run_pc.sh lote "$REPO/builds/r2work/godhand-R1-x64" 45 | head -1)
D=$(find "$out" -name 'ramdump-30.bin' | head -1)
cp "$D" analises/fase1/ramdump-30.bin
for p in cd8f 2cfd; do
    python3 -I /root/gh/lote.py analises/fase1/vu1trace-lote.txt analises/fase1/ramdump-30.bin $p 2000 3
done
