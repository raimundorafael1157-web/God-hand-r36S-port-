#!/usr/bin/env python3
# Diagnóstico (desligado por padrão): PS2X_GS_RASTER_WHY8=1 imprime, para as primeiras 60 primitivas do motivo 8
# (REGION_CLAMP no compute), os endereços da textura, do alvo, da paleta e a região — para saber se a textura é uma área
# do próprio alvo, no mesmo formato, e com qual paleta.
import sys
p = sys.argv[1] + "/runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_raster.inc"
s = open(p, encoding="utf-8").read()
old = """            if (!texSsbo() && !regionTex() && ((c.clamp & 3u) > 1u || ((c.clamp >> 2) & 3u) > 1u))
                return 8; // REGION_CLAMP/REPEAT (o modo SSBO e o REGIONTEX fazem no shader)
"""
new = """            if (!texSsbo() && !regionTex() && ((c.clamp & 3u) > 1u || ((c.clamp >> 2) & 3u) > 1u))
            {
                static const bool why8 = [] { const char *v = std::getenv("PS2X_GS_RASTER_WHY8"); return v && *v == '1'; }();
                static int why8Left = 60;
                if (why8 && why8Left > 0)
                {
                    --why8Left;
                    const auto &t = c.tex0;
                    std::fprintf(stderr, "[gs-why8] tex tbp0=%#x tbw=%u psm=%#x tw=%u th=%u tfx=%u tcc=%u cbp=%#x cpsm=%#x csa=%u | "
                                         "frame fbp=%#x(%#x) fbw=%u psm=%#x fbmsk=%08x | zbp=%#x zpsm=%#x | clamp u[%u..%u] v[%u..%u] wms=%u wmt=%u | "
                                         "prim tipo=%u abe=%u alpha=%010llx test=%llx lin=%d\\n",
                                 t.tbp0, t.tbw, t.psm, t.tw, t.th, t.tfx, t.tcc, t.cbp, t.cpsm, t.csa,
                                 c.frame.fbp, c.frame.fbp << 5, c.frame.fbw, c.frame.psm, c.frame.fbmsk, c.zbuf.zbp << 5, c.zbuf.psm,
                                 (uint32_t)((c.clamp >> 4) & 0x3FFu), (uint32_t)((c.clamp >> 14) & 0x3FFu),
                                 (uint32_t)((c.clamp >> 24) & 0x3FFu), (uint32_t)((c.clamp >> 34) & 0x3FFu),
                                 (uint32_t)(c.clamp & 3u), (uint32_t)((c.clamp >> 2) & 3u),
                                 (uint32_t)s.prim.type, (uint32_t)s.prim.abe, (unsigned long long)c.alpha, (unsigned long long)c.test, s.linearFilter ? 1 : 0);
                }
                return 8; // REGION_CLAMP/REPEAT (o modo SSBO e o REGIONTEX fazem no shader)
            }
"""
if s.count(old) != 1:
    sys.exit("trecho do motivo 8 não encontrado")
s = s.replace(old, new)
open(p, "w", encoding="utf-8").write(s)
print("ok why8")
