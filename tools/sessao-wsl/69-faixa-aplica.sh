#!/bin/bash
# Aplica a faixa nativa na r1tree (com copia dos arquivos antes) e compila o PC.
set -e
W=${WIN_SCRATCH}/wsl
T=/root/gh/repo/builds/r2work/r1tree
python3 -I $W/68-faixa.py $T --check
if [ ! -d /root/gh/antes-faixa ]; then
  mkdir -p /root/gh/antes-faixa
  (cd $T && cp --parents runtime/ps2xRuntime/include/runtime/gs/gs_types.h runtime/ps2xRuntime/include/runtime/gs/gs_backend.h \
     runtime/ps2xRuntime/include/runtime/gs/gs_threaded_backend.h runtime/ps2xRuntime/src/lib/gs/gs_threaded_backend.cpp \
     runtime/ps2xRuntime/include/runtime/gs/gs_raster_backend.h runtime/ps2xRuntime/src/lib/gs/gs_raster_backend.cpp \
     runtime/ps2xRuntime/include/runtime/gs/gs_gpu_backend.h runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_backend.cpp \
     runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_raster.inc runtime/ps2xRuntime/include/runtime/gs/gs_frontend.h \
     runtime/ps2xRuntime/src/lib/gs/gs_frontend.cpp runtime/ps2xRuntime/src/lib/vu/ps2_vu1_impl.inl \
     runtime/ps2xRuntime/src/lib/vu/ps2_vu1_core.cpp /root/gh/antes-faixa/)
fi
python3 -I $W/68-faixa.py $T
cd /root/gh/repo && bash scripts/r2/r2.sh build-pc 2>&1 | grep -E "error|warning: unused|PC:|FAILED" | head -40
