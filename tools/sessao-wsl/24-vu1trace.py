#!/usr/bin/env python3
# Fase 1 do renderizador nativo (diagnóstico, desligado por padrão): PS2X_VU1_TRACE=<arquivo> grava cada MSCAL/MSCALF/
# MSCNT e cada UNPACK do VIF1 com o endereço de origem na RAM (quando o VIF lê direto da RAM), para mapear de onde vêm
# as malhas de cada programa do VU1. PS2X_VU1_TRACE_AFTER_S (padrão 20) e PS2X_VU1_TRACE_MAX (padrão 200000 linhas).
import sys
p = sys.argv[1] + "/runtime/ps2xRuntime/src/lib/ps2_vif1_interpreter.cpp"
s = open(p, encoding="utf-8").read()

def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"esperava 1 ocorrência, achou {n}: {old[:70]!r}")
    s = s.replace(old, new)

trace = r'''
// R2 fase 1 (diagnostico): PS2X_VU1_TRACE=<arquivo> grava MSCAL/MSCNT e UNPACK do VIF1 com o endereco de origem.
namespace
{
uint32_t g_vifTraceSrc = 0u;
bool g_vifTraceValid = false;
FILE *vu1TraceFile()
{
    static FILE *f = []() -> FILE * {
        const char *path = std::getenv("PS2X_VU1_TRACE");
        return (path && *path) ? std::fopen(path, "w") : nullptr;
    }();
    return f;
}
bool vu1TraceOn()
{
    FILE *f = vu1TraceFile();
    if (!f)
        return false;
    static const auto start = std::chrono::steady_clock::now();
    static const double after = [] { const char *v = std::getenv("PS2X_VU1_TRACE_AFTER_S"); return v ? std::atof(v) : 20.0; }();
    static const long maxLines = [] { const char *v = std::getenv("PS2X_VU1_TRACE_MAX"); return v ? std::atol(v) : 200000L; }();
    static long lines = 0;
    if (std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count() < after)
        return false;
    if (lines >= maxLines)
    {
        if (lines == maxLines)
        {
            std::fflush(f);
            ++lines;
        }
        return false;
    }
    ++lines;
    return true;
}
} // namespace

void PS2Memory::processVIF1Data(uint32_t srcPhys, uint32_t sizeBytes)
'''
rep("\nvoid PS2Memory::processVIF1Data(uint32_t srcPhys, uint32_t sizeBytes)\n", trace)
rep("    processVIF1Data(m_rdram + srcPhys, sizeBytes);\n}\n",
    "    g_vifTraceSrc = srcPhys;\n    g_vifTraceValid = true;\n    processVIF1Data(m_rdram + srcPhys, sizeBytes);\n    g_vifTraceValid = false;\n}\n")

# MSCAL/MSCALF
rep("""            if (m_vu1MscalCallback)
                m_vu1MscalCallback(startPC, runTop, runItop);
            continue;
        }
        else if (opcode == VIF_MSCNT)""",
"""            if (vu1TraceOn())
                std::fprintf(vu1TraceFile(), "M %x %x %x %x\\n", startPC, runTop, runItop, g_vifTraceValid ? g_vifTraceSrc + pos - 4u : 0u);
            if (m_vu1MscalCallback)
                m_vu1MscalCallback(startPC, runTop, runItop);
            continue;
        }
        else if (opcode == VIF_MSCNT)""")

# UNPACK
rep("        else if ((opcode & 0x60) == 0x60)\n        {\n",
    "        else if ((opcode & 0x60) == 0x60)\n        {\n"
    "            if (vu1TraceOn())\n"
    "                std::fprintf(vu1TraceFile(), \"U %x %x %x %x\\n\", opcode, num, imm, g_vifTraceValid ? g_vifTraceSrc + pos - 4u : 0u);\n")

if "#include <chrono>" not in s:
    s = "#include <chrono>\n#include <cstdio>\n#include <cstdlib>\n" + s
open(p, "w", encoding="utf-8").write(s)
print("ok vu1trace")
