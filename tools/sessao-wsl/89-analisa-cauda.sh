#!/bin/bash
set -u
R=/root/gh/repo
S=${WIN_SCRATCH}/resultados/f638c28e/ENVIAR
H=$R/analises/historico/2026-11-30-f638c28e/ENVIAR
rm -rf "$H"; mkdir -p "$H"; cp "$S"/* "$H/"
cd "$R"
python3 -I tools/ia/analisar_rodada.py "$H" --ref analises/referencias/pc-compute-gsfield-4945.ppm > /tmp/an.txt 2>&1
grep -E "^\| |rodadas:|IDÊNTICO|vs referência" /tmp/an.txt | head -30
for t in N C C2 CP; do
  echo "-- $t"
  grep -aE "vu1-native\] so a conta|vu1-cauda\]" "$H/r1-$t.log" | tail -2 | cut -c1-200
  grep -aE "\[gs-prof\] GameThread" "$H/r1-$t.log" | tail -2 | cut -c1-200
  grep -aE "erro GL|nao compilaram|egmentation|Fatal" "$H/r1-$t.log" | head -3
done
