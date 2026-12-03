#!/bin/bash
# ler.sh <de> <até> [padrão]: mostra linhas do gs_gpu_raster.inc e, se dado, as linhas que casam com o padrão.
F=/root/gh/repo/builds/r2work/r1tree/runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_raster.inc
sed -n "$1,$2p" "$F"
if [ -n "${3:-}" ]; then echo ----; grep -n -E "$3" "$F" | head -20; fi
