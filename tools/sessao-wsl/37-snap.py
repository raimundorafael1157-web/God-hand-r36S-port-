#!/usr/bin/env python3
# Fase 1 (diagnóstico, desligado por padrão): PS2X_VU1_SNAP=<arquivo> grava, antes de cada MSCAL/MSCALF/MSCNT do VIF1,
# a memória de dados do VU1 (16 KB) com o programa carregado e TOP/ITOP: é a entrada exata de cada execução do VU1.
# Registro: "VS" u8 tipo ('M'/'C') u8 0, u32 startPC, u32 top, u32 itop, u64 hash do programa, 16 KB de dados.
# PS2X_VU1_SNAP_AFTER_S (padrão 30) e PS2X_VU1_SNAP_MAX (padrão 1500 registros).
import sys
p = sys.argv[1] + "/runtime/ps2xRuntime/src/lib/ps2_vif1_interpreter.cpp"
s = open(p, encoding="utf-8").read()
def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"esperava 1 ocorrência, achou {n}: {old[:70]!r}")
    s = s.replace(old, new)

snap = r'''
// R2 fase 1 (diagnostico): PS2X_VU1_SNAP=<arquivo> grava a memoria de dados do VU1 antes de cada MSCAL/MSCNT.
namespace
{
uint64_t g_vu1ProgHash = 0u;
FILE *vu1SnapFile()
{
    static FILE *f = []() -> FILE * {
        const char *path = std::getenv("PS2X_VU1_SNAP");
        return (path && *path) ? std::fopen(path, "wb") : nullptr;
    }();
    return f;
}
void vu1Snap(char kind, uint32_t startPC, uint32_t top, uint32_t itop, const uint8_t *vuData)
{
    FILE *f = vu1SnapFile();
    if (!f || !vuData)
        return;
    static const auto start = std::chrono::steady_clock::now();
    static const double after = [] { const char *v = std::getenv("PS2X_VU1_SNAP_AFTER_S"); return v ? std::atof(v) : 30.0; }();
    static const long maxRec = [] { const char *v = std::getenv("PS2X_VU1_SNAP_MAX"); return v ? std::atol(v) : 1500L; }();
    static long recs = 0;
    if (recs >= maxRec || std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count() < after)
        return;
    const uint8_t head[4] = {'V', 'S', static_cast<uint8_t>(kind), 0u};
    std::fwrite(head, 1, 4, f);
    std::fwrite(&startPC, 4, 1, f);
    std::fwrite(&top, 4, 1, f);
    std::fwrite(&itop, 4, 1, f);
    std::fwrite(&g_vu1ProgHash, 8, 1, f);
    std::fwrite(vuData, 1, PS2_VU1_DATA_SIZE, f);
    if (++recs == maxRec)
        std::fflush(f);
}
} // namespace

void PS2Memory::processVIF1Data(uint32_t srcPhys, uint32_t sizeBytes)
'''
rep("\nvoid PS2Memory::processVIF1Data(uint32_t srcPhys, uint32_t sizeBytes)\n", snap)

# hash do programa a cada MPG (quando a captura ou o snapshot estiver ligado)
rep("""                    if (vu1TraceOn())
                    {   // mesmo hash do registro de programas compilados (FNV-1a 64 da memoria de codigo inteira)
                        uint64_t h = 0xCBF29CE484222325ull;
                        for (uint32_t i = 0; i < PS2_VU1_CODE_SIZE; ++i)
                        {
                            h ^= m_vu1Code[i];
                            h *= 0x100000001B3ull;
                        }
                        std::fprintf(vu1TraceFile(), "P %016llx %x %x %x\\n", (unsigned long long)h, destAddr, copyBytes, vu1TraceAddr(pos - 4u));
                    }
""", """                    if (vu1SnapFile() || vu1TraceFile())
                    {   // mesmo hash do registro de programas compilados (FNV-1a 64 da memoria de codigo inteira)
                        uint64_t h = 0xCBF29CE484222325ull;
                        for (uint32_t i = 0; i < PS2_VU1_CODE_SIZE; ++i)
                        {
                            h ^= m_vu1Code[i];
                            h *= 0x100000001B3ull;
                        }
                        g_vu1ProgHash = h;
                        if (vu1TraceOn())
                            std::fprintf(vu1TraceFile(), "P %016llx %x %x %x\\n", (unsigned long long)h, destAddr, copyBytes, vu1TraceAddr(pos - 4u));
                    }
""")
rep("""            if (m_vu1MscalCallback)
                m_vu1MscalCallback(startPC, runTop, runItop);
""", """            vu1Snap('M', startPC, runTop, runItop, m_vu1Data);
            if (m_vu1MscalCallback)
                m_vu1MscalCallback(startPC, runTop, runItop);
""")
rep("""            if (m_vu1MscntCallback)
                m_vu1MscntCallback(runTop, runItop);
""", """            vu1Snap('C', 0xFFFFFFFFu, runTop, runItop, m_vu1Data);
            if (m_vu1MscntCallback)
                m_vu1MscntCallback(runTop, runItop);
""")
open(p, "w", encoding="utf-8").write(s)
print("ok snap")
