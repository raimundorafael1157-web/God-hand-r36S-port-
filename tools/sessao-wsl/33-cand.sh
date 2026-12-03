#!/bin/bash
# Chamadores do candidato a descompressor e as funções vizinhas por endereço (0x365000-0x369000).
G=/root/gh/repo/source/godhand-recomp/generated
python3 -I /root/gh/chamadores.py "$G" 367dc0 6 | head -40
echo "--- vizinhas"
ls "$G" | sed -E 's/(.*)_0x([0-9a-f]+)\.cpp/\2 \1/' | sort | awk '$1 >= "365000" && $1 <= "369000"' | head -40
