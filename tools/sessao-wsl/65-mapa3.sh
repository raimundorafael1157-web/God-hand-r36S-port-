#!/bin/bash
# Mapa, parte 3: copia os cabecalhos e trechos que faltam para ref/ (leitura no Windows).
R=/root/gh/repo/builds/r2work/r1tree/runtime/ps2xRuntime
D=${WIN_SCRATCH}/ref
for f in $(grep -rl "struct GSPrimitiveBatch\|struct GSDrawState\|class GSThreadedBackend\|class GSRasterGlesBackend\|class GS$\|class GS\b" $R/include $R/src 2>/dev/null | sort -u); do
  echo "copia $f"; cp "$f" "$D/$(basename $f)"
done
cp $R/src/lib/vu/ps2_vu1_core.cpp $D/ 2>/dev/null && echo "copia ps2_vu1_core.cpp"
F=$(grep -rl "submitGifPacket" $R/src --include=*.cpp | head -3); echo "submitGifPacket em: $F"
for f in $F; do cp "$f" "$D/$(basename $f)"; done
grep -rn "processGIFPacket\|void GS::processPath\|GifPathId::Path1" $R/src --include=*.cpp | head -15
ls $R/src/lib/gs/
