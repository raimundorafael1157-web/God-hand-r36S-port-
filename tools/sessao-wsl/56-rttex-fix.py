#!/usr/bin/env python3
# A chave PS2X_GS_RASTER_RTTEX liga com 1 ou 2 (2 = reaproveita a cópia entre as faixas do mesmo efeito).
import sys
p = sys.argv[1] + "/runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_raster.inc"
s = open(p, encoding="utf-8").read()
old = 'static const bool v = [] { const char *e = std::getenv("PS2X_GS_RASTER_RTTEX"); return e && *e == \'1\'; }();'
new = 'static const bool v = [] { const char *e = std::getenv("PS2X_GS_RASTER_RTTEX"); return e && (*e == \'1\' || *e == \'2\'); }();'
if s.count(old) != 1:
    sys.exit("chave do RTTEX não encontrada")
s = s.replace(old, new)
open(p, "w", encoding="utf-8").write(s)
print("ok chave")
