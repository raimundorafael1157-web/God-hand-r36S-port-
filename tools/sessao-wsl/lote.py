#!/usr/bin/env python3
# Decodifica lotes do VU1 a partir da captura do VIF1 (PS2X_VU1_TRACE) e de um dump da RAM do mesmo state:
# para o N-ésimo lote de um programa, mostra cada UNPACK (formato, quantidade, destino na memória do VU1) e os
# primeiros elementos já convertidos (V4-32 como float e int, V4-16/V2-16 com e sem sinal, V4-8 como bytes).
# Uso: lote.py <captura> <ramdump> <programa (4 hex)> [qual lote] [elementos por UNPACK]
import struct, sys
FMT = {0xC: ("V4-32", 16, 4, 4), 0xD: ("V4-16", 8, 4, 2), 0xE: ("V4-8", 4, 4, 1), 0x5: ("V2-16", 4, 2, 2),
       0x4: ("V2-32", 8, 2, 4), 0x8: ("V3-32", 12, 3, 4), 0x9: ("V3-16", 6, 3, 2), 0x0: ("S-32", 4, 1, 4)}
cap, ramf, prog = sys.argv[1], sys.argv[2], sys.argv[3]
qual = int(sys.argv[4]) if len(sys.argv) > 4 else 100
mostra = int(sys.argv[5]) if len(sys.argv) > 5 else 4
ram = open(ramf, "rb").read()
atual, lote, n = "?", [], 0
for l in open(cap):
    r = l.split()
    if not r:
        continue
    if r[0] == "P":
        atual = r[1][:4]
    elif r[0] == "U":
        # formato novo: comando e dados em endereços separados (tag REF); o antigo só tinha o do comando
        lote.append((int(r[1], 16), int(r[2], 16), int(r[3], 16), int(r[-1], 16) - 4 if len(r) > 5 else int(r[4], 16)))
    elif r[0] in ("M", "C"):
        if atual == prog and lote:
            n += 1
            if n == qual:
                break
        lote = []
else:
    sys.exit(f"só {n} lotes de {prog}")
print(f"lote {qual} do programa {prog}: {len(lote)} UNPACK")
for op, num, imm, addr in lote:
    nome, tam, comp, larg = FMT.get(op & 0xF, (f"?{op:x}", 0, 0, 0))
    num = num or 256
    usn = "u" if imm & 0x4000 else "s"            # bit 14 do imm: sem sinal
    dest = imm & 0x3FF
    print(f"  {nome:6s} x{num:<3} destino {dest:#05x}{' +TOPS' if imm & 0x8000 else ''} ({'sem' if usn == 'u' else 'com'} sinal)  RAM 0x{addr:07x}")
    if not tam:
        continue
    dados = addr + 4                               # os dados vêm logo depois do comando
    for i in range(min(mostra, num)):
        b = ram[dados + i * tam: dados + (i + 1) * tam]
        if larg == 4:
            fs = struct.unpack(f"<{comp}f", b); iv = struct.unpack(f"<{comp}i", b)
            print(f"      [{i}] float {tuple(round(x, 4) for x in fs)}  int {iv}")
        elif larg == 2:
            fmt = f"<{comp}{'H' if usn == 'u' else 'h'}"
            print(f"      [{i}] {struct.unpack(fmt, b)}")
        else:
            print(f"      [{i}] {tuple(b)}")
