#!/bin/bash
# Aplica o RTTEX, gera o patch, compila no PC e compara: N (padrão) x T (RTTEX) na faixa 4940-4960 e no 4945, com o
# verificador de GL, os flushes por motivo e as primitivas no compute.
set -u
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
G=runtime/ps2xRuntime/src/lib/gs/gpu
O=/root/gh/rttex-orig
rm -rf "$O"; mkdir -p "$O/r1tree/$G" "$O/novo/r1tree/$G"
cp "$T/$G/gs_gpu_raster.inc" "$O/r1tree/$G/"
python3 -I /root/gh/52.py "$T" || exit 1
cp "$T/$G/gs_gpu_raster.inc" "$O/novo/r1tree/$G/"
(cd "$O" && diff -ru r1tree novo/r1tree | sed 's#^+++ novo/r1tree#+++ r1tree#') > "$REPO/patches/R2-rttex.patch"
echo "patch: $(wc -l < "$REPO/patches/R2-rttex.patch") linhas"
cd "$REPO"
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -8
D=$REPO/analises/pc-rttex
rm -rf "$D"; mkdir -p "$D/dump-N" "$D/dump-T" "$D/dump-T1"
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster PS2X_GS_GLCHECK=1"
for t in N T; do
    extra=""; [ "$t" = T ] && extra="PS2X_GS_RASTER_RTTEX=1"
    out=$(env $B $extra PS2X_GS_FIELD_DUMP=4940,4960,"$D/dump-$t" tools/r1/run_pc.sh "rt-$t" "$REPO/builds/r2work/godhand-R1-x64" 90 | head -1)
    echo "== $t"
    grep -aE "compute [0-9]+ prims|flush por motivo|RTTEX|gs-glcheck\] [0-9]|bloco SSBO|erro GL|nao compilaram" "$out/run.log" | tail -5 | sed 's/| cargas.*//' | cut -c1-200
done
out=$(env $B PS2X_GS_RASTER_RTTEX=1 PS2X_GS_FIELD_DUMP=4945,4945,"$D/dump-T1" tools/r1/run_pc.sh "rt-T1" "$REPO/builds/r2work/godhand-R1-x64" 40 | head -1)
python3 -I tools/ia/comparar_quadros.py analises/referencias/pc-compute-gsfield-4945.ppm "$D/dump-T1/gsfield-4945.ppm"
iguais=0; difs=0; maxg=0; pior=0
for f in "$D"/dump-N/gsfield-*.ppm; do
    b=$(basename "$f")
    if cmp -s "$f" "$D/dump-T/$b"; then iguais=$((iguais+1)); continue; fi
    difs=$((difs+1)); l=$(python3 -I tools/ia/comparar_quadros.py "$f" "$D/dump-T/$b")
    m=$(echo "$l" | sed -E 's/.*máxima ([0-9]+).*/\1/'); [ "$m" -gt "$maxg" ] && maxg=$m
    pc=$(echo "$l" | sed -E 's/.*\| ([0-9.]+)% acima.*/\1/'); pior=$(python3 -c "print(max($pior,$pc))")
done
echo "faixa N x T: $iguais idênticos, $difs diferentes, máx $maxg níveis, pior quadro $pior% acima de 16 (ruído A/A medido antes: máx 36-73, <= 0,005%)"
