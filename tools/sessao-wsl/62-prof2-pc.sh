#!/bin/bash
# Aplica o PS2X_PROF=2, regenera o cumulativo (com prova), compila no PC e roda 40 s mostrando o [gs-prof].
set -u
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
python3 -I /root/gh/61.py "$T" || exit 1
C=/root/gh/cum
cd "$C"; rm -rf r1tree r2tree; cp -a "$T" r1tree
X="-x build-* -x .git -x generated -x generated_modules -x game_data -x cmake -x godhand.ini -x *.orig -x __pycache__"
diff -ruN $X r0tree r1tree > novo.patch || true
cp -a r0tree r2tree; (cd r2tree && patch -p1 -s < "$C/novo.patch")
if diff -r $X r1tree r2tree > /dev/null; then echo "reconstrucao: IDENTICA"; cp novo.patch "$REPO/patches/R2-arvore-completa.patch"; else echo "reconstrucao: DIFERENTE"; exit 1; fi
cd "$REPO"
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -5
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
out=$(env $B PS2X_PROF=2 tools/r1/run_pc.sh prof2 "$REPO/builds/r2work/godhand-R1-x64" 40 | head -1)
grep -a "gs-prof\|State loaded" "$out/run.log" | tail -4
