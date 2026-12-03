#!/bin/bash
set -u
R=/root/gh/repo
S=${WIN_SCRATCH}/resultados/async/ENVIAR
H=$R/analises/historico/2026-11-30-async/ENVIAR
rm -rf "$H"; mkdir -p "$H"; cp "$S"/* "$H/"
cd "$R"
python3 -I tools/ia/analisar_rodada.py "$H" --ref analises/referencias/pc-compute-gsfield-4945.ppm > /tmp/an.txt 2>&1
grep -E "^\| |rodadas:|IDÊNTICO|vs referência|vs dumps" /tmp/an.txt | head -40
for t in N A N2 A2; do
  echo "-- $t"
  grep -a "gs-wait\]" "$H/r1-$t.log" | tail -3 | cut -c1-200
  grep -aE "erro GL|egmentation|Fatal" "$H/r1-$t.log" | head -3
  tail -1 "$H/r1-$t-monitor.txt" 2>/dev/null | grep -o '([A-Za-z]*Thread) [0-9]* [0-9]*' | tr '\n' ' '; echo
done
