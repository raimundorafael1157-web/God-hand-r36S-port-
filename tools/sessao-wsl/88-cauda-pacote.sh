#!/bin/bash
# Patch da cauda (antes-cauda -> r1tree), ARM e pacote.
set -u
T=/root/gh/repo/builds/r2work/r1tree
V=runtime/ps2xRuntime/src/lib/vu
A=/root/gh/antes-cauda
P=/root/gh/repo/patches/R2-cauda-vu1.patch
WIN=${WIN_SCRATCH}/repo2/passagem-claude
: > "$P"
for f in vu1_native_4dfe.inl ps2_vu1_core.cpp; do diff -u --label "a/$V/$f" --label "b/$V/$f" "$A/$f" "$T/$V/$f" >> "$P"; done
echo "patch cauda: $(wc -l < "$P") linhas"
cp "$P" "$WIN/patches/"
for s in 77-cauda.py 79-cauda-det.py 81-rapida.py 84-tailcheck-semeado.py 86-p-status.py; do cp "$WIN/../../wsl/$s" "$WIN/tools/fase1/cauda-$s" 2>/dev/null; done
bash /root/gh/21.sh "$WIN" 2>&1 | grep -v "^[0-9]$"
