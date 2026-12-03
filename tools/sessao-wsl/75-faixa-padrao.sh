#!/bin/bash
# Faixa nativa ligada por padrao (PS2X_GS_NATIVE_STRIP=0 desliga), novo cumulativo, prova de reconstrucao, build e checagem.
set -u
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
F=$T/runtime/ps2xRuntime/src/lib/vu/ps2_vu1_impl.inl
python3 -I - "$F" <<'PY'
import sys
p = sys.argv[1]; s = open(p, encoding="utf-8").read()
old = 'static const bool on = [] { const char *v = std::getenv("PS2X_GS_NATIVE_STRIP"); return v && *v == \'1\'; }();'
new = ('// padrao desde 30/11 (R36H: +3,7%, quadro identico): PS2X_GS_NATIVE_STRIP=0 desliga\n'
       '    static const bool on = [] { const char *v = std::getenv("PS2X_GS_NATIVE_STRIP"); return !(v && *v == \'0\'); }();')
assert s.count(old) == 1, "chave nao encontrada"
s = s.replace(old, new); open(p, "w", encoding="utf-8").write(s); print("ok padrao")
PY
bash ${WIN_SCRATCH}/wsl/71-faixa-patch.sh
C=/root/gh/cum
cd "$C"
rm -rf r1tree r2tree
cp -a "$T" r1tree
X="-x build-* -x .git -x generated -x generated_modules -x game_data -x cmake -x godhand.ini -x *.orig -x __pycache__"
diff -ruN $X r0tree r1tree > novo.patch || true
cp -a r0tree r2tree
(cd r2tree && patch -p1 -s < "$C/novo.patch")
if diff -r $X r1tree r2tree > /dev/null; then echo "reconstrucao: IDENTICA"; else echo "reconstrucao: DIFERENTE"; exit 1; fi
cp "$REPO/patches/R2-arvore-completa.patch" "$REPO/patches/R2-arvore-completa-e323df36.patch"
cp novo.patch "$REPO/patches/R2-arvore-completa.patch"
echo "cumulativo: $(wc -l < novo.patch) linhas (anterior guardado como R2-arvore-completa-e323df36.patch)"
WIN=${WIN_SCRATCH}/repo2/passagem-claude
cp "$REPO/patches/R2-arvore-completa.patch" "$REPO/patches/R2-arvore-completa-e323df36.patch" "$WIN/patches/"
cd "$REPO"
./scripts/r2/r2.sh build-pc 2>&1 | grep -a "error\|PC:" | head -5
D=$REPO/analises/pc-padrao-faixa; rm -rf "$D"; mkdir -p "$D/q"
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster PS2X_GS_GLCHECK=1"
out=$(env $B PS2X_GS_FIELD_DUMP=4945,4945,"$D/q" tools/r1/run_pc.sh padrao-fx "$REPO/builds/r2work/godhand-R1-x64" 40 | head -1)
grep -aE "gs-faixa|gs-glcheck\] [0-9]|bloco SSBO|erro GL" "$out/run.log" | tail -3
python3 -I tools/ia/comparar_quadros.py analises/referencias/pc-compute-gsfield-4945.ppm "$D/q/gsfield-4945.ppm"
cmp -s "$D/q/gsfield-4945.ppm" analises/pc-faixa/dump-F1/gsfield-4945.ppm && echo "igual ao F do teste anterior"
