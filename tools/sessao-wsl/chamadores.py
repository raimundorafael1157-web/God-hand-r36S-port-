#!/usr/bin/env python3
# Cadeia de chamadores (para cima) de uma função no código gerado, até N níveis.
# Uso: chamadores.py <generated> <endereço hex> [níveis]
import os, re, sys, collections
gen, alvo, niveis = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3]) if len(sys.argv) > 3 else 4
jal = re.compile(r"\bjal\s+func_([0-9A-Fa-f]+)")
nome, chamadores = {}, collections.defaultdict(set)
for f in os.listdir(gen):
    m = re.match(r"(.+)_0x([0-9a-fA-F]+)\.cpp$", f)
    if not m:
        continue
    a = int(m.group(2), 16); nome[a] = m.group(1)
    for c in set(jal.findall(open(os.path.join(gen, f), encoding="utf-8", errors="replace").read())):
        chamadores[int(c, 16)].add(a)
vistos = set()
def sobe(a, n, pre):
    print(f"{pre}{nome.get(a, '?')} 0x{a:06x}")
    if n >= niveis or a in vistos:
        return
    vistos.add(a)
    for c in sorted(chamadores.get(a, [])):
        sobe(c, n + 1, pre + "  <- ")
sobe(alvo, 0, "")
