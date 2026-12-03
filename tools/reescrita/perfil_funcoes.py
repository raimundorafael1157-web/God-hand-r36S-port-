#!/usr/bin/env python3
"""Da nome as amostras do PS2X_GUEST_PROFILE (perfil por amostragem do codigo do jogo).

O runtime grava linhas "pc ra n_secao0 ... n_secaoN" (1000 amostras por segundo do contexto do EE que roda; "idle"
quando o EE nao roda codigo do jogo). Cada pc vai para a funcao recompilada que o contem (comentarios "// Function:"
e "// Address:" dos .cpp gerados), o ra para quem chamou. As secoes (com PS2X_PROF=2) separam o tempo do proprio
codigo do jogo (ee, dispatch, sched) do tempo que ele dispara (vu1, gif, vif, gs-wait...).

Uso: perfil_funcoes.py <arquivo do perfil> <pasta generated> [<pasta generated_modules> ...] [--top 40] [--callers 3]
     [--csv saida.csv]
A ideia vem do tools/guest_profile.py do Celosia (GPL-3.0, amarqs182/celosia); o codigo e nosso.
"""
import bisect
import glob
import os
import re
import sys
from collections import Counter, defaultdict

FUNC_RE = re.compile(r'^// Function: (\S+)')
ADDR_RE = re.compile(r'^// Address: 0x([0-9a-fA-F]+) - 0x([0-9a-fA-F]+)')
OWN = {'ee', 'dispatch', 'sched', '?'}  # tempo do proprio codigo do jogo (e do runtime que ele chama direto)


def load_functions(dirs):
    funcs = []
    for d in dirs:
        for path in glob.glob(os.path.join(d, '**', '*.cpp'), recursive=True):
            name = None
            with open(path, errors='replace') as f:
                for i, line in enumerate(f):
                    if i > 40:
                        break
                    m = FUNC_RE.match(line)
                    if m:
                        name = m.group(1)
                        continue
                    m = ADDR_RE.match(line)
                    if m and name:
                        funcs.append((int(m.group(1), 16), int(m.group(2), 16), name))
                        name = None
    funcs.sort()
    return funcs


def main():
    args = sys.argv[1:]
    top, callers, csv_out = 40, 3, None
    rest = []
    i = 0
    while i < len(args):
        if args[i] == '--top':
            top = int(args[i + 1]); i += 2
        elif args[i] == '--callers':
            callers = int(args[i + 1]); i += 2
        elif args[i] == '--csv':
            csv_out = args[i + 1]; i += 2
        else:
            rest.append(args[i]); i += 1
    if len(rest) < 2:
        print(__doc__)
        sys.exit(1)
    prof, dirs = rest[0], rest[1:]
    funcs = load_functions(dirs)
    starts = [f[0] for f in funcs]

    def find(addr):
        k = bisect.bisect_right(starts, addr) - 1
        if k >= 0 and funcs[k][0] <= addr < funcs[k][1]:
            return funcs[k][2]
        return '?%08x' % addr

    total = idle = 0
    sections = []
    self_by = defaultdict(Counter)   # funcao -> secao -> amostras
    callers_by = defaultdict(Counter)
    with open(prof) as f:
        for line in f:
            p = line.split()
            if not p:
                continue
            if p[0] == 'total':
                total = int(p[1]); continue
            if p[0] == 'idle':
                idle = int(p[1]); continue
            if p[0] == 'sections':
                sections = p[1:]; continue
            pc, ra = int(p[0], 16), int(p[1], 16)
            counts = [int(x) for x in p[2:]]
            fn = find(pc)
            for s, n in zip(sections, counts):
                if n:
                    self_by[fn][s] += n
            callers_by[fn][find(ra)] += sum(counts)
    busy = total - idle
    sec_total = Counter()
    for c in self_by.values():
        sec_total.update(c)
    print('amostras %d, EE rodando %d (%.1f%%), parado %d (%.1f%%), %d funcoes' % (
        total, busy, 100.0 * busy / max(total, 1), idle, 100.0 * idle / max(total, 1), len(self_by)))
    print('por secao: ' + ', '.join('%s %.1f%%' % (s, 100.0 * n / max(busy, 1)) for s, n in sec_total.most_common()))
    own_total = sum(n for s, n in sec_total.items() if s in OWN)
    rows = []
    for fn, c in self_by.items():
        own = sum(n for s, n in c.items() if s in OWN)
        other = sum(n for s, n in c.items() if s not in OWN)
        rows.append((own, other, fn, c))
    rows.sort(reverse=True)
    print('\nfuncoes por tempo proprio (ee/dispatch/sched), %% do tempo proprio total (%d amostras):' % own_total)
    acc = 0
    for own, other, fn, c in rows[:top]:
        acc += own
        extra = ' '.join('%s %d' % (s, n) for s, n in c.most_common() if s not in OWN)
        cl = ', '.join('%s %d' % (k, v) for k, v in callers_by[fn].most_common(callers))
        print('%6.2f%% (acum %5.1f%%) %-40s %s | chamado por: %s' % (100.0 * own / max(own_total, 1), 100.0 * acc / max(own_total, 1), fn,
                                                                  ('| disparado: ' + extra) if extra else '', cl))
    disp = sorted(((sum(n for s, n in c.items() if s not in OWN), fn, c) for fn, c in self_by.items()), reverse=True)
    print('\nfuncoes que mais disparam vu1/gif/vif/espera (o tempo fica fora do codigo do jogo):')
    for n, fn, c in disp[:15]:
        if n == 0:
            break
        print('%6.2f%% %-40s %s' % (100.0 * n / max(busy, 1), fn, ' '.join('%s %d' % (s, k) for s, k in c.most_common() if s not in OWN)))
    if csv_out:
        with open(csv_out, 'w') as f:
            f.write('funcao,proprio,disparado,' + ','.join(sections) + '\n')
            for own, other, fn, c in rows:
                f.write('%s,%d,%d,%s\n' % (fn, own, other, ','.join(str(c.get(s, 0)) for s in sections)))


if __name__ == '__main__':
    main()
