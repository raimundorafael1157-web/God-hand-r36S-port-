#!/bin/bash
# RTTEX=2 no PC: contadores e faixa 4940-4960 contra N e contra uma repetição de N (ruído A/A).
set -u
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
G=runtime/ps2xRuntime/src/lib/gs/gpu
O=/root/gh/rttex-orig
python3 -I /root/gh/54.py "$T" || exit 1
cp "$T/$G/gs_gpu_raster.inc" "$O/novo/r1tree/$G/"
(cd "$O" && diff -ru r1tree novo/r1tree | sed 's#^+++ novo/r1tree#+++ r1tree#') > "$REPO/patches/R2-rttex.patch"
cd "$REPO"
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -8
D=$REPO/analises/pc-rttex
rm -rf "$D/dump-T2" "$D/dump-N2"; mkdir -p "$D/dump-T2" "$D/dump-N2"
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster PS2X_GS_GLCHECK=1"
for t in T2 N2; do
    extra=""; [ "$t" = T2 ] && extra="PS2X_GS_RASTER_RTTEX=2"
    out=$(env $B $extra PS2X_GS_FIELD_DUMP=4940,4960,"$D/dump-$t" tools/r1/run_pc.sh "rt-$t" "$REPO/builds/r2work/godhand-R1-x64" 90 | head -1)
    echo "== $t"
    grep -aE "compute [0-9]+ prims|flush por motivo|RTTEX|gs-glcheck\] [0-9]|bloco SSBO|erro GL" "$out/run.log" | tail -4 | sed 's/| cargas.*//' | cut -c1-200
done
par() {
    local iguais=0 difs=0 maxg=0 pior=0
    for f in "$D/dump-$1"/gsfield-*.ppm; do
        b=$(basename "$f")
        if cmp -s "$f" "$D/dump-$2/$b"; then iguais=$((iguais+1)); continue; fi
        difs=$((difs+1)); l=$(python3 -I tools/ia/comparar_quadros.py "$f" "$D/dump-$2/$b")
        m=$(echo "$l" | sed -E 's/.*máxima ([0-9]+).*/\1/'); [ "$m" -gt "$maxg" ] && maxg=$m
        pc=$(echo "$l" | sed -E 's/.*\| ([0-9.]+)% acima.*/\1/'); pior=$(python3 -c "print(max($pior,$pc))")
    done
    echo "$1 x $2: $iguais idênticos, $difs diferentes, máx $maxg níveis, pior quadro $pior% acima de 16"
}
par N N2
par N T2
par T T2
