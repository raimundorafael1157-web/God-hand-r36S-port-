#!/bin/sh
# FASE R0 (tela) no R36H. Cópia descartável: godhand-T = B + page flip no vblank + ritmo por relógio + telemetria.
#   1) REF: godhand-B (produção, sem mudança), com janela, rasterizador de CPU, 90 s
#   2) T15: godhand-T, 15 min após carregar o save da luta
# Saída na pasta: r0-ambiente-*.txt, r0-execucao-*.txt, r0-<tag>.log (stderr do jogo), r0-<tag>-monitor.txt,
# r0-T15-present.csv, capturas field-*.png e quadros frame-*.ppm.
set -u
DIR=$(cd "$(dirname "$0")" && pwd)
PKG=${R0_PKG:?}
ISO=${1:?uso: run_r0.sh <iso>}
STAMP=$(date +%Y%m%d-%H%M%S)
RUNLOG="$DIR/r0-execucao-$STAMP.txt"
note() { echo "$*"; echo "$(date +%H:%M:%S) $*" >> "$RUNLOG"; }
hottest() { m=0; for z in /sys/class/thermal/thermal_zone*/temp; do t=$(cat "$z" 2>/dev/null || echo 0); [ "$t" -gt "$m" ] 2>/dev/null && m=$t; done; echo $((m / 1000)); }
: > "$RUNLOG"
{
    echo "== R0 ambiente $STAMP"; uname -a; tr -d '\0' < /proc/device-tree/model 2>/dev/null; echo
    echo "== /dev/dri"; ls -la /dev/dri 2>&1
    for c in /sys/class/drm/card*-*; do echo "$c status=$(cat $c/status 2>/dev/null) modes=$(cat $c/modes 2>/dev/null | tr '\n' ' ')"; done
    echo "== bibliotecas"; ls -la /usr/lib/aarch64-linux-gnu/libmali* /usr/lib/aarch64-linux-gnu/libgbm* /usr/lib/aarch64-linux-gnu/libEGL* /usr/lib/aarch64-linux-gnu/libGLESv2* 2>&1 | head -20
    echo "== quem usa a DRM agora"; for p in /proc/[0-9]*; do ls -la $p/fd 2>/dev/null | grep -q "/dev/dri" && echo "$(basename $p) $(cat $p/comm 2>/dev/null)"; done
    echo "== processos gráficos"; ps -eo pid,comm,args 2>/dev/null | grep -iE "emulationstation|retroarch|weston|Xorg|kmscon" | grep -v grep
    echo "== ldd godhand-T"; ldd "$DIR/godhand-T" 2>&1 | head -40
    free -m; echo "temperatura $(hottest) C"
    echo "== hashes"; (cd "$DIR" && sha256sum godhand-B godhand-T stage1.state)
} > "$DIR/r0-ambiente-$STAMP.txt" 2>&1

SAVED=""
for g in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor /sys/class/devfreq/*/governor; do
    [ -f "$g" ] || continue; SAVED="$SAVED $g=$(cat "$g")"
    echo performance > "$g" 2>/dev/null || true
done

runone() { # tag binário segundos extras...
    TAG=$1; BIN=$2; SECS=$3; shift 3
    note "== $TAG: $BIN, $SECS s, temperatura $(hottest) C, extras: $*"
    (cd "$DIR" && env PS2X_GS_GPU=0 PS2X_GS_SCALE=1 PS2X_PAD_SCRIPT="" PS2X_BENCH_LOAD_STATE="$DIR/stage1.state" PS2X_BENCH_LOAD_AT=15 \
        PS2X_SCREENSHOT_DIR="$DIR" "$@" "./$BIN" --iso "$ISO" --window --time-limit "$SECS" > "$DIR/r0-$TAG.log" 2>&1) &
    WRAP=$!
    sleep 3
    GPID=$(pidof "$BIN" | awk '{print $1}')
    [ -n "$GPID" ] && sh "$DIR/monitor_r0.sh" "$GPID" "$DIR/r0-$TAG-monitor.txt" &
    wait $WRAP
    note "   saiu: $(tail -1 "$DIR/r0-$TAG.log" | cut -c1-120)"
    grep -aE "DISPLAY:|loading save|R0 |rror" "$DIR/r0-$TAG.log" | head -20 | while read -r l; do note "   $l"; done
    sleep 20
}
runone REF godhand-B ${REF_SECS:-90} PS2X_SCREENSHOT_FIELDS=40,4935,4945
runone T15 godhand-T ${T_SECS:-915} PS2X_PRESENT_LOG="$DIR/r0-T15-present.csv" PS2X_PRESENT_DIVISOR=2 PS2X_DRM_FLIP=1 PS2X_FRAME_DUMP_EVERY=40 PS2X_SCREENSHOT_FIELDS=4935,4960,5000,5060,5120,5200
note "== fim, temperatura $(hottest) C"
for pair in $SAVED; do echo "${pair#*=}" > "${pair%%=*}" 2>/dev/null || true; done
cp "$DIR"/r0-* "$DIR"/field-*.png "$DIR"/frame-*.ppm "$PKG/" 2>/dev/null
note "resultados copiados para $PKG"
