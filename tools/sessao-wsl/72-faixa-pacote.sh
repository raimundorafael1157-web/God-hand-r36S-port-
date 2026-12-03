#!/bin/bash
# Leva run_r2.sh e docs do Windows para o Linux, compila o ARM e monta o pacote (21.sh).
set -u
W=${WIN_SCRATCH}/repo2/passagem-claude
R=/root/gh/repo
sed 's/\r$//' "$W/scripts/r2/run_r2.sh" > "$R/scripts/r2/run_r2.sh"
sed 's/\r$//' "$W/docs/renderizador-nativo/fase1-mapa.md" > "$R/docs/renderizador-nativo/fase1-mapa.md"
bash -n "$R/scripts/r2/run_r2.sh" && echo "run_r2.sh: sintaxe ok"
grep -n "^runone" "$R/scripts/r2/run_r2.sh"
bash /root/gh/21.sh 2>&1 | tail -15
