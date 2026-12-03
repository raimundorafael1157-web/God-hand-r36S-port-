#!/bin/bash
# Onde o perfil por seções (patch 0009) é ligado e se depende do modo bench.
cd /root/gh/repo/builds/r2work/r1tree/runtime/ps2xRuntime
grep -rn 'PS2X_PROF' --include=*.cpp --include=*.h --include=*.inl . | head -8
echo ---
grep -rn 'GsWait\|VuWait\|"gs-wait"\|"vu-wait"' --include=*.cpp --include=*.h . | head -8
