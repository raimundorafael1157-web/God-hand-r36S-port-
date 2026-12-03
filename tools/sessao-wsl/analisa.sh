#!/bin/bash
# analisa.sh <nome> [rodadas...]: copia ENVIAR de Downloads/GodHand-resultados/<nome> para analises/historico, roda a
# análise e mostra a tabela, os quadros 4945 e os contadores de flush/compute de cada rodada.
N="$1"; shift
H=/root/gh/repo/analises/historico/$N
mkdir -p "$H/ENVIAR"
cp "${WIN_HOME}/Downloads/GodHand-resultados/$N/ENVIAR/"* "$H/ENVIAR/"
(cd "$H/ENVIAR" && sha256sum * > ../SHA256-originais.txt)
cd /root/gh/repo
python3 -I tools/ia/analisar_rodada.py "$H" --ref analises/referencias/pc-compute-gsfield-4945.ppm > /tmp/an.txt 2>&1
sed -n 4,14p /tmp/an.txt
grep -A16 '^\*\*Quadros' /tmp/an.txt | grep -v 4946
for r in "$@"; do
    echo "== $r"
    grep -a 'flush por motivo\|compute [0-9]* prims\|erro GL\|flush do compute (todos)' "$H/ENVIAR/r1-$r.log" | tail -3 | sed 's/| cargas.*//' | cut -c1-170
done
