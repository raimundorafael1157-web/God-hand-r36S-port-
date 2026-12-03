#!/bin/bash
# contadores.sh <pasta historico> <rodadas...>: últimos contadores do raster de cada rodada.
H=/root/gh/repo/analises/historico/$1; shift
for r in "$@"; do
    echo "== $r"
    grep -aE "gs-raster\] raster [0-9]|alvo gravado|stage->textura|rasterDraw [0-9]|decodificacoes por motivo|novas:" "$H/ENVIAR/r1-$r.log" \
        | tail -6 | sed 's/motivos compute:.*//' | cut -c1-330
done
