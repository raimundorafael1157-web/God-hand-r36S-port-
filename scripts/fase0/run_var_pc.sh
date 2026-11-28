#!/bin/sh
# uso: run_var.sh <nome> "<VAR=valor ...>" [segundos]  (pasta nova a cada execução; nada é apagado)
S=/tmp/claude-0/-home-user-God-hand-r36S-port-/307435b0-379e-5e55-823e-4a332768f316/scratchpad
F=$S/fase0
T="$F/$1-$(date +%H%M%S)"
mkdir -p "$T" && cd "$T" || exit 1
ln -sf "$S/clean/build-x64-M/godhand-M" godhand-M
cp /home/user/God-hand-r36S-port-/scripts/run_bench.sh .
cp /home/user/God-hand-r36S-port-/builds/rk3326/stage1.state .
env $2 PS2X_RAMDUMP=${DUMPS:-300,900} GODHAND_BIN=godhand-M PS2X_PAD_SCRIPT="" BENCH_TAG="$1" timeout 300 sh run_bench.sh "/tmp/claude-0/disc/God Hand (USA).iso" cpu "${3:-45}" stage1.state >/dev/null 2>&1
echo "== $1 ($2) em $T"
grep -aE "ramdump\]|\[stub\]|bench-summary" bench-cpu-*.log | cut -c1-170
for k in 300 900; do [ -f ramdump-$k.bin ] && echo "  +$k: bytes diferentes da referência = $(cmp -l "$F/det-r1/ramdump-$k.bin" ramdump-$k.bin | wc -l)"; done
