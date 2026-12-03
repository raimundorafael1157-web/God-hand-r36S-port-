#!/bin/bash
# Reconstrói cada field 4940-4947 e monta, para o field com mais geometria, a imagem lado a lado com os quadros vizinhos.
cd /root/gh/repo/analises/fase1/snapq
for f in 4940 4941 4942 4943 4944 4945 4946 4947; do
    python3 -I /root/gh/reconstroi2.py vu1snap.bin "rec-$f.png" $f
done
