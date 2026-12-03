#!/bin/bash
# Copia o ENVIAR do cartao (letra em $1) e analisa a rodada da faixa nativa.
set -u
L=$(echo "$1" | tr 'A-Z' 'a-z')
R=/root/gh/repo
H=$R/analises/historico/2026-11-30-a5c26cff/ENVIAR
rm -rf "$H"; mkdir -p "$H"
cp ${WIN_SCRATCH}/resultados/a5c26cff/ENVIAR/* "$H/"
cd "$R"
python3 -I tools/ia/analisar_rodada.py "$(dirname "$H")/ENVIAR" --ref analises/referencias/pc-compute-gsfield-4945.ppm 2>&1 | tail -40
echo "== faixa / perfil"
for t in N F F2 FP; do
  echo "-- $t"
  grep -aE "gs-faixa|vu1-native\] so a conta|gif-prof" "$H/r1-$t.log" | tail -3 | cut -c1-230
  grep -aE "\[gs-prof\]" "$H/r1-$t.log" | tail -4 | cut -c1-260
  grep -aE "gs-raster\] raster [0-9]" "$H/r1-$t.log" | tail -1 | sed -E 's/.*(conversao \(so CPU\) [0-9.]+ ms).*/\1/'
  grep -aE "erro GL|nao compilaram|egmentation|Fatal" "$H/r1-$t.log" | head -3
done
