#!/bin/sh
# FASE 0 no R36H (experimental, cópia descartável). Não altera o pacote de produção: lê godhand-B e stage1.state da
# pasta godhand-teste (conferidos por SHA-256) e roda tudo numa pasta própria na memória interna.
#
# Execuções (135 s cada: save carregado aos 15 s, 30 s de estabilização, 90 s medidos):
#   B1/B2  godhand-B (produção), sem nada a mais
#   R1/R2  godhand-X sem nenhuma chave + RAM gravada em +300/+900 fields (referência funcional e determinismo)
#   P1/P2  godhand-X com o amostrador da GameThread (pilha a cada 2 ms de CPU)
#   N1a/b  godhand-X, PS2X_NOVIF=1: sem VIF1 e sem VU1 (a DMA continua terminando)
#   N2a/b  godhand-X, PS2X_NOVIF=1 + PS2X_STUB=15fba8: também sem a função Trans do jogo
# Ordem: B1 R1 P1 N1a N2a B2 N2b N1b P2 R2
set -u
DIR=$(cd "$(dirname "$0")" && pwd)
PKG=${F0_PKG:?}
ISO=${1:?uso: run_fase0.sh <iso>}
STATE="$DIR/stage1.state"
STAMP=$(date +%Y%m%d-%H%M%S)
RUNLOG="$DIR/fase0-execucao-$STAMP.txt"
VALID="$DIR/fase0-validacao-$STAMP.txt"
SECS=${SECS:-135}
COOLDOWN=${COOLDOWN:-60}
PLAN=${PLAN:-"B1 R1 P1 N1a N2a B2 N2b N1b P2 R2"}
hottest() { m=0; for z in /sys/class/thermal/thermal_zone*/temp; do t=$(cat "$z" 2>/dev/null || echo 0); [ "$t" -gt "$m" ] 2>/dev/null && m=$t; done; echo $((m / 1000)); }
note() { echo "$*"; echo "$(date +%H:%M:%S) $*" >> "$RUNLOG"; }

