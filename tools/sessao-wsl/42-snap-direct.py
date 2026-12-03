#!/usr/bin/env python3
# Snapshot do VU1: grava também cada pacote DIRECT/DIRECTHL do VIF1 (PATH2, na mesma ordem dos lotes) como registro
# 'D' (top = bytes do pacote; os dados ocupam o início da área de 16 KB). Serve para achar TEX0/CLAMP/ALPHA de cada lote.
import sys
p = sys.argv[1] + "/runtime/ps2xRuntime/src/lib/ps2_vif1_interpreter.cpp"
s = open(p, encoding="utf-8").read()
def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"esperava 1 ocorrência, achou {n}: {old[:70]!r}")
    s = s.replace(old, new)
rep("""} // namespace

// chamado pelo agendador a cada vblank""", """void vu1SnapDirect(const uint8_t *packet, uint32_t bytes)
{
    if (!vu1SnapFile())
        return;
    std::lock_guard<std::mutex> lock(g_snapMutex);
    uint64_t from = 0u, to = 0u;
    if (!vu1SnapFieldsSet(from, to) || g_snapTick < from || g_snapTick > to)
        return;
    std::vector<uint8_t> buf(PS2_VU1_DATA_SIZE, 0u);
    std::memcpy(buf.data(), packet, std::min<uint32_t>(bytes, PS2_VU1_DATA_SIZE));
    vu1SnapWrite('D', 0u, bytes, 0u, g_vu1ProgHash, buf.data());
}
} // namespace

// chamado pelo agendador a cada vblank""")
rep("""            if (qwCount > 0)
            {
                const bool directHl = (opcode == VIF_DIRECTHL);""", """            if (qwCount > 0)
            {
                vu1SnapDirect(data + pos, qwCount * 16u); // R2 fase 1 (diagnostico): registradores do GS por lote
                const bool directHl = (opcode == VIF_DIRECTHL);""")
open(p, "w", encoding="utf-8").write(s)
print("ok direct")
