#!/bin/bash
# Compila o ARM (árvore com WIP + correção do SSBO + verificador de GL), monta o pacote de confirmação e confere.
set -euo pipefail
WIN="$1"
REPO=/root/gh/repo
for f in scripts/r2/run_r2.sh scripts/r2/LEIA-ME-R1.txt; do sed 's/\r$//' "$WIN/$f" > "$REPO/$f"; done
cd "$REPO"
grep -c "PS2X_GS_GLCHECK\|POOLBLOCK" builds/r2work/r1tree/runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_raster.inc
./scripts/r2/r2.sh build-arm 2>&1 | tail -1
H=$(sha256sum builds/r2work/godhand-R1 | cut -c1-8)
./scripts/r2/r2.sh pacote
Z=$REPO/GodHand-R2-raster-$H.zip
rm -rf /tmp/t && mkdir /tmp/t && cd /tmp/t && unzip -q "$Z"
cat ports/godhand-r1/SHA256SUMS-R1
echo "binario juntado: $(cat ports/godhand-r1/godhand-R1.gz.part-* | gzip -dc | sha256sum | cut -c1-16)"
echo "state juntado:   $(cat ports/godhand-r1/stage1.state.gz.part-* | gzip -dc | sha256sum | cut -c1-16)"
grep -c "runone N2 100" ports/godhand-r1/run_r1.sh
cp "$Z" ${WIN_HOME}/Downloads/
echo "ZIP=$(basename "$Z")"
