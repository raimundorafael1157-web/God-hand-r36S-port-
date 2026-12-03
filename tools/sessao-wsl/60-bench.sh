#!/bin/bash
# O que o modo bench (PS2X_BENCH=1) muda no GS? Procura usos que desviam o GS ou a apresentação.
cd /root/gh/repo/builds/r2work/r1tree
grep -rn "benchMode\|PS2X_BENCH\b\|\"PS2X_BENCH\"\|isBench\|g_bench" --include=*.cpp --include=*.h --include=*.inl runtime src 2>/dev/null \
    | grep -iv "PS2X_BENCH_" | grep -iE "gs|gpu|present|headless|window|null|raster" | head -20
