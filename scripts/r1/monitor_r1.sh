#!/bin/sh
# Monitor da R1: a cada 2 s grava CPU por thread (ticks), RSS, temperaturas, clock da CPU, clock e carga da GPU.
# uso: monitor_r1.sh <pid> <arquivo-saida>
PID=$1; OUT=$2
GPUDEV=$(ls -d /sys/class/devfreq/*gpu* 2>/dev/null | head -1)
echo "# t_s | thread stats (tid comm utime stime) | rss_kb | temps mC | cpu0 kHz | gpu Hz | gpu load ($GPUDEV)" > "$OUT"
T0=$(date +%s)
while kill -0 "$PID" 2>/dev/null; do
    T=$(( $(date +%s) - T0 ))
    TH=$(for s in /proc/$PID/task/*/stat; do awk '{print $1, $2, $14, $15}' "$s" 2>/dev/null; done | tr '\n' ';')
    RSS=$(awk '/VmRSS/ {print $2}' /proc/$PID/status 2>/dev/null)
    TEMPS=$(cat /sys/class/thermal/thermal_zone*/temp 2>/dev/null | tr '\n' ',')
    F=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq 2>/dev/null)
    G=$(cat "$GPUDEV/cur_freq" 2>/dev/null)
    L=$(cat "$GPUDEV/load" 2>/dev/null)
    echo "$T | $TH | $RSS | $TEMPS | $F | $G | $L" >> "$OUT"
    sleep 2
done
echo "# fim (processo saiu) $(date +%s)" >> "$OUT"
