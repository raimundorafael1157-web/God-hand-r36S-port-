#!/bin/bash
# Patch da malha (antes-malha -> r1tree), ARM e pacote.
set -u
T=/root/gh/repo/builds/r2work/r1tree
A=/root/gh/antes-malha
P=/root/gh/repo/patches/R2-malha-gpu.patch
WIN=${WIN_SCRATCH}/repo2/passagem-claude
: > "$P"
(cd "$A" && find runtime -type f | sort) | while read -r f; do diff -u --label "a/$f" --label "b/$f" "$A/$f" "$T/$f" >> "$P"; done
echo "patch malha: $(wc -l < "$P") linhas, $(grep -c '^+++ ' "$P") arquivos"
cp "$P" "$WIN/patches/"
cp "$WIN/../../wsl/91-malha.py" "$WIN/tools/fase1/malha_gpu_aplica.py"
bash /root/gh/21.sh "$WIN" 2>&1 | grep -v "^[0-9]$"
