#!/bin/sh
# FASE R1-A no R36H: GS em GPU (OpenGL ES 3.2 no Mali-G31) x GS por software, mesmo binário (godhand-R1).
#   1) GD : GS na GPU, apresentação síncrona, 100 s, grava os fields 4936-4950 exatos (comparados no PC com a
#           referência de CPU, que é idêntica byte a byte em qualquer máquina: o REF no aparelho não é mais preciso)
#   2) G5 : GS na GPU, modo normal, 150 s, telemetria de apresentação e monitor (R1_LONGO=1: 15 min)
# Tudo o que deve ser enviado fica em ports/godhand-r1/ENVIAR.
set -u
DIR=$(cd "$(dirname "$0")" && pwd)
PKG=${R1_PKG:?}
ISO=${1:?uso: run_r1.sh <iso>}
STAMP=$(date +%Y%m%d-%H%M%S)
rm -rf "$DIR/shadercache" # cache de shaders de versões anteriores do programa
rm -rf "$DIR"/dump-*  "$DIR"/r1-* "$DIR"/field-*.png "$DIR"/frame-*.ppm 2>/dev/null # resultados antigos
RUNLOG="$DIR/r1-execucao-$STAMP.txt"
note() { echo "$*"; echo "$(date +%H:%M:%S) $*" >> "$RUNLOG"; }
hottest() { m=0; for z in /sys/class/thermal/thermal_zone*/temp; do t=$(cat "$z" 2>/dev/null || echo 0); [ "$t" -gt "$m" ] 2>/dev/null && m=$t; done; echo $((m / 1000)); }
: > "$RUNLOG"
{
    echo "== R1 ambiente $STAMP"; uname -a; tr -d '\0' < /proc/device-tree/model 2>/dev/null; echo
    echo "== /dev/dri"; ls -la /dev/dri 2>&1
    for c in /sys/class/drm/card*-*; do echo "$c status=$(cat $c/status 2>/dev/null) modes=$(cat $c/modes 2>/dev/null | tr '\n' ' ')"; done
    echo "== devfreq"; for d in /sys/class/devfreq/*; do echo "$d gov=$(cat $d/governor 2>/dev/null) cur=$(cat $d/cur_freq 2>/dev/null) avail=$(cat $d/available_frequencies 2>/dev/null) load=$(cat $d/load 2>/dev/null)"; done
    echo "== processos gráficos"; ps -eo pid,comm,args 2>/dev/null | grep -iE "emulationstation|retroarch|weston|Xorg|kmscon" | grep -v grep
    free -m; echo "temperatura $(hottest) C"
    echo "== hashes"; (cd "$DIR" && sha256sum godhand-R1 stage1.state)
} > "$DIR/r1-ambiente-$STAMP.txt" 2>&1

SAVED=""
for g in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor /sys/class/devfreq/*/governor; do
    [ -f "$g" ] || continue; SAVED="$SAVED $g=$(cat "$g")"
    echo performance > "$g" 2>/dev/null || true
done
mkdir -p "$DIR/shadercache"

runone() { # tag segundos extras...
    TAG=$1; SECS=$2; shift 2
    note "== $TAG: $SECS s, temperatura $(hottest) C, extras: $*"
    (cd "$DIR" && env PS2X_GS_SCALE=1 PS2X_PAD_SCRIPT="" PS2X_BENCH_LOAD_STATE="$DIR/stage1.state" PS2X_BENCH_LOAD_AT=15 \
        PS2X_SCREENSHOT_DIR="$DIR" PS2X_GS_SHADER_CACHE_DIR="$DIR/shadercache" PS2X_GS_GPU_STATS=1 \
        PS2X_PRESENT_LOG="$DIR/r1-$TAG-present.csv" PS2X_PRESENT_DIVISOR=2 PS2X_DRM_FLIP=1 "$@" \
        ./godhand-R1 --iso "$ISO" --window --time-limit "$SECS" > "$DIR/r1-$TAG.log" 2>&1) &
    WRAP=$!
    sleep 3
    GPID=$(pidof godhand-R1 | awk '{print $1}')
    [ -n "$GPID" ] && sh "$DIR/monitor_r1.sh" "$GPID" "$DIR/r1-$TAG-monitor.txt" &
    wait $WRAP
    note "   saiu: $(tail -1 "$DIR/r1-$TAG.log" | cut -c1-120)"
    grep -aE "gs-gles|gs-gpu\] (Mali|llvm|shaders|ring)|gs-glcheck|espera-ociosa\] ligada|gs-malha\] shader|vu1-native\] .*troca|so a conta|gs-raster\\] (autoteste|raster |GS trad)|\[gs\] GPU|compile failed|link failed|rash|Fatal|egmentation" "$DIR/r1-$TAG.log" | head -12 | while read -r l; do note "   $l"; done
    sleep 2
}
note "== início (log desta execução: $RUNLOG)"
# DURACAO: ~10 min no total (10 rodadas de 55 s). Pedido do usuario em 04/12: tudo o que da para testar num pacote so.
# Cada mudanca atras da propria variavel, desligada por padrao (todas passaram no PC: quadro 4945 + GLCHECK):
#   N  : padrao (controle)
#   T  : tudo junto (receita SotC + G + V + P + M)
#   G  : cache de texturas por conteudo (PS2X_GS_RASTER_CONTENTGEN=1, F2 passo 1)
#   V  : funcoes reescritas (PS2X_NATIVAS=1: sceVu0MulMatrix, func_002A3930)
#   P  : threads fixas em nucleos (PS2X_PIN=auto: GameThread 3, IOPThread 2, GSThread 1)
#   M  : VU1 em thread propria (PS2X_MTVU=1)
#   N2, T2 : repeticao do controle e de tudo junto (ruido A/A)
#   D  : diagnostico (nao conta para velocidade): GameThread por secao (PS2X_PROF=2) e thread do GS por comando
#        e espera (PS2X_GS_WAIT_STATS=1: [gs-wait], [gs-ops])
#   F  : diagnostico: perfil das funcoes do jogo no aparelho (PS2X_GUEST_PROFILE, a partir de 25 s)
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
TUDO="PS2X_ESPERA_OCIOSA=1 PS2X_NATIVO_CD8F=1 PS2X_NATIVO_JUNTA=1 PS2X_NATIVO_SEMVU=1 PS2X_GS_RASTER_CONTENTGEN=1 PS2X_NATIVAS=1 PS2X_PIN=auto PS2X_MTVU=1"
RODADAS="N T G V P M N2 T2 D F"
for t in $RODADAS; do mkdir -p "$DIR/dump-$t"; done
runone N 55 $B PS2X_GS_FIELD_DUMP=4945,4946,"$DIR/dump-N"
runone T 55 $B $TUDO PS2X_GS_FIELD_DUMP=4945,4946,"$DIR/dump-T"
runone G 55 $B PS2X_GS_RASTER_CONTENTGEN=1 PS2X_GS_FIELD_DUMP=4945,4946,"$DIR/dump-G"
runone V 55 $B PS2X_NATIVAS=1 PS2X_GS_FIELD_DUMP=4945,4946,"$DIR/dump-V"
runone P 55 $B PS2X_PIN=auto PS2X_GS_FIELD_DUMP=4945,4946,"$DIR/dump-P"
runone M 55 $B PS2X_MTVU=1 PS2X_GS_FIELD_DUMP=4945,4946,"$DIR/dump-M"
runone N2 55 $B PS2X_GS_FIELD_DUMP=4945,4946,"$DIR/dump-N2"
runone T2 55 $B $TUDO PS2X_GS_FIELD_DUMP=4945,4946,"$DIR/dump-T2"
runone D 55 $B PS2X_PROF=2 PS2X_GS_WAIT_STATS=1 PS2X_GS_FIELD_DUMP=4945,4946,"$DIR/dump-D"
runone F 55 $B PS2X_PROF=2 PS2X_GUEST_PROFILE="$DIR/r1-F-perfil.txt" PS2X_GUEST_PROFILE_START=25 PS2X_GS_FIELD_DUMP=4945,4946,"$DIR/dump-F"
# sistema: memória, frequências (tempo em cada uma), temperatura, mensagens do driver
{
    echo "== meminfo"; head -20 /proc/meminfo
    echo "== cpufreq time_in_state (cpu0)"; cat /sys/devices/system/cpu/cpu0/cpufreq/stats/time_in_state 2>/dev/null
    echo "== gpu devfreq trans_stat"; cat /sys/class/devfreq/ff400000.gpu/trans_stat 2>/dev/null
    echo "== dmc trans_stat"; cat /sys/class/devfreq/dmc/trans_stat 2>/dev/null
    echo "== termica"; for z in /sys/class/thermal/thermal_zone*; do echo "$z $(cat $z/type 2>/dev/null) $(cat $z/temp 2>/dev/null)"; done
    echo "== dmesg (mali, gpu, erros)"; dmesg 2>/dev/null | grep -iE "mali|gpu|error|fail|oom" | tail -40
} > "$DIR/r1-sistema.txt" 2>&1
# resumo: as linhas-chave de cada rodada num arquivo só
{
    for t in $RODADAS; do
        echo "=================== $t"
        grep -aE "State loaded|time limit|runtime exited|autoteste|espera-ociosa|gs-raster\] (raster [0-9]|decodificacoes|contentgen|rasterDraw|flush do compute \(todos|flush por motivo|texturas em SSBO|alvo gravado|runs de duas)|gs-fieldskip\] [0-9]|ramdump\]|gs-raster-why|vu1-native\] (4dfe|so a conta)|gs-malha|nativo-|pin\]|mtvu|gif-prof|gs-faixa|gs-prof|vu1-cauda|gs-malha|gs-wait|gs-ops|gs-gpu-profile|guest-prof|iop-thread|erro GL|nao compilaram|link falhou" "$DIR/r1-$t.log" 2>/dev/null | tail -30
    done
    echo "=================== extensoes GL"; grep -a -m1 "extensoes" "$DIR/r1-R.log" 2>/dev/null
} > "$DIR/r1-resumo.txt" 2>&1
note "== fim, temperatura $(hottest) C"
for pair in $SAVED; do echo "${pair#*=}" > "${pair%%=*}" 2>/dev/null || true; done
OUTDIR="$PKG/ENVIAR"
rm -rf "$OUTDIR"; mkdir -p "$OUTDIR"
(cd "$DIR" && tar czf - $(ls -d dump-* 2>/dev/null) 2>/dev/null | split -b 4000000 - "$OUTDIR/r1-dumps.tar.gz.part-")
cp "$DIR"/r1-*.log "$DIR"/r1-*.csv "$DIR"/r1-*-monitor.txt "$DIR"/r1-ambiente-*.txt "$DIR"/r1-sistema.txt "$DIR"/r1-resumo.txt "$DIR"/r1-*-perfil.txt "$DIR"/field-*.png "$OUTDIR/" 2>/dev/null
rm -rf "$DIR"/ram-* 2>/dev/null # 32 MB cada: só a comparação vai para o ENVIAR
note "resultados em $OUTDIR"
cp "$RUNLOG" "$OUTDIR/" 2>/dev/null
