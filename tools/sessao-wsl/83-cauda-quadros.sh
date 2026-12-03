#!/bin/bash
# N (padrao) x C (PS2X_VU1_CAUDA=1) na faixa 4940-4960 + 4945 contra a referencia + tempos.
set -u
REPO=/root/gh/repo
cd "$REPO"
D=$REPO/analises/pc-cauda
rm -rf "$D"; mkdir -p "$D/dump-N" "$D/dump-C"
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster PS2X_GS_GLCHECK=1"
for t in N C; do
    extra=""; [ "$t" = C ] && extra="PS2X_VU1_CAUDA=1"
    out=$(env $B $extra PS2X_GS_FIELD_DUMP=4940,4960,"$D/dump-$t" tools/r1/run_pc.sh "cd-$t" "$REPO/builds/r2work/godhand-R1-x64" 90 | head -1)
    echo "== $t"
    grep -aE "vu1-cauda|so a conta|gs-glcheck\] [0-9]|erro GL" "$out/run.log" | tail -3 | cut -c1-200
done
python3 -I tools/ia/comparar_quadros.py analises/referencias/pc-compute-gsfield-4945.ppm "$D/dump-C/gsfield-4945.ppm"
iguais=0; difs=0
for f in "$D"/dump-N/gsfield-*.ppm; do
    b=$(basename "$f")
    if cmp -s "$f" "$D/dump-C/$b"; then iguais=$((iguais+1)); else difs=$((difs+1)); python3 -I tools/ia/comparar_quadros.py "$f" "$D/dump-C/$b"; fi
done
echo "faixa N x C: $iguais idênticos, $difs diferentes"
