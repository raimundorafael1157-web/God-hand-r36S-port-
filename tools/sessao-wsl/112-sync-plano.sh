#!/bin/bash
W=${WIN_SCRATCH}/repo2/passagem-claude
mkdir -p /root/gh/repo/docs/reescrita
sed 's/\r$//' "$W/docs/reescrita/plano.md" > /root/gh/repo/docs/reescrita/plano.md
wc -l /root/gh/repo/docs/reescrita/plano.md
# patch do perfil (antes-reescrita -> r1tree) e o cabecalho novo
T=/root/gh/repo/builds/r2work/r1tree
P=/root/gh/repo/patches/R2-perfil-funcoes.patch
f=runtime/ps2xRuntime/src/lib/Kernel/EeScheduler.cpp
diff -u --label "a/$f" --label "b/$f" /root/gh/antes-reescrita/$f $T/$f > $P
h=runtime/ps2xRuntime/include/ps2_guest_profile.h
diff -u --label "a/$h" --label "b/$h" /dev/null $T/$h >> $P
echo "patch: $(wc -l < $P) linhas"
cp $P "$W/patches/"