: > "$RUNLOG"
note "== fase 0 $STAMP: ISO '$ISO', $SECS s por execução, ordem $PLAN"
# Etapa A: ambiente real do aparelho.
{
    echo "== fase 0 ambiente $STAMP"
    uname -a; cat /etc/os-release 2>/dev/null | head -3; ldd --version 2>/dev/null | head -1
    tr -d '\0' < /proc/device-tree/model 2>/dev/null; echo
    grep -E "processor|BogoMIPS|Features|CPU (implementer|architecture|variant|part|revision)" /proc/cpuinfo
    for c in /sys/devices/system/cpu/cpu[0-9]*; do
        echo "$c gov=$(cat $c/cpufreq/scaling_governor 2>/dev/null) cur=$(cat $c/cpufreq/scaling_cur_freq 2>/dev/null) min=$(cat $c/cpufreq/scaling_min_freq 2>/dev/null) max=$(cat $c/cpufreq/scaling_max_freq 2>/dev/null) avail=$(cat $c/cpufreq/scaling_available_frequencies 2>/dev/null)"
    done
    for d in /sys/class/devfreq/*; do echo "$d gov=$(cat $d/governor 2>/dev/null) cur=$(cat $d/cur_freq 2>/dev/null) avail=$(cat $d/available_frequencies 2>/dev/null)"; done
    echo "perf_event_paranoid=$(cat /proc/sys/kernel/perf_event_paranoid 2>/dev/null) uid=$(id -u)"
    free -m; df -h "$DIR" 2>/dev/null | tail -1
    for z in /sys/class/thermal/thermal_zone*; do echo "$z $(cat $z/type 2>/dev/null) $(cat $z/temp 2>/dev/null)"; done
    ls -la /usr/lib/aarch64-linux-gnu/libmali* /usr/lib/libmali* 2>/dev/null | head
    echo "== hashes"; (cd "$DIR" && sha256sum godhand-B godhand-X stage1.state run_bench_f0.sh run_fase0.sh)
} > "$DIR/fase0-ambiente-$STAMP.txt" 2>&1

export PS2X_PAD_SCRIPT=""
START_TEMP=$(hottest)
note "temperatura no início: ${START_TEMP} C"
LOGS=""
n=0
for TAG in $PLAN; do
    n=$((n + 1))
    EXTRA=""
    case "$TAG" in
        B*) BIN=godhand-B ;;
        R*) BIN=godhand-X; EXTRA="PS2X_RAMDUMP=300,900" ;;
        P*) BIN=godhand-X; EXTRA="PS2X_HOSTPROF=1 PS2X_HOSTPROF_AFTER=45 PS2X_HOSTPROF_US=2000" ;;
        N1*) BIN=godhand-X; EXTRA="PS2X_NOVIF=1" ;;
        N2*) BIN=godhand-X; EXTRA="PS2X_NOVIF=1 PS2X_STUB=15fba8" ;;
    esac
    case "$TAG" in N1a|N2a) EXTRA="$EXTRA PS2X_RAMDUMP=300,900" ;; esac
    sleep "$COOLDOWN"
    waited=0
    while [ "$(hottest)" -gt $((START_TEMP + 2)) ] && [ "$waited" -lt 120 ]; do sleep 10; waited=$((waited + 10)); done
    note "== execução $n ($TAG): $BIN $EXTRA, temperatura antes $(hottest) C"
    rm -f "$DIR/ramdump-300.bin" "$DIR/ramdump-900.bin" "$DIR/hostprof.txt"
    (cd "$DIR" && env $EXTRA GODHAND_BIN="$BIN" BENCH_TAG="$TAG" sh ./run_bench_f0.sh "$ISO" cpu "$SECS" "$STATE" > /dev/null 2>&1)
    LOG=$(ls -t "$DIR"/bench-cpu-"$TAG"-*.log 2>/dev/null | head -1)
    if [ -z "$LOG" ]; then note "   ANOMALIA: sem log para $TAG"; continue; fi
    LOGS="$LOGS $LOG"
    note "   $(grep -aE "^\[bench-summary\]" "$LOG" | cut -c1-110) ($(grep -aE "^exit code" "$LOG" | tail -1))"
    grep -aE "^\[stub\]|^\[ramdump\]|^\[hostprof\]" "$LOG" | while read -r l; do note "   $l"; done
    for k in 300 900; do [ -f "$DIR/ramdump-$k.bin" ] && mv "$DIR/ramdump-$k.bin" "$DIR/ramdump-$TAG-$k.bin"; done
    [ -f "$DIR/hostprof.txt" ] && mv "$DIR/hostprof.txt" "$DIR/hostprof-$TAG.txt"
done
note "== fim; temperatura $(hottest) C"

# Validação funcional no aparelho: RAM inteira do EE (32 MB) comparada byte a byte.
{
    echo "Validação funcional (bytes diferentes na RAM do EE, mesmo field após o carregamento do save)"
    for k in 300 900; do
        for t in R2 N1a N2a; do
            if [ -f "$DIR/ramdump-R1-$k.bin" ] && [ -f "$DIR/ramdump-$t-$k.bin" ]; then
                echo "+$k  R1 x $t: $(cmp -l "$DIR/ramdump-R1-$k.bin" "$DIR/ramdump-$t-$k.bin" 2>/dev/null | wc -l)"
            fi
        done
    done
} > "$VALID"
cat "$VALID" | tee -a "$RUNLOG"
sh "$DIR/run_ab.sh" --resumo $LOGS > /dev/null 2>&1
LAST=$(ls -t "$DIR"/ab-resumo-*.txt 2>/dev/null | head -1)
[ -n "$LAST" ] && mv "$LAST" "$DIR/fase0-resumo-$STAMP.txt"
# Os arquivos de RAM (32 MB cada) ficam só na memória interna; para o cartão vão logs, perfis e resumos.
cp "$DIR"/fase0-*.txt "$DIR"/hostprof-*.txt $LOGS "$PKG/" 2>/dev/null
note "resultados copiados para $PKG"
