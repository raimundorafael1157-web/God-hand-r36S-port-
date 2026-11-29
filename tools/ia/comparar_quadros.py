#!/usr/bin/env python3
"""Compara quadros (PPM P6, PNG) ou dumps de VRAM (.bin) entre uma referência e um teste.

Metodologia (a mesma do cmpppm.py usado nas rodadas R1/R2):
  - por pixel, d = maior diferença absoluta entre os canais R, G e B;
  - "diferente" se d > 0; "acima do limiar" se d > limiar (padrão 16);
  - "média" = soma de d dos pixels diferentes / número de pixels diferentes;
  - "idêntico" = arquivos com o mesmo conteúdo de pixels (d = 0 em todos).
Para .bin (VRAM): palavras de 32 bits diferentes e páginas de 8 KB com alguma diferença.

Uso:
  comparar_quadros.py REF TESTE [--limiar 16] [--json SAIDA.json]
  REF e TESTE podem ser arquivos ou pastas (pastas: compara os arquivos de mesmo nome).
Só lê as entradas; nunca as modifica. Sai com código 2 se faltar arquivo.
"""
import argparse
import hashlib
import json
import os
import sys


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def ler_ppm(path):
    with open(path, 'rb') as f:
        dados = f.read()
    if not dados.startswith(b'P6'):
        raise ValueError(f'{path}: não é PPM P6')
    # cabeçalho: P6 <espaços> largura <espaços> altura <espaços> maxval <1 espaço> pixels
    campos = []
    i = 2
    while len(campos) < 3:
        while dados[i:i + 1].isspace():
            i += 1
        if dados[i:i + 1] == b'#':
            while dados[i:i + 1] not in (b'\n', b''):
                i += 1
            continue
        j = i
        while not dados[j:j + 1].isspace():
            j += 1
        campos.append(int(dados[i:j]))
        i = j
    i += 1
    w, h, maxval = campos
    if maxval != 255:
        raise ValueError(f'{path}: maxval {maxval} não suportado')
    pix = dados[i:i + w * h * 3]
    if len(pix) != w * h * 3:
        raise ValueError(f'{path}: dados incompletos ({len(pix)} de {w * h * 3} bytes)')
    return w, h, pix


def ler_imagem(path):
    if path.lower().endswith('.ppm'):
        return ler_ppm(path)
    from PIL import Image  # só para PNG
    im = Image.open(path).convert('RGB')
    return im.width, im.height, im.tobytes()


def comparar_imagens(ref, teste, limiar=16):
    wr, hr, a = ler_imagem(ref)
    wt, ht, b = ler_imagem(teste)
    r = {'tipo': 'imagem', 'ref': ref, 'teste': teste, 'sha256_ref': sha256(ref), 'sha256_teste': sha256(teste),
         'tamanho_ref': [wr, hr], 'tamanho_teste': [wt, ht], 'limiar': limiar}
    if (wr, hr) != (wt, ht):
        r['erro'] = 'tamanhos diferentes'
        return r
    n = wr * hr
    try:
        import numpy as np
        x = np.frombuffer(a, dtype=np.uint8).reshape(n, 3).astype(np.int16)
        y = np.frombuffer(b, dtype=np.uint8).reshape(n, 3).astype(np.int16)
        d = np.abs(x - y).max(axis=1)
        dif = int((d > 0).sum())
        acima = int((d > limiar).sum())
        soma = int(d.sum())
        maximo = int(d.max()) if n else 0
    except ImportError:
        dif = acima = soma = maximo = 0
        for k in range(0, n * 3, 3):
            dd = max(abs(a[k] - b[k]), abs(a[k + 1] - b[k + 1]), abs(a[k + 2] - b[k + 2]))
            if dd:
                dif += 1
                soma += dd
                maximo = max(maximo, dd)
                if dd > limiar:
                    acima += 1
    r.update({'pixels': n, 'pixels_diferentes': dif, 'pct_diferentes': 100.0 * dif / n,
              'pixels_acima_limiar': acima, 'pct_acima_limiar': 100.0 * acima / n,
              'media_diferenca': soma / max(dif, 1), 'max_diferenca': maximo, 'identico': dif == 0})
    return r


def comparar_bin(ref, teste, pagina=8192):
    with open(ref, 'rb') as f:
        a = f.read()
    with open(teste, 'rb') as f:
        b = f.read()
    r = {'tipo': 'vram', 'ref': ref, 'teste': teste, 'sha256_ref': sha256(ref), 'sha256_teste': sha256(teste),
         'bytes_ref': len(a), 'bytes_teste': len(b)}
    if len(a) != len(b):
        r['erro'] = 'tamanhos diferentes'
        return r
    palavras = sum(1 for k in range(0, len(a), 4) if a[k:k + 4] != b[k:k + 4])
    paginas = [p for p in range(len(a) // pagina) if a[p * pagina:(p + 1) * pagina] != b[p * pagina:(p + 1) * pagina]]
    r.update({'palavras_diferentes': palavras, 'paginas_diferentes': len(paginas), 'primeiras_paginas': paginas[:16],
              'identico': palavras == 0})
    return r


def comparar(ref, teste, limiar=16):
    if ref.lower().endswith('.bin'):
        return comparar_bin(ref, teste)
    return comparar_imagens(ref, teste, limiar)


def linha(r):
    nome = os.path.basename(r['teste'])
    if 'erro' in r:
        return f"{nome}: ERRO {r['erro']}"
    if r['tipo'] == 'vram':
        return (f"{nome}: {'IDÊNTICO' if r['identico'] else 'diferente'} | palavras diferentes {r['palavras_diferentes']} | "
                f"páginas diferentes {r['paginas_diferentes']}")
    return (f"{nome}: {'IDÊNTICO' if r['identico'] else 'diferente'} | {r['pct_diferentes']:.2f}% pixels diferentes | "
            f"{r['pct_acima_limiar']:.3f}% acima de {r['limiar']} | diferença média {r['media_diferenca']:.2f} | máxima {r['max_diferenca']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('ref')
    ap.add_argument('teste')
    ap.add_argument('--limiar', type=int, default=16)
    ap.add_argument('--json')
    args = ap.parse_args()
    pares, faltando = [], []
    if os.path.isdir(args.ref) and os.path.isdir(args.teste):
        for nome in sorted(os.listdir(args.ref)):
            if not nome.lower().endswith(('.ppm', '.png', '.bin')):
                continue
            t = os.path.join(args.teste, nome)
            (pares if os.path.exists(t) else faltando).append((os.path.join(args.ref, nome), t))
    else:
        for p in (args.ref, args.teste):
            if not os.path.exists(p):
                faltando.append((args.ref, args.teste))
                break
        else:
            pares.append((args.ref, args.teste))
    resultados = [comparar(a, b, args.limiar) for a, b in pares]
    for r in resultados:
        print(linha(r))
    for a, b in faltando:
        print(f"FALTANDO: {b} (referência {a})")
    if args.json:
        with open(args.json, 'w') as f:
            json.dump({'resultados': resultados, 'faltando': faltando}, f, indent=1, ensure_ascii=False)
    sys.exit(2 if faltando else 0)


if __name__ == '__main__':
    main()
