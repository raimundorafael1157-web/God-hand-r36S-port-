#!/bin/bash
# Aplica os trechos da cadeia na captura, regenera o patch (interpretador + memória), compila no PC e grava de novo.
set -u
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
L=runtime/ps2xRuntime/src/lib
O=/root/gh/vu1trace-orig
cp "$T/$L/ps2_memory.cpp" "$O/r1tree/$L/"
python3 -I /root/gh/27.py "$T" || exit 1
cp "$T/$L/ps2_vif1_interpreter.cpp" "$T/$L/ps2_memory.cpp" "$O/novo/r1tree/$L/"
(cd "$O" && diff -ru r1tree novo/r1tree | sed 's#^+++ novo/r1tree#+++ r1tree#') > "$REPO/patches/R2-vu1trace.patch"
echo "patch: $(wc -l < "$REPO/patches/R2-vu1trace.patch") linhas"
cd "$REPO"
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -8
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
env $B PS2X_VU1_TRACE=$REPO/analises/fase1/vu1trace.txt PS2X_VU1_TRACE_AFTER_S=25 PS2X_VU1_TRACE_MAX=200000 \
    tools/r1/run_pc.sh vu1trace "$REPO/builds/r2work/godhand-R1-x64" 60 > /dev/null
awk '{print $1, ($NF=="0") ? "sem-endereco" : "com-endereco"}' analises/fase1/vu1trace.txt | sort | uniq -c
grep '^M' analises/fase1/vu1trace.txt | head -5
