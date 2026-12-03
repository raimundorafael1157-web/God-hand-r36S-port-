#!/bin/bash
# Gera patches/R2-faixa-nativa.patch (antes-faixa -> r1tree) e copia para a copia do Windows.
set -u
T=/root/gh/repo/builds/r2work/r1tree
A=/root/gh/antes-faixa
P=/root/gh/repo/patches/R2-faixa-nativa.patch
WIN=${WIN_SCRATCH}/repo2/passagem-claude
: > "$P"
(cd "$A" && find runtime -type f | sort) | while read -r f; do
    diff -u --label "a/$f" --label "b/$f" "$A/$f" "$T/$f" >> "$P"
done
echo "patch: $(wc -l < "$P") linhas, $(grep -c '^+++ ' "$P") arquivos"
# confere: aplica sobre a copia de antes
rm -rf /tmp/fx-prova && mkdir -p /tmp/fx-prova && cp -a "$A/runtime" /tmp/fx-prova/
(cd /tmp/fx-prova && patch -p1 -s < "$P") && (cd /tmp/fx-prova && find runtime -type f | while read -r f; do cmp -s "$f" "$T/$f" || echo "DIFERE $f"; done) && echo "patch reconstroi os arquivos"
cp "$P" "$WIN/patches/"
cp ${WIN_SCRATCH}/wsl/68-faixa.py "$WIN/tools/fase1/faixa_nativa_aplica.py"
