#!/bin/bash
# g.sh <arquivo: raster|backend|shaders> <padrão> [antes] [depois]: trecho do código da r1tree em volta do padrão.
D=/root/gh/repo/builds/r2work/r1tree/runtime/ps2xRuntime/src/lib/gs/gpu
case "$1" in raster) F=$D/gs_gpu_raster.inc;; backend) F=$D/gs_gpu_backend.cpp;; shaders) F=$D/gs_gpu_shaders.cpp;; *) F=$1;; esac
grep -n -B "${3:-3}" -A "${4:-3}" -E -- "$2" "$F"
