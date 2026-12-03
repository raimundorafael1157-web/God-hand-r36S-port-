#!/usr/bin/env python3
# Analisa a captura do VIF1 (PS2X_VU1_TRACE): de quais regiões da RAM vêm os UNPACK de cada programa do VU1.
# Linhas (hex): "M startPC top itop addr" (MSCAL), "C top itop addr" (MSCNT), "U opcode num imm addr" (UNPACK),
# "P hash destino bytes addr" (carga de microprograma).
import sys, collections
FMT = {0x0: "S-32", 0x1: "S-16", 0x2: "S-8", 0x4: "V2-32", 0x5: "V2-16", 0x6: "V2-8", 0x8: "V3-32", 0x9: "V3-16",
       0xA: "V3-8", 0xC: "V4-32", 0xD: "V4-16", 0xE: "V4-8", 0xF: "V4-5"}
recs = [l.split() for l in open(sys.argv[1]) if l.strip()]
addrs = sorted({int(r[-1], 16) for r in recs if r[-1] != "0"})
regioes, ini, ant = [], addrs[0], addrs[0]
for a in addrs[1:]:
    if a - ant > 0x10000:
        regioes.append((ini, ant)); ini = a
    ant = a
regioes.append((ini, ant))
def reg(a):
    for i, (x, y) in enumerate(regioes):
        if x <= a <= y:
            return i
    return -1
prog = "?"
pc = None
lote = collections.Counter()                       # vetores do lote atual por região
execs = collections.Counter()                      # (programa, entrada) -> execuções
vet = collections.defaultdict(collections.Counter) # (programa, entrada) -> região -> vetores
fmtp = collections.defaultdict(collections.Counter)
cargas = collections.Counter()
fmt_lote = collections.Counter()
for r in recs:
    t = r[0]
    if t == "P":
        prog = r[1][:4]; cargas[prog] += 1
    elif t == "U":
        op, num = int(r[1], 16), int(r[2], 16)
        g = reg(int(r[-1], 16)); n = num or 256
        lote[g] += n
        fmt_lote[FMT.get(op & 0xF, "?")] += 1
    elif t in ("M", "C"):
        if t == "M":
            pc = int(r[1], 16)
        k = (prog, pc)
        execs[k] += 1
        for g, n in lote.items():
            vet[k][g] += n
        for f, n in fmt_lote.items():
            fmtp[k][f] += n
        lote.clear(); fmt_lote.clear()
print(f"registros: {len(recs)}; cargas de microprograma: " + ", ".join(f"{p} {n}" for p, n in cargas.most_common()))
print(f"regiões: " + "; ".join(f"R{i} 0x{x:07x}-0x{y:07x}" for i, (x, y) in enumerate(regioes)))
print("\nprograma:entrada  execuções  vetores por região (maiores)  |  formatos de UNPACK")
for (p, e), n in execs.most_common(14):
    rs = ", ".join(f"R{g} {c}" for g, c in vet[(p, e)].most_common(3))
    fs = ", ".join(f"{f} {c}" for f, c in fmtp[(p, e)].most_common(4))
    print(f"  {p}:{e if e is None else hex(e)[2:]:<6} {n:>7}   {rs}  |  {fs}")
