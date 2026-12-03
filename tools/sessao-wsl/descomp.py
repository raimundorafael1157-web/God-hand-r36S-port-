#!/usr/bin/env python3
# Candidatas a descompressor no código gerado: muitas leituras/escritas de byte (lbu/sb) e operações de bit
# (srl/sll/andi/or), poucas chamadas, desvio para trás (laço). Mostra as 25 com maior pontuação e quem as chama.
import os, re, sys, collections
gen = sys.argv[1]
ins = re.compile(r"//\s*0x[0-9a-f]+:\s*0x[0-9a-f]+\s+(\w+)")
jal = re.compile(r"\bjal\s+func_([0-9A-Fa-f]+)")
info, chamadores = {}, collections.defaultdict(set)
for f in os.listdir(gen):
    m = re.match(r"(.+)_0x([0-9a-fA-F]+)\.cpp$", f)
    if not m:
        continue
    a = int(m.group(2), 16)
    txt = open(os.path.join(gen, f), encoding="utf-8", errors="replace").read()
    c = collections.Counter(ins.findall(txt))
    n = sum(c.values())
    for cal in set(jal.findall(txt)):
        chamadores[int(cal, 16)].add(m.group(1))
    if n < 25:
        continue
    byte = c["lbu"] + c["lb"] + c["sb"]
    bits = c["srl"] + c["sll"] + c["andi"] + c["or"] + c["srlv"] + c["sllv"]
    calls = c["jal"] + c["jalr"]
    score = (byte * 2 + bits) / n - calls * 0.05
    info[a] = (score, n, byte, bits, calls, m.group(1))
top = sorted(info.items(), key=lambda kv: -kv[1][0])[:25]
print(f"{'função':42s} {'instr':>6} {'byte':>5} {'bits':>5} {'jal':>4} pontuação  chamada por")
for a, (s, n, b, bi, ca, nome) in top:
    quem = ", ".join(sorted(chamadores.get(a, []))[:4])
    print(f"{nome[:40]:42s} {n:>6} {b:>5} {bi:>5} {ca:>4} {s:9.2f}  {quem}")
