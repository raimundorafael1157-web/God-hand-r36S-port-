#!/bin/bash
# Aplica a malha nativa, compila o PC e compara N x M (GPU) x MC (conta na CPU do GS) na faixa 4940-4960.
set -u
W=${WIN_SCRATCH}/wsl
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
RT=$T/runtime/ps2xRuntime
if [ ! -d /root/gh/antes-malha ]; then
  mkdir -p /root/gh/antes-malha
  (cd $T && cp --parents runtime/ps2xRuntime/include/runtime/gs/gs_types.h runtime/ps2xRuntime/include/runtime/gs/gs_backend.h \
     runtime/ps2xRuntime/include/runtime/gs/gs_threaded_backend.h runtime/ps2xRuntime/src/lib/gs/gs_threaded_backend.cpp \
     runtime/ps2xRuntime/include/runtime/gs/gs_raster_backend.h runtime/ps2xRuntime/src/lib/gs/gs_raster_backend.cpp \
     runtime/ps2xRuntime/include/runtime/gs/gs_gpu_backend.h runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_backend.cpp \
     runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_raster.inc runtime/ps2xRuntime/include/runtime/gs/gs_frontend.h \
     runtime/ps2xRuntime/src/lib/gs/gs_frontend.cpp runtime/ps2xRuntime/src/lib/vu/vu1_native_4dfe.inl \
     runtime/ps2xRuntime/src/lib/vu/ps2_vu1_core.cpp /root/gh/antes-malha/)
fi
grep -q "rasterSubmitMesh" $RT/src/lib/gs/gpu/gs_gpu_raster.inc || python3 -I $W/91-malha.py $T || exit 1
cd $REPO
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -20
D=$REPO/analises/pc-malha
rm -rf "$D"; mkdir -p "$D/dump-N" "$D/dump-M" "$D/dump-MC"
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster PS2X_GS_GLCHECK=1"
for t in N M MC; do
    extra=""; [ "$t" = M ] && extra="PS2X_GS_NATIVE_MESH=1"; [ "$t" = MC ] && extra="PS2X_GS_NATIVE_MESH=1 PS2X_GS_MESH_GPU=0"
    out=$(env $B $extra PS2X_GS_FIELD_DUMP=4940,4960,"$D/dump-$t" tools/r1/run_pc.sh "ml-$t" "$REPO/builds/r2work/godhand-R1-x64" 90 | head -1)
    echo "== $t ($out)"
    grep -aE "gs-malha|so a conta|gs-glcheck\] [0-9]|erro GL|nao compilaram|link falhou|egmentation" "$out/run.log" | tail -5 | cut -c1-220
done
python3 -I tools/ia/comparar_quadros.py analises/referencias/pc-compute-gsfield-4945.ppm "$D/dump-M/gsfield-4945.ppm"
for t in M MC; do
  iguais=0; difs=0; pior=0; maxg=0
  for f in "$D"/dump-N/gsfield-*.ppm; do
    b=$(basename "$f"); [ -f "$D/dump-$t/$b" ] || { echo "falta $b em $t"; continue; }
    if cmp -s "$f" "$D/dump-$t/$b"; then iguais=$((iguais+1)); continue; fi
    difs=$((difs+1)); l=$(python3 -I tools/ia/comparar_quadros.py "$f" "$D/dump-$t/$b")
    m=$(echo "$l" | sed -E 's/.*máxima ([0-9]+).*/\1/'); [ "$m" -gt "$maxg" ] && maxg=$m
    pc=$(echo "$l" | sed -E 's/.*\| ([0-9.]+)% acima.*/\1/'); pior=$(python3 -c "print(max($pior,$pc))")
  done
  echo "N x $t: $iguais idênticos, $difs diferentes, máx $maxg níveis, pior $pior% acima de 16"
done
