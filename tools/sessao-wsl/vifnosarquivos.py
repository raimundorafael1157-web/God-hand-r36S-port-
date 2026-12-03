#!/usr/bin/env python3
# Os modelos ficam no disco do jeito que vão para o VU1, ou comprimidos? Conta palavras com cara de comando de VIF
# (UNPACK V4-8/V4-16/V4-32/V2-16 com num > 0, STCYCL, MSCNT) e a entropia em: regiões da RAM e arquivos do AFS.
# Uso: vifnosarquivos.py <ramdump> <iso> <tools/snr2> <região hex-hex>... -- <caminho no FST>...
import collections, math, struct, sys
sys.path.insert(0, sys.argv[3])
from snr2disc import Disc
args = sys.argv[4:]
sep = args.index("--")
regs, arquivos = args[:sep], args[sep + 1:]
ram = open(sys.argv[1], "rb").read()
d = Disc(sys.argv[2])
nomes = {c: r[-1] for c, *r in d.fst_files()}
def medir(b):
    n = len(b) // 4
    vif = 0
    for (w,) in struct.iter_unpack("<I", b[: n * 4]):
        op = (w >> 24) & 0x7F
        num = (w >> 16) & 0xFF
        if op in (0x6C, 0x6D, 0x6E, 0x65) and 0 < num <= 64:
            vif += 1
        elif op == 0x01 and (w & 0xFFFF) in (0x0404, 0x0101, 0x0202):
            vif += 1
        elif w == 0x17000000:
            vif += 1
    cont = collections.Counter(b)
    ent = -sum(c / len(b) * math.log2(c / len(b)) for c in cont.values()) if b else 0
    return vif, vif * 1000 / max(n, 1), ent
print(f"{'origem':28s} {'KB':>7} {'cmds VIF':>9} {'por mil palavras':>16} {'entropia (bits/byte)':>20}")
for r in regs:
    a, z = (int(x, 16) for x in r.split("-"))
    v, pm, e = medir(ram[a:z])
    print(f"{'RAM ' + r:28s} {(z - a) // 1024:>7} {v:>9} {pm:>16.1f} {e:>20.2f}")
for c in arquivos:
    if c not in nomes:
        print(f"{c}: não está no FST"); continue
    b = d.read_afs(nomes[c])
    v, pm, e = medir(b)
    print(f"{c:28s} {len(b) // 1024:>7} {v:>9} {pm:>16.1f} {e:>20.2f}")
