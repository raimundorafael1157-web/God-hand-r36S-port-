#!/usr/bin/env python3
# Lê os registros 'D' (pacotes DIRECT do VIF1) do snapshot de um field e decodifica as escritas A+D de registradores
# do GS (TEX0_1/2, CLAMP, ALPHA, TEST, TEX1...), na ordem em que aparecem entre os lotes do VU1.
# Uso: direct_an.py <vu1snap.bin> <field> [quantos mostrar]
import collections, struct, sys
REC = 24 + 16384
REG = {0x06: "TEX0_1", 0x07: "TEX0_2", 0x08: "CLAMP_1", 0x09: "CLAMP_2", 0x14: "TEX1_1", 0x15: "TEX1_2",
       0x42: "ALPHA_1", 0x43: "ALPHA_2", 0x47: "TEST_1", 0x48: "TEST_2", 0x4C: "FRAME_1", 0x4E: "ZBUF_1",
       0x3B: "TEXA", 0x3F: "TEXFLUSH", 0x18: "XYOFFSET_1", 0x1A: "PRMODECONT", 0x00: "PRIM", 0x1C: "TEXCLUT",
       0x34: "MIPTBP1_1", 0x36: "MIPTBP2_1", 0x22: "SCANMSK", 0x40: "SCISSOR_1", 0x44: "DIMX", 0x45: "DTHE",
       0x46: "COLCLAMP", 0x49: "PABE", 0x4A: "FBA_1", 0x50: "BITBLTBUF", 0x51: "TRXPOS", 0x52: "TRXREG", 0x53: "TRXDIR"}
d = open(sys.argv[1], "rb").read(); campo = int(sys.argv[2]); mostra = int(sys.argv[3]) if len(sys.argv) > 3 else 30
dentro, ev, cont, regs = False, [], collections.Counter(), collections.Counter()
for i in range(len(d) // REC):
    o = i * REC; tipo = chr(d[o + 2]); pc, top = struct.unpack_from("<II", d, o + 4)
    h = f"{struct.unpack_from('<Q', d, o + 16)[0]:016x}"[:4]
    if tipo == "V":
        dentro = pc == campo; continue
    if not dentro:
        continue
    if tipo in "MC":
        ev.append(f"lote {h}"); cont["lote"] += 1; continue
    if tipo != "D":
        continue
    pk = d[o + 24:o + 24 + top]; q = 0
    while q + 16 <= len(pk):
        lo, hi = struct.unpack_from("<QQ", pk, q); q += 16
        nloop = lo & 0x7FFF; flg = (lo >> 58) & 3; nreg = (lo >> 60) & 0xF or 16
        if flg == 0:                         # PACKED
            regsd = [(hi >> (4 * k)) & 0xF for k in range(nreg)]
            for _ in range(nloop):
                for r in regsd:
                    if q + 16 > len(pk): break
                    v, ad = struct.unpack_from("<QQ", pk, q); q += 16
                    if r == 0xE:             # A+D
                        nome = REG.get(ad & 0xFF, f"r{ad & 0xFF:02x}")
                        regs[nome] += 1
                        ev.append(f"{nome}={v:016x}")
        elif flg == 1:                       # REGLIST
            q += ((nloop * nreg + 1) // 2) * 16
        else:                                # IMAGE
            q += nloop * 16
print(f"field {campo}: {cont['lote']} lotes; registradores escritos por DIRECT: " + ", ".join(f"{k} {v}" for k, v in regs.most_common()))
print(" | ".join(ev[:mostra]))
