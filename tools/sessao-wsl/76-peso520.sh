#!/bin/bash
H=/root/gh/repo/analises/historico/2026-11-30-a5c26cff/ENVIAR
for t in F FP; do
  echo "== $t"
  grep -anE "4dfe:520 troca|cd8f|vu1-native\] so a conta|State loaded|time limit" "$H/r1-$t.log" | cut -c1-200 | head -30
done
grep -aE "^\[ *[0-9.]+\]" "$H/r1-F.log" | grep -a "troca" | head -3
