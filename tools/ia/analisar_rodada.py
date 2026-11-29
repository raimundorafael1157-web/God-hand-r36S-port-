#!/usr/bin/env python3
"""Analisa uma rodada de teste do R36H (pasta ENVIAR ou .zip) e gera um relatório técnico compacto.

Uso:
  analisar_rodada.py ENTRADA [--saida PASTA] [--ref REF.ppm|PASTA] [--desde 4945]

O que faz (só lê a entrada; nunca a modifica):
  1. Copia a entrada inteira para <saida>/bruto/ e registra o SHA-256 de cada arquivo (manifesto.txt).
  2. Junta e extrai r1-dumps.tar.gz.part-* em <saida>/dumps/.
  3. Para cada rodada (TAG em r1-TAG.log / r1-TAG-present.csv / r1-TAG-monitor.txt):
     - present.csv: fields/s, ms por field e quadros apresentados por segundo, do primeiro registro com
       field >= --desde até o último (mesmo método usado nos relatórios anteriores);
     - monitor: memória (RSS), carga da GPU, temperatura e CPU por thread;
     - log: linhas-chave (último resumo de cada contador, state carregado, limite de tempo) e erros agrupados.
  4. Compara os quadros gsfield-*.ppm com a referência (--ref) e entre as rodadas, com comparar_quadros.py.
  5. Escreve <saida>/relatorio.md (compacto), <saida>/resultado.json (tudo) e confere que a entrada não mudou.
Nunca sobrescreve: se <saida> existir, cria <saida>-2, -3, ...
O conteúdo dos logs é tratado como dado: nada dele é executado.
"""
import argparse
import datetime
import glob
import hashlib
import io
import json
import os
import re
import shutil
import sys
import tarfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comparar_quadros  # noqa: E402

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
USER_HZ = 100  # jiffies por segundo em /proc/<pid>/task/*/stat (padrão do kernel do R36H; suposição registrada)


def sha256(path):
    return comparar_quadros.sha256(path)


def manifesto(pasta):
    itens = []
    for raiz, _, arqs in os.walk(pasta):
        for a in sorted(arqs):
            p = os.path.join(raiz, a)
            itens.append((os.path.relpath(p, pasta), os.path.getsize(p), sha256(p)))
    return sorted(itens)


def pasta_nova(base):
    if not os.path.exists(base):
        return base
    k = 2
    while os.path.exists(f'{base}-{k}'):
        k += 1
    return f'{base}-{k}'


# ---------------------------------------------------------------- present.csv
def analisar_present(path, desde):
    linhas = []
    with open(path, errors='replace') as f:
        for l in f:
            if l.startswith('#') or l.startswith('t_ms'):
                continue
            p = l.strip().split(',')
            if len(p) < 2:
                continue
            try:
                linhas.append((float(p[0]), int(p[1])))
            except ValueError:
                continue
    r = {'arquivo': os.path.basename(path), 'registros': len(linhas)}
    if not linhas:
        r['erro'] = 'sem registros'
        return r
    r['ultimo_field'] = linhas[-1][1]
    r['duracao_s'] = round(linhas[-1][0] / 1000.0, 3)
    carga = next((t for t, fld in linhas if fld >= 4931), None)
    r['state_carregado_em_s'] = None if carga is None else round(carga / 1000.0, 3)
    janela = [(t, fld) for t, fld in linhas if fld >= desde]
    if len(janela) < 2:
        r['erro'] = f'menos de 2 registros com field >= {desde}'
        return r
    (t0, f0), (t1, f1) = janela[0], janela[-1]
    dt = (t1 - t0) / 1000.0
    nf = f1 - f0
    r.update({'janela': f'field {f0} ({t0 / 1000:.3f} s) a {f1} ({t1 / 1000:.3f} s)', 'fields': nf, 'segundos': round(dt, 3),
              'fields_por_s': round(nf / dt, 4) if dt > 0 else None, 'ms_por_field': round(dt * 1000 / nf, 1) if nf else None,
              'quadros_apresentados': len(janela) - 1, 'fps_apresentacao': round((len(janela) - 1) / dt, 4) if dt > 0 else None})
    return r


