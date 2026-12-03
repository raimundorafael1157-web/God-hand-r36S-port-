#!/usr/bin/env python3
# Traduz deslocamentos dentro do _DATA.AFS em nomes do GODHAND.FST e resume as extensões de arquivo do disco.
# Uso: afsnomes.py <iso> <tools/snr2 do projeto base> <deslocamento hex no AFS>...
import collections, sys
sys.path.insert(0, sys.argv[2])
from snr2disc import Disc
d = Disc(sys.argv[1])
nomes = {}
for item in d.fst_files():
    # fst_files() devolve (caminho, índice AFS) ou parecido; aceita os dois formatos
    if isinstance(item, (tuple, list)):
        caminho, idx = item[0], item[-1]
    else:
        continue
    nomes[idx] = caminho
print(f"entradas no AFS: {len(d.afs_entries)}, com nome no FST: {len(nomes)}")
ext = collections.Counter()
tam = collections.Counter()
for idx, caminho in nomes.items():
    e = caminho.rsplit(".", 1)[-1].lower() if "." in caminho else "(sem)"
    ext[e] += 1
    tam[e] += d.afs_entries[idx][1]
print("extensões: " + ", ".join(f".{e} {n} ({tam[e] // 1024} KB)" for e, n in ext.most_common(20)))
for h in sys.argv[3:]:
    off = int(h, 16)
    for idx, (o, s) in enumerate(d.afs_entries):
        if o <= off < o + s:
            print(f"AFS +0x{off:x}: entrada {idx} ({s // 1024} KB), +0x{off - o:x} dentro dela, nome: {nomes.get(idx, '?')}")
            break
    else:
        print(f"AFS +0x{off:x}: fora das entradas")
