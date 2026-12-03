#!/bin/bash
# RTTEX ligado por padrão (PS2X_GS_RASTER_RTTEX=0 desliga), novo cumulativo r0tree -> r1tree atual (com REGIONTEX,
# CLUT, captura do VU1, WHY8 e RTTEX; tudo desligado por padrão menos o RTTEX), prova de reconstrução, build e checagem.
set -u
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
F=$T/runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_raster.inc
python3 -I - "$F" <<'PY'
import sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
old = 'static const bool v = [] { const char *e = std::getenv("PS2X_GS_RASTER_RTTEX"); return e && (*e == \'1\' || *e == \'2\'); }();'
new = ('// padrao desde 29/11 (R36H: +10,1%, quadro identico): PS2X_GS_RASTER_RTTEX=0 desliga\n'
       '        static const bool v = [] { const char *e = std::getenv("PS2X_GS_RASTER_RTTEX"); return !(e && *e == \'0\'); }();')
assert s.count(old) == 1, "chave nao encontrada"
s = s.replace(old, new); open(p, "w", encoding="utf-8").write(s); print("ok padrao")
PY
C=/root/gh/cum
cd "$C"
rm -rf r1tree r2tree
cp -a "$T" r1tree
X="-x build-* -x .git -x generated -x generated_modules -x game_data -x cmake -x godhand.ini -x *.orig -x __pycache__"
diff -ruN $X r0tree r1tree > novo.patch || true
cp -a r0tree r2tree
(cd r2tree && patch -p1 -s < "$C/novo.patch")
if diff -r $X r1tree r2tree > /dev/null; then echo "reconstrucao: IDENTICA"; else echo "reconstrucao: DIFERENTE"; exit 1; fi
cp "$REPO/patches/R2-arvore-completa.patch" "$REPO/patches/R2-arvore-completa-65840c31.patch"
cp novo.patch "$REPO/patches/R2-arvore-completa.patch"
echo "cumulativo: $(wc -l < novo.patch) linhas (anterior guardado como R2-arvore-completa-65840c31.patch)"
cd "$REPO"
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -5
D=$REPO/analises/pc-padrao; rm -rf "$D"; mkdir -p "$D/q"
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster PS2X_GS_GLCHECK=1"
out=$(env $B PS2X_GS_FIELD_DUMP=4945,4945,"$D/q" tools/r1/run_pc.sh padrao "$REPO/builds/r2work/godhand-R1-x64" 40 | head -1)
grep -aE "RTTEX|gs-glcheck\] [0-9]|bloco SSBO|erro GL" "$out/run.log" | tail -2
python3 -I tools/ia/comparar_quadros.py analises/referencias/pc-compute-gsfield-4945.ppm "$D/q/gsfield-4945.ppm"