# ---------------------------------------------------------------- monitor
def analisar_monitor(path):
    amostras = []
    with open(path, errors='replace') as f:
        for l in f:
            if l.startswith('#'):
                continue
            p = [x.strip() for x in l.split('|')]
            if len(p) < 7:
                continue
            try:
                t = float(p[0])
            except ValueError:
                continue
            threads = {}
            for item in p[1].split(';'):
                m = re.match(r'(\d+) \((.*?)\) (\d+) (\d+)', item.strip())
                if m:
                    threads[(m.group(1), m.group(2))] = int(m.group(3)) + int(m.group(4))
            try:
                rss = int(p[2])
            except ValueError:
                rss = None
            temps = [int(x) for x in p[3].split(',') if x.strip().isdigit()]
            gm = re.match(r'(\d+)@', p[6])
            amostras.append({'t': t, 'threads': threads, 'rss': rss, 'temp': max(temps) / 1000.0 if temps else None,
                             'gpu': int(gm.group(1)) if gm else None})
    r = {'arquivo': os.path.basename(path), 'amostras': len(amostras)}
    if len(amostras) < 2:
        r['erro'] = 'menos de 2 amostras'
        return r
    rss = [a['rss'] for a in amostras if a['rss']]
    gpu = [a['gpu'] for a in amostras if a['gpu'] is not None]
    temp = [a['temp'] for a in amostras if a['temp'] is not None]
    r['rss_mb'] = {'inicio': round(rss[0] / 1024, 1), 'fim': round(rss[-1] / 1024, 1), 'max': round(max(rss) / 1024, 1)} if rss else None
    r['gpu_carga_pct'] = {'media': round(sum(gpu) / len(gpu), 1), 'min': min(gpu), 'max': max(gpu)} if gpu else None
    r['temp_max_c'] = max(temp) if temp else None
    # CPU por thread: diferença de jiffies entre a primeira e a última amostra em que a thread aparece
    primeiro, ultimo = {}, {}
    for a in amostras:
        for k, v in a['threads'].items():
            primeiro.setdefault(k, (a['t'], v))
            ultimo[k] = (a['t'], v)
    cpu = {}
    for k in primeiro:
        (ta, va), (tb, vb) = primeiro[k], ultimo[k]
        if tb > ta:
            nome = k[1]
            pct = 100.0 * (vb - va) / USER_HZ / (tb - ta)
            if pct >= 1.0:
                cpu[nome] = round(max(cpu.get(nome, 0.0), pct), 1)
    r['cpu_pct_por_thread'] = dict(sorted(cpu.items(), key=lambda kv: -kv[1]))
    r['nota_cpu'] = f'% de um núcleo, supondo USER_HZ={USER_HZ}'
    return r


# ---------------------------------------------------------------- log
CHAVES = [
    ('state', re.compile(r'\[savestate\] State loaded')),
    ('limite', re.compile(r'time limit of \d+ s reached|exiting with code|runtime exited')),
    ('gpu', re.compile(r'\[gs-gpu\] (Mali|llvmpipe|shaders ready|ring:)')),
    ('raster', re.compile(r'\[gs-raster\] (raster \d+ prims|flush do compute|GS tradicional ativo|autoteste)')),
    ('vu1', re.compile(r'\[vu1-native\] (4dfe:520 troca|so a conta|.* check:)')),
    ('gif', re.compile(r'\[gif-prof\]')),
    ('vu1-prog', re.compile(r'\[vu1-progstats\]')),
]
ERROS = re.compile(r'(erro GL|GL error|failed|Fatal|egmentation|incompleto|nao compilaram|desligado|ERROR|abort)', re.I)


def normalizar(l):
    return re.sub(r'0x[0-9a-fA-F]+|\d+(\.\d+)?', '#', l)


