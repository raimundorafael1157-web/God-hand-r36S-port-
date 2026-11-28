#!/bin/sh
# R1 PC run: run_pc.sh <tag> <binary> <seconds> [env...]  (runs in a fresh dir under r1/)
S=/tmp/claude-0/-home-user-God-hand-r36S-port-/307435b0-379e-5e55-823e-4a332768f316/scratchpad
TAG=$1; BIN=$2; SECS=$3; shift 3
T=$S/r1/pc-$TAG-$(date +%H%M%S); mkdir -p $T/game_data && cd $T || exit 1
cp /home/user/God-hand-r36S-port-/builds/rk3326/stage1.state .
cp /home/user/God-hand-r36S-port-/source/godhand-recomp/game_data/SLUS_215.03 game_data/
echo "$T"
env PS2X_GS_SCALE=1 PS2X_PAD_SCRIPT="" PS2X_BENCH_LOAD_STATE=stage1.state PS2X_BENCH_LOAD_AT=10 PS2X_SCREENSHOT_DIR=$T "$@" \
  xvfb-run -a -s "-screen 0 1024x768x24" "$BIN" --iso "/tmp/claude-0/disc/God Hand (USA).iso" --window --time-limit "$SECS" > run.log 2>&1
echo "exit $?"
