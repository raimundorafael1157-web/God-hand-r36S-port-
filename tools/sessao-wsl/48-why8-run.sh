#!/bin/bash
# Aplica o diagnóstico do motivo 8, compila no PC e roda 40 s; mostra as linhas [gs-why8] agrupadas.
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
python3 -I /root/gh/47.py "$T" || exit 1
cd "$REPO"
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -5
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
out=$(env $B PS2X_GS_RASTER_WHY8=1 tools/r1/run_pc.sh why8 "$REPO/builds/r2work/godhand-R1-x64" 40 | head -1)
grep -a "gs-why8" "$out/run.log" | sed 's/\[gs-why8\] //' | sort | uniq -c | sort -rn | head -20
