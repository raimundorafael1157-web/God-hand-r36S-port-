#!/usr/bin/env python3
# Duas mudanças na CLUT do GS da GPU, cada uma com a própria variável (desligadas por padrão):
#  PS2X_GS_CLUTSKIP=1 : no modo raster, só marca a pendência da CLUT (que força desenho + flush antes da próxima
#                       textura) quando a carga entrou de fato na fila; cargas repetidas (mesma chave, CBP igual com
#                       CLD 4/5, PSM sem paleta) não marcam mais nada.
#  PS2X_GS_CLUTBAR=1  : barreira só de SSBO depois do dispatch da CLUT (quem lê a CLUT lê por SSBO), em vez da geral.
import sys
p = sys.argv[1] + "/runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_backend.cpp"
s = open(p, encoding="utf-8").read()

def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"esperava 1 ocorrência, achou {n}: {old[:70]!r}")
    s = s.replace(old, new)

# contador de cargas enfileiradas (para o CLUTSKIP saber se a loadClut fez algo)
rep("""        clutKey = key;
        clutKeyValid = true;
        clutSourcePages = source;
""", """        clutKey = key;
        clutKeyValid = true;
        clutSourcePages = source;
        ++clutOpsQueued; // R2 (PS2X_GS_CLUTSKIP): a carga entrou na fila
""")
rep("    void loadClut(const GSTex0Reg &tex0, const GSTexClutReg &texclut)\n    {\n",
    "    uint64_t clutOpsQueued = 0u, clutCalls = 0u, clutSkipped = 0u;\n"
    "    void loadClut(const GSTex0Reg &tex0, const GSTexClutReg &texclut)\n    {\n")

# barreira da CLUT
rep("""            profEnd(ProfClut, profClut);
            barrier();
            stats.clutLoads += clutOps.size();""",
"""            profEnd(ProfClut, profClut);
            static const bool clutBar = [] { const char *v = std::getenv("PS2X_GS_CLUTBAR"); return v && *v == '1'; }();
            if (clutBar)
                g.MemBarrier(0x00002000u); // GL_SHADER_STORAGE_BARRIER_BIT: a CLUT so e lida por SSBO
            else
                barrier();
            stats.clutLoads += clutOps.size();""")

# LoadClut do modo raster
rep("""    if (m_impl->rasterReady && m_impl->rasterMode)
    {   // R2: a carga da CLUT le a VRAM em CBP; escreve o alvo de volta so se ele cobre essas paginas
        std::bitset<kPages> src;
        markPages(src, tex0.cpsm, tex0.cbp, std::max<uint32_t>(texclut.cbw, 1u), 0, 0, 15, 15);
        if ((src & m_impl->rtPages).any())
            m_impl->rasterStore();
        m_impl->rasterClutPending = true;
        ++m_impl->pendingEpoch;
        m_impl->pendingPages |= src;
    }
""", """    static const bool clutSkip = [] { const char *v = std::getenv("PS2X_GS_CLUTSKIP"); return v && *v == '1'; }();
    const bool rasterClut = m_impl->rasterReady && m_impl->rasterMode;
    if (rasterClut && !clutSkip)
    {   // R2: a carga da CLUT le a VRAM em CBP; escreve o alvo de volta so se ele cobre essas paginas
        std::bitset<kPages> src;
        markPages(src, tex0.cpsm, tex0.cbp, std::max<uint32_t>(texclut.cbw, 1u), 0, 0, 15, 15);
        if ((src & m_impl->rtPages).any())
            m_impl->rasterStore();
        m_impl->rasterClutPending = true;
        ++m_impl->pendingEpoch;
        m_impl->pendingPages |= src;
    }
""")
rep("""    if (d.ensure())
        d.loadClut(tex0, texclut);
}
""", """    if (d.ensure())
    {
        const uint64_t before = d.clutOpsQueued;
        ++d.clutCalls;
        d.loadClut(tex0, texclut);
        if (rasterClut && clutSkip)
        {   // R2 (PS2X_GS_CLUTSKIP): so a carga que entrou na fila marca a pendencia (o dispatch so roda no proximo
            // flush, entao gravar o alvo aqui ainda vem antes dele na ordem do GL)
            if (d.clutOpsQueued != before)
            {
                std::bitset<kPages> src;
                markPages(src, tex0.cpsm, tex0.cbp, std::max<uint32_t>(texclut.cbw, 1u), 0, 0, 15, 15);
                if ((src & d.rtPages).any())
                    d.rasterStore();
                d.rasterClutPending = true;
                ++d.pendingEpoch;
                d.pendingPages |= src;
            }
            else
                ++d.clutSkipped;
            if ((d.clutCalls % 20000u) == 0u)
                std::fprintf(stderr, "[gs-clut] cargas: %llu chamadas, %llu na fila, %llu sem pendencia (CLUTSKIP)\\n",
                             (unsigned long long)d.clutCalls, (unsigned long long)d.clutOpsQueued, (unsigned long long)d.clutSkipped);
        }
    }
}
""")
open(p, "w", encoding="utf-8").write(s)
print("ok clut")
