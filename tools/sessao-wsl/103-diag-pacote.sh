#!/bin/bash
# Aplica os diagnosticos (gs-ops, perfil de GPU do raster), compila PC (checagem rapida) e ARM, monta o pacote.
set -u
W=${WIN_SCRATCH}/wsl
WIN=${WIN_SCRATCH}/repo2/passagem-claude
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
grep -q "gsOpsMaybePrint" $T/runtime/ps2xRuntime/src/lib/gs/gs_threaded_backend.cpp || python3 -I $W/100-gsops.py $T || exit 1
grep -q "profDraw" $T/runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_raster.inc || python3 -I $W/102-gpuprof.py $T || exit 1
cd $REPO
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -10
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster PS2X_GS_WAIT_STATS=1 PS2X_GS_GPU_PROFILE=1"
mkdir -p analises/pc-diag
out=$(env $B tools/r1/run_pc.sh diag "$REPO/builds/r2work/godhand-R1-x64" 45 | head -1)
grep -aE "gs-ops|gs-gpu-profile" "$out/run.log" | tail -4 | cut -c1-400
bash /root/gh/21.sh "$WIN" 2>&1 | grep -v "^[0-9]$"