def analisar_log(path):
    with open(path, errors='replace') as f:
        linhas = f.read().splitlines()
    r = {'arquivo': os.path.basename(path), 'linhas': len(linhas), 'chaves': {}, 'erros': []}
    ultimas = {}
    for l in linhas:
        for nome, rx in CHAVES:
            if rx.search(l):
                sub = rx.search(l).group(0)[:40]
                ultimas[(nome, sub)] = l.strip()[:400]
    for (nome, _), l in ultimas.items():
        r['chaves'].setdefault(nome, []).append(l)
    grupos = {}
    for i, l in enumerate(linhas):
        if ERROS.search(l):
            k = normalizar(l.strip())[:160]
            g = grupos.setdefault(k, {'exemplo': l.strip()[:300], 'vezes': 0, 'primeira_linha': i + 1})
            g['vezes'] += 1
    r['erros'] = sorted(grupos.values(), key=lambda g: g['primeira_linha'])
    return r


# ---------------------------------------------------------------- dumps
def extrair_dumps(bruto, destino):
    partes = sorted(glob.glob(os.path.join(bruto, '**', '*dumps.tar.gz.part-*'), recursive=True))
    if not partes:
        return {'partes': 0}
    dados = b''.join(open(p, 'rb').read() for p in partes)
    os.makedirs(destino, exist_ok=True)
    r = {'partes': len(partes), 'bytes': len(dados), 'arquivos': []}
    try:
        with tarfile.open(fileobj=io.BytesIO(dados), mode='r:gz') as tar:
            for m in tar.getmembers():
                if not m.isfile() or m.name.startswith('/') or '..' in m.name.split('/'):
                    continue  # só arquivos comuns dentro da pasta de destino
                if hasattr(tarfile, 'data_filter'):
                    tar.extract(m, destino, filter='data')
                else:
                    tar.extract(m, destino)
                r['arquivos'].append(m.name)
    except (tarfile.TarError, EOFError, OSError) as e:
        r['erro'] = f'dumps incompletos ou corrompidos: {e}'
    return r


