#!/bin/bash
# arvores.sh <profundidade> <prefixos de nome...>: árvore de chamadas de cada função gerada cujo nome começa com o prefixo.
G=/root/gh/repo/source/godhand-recomp/generated
P=$1; shift
for pre in "$@"; do
    for f in "$G"/"$pre"_0x*.cpp; do
        [ -f "$f" ] || continue
        a=$(basename "$f" | sed -E 's/.*_0x([0-9a-f]+)\.cpp/\1/')
        echo "### $(basename "$f")"
        python3 -I /root/gh/callgraph.py "$G" "$a" "$P" | head -40
    done
done
