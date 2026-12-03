#!/bin/bash
# Cumulativo novo r0tree -> r1tree atual (faixa nativa padrao; cauda, malha, diagnosticos e reescrita desligados por
# padrao), prova de reconstrucao, copia para a passagem do Windows.
set -u
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
C=/root/gh/cum
WIN=${WIN_SCRATCH}/repo2/passagem-claude
cd "$C"
rm -rf r1tree r2tree
cp -a "$T" r1tree
X="-x build-* -x .git -x generated -x generated_modules -x game_data -x cmake -x godhand.ini -x *.orig -x __pycache__"
diff -ruN $X r0tree r1tree > novo.patch || true
cp -a r0tree r2tree
(cd r2tree && patch -p1 -s < "$C/novo.patch")
if diff -r $X r1tree r2tree > /dev/null; then echo "reconstrucao: IDENTICA"; else echo "reconstrucao: DIFERENTE"; exit 1; fi
cp "$REPO/patches/R2-arvore-completa.patch" "$REPO/patches/R2-arvore-completa-a5c26cff.patch"
cp novo.patch "$REPO/patches/R2-arvore-completa.patch"
echo "cumulativo: $(wc -l < novo.patch) linhas (anterior: R2-arvore-completa-a5c26cff.patch)"
cp "$REPO/patches/R2-arvore-completa.patch" "$REPO/patches/R2-arvore-completa-a5c26cff.patch" "$WIN/patches/"
rm -f "$WIN/patches/R2-arvore-completa-e323df36.patch.tmp"
ls "$WIN/patches"
