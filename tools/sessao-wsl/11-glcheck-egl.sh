#!/bin/bash
# Carrega as consultas do verificador também no caminho EGL (Linux/Mali), regenera o patch e repete a prova S0 x S.
set -euo pipefail
REPO=/root/gh/repo
T=$REPO/builds/r2work/r1tree
G=runtime/ps2xRuntime/src/lib/gs/gpu
O=/root/gh/glcheck-orig
cp "$T/$G/gs_gl_egl.inc" "$O/r1tree/$G/"
python3 -I - "$T/$G/gs_gl_egl.inc" <<'PY'
import sys
p = sys.argv[1]
s = open(p, encoding="utf-8").read()
old = '                load(a.Uniform4f, "glUniform4f", rasterMissing);\n'
assert s.count(old) == 1
s = s.replace(old, old +
    '                std::string checkMissing; // diagnostico (PS2X_GS_GLCHECK): nao desliga nada se faltar\n'
    '                load(a.GetProgramInterfaceiv, "glGetProgramInterfaceiv", checkMissing);\n'
    '                load(a.GetProgramResourceiv, "glGetProgramResourceiv", checkMissing);\n'
    '                load(a.GetIntegeri_v, "glGetIntegeri_v", checkMissing);\n')
open(p, "w", encoding="utf-8").write(s)
print("ok gs_gl_egl.inc")
PY
for f in gs_gl.h gs_gl.cpp gs_gl_egl.inc gs_gpu_raster.inc; do cp "$T/$G/$f" "$O/novo/r1tree/$G/"; done
(cd "$O" && diff -ru r1tree novo/r1tree | sed 's#^+++ novo/r1tree#+++ r1tree#') > "$REPO/patches/R2-glcheck.patch" || true
echo "patch: $(wc -l < "$REPO/patches/R2-glcheck.patch") linhas"
SECS=50 bash /root/gh/10.sh
