#!/usr/bin/env python3
"""Compara a memoria do VU1 montada pelo leitor da lista (PS2X_NATIVO_SNAP) com a do VIF do runtime (PS2X_VU1_SNAP),
antes de cada execucao, so nos qwords que o leitor escreveu desde a execucao anterior (mascara "fresco").
Uso: compara_vumem.py <walker.bin> <vif.bin>
"""
import sys

def le(path, extra):
    recs = []
    d = open(path, 'rb').read()
    tam = 24 + 16384 + extra
    p = 0
    while p + tam <= len(d):
        tipo = chr(d[p + 2])
        recs.append((tipo, int.from_bytes(d[p+4:p+8], 'little'), int.from_bytes(d[p+8:p+12], 'little'),
                     d[p+24:p+24+16384], d[p+24+16384:p+tam] if extra else None))
        p += tam
    return recs

W = le(sys.argv[1], 1024)
V = [r for r in le(sys.argv[2], 0) if r[0] in 'MC']

def igual(w, v):
    if w[0] != v[0] or (w[0] == 'M' and w[1] != v[1]) or w[2] != v[2]:
        return False, 'programa/TOP'
    for q in range(1024):
        if w[4][q] and w[3][q*16:q*16+16] != v[3][q*16:q*16+16]:
            return False, f'qword {q}'
    return True, ''

inicio = None
for j in range(len(V)):
    if igual(W[0], V[j])[0] and all(igual(W[k], V[j+k])[0] for k in range(1, min(20, len(W))) if j + k < len(V)):
        inicio = j
        break
if inicio is None:
    print('sem alinhamento: a 1a execucao do leitor nao aparece no VIF')
    sys.exit(1)
ok = 0
qw = 0
erros = []
for k, w in enumerate(W):
    if inicio + k >= len(V):
        break
    r, motivo = igual(w, V[inicio + k])
    qw += sum(w[4])
    if r:
        ok += 1
    elif len(erros) < 5:
        erros.append((k, motivo))
print(f'execucoes do leitor: {len(W)}; alinhado no registro {inicio} do VIF; iguais {ok} de {min(len(W), len(V)-inicio)}; '
      f'qwords conferidos {qw}')
for e in erros:
    print('diferente:', e)
