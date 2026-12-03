#!/bin/bash
# Monta a árvore só com o cumulativo novo (sem WIP), compila PC e ARM e confere o quadro 4945 no PC (N, verificador ligado).
set -euo pipefail
REPO=/root/gh/repo
cd "$REPO"
unset R2_EXTRA
./scripts/r2/r2.sh montar | tail -2
./scripts/r2/r2.sh build-pc 2>&1 | tail -1
./scripts/r2/r2.sh build-arm 2>&1 | tail -1
D=$REPO/analises/pc-cumulativo
rm -rf "$D"; mkdir -p "$D/dump-N"
R="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster PS2X_GS_GLCHECK=1"
out=$(env $R PS2X_GS_FIELD_DUMP=4945,4945,"$D/dump-N" tools/r1/run_pc.sh cum-N "$REPO/builds/r2work/godhand-R1-x64" 60 | head -1)
grep -a "gs-glcheck" "$out/run.log" | head -4 || true
python3 -I tools/ia/comparar_quadros.py analises/referencias/pc-compute-gsfield-4945.ppm "$D/dump-N/gsfield-4945.ppm"
python3 -I tools/ia/comparar_quadros.py analises/pc-2026-11-29/dump-N/gsfield-4945.ppm "$D/dump-N/gsfield-4945.ppm"
