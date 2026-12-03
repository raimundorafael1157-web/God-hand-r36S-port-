#!/usr/bin/env python3
# Complemento da captura do VIF1 (PS2X_VU1_TRACE): a cadeia de DMA do VIF1 é copiada para um buffer antes de ir ao
# VIF; aqui guardamos, para cada trecho copiado, o endereço de origem na RAM, e o interpretador usa isso para gravar o
# endereço original de cada MSCAL/UNPACK. Só age com a captura ligada.
import sys
root = sys.argv[1] + "/runtime/ps2xRuntime/src/lib/"

def edit(name, pairs):
    p = root + name
    s = open(p, encoding="utf-8").read()
    for old, new in pairs:
        n = s.count(old)
        if n != 1:
            sys.exit(f"{name}: esperava 1 ocorrência, achou {n}: {old[:70]!r}")
        s = s.replace(old, new)
    open(p, "w", encoding="utf-8").write(s)
    print("ok", name)

segs_api = r'''
// R2 fase 1: mapa "buffer da cadeia do VIF1 -> trechos (posição no buffer, endereço na RAM)", so com a captura ligada.
#include <mutex>
#include <unordered_map>
#include <utility>
#include <vector>
namespace
{
std::mutex g_segMutex;
std::unordered_map<const uint8_t *, std::vector<std::pair<uint32_t, uint32_t>>> g_segMap;
thread_local std::vector<std::pair<uint32_t, uint32_t>> t_segs;
thread_local std::vector<std::pair<uint32_t, uint32_t>> t_active;
}
bool ps2xVu1TraceEnabled() { return vu1TraceFile() != nullptr; }
void ps2xVu1TraceSeg(uint32_t bufPos, uint32_t srcAddr)
{
    if (ps2xVu1TraceEnabled())
        t_segs.emplace_back(bufPos, srcAddr);
}
void ps2xVu1TraceDrop() { t_segs.clear(); }
void ps2xVu1TraceCommit(const uint8_t *buf)
{
    if (!ps2xVu1TraceEnabled() || t_segs.empty())
        return;
    std::lock_guard<std::mutex> lock(g_segMutex);
    if (g_segMap.size() > 4096u)
        g_segMap.clear();
    g_segMap[buf] = std::move(t_segs);
    t_segs.clear();
}
static void vu1TraceTake(const uint8_t *buf)
{
    t_active.clear();
    if (!ps2xVu1TraceEnabled())
        return;
    std::lock_guard<std::mutex> lock(g_segMutex);
    auto it = g_segMap.find(buf);
    if (it != g_segMap.end())
    {
        t_active = std::move(it->second);
        g_segMap.erase(it);
    }
}
static uint32_t vu1TraceAddr(uint32_t pos)
{
    if (g_vifTraceValid)
        return g_vifTraceSrc + pos;
    uint32_t best = 0u;
    for (const auto &sg : t_active)
    {
        if (sg.first > pos)
            break;
        best = sg.second + (pos - sg.first);
    }
    return best;
}

void PS2Memory::processVIF1Data(uint32_t srcPhys, uint32_t sizeBytes)
'''

edit("ps2_vif1_interpreter.cpp", [
    ("\nvoid PS2Memory::processVIF1Data(uint32_t srcPhys, uint32_t sizeBytes)\n", segs_api),
    ("    const ps2x_prof::Scope profScope(ps2x_prof::Vif);\n    if (sizeBytes == 0u)\n        return;\n\n    uint32_t pos = 0;\n",
     "    const ps2x_prof::Scope profScope(ps2x_prof::Vif);\n    if (sizeBytes == 0u)\n        return;\n    if (!g_vifTraceValid)\n        vu1TraceTake(data);\n\n    uint32_t pos = 0;\n"),
    ('runTop, runItop, g_vifTraceValid ? g_vifTraceSrc + pos - 4u : 0u);', 'runTop, runItop, vu1TraceAddr(pos - 4u));'),
    ('opcode, num, imm, g_vifTraceValid ? g_vifTraceSrc + pos - 4u : 0u);', 'opcode, num, imm, vu1TraceAddr(pos - 4u));'),
])

edit("ps2_memory.cpp", [
    ("                    auto appendData = [&](uint32_t srcAddr, uint32_t qwCount)\n                    {\n",
     "                    auto appendData = [&](uint32_t srcAddr, uint32_t qwCount)\n                    {\n"
     "                        ps2xVu1TraceSeg(static_cast<uint32_t>(chainBuf.size()), srcAddr); // R2 fase 1 (captura)\n"),
    ("                        chainBuf.insert(chainBuf.end(), localBase + tagPhys + 8u, localBase + tagPhys + 16u);\n",
     "                        ps2xVu1TraceSeg(static_cast<uint32_t>(chainBuf.size()), localTagAddr + 8u); // R2 fase 1 (captura)\n"
     "                        chainBuf.insert(chainBuf.end(), localBase + tagPhys + 8u, localBase + tagPhys + 16u);\n"),
    ("                    int tagsProcessed = 0;\n", "                    ps2xVu1TraceDrop(); // R2 fase 1 (captura)\n                    int tagsProcessed = 0;\n"),
    ("                        pt.chainData = std::move(chainBuf);\n",
     "                        pt.chainData = std::move(chainBuf);\n"
     "                        if (channelBase == 0x10009000u) // R2 fase 1 (captura): trechos da cadeia do VIF1\n"
     "                            ps2xVu1TraceCommit(pt.chainData.data());\n"
     "                        else\n"
     "                            ps2xVu1TraceDrop();\n"),
])

# declarações no ps2_memory.cpp
p = root + "ps2_memory.cpp"
s = open(p, encoding="utf-8").read()
decl = ("// R2 fase 1 (captura do VIF1, ps2_vif1_interpreter.cpp)\n"
        "void ps2xVu1TraceSeg(uint32_t bufPos, uint32_t srcAddr);\nvoid ps2xVu1TraceDrop();\nvoid ps2xVu1TraceCommit(const uint8_t *buf);\n")
i = s.find("\n", s.rfind("#include", 0, 4000)) + 1
s = s[:i] + decl + s[i:]
open(p, "w", encoding="utf-8").write(s)
print("ok declaracoes")
