#!/bin/bash
# Mapa, parte 2: PATH1 (XGKICK), GSPrimitiveBatch e o caminho do GIF até o backend.
R=/root/gh/repo/builds/r2work/r1tree/runtime/ps2xRuntime
echo "== Path1"; grep -rn "GifPathId::Path1" --include=*.cpp --include=*.inl $R/src | head -8
echo "== GSPrimitiveBatch"; grep -rn "struct GSPrimitiveBatch" $R/include | head -3
F=$(grep -rln "struct GSPrimitiveBatch" $R/include | head -1); n=$(grep -n "struct GSPrimitiveBatch" $F | cut -d: -f1); sed -n "$n,$((n+30))p" $F
echo "== GSVertex"; n=$(grep -n "struct GSVertex" $F | cut -d: -f1); [ -n "$n" ] && sed -n "$n,$((n+20))p" $F
echo "== onde o GS monta o lote"; grep -n "GSPrimitiveBatch" $R/src/lib/gs/*.cpp | grep -v "const GSPrimitiveBatch &" | head -10
echo "== linhas do native4dfeReplace"; sed -n 1463,1560p $R/src/lib/vu/ps2_vu1_core.cpp | grep -n "xgkick\|Xgkick\|XGKICK\|kick\|gif" | head -20
