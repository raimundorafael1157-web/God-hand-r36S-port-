#!/usr/bin/env python3
# Resumo de um arquivo PS2X_VU1_SNAP: tipo (M/C), entrada e hash do programa de cada registro.
import collections, struct, sys
REC = 24 + 16384
d = open(sys.argv[1], "rb").read()
c = collections.Counter()
seq = []
for i in range(len(d) // REC):
    o = i * REC
    tipo = chr(d[o + 2]); pc = struct.unpack_from("<I", d, o + 4)[0]; h = struct.unpack_from("<Q", d, o + 16)[0]
    c[(f"{h:016x}", tipo, pc if pc != 0xFFFFFFFF else -1)] += 1
    if i < 40:
        seq.append(f"{h:016x}"[:4] + tipo + (hex(pc) if pc != 0xFFFFFFFF else ""))
for k, v in c.most_common(12):
    print(v, k)
print(" ".join(seq))
