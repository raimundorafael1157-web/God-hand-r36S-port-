#!/bin/bash
# Aplica o registro dos pacotes DIRECT, recompila, captura os fields 4942-4944 e decodifica os registradores do GS.
set -u
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
L=runtime/ps2xRuntime/src/lib
O=/root/gh/vu1trace-orig
python3 -I /root/gh/42.py "$T" || exit 1
cp "$T/$L/ps2_vif1_interpreter.cpp" "$O/novo/r1tree/$L/"
(cd "$O" && diff -ruN r1tree novo/r1tree | sed 's#^+++ novo/r1tree#+++ r1tree#') > "$REPO/patches/R2-vu1trace.patch"
cd "$REPO"
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -8
D=$REPO/analises/fase1/snapd
rm -rf "$D"; mkdir -p "$D/quadros"
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
env $B PS2X_VU1_SNAP=$D/vu1snap.bin PS2X_VU1_SNAP_FIELDS=4942,4944 PS2X_GS_VRAM_DUMP=4944,4944,"$D" \
    PS2X_GS_FIELD_DUMP=4942,4944,"$D/quadros" tools/r1/run_pc.sh snapd "$REPO/builds/r2work/godhand-R1-x64" 30 > /dev/null
ls -la "$D"
python3 -I /root/gh/direct_an.py "$D/vu1snap.bin" 4943 60
