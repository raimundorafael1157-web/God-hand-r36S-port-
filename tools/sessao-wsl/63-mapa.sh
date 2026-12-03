#!/bin/bash
# Mapa do caminho: chamada do VU1 nativo, XGKICK, frontend do GS e interface do backend.
R=/root/gh/repo/builds/r2work/r1tree/runtime/ps2xRuntime
echo "== native4dfeReplace (chamadas)"; grep -n "native4dfeReplace\|nativeCd8fRun\|bool native.*Replace" $R/src/lib/vu/*.cpp $R/src/lib/vu/*.inl | head -12
echo "== finishXgkick / submitGifPacket no VU1"; grep -n "finishXgkick\|submitGifPacket" $R/src/lib/vu/*.cpp $R/src/lib/*.cpp | head -10
echo "== GSBackend (interface)"; grep -n "virtual" $R/include/runtime/gs/gs_backend.h | head -30
echo "== GSPrimitiveBatch"; grep -n "struct GSPrimitiveBatch" -A 25 $R/include/runtime/gs/gs_backend.h | head -40
echo "== threaded backend: comandos"; grep -n "enum class\|case Cmd\|Submit(" $R/src/lib/gs/gs_threaded_backend.cpp | head -20
