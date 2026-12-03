#!/bin/bash
# Novo patch cumulativo r0tree -> r1tree = cumulativo atual + correção do SSBO + verificador de GL (sem o WIP, que não
# está pronto). Confere que ele reconstrói a árvore byte a byte. Guarda o antigo como R2-arvore-completa-32a6cab7.patch.
set -euo pipefail
REPO=/root/gh/repo
BASE=$REPO/source/godhand-recomp
C=/root/gh/cum
rm -rf "$C"; mkdir -p "$C/r0tree"
(cd "$BASE" && tar cf - --exclude='build-*' --exclude=generated --exclude=generated_modules --exclude=game_data .) | (cd "$C/r0tree" && tar xf -)
(cd "$C/r0tree" && patch -p1 -s < "$REPO/patches/R0-tela.patch")
cp -a "$C/r0tree" "$C/r1tree"
cd "$C/r1tree"
patch -p1 -s --no-backup-if-mismatch < "$REPO/patches/R2-arvore-completa.patch"
for p in R2-ssbo-bloco-condicional.patch R2-glcheck.patch; do
    patch -p1 --no-backup-if-mismatch < "$REPO/patches/$p" | sed "s/^/  $p: /"
done
find . -name '*.rej' | grep . && { echo "REJEITOS: parando"; exit 1; } || true
cd "$C"
X="-x build-* -x .git -x generated -x generated_modules -x game_data -x cmake -x godhand.ini -x *.orig -x __pycache__"
diff -ruN $X r0tree r1tree > "$C/novo.patch" || true
echo "novo patch: $(wc -l < novo.patch) linhas (antigo: $(wc -l < "$REPO/patches/R2-arvore-completa.patch"))"
# prova: base + R0 + novo patch == r1tree
cp -a r0tree r2tree
(cd r2tree && patch -p1 -s < "$C/novo.patch")
if diff -r $X r1tree r2tree > /dev/null; then echo "reconstrucao: IDENTICA"; else echo "reconstrucao: DIFERENTE"; exit 1; fi
cp "$REPO/patches/R2-arvore-completa.patch" "$REPO/patches/R2-arvore-completa-32a6cab7.patch"
cp "$C/novo.patch" "$REPO/patches/R2-arvore-completa.patch"
echo "trocado: patches/R2-arvore-completa.patch (antigo em R2-arvore-completa-32a6cab7.patch)"
