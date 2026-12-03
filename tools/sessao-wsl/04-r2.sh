#!/bin/bash
# Monta a r1tree (base + R0-tela + R2 cumulativo + WIP + correção do SSBO) e compila PC e ARM.
set -euo pipefail
cd /root/gh/repo
export R2_EXTRA="R2-cow-pendencia-WIP.patch R2-ssbo-bloco-condicional.patch"
echo "== montar $(date +%H:%M:%S)"
./scripts/r2/r2.sh montar
grep -n "TEXSSBO\|POOLBLOCK" builds/r2work/r1tree/runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_raster.inc | head -8
echo "== build-pc $(date +%H:%M:%S)"
./scripts/r2/r2.sh build-pc 2>&1 | tail -5
echo "== build-arm $(date +%H:%M:%S)"
./scripts/r2/r2.sh build-arm 2>&1 | tail -5
echo "== fim $(date +%H:%M:%S)"
ls -la builds/r2work/godhand-R1 builds/r2work/godhand-R1-x64
