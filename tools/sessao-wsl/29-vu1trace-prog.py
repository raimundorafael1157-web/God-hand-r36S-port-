#!/usr/bin/env python3
# Captura do VIF1 (PS2X_VU1_TRACE), parte 3: grava também o MSCNT ("C top itop endereço") e cada carga de
# microprograma do VU1 ("P hash destino bytes endereço"), com o mesmo hash FNV-1a 64 da memória de código inteira que o
# runtime usa para achar o programa compilado (os nomes 4dfe, 2cfd... são o começo desse hash).
import sys
p = sys.argv[1] + "/runtime/ps2xRuntime/src/lib/ps2_vif1_interpreter.cpp"
s = open(p, encoding="utf-8").read()
def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"esperava 1 ocorrência, achou {n}: {old[:70]!r}")
    s = s.replace(old, new)
rep("""            if (m_vu1MscntCallback)
                m_vu1MscntCallback(runTop, runItop);
""", """            if (vu1TraceOn())
                std::fprintf(vu1TraceFile(), "C %x %x %x\\n", runTop, runItop, vu1TraceAddr(pos - 4u));
            if (m_vu1MscntCallback)
                m_vu1MscntCallback(runTop, runItop);
""")
rep("""                    std::memcpy(m_vu1Code + destAddr, data + pos, copyBytes);
                    markVU1CodeModified();
""", """                    std::memcpy(m_vu1Code + destAddr, data + pos, copyBytes);
                    markVU1CodeModified();
                    if (vu1TraceOn())
                    {   // mesmo hash do registro de programas compilados (FNV-1a 64 da memoria de codigo inteira)
                        uint64_t h = 0xCBF29CE484222325ull;
                        for (uint32_t i = 0; i < PS2_VU1_CODE_SIZE; ++i)
                        {
                            h ^= m_vu1Code[i];
                            h *= 0x100000001B3ull;
                        }
                        std::fprintf(vu1TraceFile(), "P %016llx %x %x %x\\n", (unsigned long long)h, destAddr, copyBytes, vu1TraceAddr(pos - 4u));
                    }
""")
open(p, "w", encoding="utf-8").write(s)
print("ok prog")
