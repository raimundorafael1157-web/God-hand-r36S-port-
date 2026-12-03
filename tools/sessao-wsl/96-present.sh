#!/bin/bash
R=/root/gh/repo/builds/r2work/r1tree/runtime/ps2xRuntime
grep -rn "Active()\|SetActive\|s_active\|bool Active" $R/include/runtime/gs/gs_shared_present.h $R/src/lib/gs/*.cpp $R/src/lib/gs/gpu/*.cpp 2>/dev/null | grep -i "sharedpresent\|gs_shared_present" | head -12
echo "== asyncPresentMode usos"
grep -rn "asyncPresentMode()" $R/src | head -10
echo "== SetAsyncPresentDefault chamadas"
grep -rn "SetAsyncPresentDefault\|SharedPresent::Enable\|GSSharedPresent::Set" $R/src /root/gh/repo/source/godhand-recomp/src 2>/dev/null | head -10
echo "== run_r1 / atalho: variaveis de present"
grep -n "PRESENT\|SHARED" /root/gh/repo/scripts/r2/run_r2.sh "/root/gh/repo/scripts/r1/GodHand - 9 GS GPU R1.sh" | head
H=/root/gh/repo/analises/historico/2026-11-30-e98dba04/ENVIAR
echo "== log N: present"
grep -a -i "present\|shared" $H/r1-N.log | head -12 | cut -c1-200
