#!/bin/bash
# Compara o quadro 4945 de cada rodada do PC com a referência do compute e entre si.
cd /root/gh/repo
D=analises/pc-2026-11-29
REF=analises/referencias/pc-compute-gsfield-4945.ppm
for t in S0 S N R; do
    echo "== $t x compute"
    python3 -I tools/ia/comparar_quadros.py "$REF" "$D/dump-$t/gsfield-4945.ppm"
done
echo "== S x S0"; python3 -I tools/ia/comparar_quadros.py "$D/dump-S0/gsfield-4945.ppm" "$D/dump-S/gsfield-4945.ppm"
echo "== N x S";  python3 -I tools/ia/comparar_quadros.py "$D/dump-S/gsfield-4945.ppm" "$D/dump-N/gsfield-4945.ppm"
for t in S0 S N R; do
    echo "== $t velocidade"; grep -a "bench-summary" "$D/$t.log" | cut -c1-140
done
