#!/bin/bash
# Aplica as mudanças da CLUT, gera o patch, compila no PC e valida: faixa 4940-4960 de C12 (as duas ligadas) contra o
# padrão, com o verificador de GL e os contadores de flush.
set -u
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
G=runtime/ps2xRuntime/src/lib/gs/gpu
O=/root/gh/clut-orig
rm -rf "$O"; mkdir -p "$O/r1tree/$G" "$O/novo/r1tree/$G"
cp "$T/$G/gs_gpu_backend.cpp" "$O/r1tree/$G/"
python3 -I /root/gh/22.py "$T" || exit 1
cp "$T/$G/gs_gpu_backend.cpp" "$O/novo/r1tree/$G/"
(cd "$O" && diff -ru r1tree novo/r1tree | sed 's#^+++ novo/r1tree#+++ r1tree#') > "$REPO/patches/R2-clut.patch"
echo "patch: $(wc -l < "$REPO/patches/R2-clut.patch") linhas"
cd "$REPO"
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -5
D=$REPO/analises/pc-clut
rm -rf "$D"; mkdir -p "$D/dump-N" "$D/dump-C"
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster PS2X_GS_GLCHECK=1"
for t in N C; do
    extra=""; [ "$t" = C ] && extra="PS2X_GS_CLUTSKIP=1 PS2X_GS_CLUTBAR=1"
    out=$(env $B $extra PS2X_GS_FIELD_DUMP=4940,4960,"$D/dump-$t" tools/r1/run_pc.sh "clut-$t" "$REPO/builds/r2work/godhand-R1-x64" 90 | head -1)
    echo "== $t"
    grep -aE "flush do compute \(todos\)|flush por motivo|rasterDraw [0-9]|gs-clut|gs-glcheck\] [0-9]|erro GL" "$out/run.log" | tail -5 | cut -c1-170
done
iguais=0; difs=0; maxg=0
for f in "$D"/dump-N/gsfield-*.ppm; do
    b=$(basename "$f")
    if cmp -s "$f" "$D/dump-C/$b"; then iguais=$((iguais+1)); continue; fi
    difs=$((difs+1)); l=$(python3 -I tools/ia/comparar_quadros.py "$f" "$D/dump-C/$b")
    m=$(echo "$l" | sed -E 's/.*máxima ([0-9]+).*/\1/'); [ "$m" -gt "$maxg" ] && maxg=$m
done
echo "quadros N x C: $iguais idênticos, $difs diferentes, máx $maxg níveis (ruído A/A medido antes: máx 36-73)"
python3 -I tools/ia/comparar_quadros.py analises/referencias/pc-compute-gsfield-4945.ppm "$D/dump-C/gsfield-4945.ppm"
