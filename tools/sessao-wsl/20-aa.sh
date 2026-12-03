#!/bin/bash
# Ruído A/A na faixa 4940-4960: N2 e G2 (mesma configuração), comparados com N e G da rodada anterior.
set -u
REPO=/root/gh/repo
cd "$REPO"
D=$REPO/analises/pc-regiontex-faixa
rm -rf "$D/dump-N2" "$D/dump-G2"; mkdir -p "$D/dump-N2" "$D/dump-G2"
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
for t in N2 G2; do
    extra=""; [ "$t" = G2 ] && extra="PS2X_GS_RASTER_REGIONTEX=1"
    env $B $extra PS2X_GS_FIELD_DUMP=4940,4960,"$D/dump-$t" tools/r1/run_pc.sh "rtf-$t" "$REPO/builds/r2work/godhand-R1-x64" 90 > /dev/null
done
par() { # a b
    local iguais=0 difs=0 maxg=0 pmax=0
    for f in "$D/dump-$1"/gsfield-*.ppm; do
        b=$(basename "$f")
        if cmp -s "$f" "$D/dump-$2/$b"; then iguais=$((iguais+1)); continue; fi
        difs=$((difs+1))
        l=$(python3 -I tools/ia/comparar_quadros.py "$f" "$D/dump-$2/$b")
        m=$(echo "$l" | sed -E 's/.*máxima ([0-9]+).*/\1/'); p=$(echo "$l" | sed -E 's/.*\| ([0-9.]+)% acima.*/\1/')
        [ "$m" -gt "$maxg" ] && maxg=$m
        pmax=$(python3 -c "print(max($pmax,$p))")
    done
    echo "$1 x $2: $iguais idênticos, $difs diferentes, máx $maxg níveis, pior quadro com $pmax% acima de 16"
}
par N N2
par G G2
par N G
par N2 G2
