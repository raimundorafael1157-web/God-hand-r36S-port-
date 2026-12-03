#!/usr/bin/env python3
# Grafo de chamadas a partir do código gerado: cada arquivo generated/<nome>_0x<end>.cpp tem comentários "jal func_X".
# Uso: callgraph.py <pasta generated> <endereço raiz em hex> [profundidade]
# Mostra a árvore de chamadas (por endereço, com o nome do arquivo quando houver) e quantas linhas cada função tem.
import os, re, sys
gen, root, depth = sys.argv[1], int(sys.argv[2], 16), int(sys.argv[3]) if len(sys.argv) > 3 else 3
byaddr = {}
for f in os.listdir(gen):
    m = re.match(r"(.+)_0x([0-9a-fA-F]+)\.cpp$", f)
    if m:
        byaddr[int(m.group(2), 16)] = (m.group(1), f)
jal = re.compile(r"\bjal\s+func_([0-9A-Fa-f]+)")
cache = {}
def callees(a):
    if a in cache:
        return cache[a]
    out, lines = [], 0
    if a in byaddr:
        txt = open(os.path.join(gen, byaddr[a][1]), encoding="utf-8", errors="replace").read()
        lines = txt.count("\n")
        seen = set()
        for m in jal.finditer(txt):
            c = int(m.group(1), 16)
            if c not in seen:
                seen.add(c); out.append(c)
    cache[a] = (out, lines)
    return cache[a]
printed = set()
def walk(a, d, pre):
    name = byaddr.get(a, ("?", ""))[0]
    cs, lines = callees(a)
    again = a in printed
    print(f"{pre}{name} 0x{a:06x} ({lines} linhas, {len(cs)} chamadas){' [repetida]' if again else ''}")
    if again or d >= depth:
        return
    printed.add(a)
    for c in cs:
        walk(c, d + 1, pre + "  ")
walk(root, 0, "")
