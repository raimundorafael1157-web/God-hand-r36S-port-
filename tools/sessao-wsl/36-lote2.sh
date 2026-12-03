#!/bin/bash
# Grava o endereço dos dados do UNPACK, recompila, captura + dump da RAM na mesma rodada e decodifica lotes.
set -u
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
L=runtime/ps2xRuntime/src/lib
O=/root/gh/vu1trace-orig
python3 -I /root/gh/35.py "$T" || exit 1
cp "$T/$L/ps2_vif1_interpreter.cpp" "$O/novo/r1tree/$L/"
(cd "$O" && diff -ru r1tree novo/r1tree | sed 's#^+++ novo/r1tree#+++ r1tree#') > "$REPO/patches/R2-vu1trace.patch"
cd "$REPO"
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -5
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
out=$(env $B PS2X_RAMDUMP=30 PS2X_VU1_TRACE=$REPO/analises/fase1/vu1trace-lote.txt PS2X_VU1_TRACE_AFTER_S=0 \
      PS2X_VU1_TRACE_MAX=1500000 tools/r1/run_pc.sh lote "$REPO/builds/r2work/godhand-R1-x64" 45 | head -1)
cp "$(find "$out" -name 'ramdump-30.bin' | head -1)" analises/fase1/ramdump-30.bin
grep -m2 '^U' analises/fase1/vu1trace-lote.txt
for p in cd8f 2cfd; do
    python3 -I /root/gh/lote.py analises/fase1/vu1trace-lote.txt analises/fase1/ramdump-30.bin $p 2000 4
done
