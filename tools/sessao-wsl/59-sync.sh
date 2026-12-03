#!/bin/bash
# Sincroniza as duas cópias depois do RTTEX padrão: patches do Linux -> Windows; HANDOFF e docs do Windows -> Linux.
W="$1"
R=/root/gh/repo
for f in R2-arvore-completa.patch R2-arvore-completa-65840c31.patch R2-rttex.patch R2-regiontex.patch R2-clut.patch R2-vu1trace.patch; do
    cp "$R/patches/$f" "$W/patches/"
done
cp "$W/HANDOFF.md" "$R/"
cp "$W/docs/renderizador-nativo/fase1-mapa.md" "$R/docs/renderizador-nativo/"
for f in patches/R2-arvore-completa.patch patches/R2-rttex.patch HANDOFF.md CLAUDE.md docs/renderizador-nativo/fase1-mapa.md \
         docs/r2/gs-tradicional-plano.md scripts/r2/run_r2.sh scripts/r2/r2.sh; do
    if cmp -s "$R/$f" "$W/$f" || cmp -s "$R/$f" <(sed 's/\r$//' "$W/$f"); then echo "igual      $f"; else echo "DIFERENTE  $f"; fi
done
