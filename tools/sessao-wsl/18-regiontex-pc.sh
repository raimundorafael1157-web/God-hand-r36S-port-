#!/bin/bash
# Aplica o REGIONTEX, gera o patch, compila no PC e compara: N (desligado) x G (ligado) no quadro 4945, com o
# histograma do compute e o verificador de GL.
set -u
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
G=runtime/ps2xRuntime/src/lib/gs/gpu
O=/root/gh/regiontex-orig
rm -rf "$O"; mkdir -p "$O/r1tree/$G" "$O/novo/r1tree/$G"
cp "$T/$G/gs_gpu_raster.inc" "$O/r1tree/$G/"
python3 -I /root/gh/17.py "$T" || exit 1
cp "$T/$G/gs_gpu_raster.inc" "$O/novo/r1tree/$G/"
(cd "$O" && diff -ru r1tree novo/r1tree | sed 's#^+++ novo/r1tree#+++ r1tree#') > "$REPO/patches/R2-regiontex.patch"
echo "patch: $(wc -l < "$REPO/patches/R2-regiontex.patch") linhas"
cd "$REPO"
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -5
D=$REPO/analises/pc-regiontex
rm -rf "$D"; mkdir -p "$D/dump-N" "$D/dump-G"
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster PS2X_GS_RASTER_WHY=1 PS2X_GS_GLCHECK=1"
for t in N G; do
    extra=""; [ "$t" = G ] && extra="PS2X_GS_RASTER_REGIONTEX=1"
    out=$(env $B $extra PS2X_GS_FIELD_DUMP=4945,4945,"$D/dump-$t" tools/r1/run_pc.sh "rt-$t" "$REPO/builds/r2work/godhand-R1-x64" 70 | head -1)
    echo "== $t ($out)"
    grep -a "compute [0-9]* prims\|flush por motivo\|gs-glcheck\] [0-9]\|gs-glcheck\] desenho: bloco\|erro GL\|nao compilaram" "$out/run.log" | tail -4 | sed 's/| cargas.*//' | cut -c1-200
    grep -a "gs-raster-why" "$out/run.log" | tail -4 | cut -c1-160
done
echo "== quadros"
python3 -I tools/ia/comparar_quadros.py analises/referencias/pc-compute-gsfield-4945.ppm "$D/dump-N/gsfield-4945.ppm"
python3 -I tools/ia/comparar_quadros.py analises/referencias/pc-compute-gsfield-4945.ppm "$D/dump-G/gsfield-4945.ppm"
python3 -I tools/ia/comparar_quadros.py "$D/dump-N/gsfield-4945.ppm" "$D/dump-G/gsfield-4945.ppm"
