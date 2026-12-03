#!/bin/bash
# N x G nos fields 4940-4960 (mesma configuração de dump nas duas, como pede o HANDOFF).
set -u
REPO=/root/gh/repo
cd "$REPO"
D=$REPO/analises/pc-regiontex-faixa
rm -rf "$D"; mkdir -p "$D/dump-N" "$D/dump-G"
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
for t in N G; do
    extra=""; [ "$t" = G ] && extra="PS2X_GS_RASTER_REGIONTEX=1"
    env $B $extra PS2X_GS_FIELD_DUMP=4940,4960,"$D/dump-$t" tools/r1/run_pc.sh "rtf-$t" "$REPO/builds/r2work/godhand-R1-x64" 90 > /dev/null
done
iguais=0; difs=0; pior=""
for f in "$D"/dump-N/gsfield-*.ppm; do
    b=$(basename "$f")
    if cmp -s "$f" "$D/dump-G/$b"; then iguais=$((iguais+1)); else difs=$((difs+1)); pior="$pior $(python3 -I tools/ia/comparar_quadros.py "$f" "$D/dump-G/$b" | sed 's/|.*máxima/ max/')"; fi
done
echo "quadros N x G: $iguais idênticos, $difs diferentes"
[ -n "$pior" ] && echo "$pior" | tr ' ' '\n' | grep -v '^$' | head -30
ls "$D/dump-N" | wc -l
