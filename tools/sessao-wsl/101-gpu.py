#!/usr/bin/env python3
# Carga da GPU (devfreq do Mali) e CPU por thread na luta (t >= 27 s), por rodada.
import sys, glob, os, re
d = sys.argv[1]
for f in sorted(glob.glob(os.path.join(d, 'r1-*-monitor.txt'))):
    tag = os.path.basename(f)[3:-12]
    loads, freqs, cpu = [], [], {}
    first = last = None
    for line in open(f, errors='replace'):
        if line.startswith('#'):
            continue
        parts = line.split('|')
        if len(parts) < 7:
            continue
        try:
            t = float(parts[0])
        except ValueError:
            continue
        m = re.match(r'\s*(\d+)@(\d+)Hz', parts[6])
        if t >= 27 and m:
            loads.append(int(m.group(1))); freqs.append(int(m.group(2)) // 1000000)
        th = {}
        for e in parts[1].split(';'):
            mm = re.match(r'\s*\d+ \(([^)]+)\) (\d+) (\d+)', e)
            if mm:
                th[mm.group(1)] = th.get(mm.group(1), 0) + int(mm.group(2)) + int(mm.group(3))
        if t >= 27 and first is None:
            first = (t, th)
        last = (t, th)
    if not loads:
        continue
    dt = last[0] - first[0]
    use = {k: (last[1].get(k, 0) - first[1].get(k, 0)) / dt for k in ('GameThread', 'GSThread', 'IOPThread') if dt > 0}
    print(f"{tag}: GPU carga média {sum(loads)/len(loads):.0f}% (mín {min(loads)}%, máx {max(loads)}%), freq média {sum(freqs)/len(freqs):.0f} MHz | "
          + " ".join(f"{k} {v:.0f}%" for k, v in use.items()))
