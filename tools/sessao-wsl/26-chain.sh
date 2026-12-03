#!/bin/bash
# Quanto da captura veio sem endereço, e onde a cadeia de DMA do VIF1 é copiada (para levar o endereço junto).
cd /root/gh/repo
awk '{print $1, ($NF=="0") ? "sem-endereco" : "com-endereco"}' analises/fase1/vu1trace.txt | sort | uniq -c
L=builds/r2work/r1tree/runtime/ps2xRuntime/src/lib
grep -n "chainData" $L/ps2_memory.cpp | head -14
grep -n "processVIF1Data" $L/ps2_async_vif.cpp $L/ps2_memory.cpp
