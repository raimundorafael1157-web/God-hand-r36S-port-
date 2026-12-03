#!/usr/bin/env python3
# De qual arquivo do disco vem cada região da RAM? Pega amostras de 48 bytes de cada região (num dump da RAM do EE),
# procura na ISO e traduz o setor achado para o arquivo pela tabela do isoinfo (-l).
# Uso: origem.py <ramdump.bin> <iso> <isoinfo -l (texto)> <regiões "R3:1628d0c-16fb77c" ...>
import mmap, re, sys, collections
ram = open(sys.argv[1], "rb").read()
iso_f = open(sys.argv[2], "rb"); iso = mmap.mmap(iso_f.fileno(), 0, access=mmap.ACCESS_READ)
# tabela de extensões: linhas do isoinfo -l com "[ LBA  ...]" ... tamanho ... nome
ext, cur_dir = [], ""
for l in open(sys.argv[3], encoding="latin-1"):
    m = re.match(r"Directory listing of (.*)", l)
    if m:
        cur_dir = m.group(1).strip(); continue
    m = re.search(r"\s(\d+)\s+\w{3}\s+\d+\s+\d{4}\s+\[\s*(\d+)\s+\d+\]\s+(.+?)\s*$", l)
    if m:
        size, lba, name = int(m.group(1)), int(m.group(2)), m.group(3)
        if not name.startswith("."):
            ext.append((lba * 2048, lba * 2048 + size, cur_dir + name))
def arquivo(off):
    for a, b, n in ext:
        if a <= off < b:
            return n, off - a
    return None, None
for spec in sys.argv[4:]:
    nome, faixa = spec.split(":")
    ini, fim = (int(x, 16) for x in faixa.split("-"))
    achados, tent = collections.Counter(), 0
    exemplo = {}
    for a in range(ini, fim, max(16, (fim - ini) // 64)):
        a &= ~15
        amostra = ram[a:a + 48]
        if len(set(amostra)) < 8:      # zeros ou padrão repetido: não serve
            continue
        tent += 1
        off = iso.find(amostra)
        if off < 0:
            achados["(não achado)"] += 1
            continue
        n, rel = arquivo(off)
        achados[n or f"setor {off // 2048}"] += 1
        exemplo.setdefault(n, (a, rel))
    print(f"{nome} 0x{ini:07x}-0x{fim:07x}: {tent} amostras")
    for n, c in achados.most_common(6):
        ex = exemplo.get(n)
        extra = f" (ex.: RAM 0x{ex[0]:07x} = arquivo +0x{ex[1]:x})" if ex and ex[1] is not None else ""
        print(f"   {c:>3}  {n}{extra}")
