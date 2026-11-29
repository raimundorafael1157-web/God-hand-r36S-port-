#!/bin/sh
# R1 PC run: run_pc.sh <tag> <binary> <seconds> [env...]  (runs in a fresh dir under $R1_OUT)
# Caminhos por variável (antes eram fixos da sessão antiga):
#   R1_OUT  pasta das rodadas (padrão: <repo>/builds/pc-runs)
#   R1_ISO  ISO do usuário (padrão: o link em <repo>/source/disc/God Hand (USA).iso)
REPO=$(cd "$(dirname "$0")/../.." && pwd)
OUT=${R1_OUT:-$REPO/builds/pc-runs}
ISO=${R1_ISO:-$REPO/source/disc/God Hand (USA).iso}
TAG=$1; BIN=$2; SECS=$3; shift 3
case "$BIN" in /*) ;; *) BIN="$PWD/$BIN" ;; esac
T=$OUT/pc-$TAG-$(date +%H%M%S); mkdir -p "$T/game_data" && cd "$T" || exit 1
cp "$REPO/builds/rk3326/stage1.state" .
cp "$REPO/source/godhand-recomp/game_data/SLUS_215.03" game_data/
echo "$T"
env PS2X_GS_SCALE=1 PS2X_PAD_SCRIPT="" PS2X_BENCH_LOAD_STATE=stage1.state PS2X_BENCH_LOAD_AT=10 PS2X_SCREENSHOT_DIR="$T" "$@" \
  xvfb-run -a -s "-screen 0 1024x768x24" "$BIN" --iso "$ISO" --window --time-limit "$SECS" > run.log 2>&1
echo "exit $?"
