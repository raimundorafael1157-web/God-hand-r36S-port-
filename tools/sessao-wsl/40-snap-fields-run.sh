#!/bin/bash
# Snapshot do VU1 nos fields 4940-4948 com marcas de vblank, e os quadros 4940-4948.
set -u
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
L=runtime/ps2xRuntime/src/lib
O=/root/gh/vu1trace-orig
mkdir -p "$O/r1tree/$L/Kernel" "$O/novo/r1tree/$L/Kernel"
[ -f "$O/r1tree/$L/Kernel/EeScheduler.cpp" ] || cp "$T/$L/Kernel/EeScheduler.cpp" "$O/r1tree/$L/Kernel/"
python3 -I /root/gh/39.py "$T" || exit 1
cp "$T/$L/ps2_vif1_interpreter.cpp" "$O/novo/r1tree/$L/"
cp "$T/$L/Kernel/EeScheduler.cpp" "$O/novo/r1tree/$L/Kernel/"
(cd "$O" && diff -ruN r1tree novo/r1tree | sed 's#^+++ novo/r1tree#+++ r1tree#') > "$REPO/patches/R2-vu1trace.patch"
echo "patch: $(wc -l < "$REPO/patches/R2-vu1trace.patch") linhas"
cd "$REPO"
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -8
D=$REPO/analises/fase1/snapq
rm -rf "$D"; mkdir -p "$D/quadros"
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
env $B PS2X_VU1_SNAP=$D/vu1snap.bin PS2X_VU1_SNAP_FIELDS=4940,4948 \
    PS2X_GS_FIELD_DUMP=4940,4948,"$D/quadros" tools/r1/run_pc.sh snapq "$REPO/builds/r2work/godhand-R1-x64" 30 > /dev/null
ls -la "$D/vu1snap.bin"; ls "$D/quadros"
python3 -I /root/gh/snapstat.py "$D/vu1snap.bin" | tail -1 | cut -c1-400
