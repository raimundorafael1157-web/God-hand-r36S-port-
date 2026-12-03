#!/bin/bash
# patches/R2-reescrita.patch: tudo da reescrita das funcoes quentes (perfil, registro, teste diferencial, nativas),
# de antes-reescrita (arquivos alterados) e /dev/null (arquivos novos) para a r1tree.
set -u
T=/root/gh/repo/builds/r2work/r1tree
A=/root/gh/antes-reescrita
P=/root/gh/repo/patches/R2-reescrita.patch
W=${WIN_SCRATCH}/repo2/passagem-claude
: > $P
for f in runtime/ps2xRuntime/src/lib/Kernel/EeScheduler.cpp runtime/ps2xRuntime/src/lib/ps2_runtime.cpp; do
  diff -u --label "a/$f" --label "b/$f" $A/$f $T/$f >> $P
done
for f in runtime/ps2xRuntime/include/ps2_guest_profile.h runtime/ps2xRuntime/include/runtime/godhand_nativas.h \
         $(cd $T && ls runtime/ps2xRuntime/src/lib/Kernel/godhand_nativas/*); do
  diff -u --label "a/$f" --label "b/$f" /dev/null $T/$f >> $P
done
echo "patch: $(wc -l < $P) linhas, $(grep -c '^+++ ' $P) arquivos"
# prova: aplica numa copia limpa dos arquivos de antes e compara
rm -rf /tmp/rp && mkdir -p /tmp/rp && cp -a $A/runtime /tmp/rp/
(cd /tmp/rp && patch -p1 -s < $P) && for f in $(grep '^+++ ' $P | sed 's#^+++ b/##'); do cmp -s /tmp/rp/$f $T/$f || echo "DIFERE $f"; done && echo "patch reconstroi os arquivos"
rm -f /root/gh/repo/patches/R2-perfil-funcoes.patch "$W/patches/R2-perfil-funcoes.patch"
cp $P "$W/patches/"
