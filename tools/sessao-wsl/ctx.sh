#!/bin/bash
# ctx.sh <padrão> [antes] [depois]: mostra o trecho do gs_gpu_raster.inc em volta de cada ocorrência.
F=/root/gh/repo/builds/r2work/r1tree/runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_raster.inc
grep -n -B "${2:-5}" -A "${3:-5}" -- "$1" "$F"
