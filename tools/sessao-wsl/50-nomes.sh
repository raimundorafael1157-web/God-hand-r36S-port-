#!/bin/bash
# Nomes no raster: textura de cor do alvo, dimensões, FBP do alvo, montagem do rDecode e o passe stage->textura.
F=/root/gh/repo/builds/r2work/r1tree/runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_raster.inc
grep -n "GLuint rt\|uint32_t rt\|rtColor\|rtFbp\|rtKey\|rtFbw\|rtTex\b\|rtDepth" $F | head -20
echo ----
grep -n "rDecode = \|rDecode\.id = \|struct RasterProgram\|compileCompute\|buildCompute\|rDecode;" $F | head -10
echo ----
grep -n "void rasterStageToTexture\|void rasterStageDraw\|void dispatch2" $F
grep -n "void rasterEnsureTargets\|bool rasterEnsureTargets" $F
