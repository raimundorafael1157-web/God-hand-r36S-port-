#!/usr/bin/env python3
# Snapshot do VU1 por faixa de fields: PS2X_VU1_SNAP_FIELDS=<de>,<até> (vsync tick do agendador, o mesmo número do
# PS2X_GS_FIELD_DUMP). A cada vblank dentro da faixa grava um registro de marca ('V', startPC = tick). As escritas
# ficam sob uma trava (o VIF pode rodar em outra thread).
import sys
root = sys.argv[1] + "/runtime/ps2xRuntime/src/lib/"
def edit(nome, pares):
    p = root + nome
    s = open(p, encoding="utf-8").read()
    for old, new in pares:
        n = s.count(old)
        if n != 1:
            sys.exit(f"{nome}: esperava 1 ocorrência, achou {n}: {old[:70]!r}")
        s = s.replace(old, new)
    open(p, "w", encoding="utf-8").write(s)
    print("ok", nome)

edit("ps2_vif1_interpreter.cpp", [
("""void vu1Snap(char kind, uint32_t startPC, uint32_t top, uint32_t itop, const uint8_t *vuData)
{
    FILE *f = vu1SnapFile();
    if (!f || !vuData)
        return;
    static const auto start = std::chrono::steady_clock::now();""",
"""std::mutex g_snapMutex;
uint64_t g_snapTick = 0u;
bool vu1SnapFieldsSet(uint64_t &from, uint64_t &to)
{
    static uint64_t a = 0u, b = 0u;
    static const bool set = [] {
        const char *v = std::getenv("PS2X_VU1_SNAP_FIELDS");
        unsigned long long x = 0u, y = 0u;
        if (v && std::sscanf(v, "%llu,%llu", &x, &y) == 2) { a = x; b = y; return true; }
        return false;
    }();
    from = a; to = b;
    return set;
}
void vu1SnapWrite(char kind, uint32_t startPC, uint32_t top, uint32_t itop, uint64_t hash, const uint8_t *vuData)
{
    FILE *f = vu1SnapFile();
    const uint8_t head[4] = {'V', 'S', static_cast<uint8_t>(kind), 0u};
    std::fwrite(head, 1, 4, f);
    std::fwrite(&startPC, 4, 1, f);
    std::fwrite(&top, 4, 1, f);
    std::fwrite(&itop, 4, 1, f);
    std::fwrite(&hash, 8, 1, f);
    static const std::vector<uint8_t> zeros(PS2_VU1_DATA_SIZE, 0u);
    std::fwrite(vuData ? vuData : zeros.data(), 1, PS2_VU1_DATA_SIZE, f);
}
void vu1Snap(char kind, uint32_t startPC, uint32_t top, uint32_t itop, const uint8_t *vuData)
{
    FILE *f = vu1SnapFile();
    if (!f || !vuData)
        return;
    std::lock_guard<std::mutex> lock(g_snapMutex);
    uint64_t from = 0u, to = 0u;
    if (vu1SnapFieldsSet(from, to))
    {
        if (g_snapTick >= from && g_snapTick <= to)
            vu1SnapWrite(kind, startPC, top, itop, g_vu1ProgHash, vuData);
        return;
    }
    static const auto start = std::chrono::steady_clock::now();"""),
("""    const uint8_t head[4] = {'V', 'S', static_cast<uint8_t>(kind), 0u};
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
""",
"""    vu1SnapWrite(kind, startPC, top, itop, g_vu1ProgHash, vuData);
    if (++recs == maxRec)
        std::fflush(f);
}
} // namespace

// chamado pelo agendador a cada vblank (EeScheduler, junto do PS2X_GS_FIELD_DUMP): marca o fim do field
void ps2xVu1SnapVblank(uint64_t tick)
{
    if (!vu1SnapFile())
        return;
    std::lock_guard<std::mutex> lock(g_snapMutex);
    g_snapTick = tick;
    uint64_t from = 0u, to = 0u;
    if (vu1SnapFieldsSet(from, to) && tick >= from && tick <= to + 1u)
    {
        vu1SnapWrite('V', static_cast<uint32_t>(tick), 0u, 0u, 0u, nullptr);
        if (tick == to + 1u)
            std::fflush(vu1SnapFile());
    }
}
"""),
])
edit("Kernel/EeScheduler.cpp", [
("""        {   // R1 (measurement): PS2X_GS_FIELD_DUMP=<from>,<to>,<dir> latches the displayed image at this vblank on the""",
"""        ps2xVu1SnapVblank(m_vsyncTick); // R2 fase 1 (diagnostico): marca de field no PS2X_VU1_SNAP
        {   // R1 (measurement): PS2X_GS_FIELD_DUMP=<from>,<to>,<dir> latches the displayed image at this vblank on the"""),
])
p = root + "Kernel/EeScheduler.cpp"
s = open(p, encoding="utf-8").read()
i = s.find("\n", s.rfind("#include", 0, 5000)) + 1
s = s[:i] + "void ps2xVu1SnapVblank(uint64_t tick); // R2 fase 1 (ps2_vif1_interpreter.cpp)\n" + s[i:]
open(p, "w", encoding="utf-8").write(s)
p = root + "ps2_vif1_interpreter.cpp"
s = open(p, encoding="utf-8").read()
if "#include <mutex>" not in s[:400]:
    s = "#include <mutex>\n#include <vector>\n" + s
open(p, "w", encoding="utf-8").write(s)
print("ok declaracoes")
