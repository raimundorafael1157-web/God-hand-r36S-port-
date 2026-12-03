#!/usr/bin/env python3
# R2 (diagnostico, PS2X_GS_GPU_PROFILE=1): mede na GPU tambem os desenhos do raster (tipo "raster") e a decodificacao de
# texturas do raster (tipo "rasterCompute"); relatorio a cada 20 apresentacoes (eram 120: ~2 min no aparelho).
import sys, os
T = sys.argv[1]
G = os.path.join(T, 'runtime/ps2xRuntime/src/lib/gs/gpu')
def edit(f, reps):
    p = os.path.join(G, f); s = open(p, encoding='utf-8').read()
    for a, b in reps:
        assert s.count(a) == 1, (f, a[:60]); s = s.replace(a, b)
    open(p, 'w', encoding='utf-8').write(s); print('editado', f)
edit('gs_gpu_raster.inc', [
 ('        ++rasterDrawCalls;\n', '        ++rasterDrawCalls;\n        const GLuint profDraw = profBegin(); // R2 (PS2X_GS_GPU_PROFILE)\n'),
 ('        rstat.drawNs += rnow() - t0;\n', '        profEnd(ProfRasterHw, profDraw);\n        rstat.drawNs += rnow() - t0;\n'),
 ('            gl().DispatchCompute((rw + 7u) / 8u, (rh + 7u) / 8u, 1u);\n',
  '            const GLuint profDec = profBegin();\n            gl().DispatchCompute((rw + 7u) / 8u, (rh + 7u) / 8u, 1u);\n            profEnd(ProfRasterCompute, profDec);\n'),
 ('        dispatch2(w, h);\n        rasterStageToTexture(e.tex, w, h, false);\n',
  '        const GLuint profDec = profBegin();\n        dispatch2(w, h);\n        profEnd(ProfRasterCompute, profDec);\n        rasterStageToTexture(e.tex, w, h, false);\n'),
])
edit('gs_gpu_backend.cpp', [
 ('            if (prof.frames.size() >= 120u)\n', '            if (prof.frames.size() >= 20u) // R2: eram 120 (~2 min a ~1 apresentacao/s no aparelho)\n'),
])
