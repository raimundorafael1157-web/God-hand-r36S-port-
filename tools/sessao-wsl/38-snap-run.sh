#!/bin/bash
# Aplica o snapshot do VU1, regenera o patch, compila no PC e captura: entradas do VU1 logo depois da carga do state
# e os quadros 4921-4960 (para achar o quadro que corresponde).
set -u
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
L=runtime/ps2xRuntime/src/lib
O=/root/gh/vu1trace-orig
python3 -I /root/gh/37.py "$T" || exit 1
cp "$T/$L/ps2_vif1_interpreter.cpp" "$O/novo/r1tree/$L/"
(cd "$O" && diff -ru r1tree novo/r1tree | sed 's#^+++ novo/r1tree#+++ r1tree#') > "$REPO/patches/R2-vu1trace.patch"
echo "patch: $(wc -l < "$REPO/patches/R2-vu1trace.patch") linhas"
cd "$REPO"
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -8
D=$REPO/analises/fase1/snap
rm -rf "$D"; mkdir -p "$D/quadros"
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
env $B PS2X_VU1_SNAP=$D/vu1snap.bin PS2X_VU1_SNAP_AFTER_S=10.9 PS2X_VU1_SNAP_MAX=6000 \
    PS2X_GS_FIELD_DUMP=4921,4960,"$D/quadros" tools/r1/run_pc.sh snap "$REPO/builds/r2work/godhand-R1-x64" 40 | head -1
ls -la "$D/vu1snap.bin"; ls "$D/quadros" | wc -l
