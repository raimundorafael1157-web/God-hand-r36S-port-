#!/bin/bash
# Sincroniza: patches novos do Linux -> Windows; docs do Windows -> Linux; confere se as duas cópias ficaram iguais.
W="$1"
R=/root/gh/repo
cp "$R/patches/R2-arvore-completa.patch" "$R/patches/R2-arvore-completa-32a6cab7.patch" "$W/patches/"
cp "$W/HANDOFF.md" "$R/"
cp "$W/docs/r2/gs-tradicional-plano.md" "$R/docs/r2/"
for f in patches/R2-arvore-completa.patch patches/R2-arvore-completa-32a6cab7.patch patches/R2-glcheck.patch \
         patches/R2-ssbo-bloco-condicional.patch HANDOFF.md CLAUDE.md docs/r2/gs-tradicional-plano.md \
         scripts/r2/r2.sh scripts/setup_base.sh scripts/make_sysroot.sh tools/r1/run_pc.sh; do
    if cmp -s "$R/$f" "$W/$f" || cmp -s "$R/$f" <(sed 's/\r$//' "$W/$f"); then echo "igual      $f"; else echo "DIFERENTE  $f"; fi
done
