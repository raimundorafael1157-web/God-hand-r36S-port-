#!/usr/bin/env python3
# Procura no código gerado funções que montam comandos do VIF (para o VU1): constantes "lui" com o comando no byte alto
# (MSCAL 0x14, MSCALF 0x15, MSCNT 0x17, FLUSH 0x11/0x13, DIRECT 0x50/0x51, UNPACK 0x60-0x7F, STCYCL 0x01, ITOP 0x04,
# BASE 0x03, OFFSET 0x02, STMASK 0x20, STROW 0x30). Conta por função e lista as que mais têm.
import os, re, sys, collections
gen = sys.argv[1]
NOMES = {0x14: "MSCAL", 0x15: "MSCALF", 0x17: "MSCNT", 0x11: "FLUSH", 0x13: "FLUSHA", 0x50: "DIRECT", 0x51: "DIRECTHL",
         0x01: "STCYCL", 0x04: "ITOP", 0x03: "BASE", 0x02: "OFFSET", 0x20: "STMASK", 0x30: "STROW", 0x10: "FLUSHE"}
# lui rX, 0xCCxx  -> comando CC no byte alto (o gerado deixa o texto MIPS em comentário: "lui  $t0, 0x1400")
lui = re.compile(r"\blui\s+\$?\w+\s*,\s*0x([0-9a-fA-F]{1,4})\b")
por_func = {}
for f in os.listdir(gen):
    m = re.match(r"(.+)_0x([0-9a-fA-F]+)\.cpp$", f)
    if not m:
        continue
    txt = open(os.path.join(gen, f), encoding="utf-8", errors="replace").read()
    c = collections.Counter()
    for v in lui.findall(txt):
        val = int(v, 16)
        if val & 0xFF:          # comando VIF: o lui carrega 0xCC00 (byte baixo zero)
            continue
        cmd = val >> 8
        if cmd in NOMES:
            c[NOMES[cmd]] += 1
        elif 0x60 <= cmd <= 0x7F:
            c["UNPACK"] += 1
    if c.get("MSCAL") or c.get("MSCALF") or c.get("MSCNT") or c.get("UNPACK", 0) >= 2:
        por_func[f"{m.group(1)} 0x{int(m.group(2),16):06x}"] = c
ordem = sorted(por_func.items(), key=lambda kv: -(kv[1].get("MSCAL", 0) * 10 + kv[1].get("UNPACK", 0) + kv[1].get("MSCNT", 0) * 10))
print(f"funções com comandos de VIF: {len(por_func)}")
for nome, c in ordem[:40]:
    print(f"{nome:60s} " + " ".join(f"{k}={v}" for k, v in sorted(c.items())))
