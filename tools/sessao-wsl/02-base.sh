#!/bin/bash
# Gera o código do jogo a partir da ISO do usuário e faz os builds da base (PC e RK3326), o state e o sysroot.
# Cada etapa grava um marcador em /root/gh/etapas para não repetir o que já terminou.
set -euo pipefail
GH=/root/gh
ISO=$(find "$GH/disc" -iname '*.iso' | head -1)
export JOBS=${JOBS:-12}   # 7 GB de RAM no WSL: menos jobs que núcleos para não faltar memória
mkdir -p "$GH/etapas"
cd "$GH/repo"
etapa() { # nome comando...
    local n=$1; shift
    if [ -f "$GH/etapas/$n" ]; then echo "== $n: já feito"; return; fi
    echo "== $n: início $(date +%H:%M:%S)"
    "$@"
    touch "$GH/etapas/$n"
    echo "== $n: fim $(date +%H:%M:%S)"
}
etapa generate ./scripts/build_rk3326.sh generate "$ISO"
etapa vu1 ./scripts/build_rk3326.sh vu1 "$ISO"
etapa state ./scripts/build_rk3326.sh state "$ISO"
etapa sysroot ./scripts/make_sysroot.sh
etapa build ./scripts/build_rk3326.sh build
echo "== base completa $(date +%H:%M:%S)"
ls -la builds/rk3326/
