#!/usr/bin/env python3
# Captura do VIF1, parte 4: o UNPACK fica na tag de DMA (TTE) e os dados vêm do endereço da tag REF. Grava também o
# endereço dos dados: "U opcode num imm endereço-do-comando endereço-dos-dados".
import sys
p = sys.argv[1] + "/runtime/ps2xRuntime/src/lib/ps2_vif1_interpreter.cpp"
s = open(p, encoding="utf-8").read()
old = 'opcode, num, imm, vu1TraceAddr(pos - 4u));'
if s.count(old) != 1:
    sys.exit("trecho do UNPACK não encontrado")
s = s.replace('"U %x %x %x %x\\n", ' + old, '"U %x %x %x %x %x\\n", opcode, num, imm, vu1TraceAddr(pos - 4u), vu1TraceAddr(pos));')
open(p, "w", encoding="utf-8").write(s)
print("ok dados")
