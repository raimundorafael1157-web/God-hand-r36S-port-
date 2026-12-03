#!/bin/bash
R=/root/gh/repo/builds/r2work/r1tree/runtime/ps2xRuntime
grep -rn "PS2X_GS_FIELD_DUMP" $R/src | head -5
F=$(grep -rln "PS2X_GS_FIELD_DUMP" $R/src | head -1)
n=$(grep -n "PS2X_GS_FIELD_DUMP" $F | head -1 | cut -d: -f1)
echo "== $F:$n"; sed -n "$((n-5)),$((n+45))p" $F
echo "== SharedPresent::Active"
grep -rn "Active()" -A 10 $R/src/lib/gs/gs_shared_present.cpp 2>/dev/null | head -25
ls $R/src/lib/gs/ | grep -i shared
grep -rln "GSSharedPresent" /root/gh/repo/source/godhand-recomp/src $R/src 2>/dev/null | head
