#!/usr/bin/env python3
# Pastas do GODHAND.FST (quantos arquivos e KB) e os 16 primeiros bytes de alguns arquivos de cada pasta (assinatura).
# Uso: afspastas.py <iso> <tools/snr2>
import collections, sys
sys.path.insert(0, sys.argv[2])
from snr2disc import Disc
d = Disc(sys.argv[1])
pastas = collections.defaultdict(list)
for caminho, *_resto in d.fst_files():
    idx = _resto[-1]
    pastas[caminho.rsplit("/", 1)[0] if "/" in caminho else "."].append((caminho, idx))
for p, itens in sorted(pastas.items(), key=lambda kv: -sum(d.afs_entries[i][1] for _, i in kv[1]))[:22]:
    kb = sum(d.afs_entries[i][1] for _, i in itens) // 1024
    amostras = []
    for caminho, idx in itens[:2]:
        b = d.read_afs(idx)[:16]
        txt = "".join(chr(c) if 32 <= c < 127 else "." for c in b)
        amostras.append(f"{caminho.rsplit('/', 1)[-1]}=[{b[:8].hex()} {txt}]")
    print(f"{p:16s} {len(itens):>4} arq {kb:>7} KB  " + "  ".join(amostras))
