#!/bin/bash
set -u
W=${WIN_SCRATCH}
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
RT=$T/runtime/ps2xRuntime
A=/root/gh/antes-reescrita
if [ ! -d $A ]; then mkdir -p $A; (cd $T && cp --parents runtime/ps2xRuntime/src/lib/Kernel/EeScheduler.cpp $A/); fi
[ -f $RT/include/ps2_guest_profile.h ] || python3 -I $W/wsl/110-perfil.py $T || exit 1
mkdir -p $REPO/tools/reescrita
sed 's/\r$//' $W/repo2/passagem-claude/tools/reescrita/perfil_funcoes.py > $REPO/tools/reescrita/perfil_funcoes.py
cd $REPO
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -10
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster PS2X_PROF=2"
P=/tmp/guestprof-pc.txt; rm -f $P
out=$(env $B PS2X_GUEST_PROFILE=$P PS2X_GUEST_PROFILE_START=25 tools/r1/run_pc.sh gprof "$REPO/builds/r2work/godhand-R1-x64" 70 | head -1)
grep -a "guest-prof" "$out/run.log" | head -2
ls -la $P
ls $REPO/source/godhand-recomp/generated_modules | head -5
python3 -I tools/reescrita/perfil_funcoes.py $P $REPO/source/godhand-recomp/generated $REPO/source/godhand-recomp/generated_modules --top 40 --csv /tmp/guestprof-pc.csv
