#!/bin/bash
set -u
R=/root/gh/repo
S=${WIN_SCRATCH}/resultados/e98dba04/ENVIAR
H=$R/analises/historico/2026-11-30-e98dba04/ENVIAR
rm -rf "$H"; mkdir -p "$H"; cp "$S"/* "$H/"
cd "$R"
python3 -I tools/ia/analisar_rodada.py "$H" --ref analises/referencias/pc-compute-gsfield-4945.ppm > /tmp/an.txt 2>&1
grep -E "^\| |rodadas:|IDÊNTICO|vs referência|vs dumps" /tmp/an.txt | head -40
for t in N M N2 M2; do
  echo "-- $t"
  grep -aE "gs-malha|vu1-native\] so a conta" "$H/r1-$t.log" | tail -3 | cut -c1-200
  grep -aE "erro GL|nao compilaram|link falhou|egmentation|Fatal|falhou" "$H/r1-$t.log" | head -5 | cut -c1-200
  awk -F'|' 'NR>1 && $1+0>=20 {split($4,t,","); print "   t="$1+0" temp="t[1]" cpu="$5" gpu="$6" carga="$7}' "$H/r1-$t-monitor.txt" | sed -n '1p;$p'
done