# ---------------------------------------------------------------- principal
def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('entrada')
    ap.add_argument('--saida')
    ap.add_argument('--ref', help='quadro (ou pasta) de referência para os gsfield-*.ppm')
    ap.add_argument('--desde', type=int, default=4945, help='field inicial da janela de velocidade (padrão 4945)')
    args = ap.parse_args()
    entrada = os.path.abspath(args.entrada)
    if not os.path.exists(entrada):
        print(f'ERRO: entrada não encontrada: {entrada}')
        sys.exit(2)
    nome = os.path.basename(entrada.rstrip('/'))
    if nome.upper() == 'ENVIAR':
        nome = os.path.basename(os.path.dirname(entrada.rstrip('/')))
    agora = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    saida = pasta_nova(os.path.abspath(args.saida or os.path.join(RAIZ, 'analises', 'rodadas', f'{agora}-{nome}')))
    bruto = os.path.join(saida, 'bruto')
    os.makedirs(saida)

    antes = manifesto(entrada) if os.path.isdir(entrada) else [(nome, os.path.getsize(entrada), sha256(entrada))]
    if os.path.isdir(entrada):
        shutil.copytree(entrada, bruto)
    else:
        os.makedirs(bruto)
        shutil.copy2(entrada, bruto)
        if zipfile.is_zipfile(entrada):
            with zipfile.ZipFile(entrada) as z:
                for m in z.infolist():
                    if m.is_dir() or m.filename.startswith('/') or '..' in m.filename.split('/'):
                        continue
                    z.extract(m, os.path.join(bruto, 'zip'))

    arquivos = [os.path.relpath(p, bruto) for p in glob.glob(os.path.join(bruto, '**', '*'), recursive=True) if os.path.isfile(p)]
    # rodada = TAG com present.csv ou monitor.txt (r1-atalho.log sozinho é o log do atalho, não uma rodada)
    tags = sorted({m.group(1) for a in arquivos for m in [re.search(r'r\d-([A-Za-z0-9]+)(?:-present\.csv|-monitor\.txt)$', a)] if m})
    achar = lambda padrao: sorted(glob.glob(os.path.join(bruto, '**', padrao), recursive=True))

    res = {'entrada': entrada, 'saida': saida, 'gerado_em': agora, 'desde_field': args.desde, 'tags': tags, 'rodadas': {}, 'faltando': [],
           'ambiente': {}}
    for padrao in ('r1-ambiente-*.txt', 'r1-execucao-*.txt', 'r1-atalho.log', 'r1-atalho-saida.txt'):
        if not achar(padrao):
            res['faltando'].append(padrao)
    if not tags:
        res['faltando'].append('r1-<TAG>-present.csv / r1-<TAG>-monitor.txt (nenhuma rodada encontrada)')
    for amb in achar('r1-ambiente-*.txt'):
        with open(amb, errors='replace') as f:
            for l in f:
                m = re.match(r'([0-9a-f]{64})\s+(\S+)', l.strip())
                if m:
                    res['ambiente'][m.group(2)] = m.group(1)
    for sx in achar('r1-atalho-saida.txt'):
        with open(sx, errors='replace') as f:
            res['saidas'] = [l.strip()[:200] for l in f if 'saiu:' in l or l.startswith('==')]

    for tag in tags:
        rod = {}
        for tipo, padrao, func in (('present', f'r1-{tag}-present.csv', lambda p: analisar_present(p, args.desde)),
                                   ('monitor', f'r1-{tag}-monitor.txt', analisar_monitor), ('log', f'r1-{tag}.log', analisar_log)):
            ps = achar(padrao)
            if ps:
                rod[tipo] = func(ps[0])
            else:
                res['faltando'].append(padrao)
        res['rodadas'][tag] = rod

    for rc in achar('r1-ram-comparacao.txt'):
        with open(rc, errors='replace') as f:
            res['ram_comparacao'] = [l.rstrip()[:200] for l in f if l.startswith('+')]
    res['dumps'] = extrair_dumps(bruto, os.path.join(saida, 'dumps'))
    if res['dumps'].get('partes', 0) == 0:
        res['faltando'].append('r1-dumps.tar.gz.part-*')
    quadros = sorted(glob.glob(os.path.join(saida, 'dumps', '**', 'gsfield-*.ppm'), recursive=True))
    vram = sorted(glob.glob(os.path.join(saida, 'dumps', '**', 'gsvram-*.bin'), recursive=True))
    comps = []
    if args.ref:
        for q in quadros:
            ref = args.ref
            if os.path.isdir(ref):
                ref = os.path.join(ref, os.path.basename(q))
            if os.path.exists(ref):
                comps.append(('referência', comparar_quadros.comparar(ref, q)))
            else:
                res['faltando'].append(f'referência para {os.path.basename(q)}')
    por_nome = {}
    for q in quadros + vram:
        por_nome.setdefault(os.path.basename(q), []).append(q)
    for nome_q, qs in por_nome.items():
        for i in range(1, len(qs)):
            comps.append(('entre rodadas', comparar_quadros.comparar(qs[0], qs[i])))
    res['comparacoes'] = [{'comparacao': t, **c} for t, c in comps]

    depois = manifesto(entrada) if os.path.isdir(entrada) else [(nome, os.path.getsize(entrada), sha256(entrada))]
    res['entrada_intacta'] = antes == depois
    with open(os.path.join(saida, 'manifesto.txt'), 'w') as f:
        f.write(f'# entrada: {entrada}\n# SHA-256 dos arquivos da entrada (antes da análise; entrada intacta depois: {res["entrada_intacta"]})\n')
        for rel, tam, h in antes:
            f.write(f'{h}  {tam:>10}  {rel}\n')
    with open(os.path.join(saida, 'resultado.json'), 'w') as f:
        json.dump(res, f, indent=1, ensure_ascii=False)

    # ---------------- relatório compacto
    L = [f'# Rodada {nome}', f'- entrada: `{entrada}` ({len(antes)} arquivos; intacta: {"sim" if res["entrada_intacta"] else "NÃO"})',
         f'- saída: `{saida}` (bruto/, dumps/, resultado.json, manifesto.txt)']
    if res['ambiente']:
        L.append('- binários: ' + ', '.join(f'{k} {v[:8]}' for k, v in res['ambiente'].items()))
    L.append(f'- rodadas: {", ".join(tags) or "nenhuma"}; janela de velocidade a partir do field {args.desde}')
    L.append('')
    L.append('| rodada | fields/s | ms/field | quadros/s | janela | RSS fim (MB) | GPU média | temp máx |')
    L.append('|---|---|---|---|---|---|---|---|')
    for tag in tags:
        p = res['rodadas'][tag].get('present', {})
        m = res['rodadas'][tag].get('monitor', {})
        L.append(f"| {tag} | {p.get('fields_por_s', p.get('erro', '—'))} | {p.get('ms_por_field', '—')} | {p.get('fps_apresentacao', '—')} | "
                 f"{p.get('janela', '—')} | {(m.get('rss_mb') or {}).get('fim', '—')} | {(m.get('gpu_carga_pct') or {}).get('media', '—')}% | "
                 f"{m.get('temp_max_c', '—')} |")
    for tag in tags:
        lg = res['rodadas'][tag].get('log')
        m = res['rodadas'][tag].get('monitor', {})
        L.append(f'\n**{tag}**')
        if m.get('cpu_pct_por_thread'):
            L.append('- CPU (% de um núcleo): ' + ', '.join(f'{k} {v}' for k, v in list(m['cpu_pct_por_thread'].items())[:5]))
        if lg:
            for nome_k in ('state', 'limite', 'raster', 'vu1', 'gif'):
                for l in lg['chaves'].get(nome_k, [])[-2:]:
                    L.append(f'- `{l[:220]}`')
            if lg['erros']:
                L.append(f"- erros/avisos ({len(lg['erros'])} tipos):")
                for g in lg['erros'][:6]:
                    L.append(f"  - {g['vezes']}× (linha {g['primeira_linha']}): `{g['exemplo'][:160]}`")
                if len(lg['erros']) > 6:
                    L.append(f"  - … mais {len(lg['erros']) - 6} tipos em resultado.json")
    if res['comparacoes']:
        L.append('\n**Quadros**')
        for c in res['comparacoes']:
            rel = os.path.relpath(c['teste'], saida)
            base = os.path.relpath(c['ref'], saida) if c['comparacao'] == 'entre rodadas' else 'referência'
            if 'erro' in c:
                L.append(f"- {rel} vs {base}: ERRO {c['erro']}")
            elif c['tipo'] == 'vram':
                L.append(f"- {rel} vs {base}: {'IDÊNTICO' if c['identico'] else 'diferente'}, {c['palavras_diferentes']} palavras, "
                         f"{c['paginas_diferentes']} páginas de 8 KB")
            else:
                L.append(f"- {rel} vs {base}: {'IDÊNTICO' if c['identico'] else ''} {c['pct_diferentes']:.2f}% dif., "
                         f"{c['pct_acima_limiar']:.3f}% > {c['limiar']}, média {c['media_diferenca']:.2f}, máx {c['max_diferenca']}")
    if res.get('ram_comparacao'):
        L.append('\n**RAM do EE entre rodadas (aparelho)**')
        for l in res['ram_comparacao']:
            L.append(f'- {l}')
    if res['dumps'].get('erro'):
        L.append(f"\n- dumps: ERRO {res['dumps']['erro']}")
    if res['faltando']:
        L.append('\n**Faltando:** ' + ', '.join(res['faltando']))
    with open(os.path.join(saida, 'relatorio.md'), 'w') as f:
        f.write('\n'.join(L) + '\n')
    print('\n'.join(L))
    sys.exit(0 if res['entrada_intacta'] else 3)


if __name__ == '__main__':
    main()
