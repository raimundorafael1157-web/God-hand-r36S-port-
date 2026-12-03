#!/bin/bash
# Como os shaders leem a CLUT: o trecho do decodificador do raster e a definição de clutEntry.
F=/root/gh/repo/builds/r2work/r1tree/runtime/ps2xRuntime/src/lib/gs/gpu
sed -n 370,402p $F/gs_gpu_raster.inc
echo ----
grep -n "clutEntry\|uint clutSlot\|clutVersion\|binding = 2" $F/gs_gpu_shaders.cpp $F/gs_gpu_raster.inc | head -12
