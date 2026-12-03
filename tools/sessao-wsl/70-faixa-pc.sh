#!/bin/bash
# Faixa nativa no PC: N (padrao) x F (PS2X_GS_NATIVE_STRIP=1) na faixa 4940-4960, com GLCHECK; e o 4945 de F contra a
# referencia do compute.
set -u
REPO=/root/gh/repo
cd "$REPO"
D=$REPO/analises/pc-faixa
rm -rf "$D"; mkdir -p "$D/dump-N" "$D/dump-F" "$D/dump-F1"
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster PS2X_GS_GLCHECK=1"
for t in N F; do
    extra=""; [ "$t" = F ] && extra="PS2X_GS_NATIVE_STRIP=1"
    out=$(env $B $extra PS2X_GS_FIELD_DUMP=4940,4960,"$D/dump-$t" tools/r1/run_pc.sh "fx-$t" "$REPO/builds/r2work/godhand-R1-x64" 90 | head -1)
    echo "== $t ($out)"
    grep -aE "gs-faixa|gs-glcheck\] [0-9]|bloco SSBO|erro GL|nao compilaram|conversao|fields/s" "$out/run.log" | tail -6 | cut -c1-220
done
out=$(env $B PS2X_GS_NATIVE_STRIP=1 PS2X_GS_FIELD_DUMP=4945,4945,"$D/dump-F1" tools/r1/run_pc.sh "fx-F1" "$REPO/builds/r2work/godhand-R1-x64" 40 | head -1)
python3 -I tools/ia/comparar_quadros.py analises/referencias/pc-compute-gsfield-4945.ppm "$D/dump-F1/gsfield-4945.ppm"
iguais=0; difs=0; maxg=0; pior=0
for f in "$D"/dump-N/gsfield-*.ppm; do
    b=$(basename "$f")
    [ -f "$D/dump-F/$b" ] || { echo "falta $b em F"; continue; }
    if cmp -s "$f" "$D/dump-F/$b"; then iguais=$((iguais+1)); continue; fi
    difs=$((difs+1)); l=$(python3 -I tools/ia/comparar_quadros.py "$f" "$D/dump-F/$b")
    m=$(echo "$l" | sed -E 's/.*máxima ([0-9]+).*/\1/'); [ "$m" -gt "$maxg" ] && maxg=$m
    pc=$(echo "$l" | sed -E 's/.*\| ([0-9.]+)% acima.*/\1/'); pior=$(python3 -c "print(max($pior,$pc))")
done
echo "faixa N x F: $iguais idênticos, $difs diferentes, máx $maxg níveis, pior quadro $pior% acima de 16"
