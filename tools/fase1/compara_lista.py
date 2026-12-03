#!/usr/bin/env python3
"""Compara o leitor da lista (PS2X_NATIVO_LISTA) com o rastreio do interpretador do VIF1 (PS2X_VU1_TRACE).

Para cada envio do leitor (linha K), acha no rastreio a mesma primeira linha (mesmo endereco de codigo) e compara as
linhas seguintes: M (programa, endereco do codigo), C (endereco), U (opcode, num, imm, endereco do codigo, dos dados).
Uso: compara_lista.py <lista.txt> <trace.txt> [ultimos N envios, padrao 20]
"""
import sys

def chave(campos):
    t = campos[0]
    if t == 'M' and len(campos) >= 3:
        return ('M', campos[1], campos[-1])       # trace: M startPC top itop addr; lista: M startPC addr
    if t == 'C':
        return ('C', campos[-1])
    if t == 'U' and len(campos) >= 6:
        return ('U', int(campos[1], 16) & 0x7F, campos[2], campos[3], campos[4], campos[5])
    return None

def main():
    lista, trace = sys.argv[1], sys.argv[2]
    ultimos = int(sys.argv[3]) if len(sys.argv) > 3 else 20
    envios, atual = [], None
    for ln in open(lista):
        c = ln.split()
        if not c:
            continue
        if c[0] == 'K':
            atual = []
            envios.append(atual)
        elif atual is not None:
            k = chave(c)
            if k:
                atual.append(k)
    T = [k for k in (chave(ln.split()) for ln in open(trace) if ln.strip()) if k]
    indice = {}
    for i, k in enumerate(T):
        indice.setdefault(k, []).append(i)
    ok = total = 0
    for e in envios[-ultimos - 1:-1]:  # o ultimo envio pode estar incompleto no rastreio
        if not e:
            continue
        total += 1
        melhor = None
        for i in indice.get(e[0], []):
            n = 0
            while n < len(e) and i + n < len(T) and T[i + n] == e[n]:
                n += 1
            if melhor is None or n > melhor[0]:
                melhor = (n, i)
            if n == len(e):
                break
        if melhor and melhor[0] == len(e):
            ok += 1
            print(f'envio com {len(e)} linhas: IGUAL ao rastreio')
        else:
            n, i = melhor if melhor else (0, -1)
            print(f'envio com {len(e)} linhas: igual ate a linha {n}; leitor {e[n] if n < len(e) else "-"} '
                  f'rastreio {T[i + n] if i >= 0 and i + n < len(T) else "-"}')
    print(f'{ok} de {total} envios iguais')

main()
