#!/usr/bin/env python3
# PS2X_GS_RASTER_RTTEX=2: reaproveita a mesma cópia do alvo enquanto só sprites desse efeito (mesma textura, paleta e
# alvo) entraram desde a última conversão. As faixas do efeito vão todas juntas num rasterDraw só. Hipótese a validar
# pela imagem: as faixas não se sobrepõem (cada uma lê e escreve só a sua área).
import sys
p = sys.argv[1] + "/runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_raster.inc"
s = open(p, encoding="utf-8").read()
def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"esperava 1 ocorrência, achou {n}: {old[:80]!r}")
    s = s.replace(old, new)
rep("    uint64_t rtTexUses = 0u, rtTexNs = 0u;\n",
    "    uint64_t rtTexUses = 0u, rtTexNs = 0u, rtTexReuses = 0u, rtTexSig = 0u, rtTexPrimsAt = ~0ull;\n")
rep("""        const auto &t = s.context.tex0;
        rasterApplyPending(); // CLUT e uploads pendentes antes de ler a paleta
        rasterDraw();         // o pendente precisa estar no alvo (e os runs que usam a copia anterior)
        const uint64_t t0 = rnow();""",
"""        const auto &t = s.context.tex0;
        {   // RTTEX=2: mesma textura/paleta/alvo e so sprites deste efeito desde a ultima conversao -> mesma copia
            static const bool reuseOn = [] { const char *e = std::getenv("PS2X_GS_RASTER_RTTEX"); return e && *e == '2'; }();
            const uint64_t sig = mix64(mix64(mix64(static_cast<uint64_t>(t.tbp0) | (static_cast<uint64_t>(t.psm) << 20) | (static_cast<uint64_t>(t.cbp) << 32),
                                                   static_cast<uint64_t>(clutSlot) | (static_cast<uint64_t>(t.csa) << 32)),
                                             static_cast<uint64_t>(rtFbp) | (static_cast<uint64_t>(w) << 16) | (static_cast<uint64_t>(h) << 32)),
                                       pendingEpoch);
            if (reuseOn && rRtCopyTex && sig == rtTexSig && rstat.prims <= rtTexPrimsAt + 1u && !rasterClutPending)
            {
                rtTexPrimsAt = rstat.prims;
                ++rtTexReuses;
                texOrig[0] = 0u; texOrig[1] = 0u; texOrig[2] = w; texOrig[3] = h;
                lastTexKey = ~0ull;
                lastTex = 0u;
                return rRtCopyTex;
            }
            rtTexSig = sig;
        }
        rasterApplyPending(); // CLUT e uploads pendentes antes de ler a paleta
        rasterDraw();         // o pendente precisa estar no alvo (e os runs que usam a copia anterior)
        const uint64_t t0 = rnow();""")
rep("""        ++rtTexUses;
        rtTexNs += rnow() - t0;
        return rRtCopyTex;""", """        ++rtTexUses;
        rtTexNs += rnow() - t0;
        rtTexPrimsAt = rstat.prims;
        return rRtCopyTex;""")
rep('"[gs-raster] textura lida do alvo (RTTEX): %llu vezes, %.1f ms\\n", (unsigned long long)rtTexUses, rtTexNs / 1e6);',
    '"[gs-raster] textura lida do alvo (RTTEX): %llu vezes, %.1f ms; reaproveitada %llu vezes\\n", (unsigned long long)rtTexUses, rtTexNs / 1e6, (unsigned long long)rtTexReuses);')
open(p, "w", encoding="utf-8").write(s)
print("ok rttex2")
