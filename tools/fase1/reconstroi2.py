#!/usr/bin/env python3
# Prova de conceito do renderizador nativo, versão 2: um field exato (entre marcas 'V' do PS2X_VU1_SNAP_FIELDS),
# triângulos em faixa (o marcador 0x8000 no 4º valor da posição = não fecha triângulo), cor do vértice, e ordem por
# profundidade (do mais longe para o mais perto; no GS o Z maior está mais perto). Sem o VU1.
# Uso: reconstroi2.py <vu1snap.bin> <saída.ppm> <field> [--x0 1792 --y0 1824] [--pontos]
import argparse, struct
import numpy as np
from PIL import Image, ImageDraw
ap = argparse.ArgumentParser()
ap.add_argument("snap"); ap.add_argument("saida"); ap.add_argument("field", type=int)
ap.add_argument("--x0", type=float, default=2048 - 256); ap.add_argument("--y0", type=float, default=2048 - 224)
ap.add_argument("--w", type=int, default=512); ap.add_argument("--h", type=int, default=448)
ap.add_argument("--fields", type=int, default=1, help="quantos fields juntar a partir do pedido")
ap.add_argument("--porprog", action="store_true", help="pinta cada programa de uma cor")
ap.add_argument("--so", default="", help="só estes programas (ex.: 4dfe,390a)")
a = ap.parse_args()
REC = 24 + 16384
d = open(a.snap, "rb").read()
n = len(d) // REC
mats, tris, est, tipos = {}, [], {}, {}
dentro = False
def qw(m, q):
    q &= 0x3FF
    return m[q * 4:q * 4 + 4]
for i in range(n):
    o = i * REC
    tipo = chr(d[o + 2]); pc, top, itop = struct.unpack_from("<III", d, o + 4)
    h = f"{struct.unpack_from('<Q', d, o + 16)[0]:016x}"[:4]
    if tipo == "V":
        dentro = a.field <= pc < a.field + a.fields
        continue
    memf = np.frombuffer(d, "<f4", 4096, o + 24); memi = np.frombuffer(d, "<i4", 4096, o + 24)
    base = {"2cfd": 192, "4dfe": 192, "390a": 192, "cd8f": 0}.get(h)
    if base is None:
        est[h] = est.get(h, 0) + 1
        continue
    if tipo == "M" and pc == 0:
        mats[h] = np.array([qw(memf, base + k) for k in range(4)], np.float64)
        continue
    if not dentro or h not in mats or (a.so and h not in a.so.split(",")):
        continue
    est[h] = est.get(h, 0) + 1
    tela = mats[h]
    nloop = int(memi[(top & 0x3FF) * 4]) & 0x7FFF
    v0 = top + 2
    vs = []
    for k in range(min(nloop, 160)):
        if h in ("2cfd", "4dfe", "390a"):
            q = v0 + k * 6
            p = qw(memf, q).astype(np.float64); flag = int(qw(memi, q)[3]) & 0x8000
            idx = qw(memi, q + 3); pesos = qw(memi, q + 4)[:3].astype(np.float64) * 0.01
            m = np.zeros((4, 4))
            for b in range(3):
                m += np.array([qw(memf, int(idx[1 + b]) + r) for r in range(4)], np.float64) * pesos[b]
            mundo = m[0] * p[0] + m[1] * p[1] + m[2] * p[2] + m[3]
            cor = qw(memi, q + 1)[:3]
        else:
            q = v0 + k * 3
            pi = qw(memi, q); flag = int(pi[3]) & 0x8000
            mundo = np.array([pi[0] * 0.01, pi[1] * 0.01, pi[2] * 0.01, 1.0])
            cor = qw(memi, q + 1)[:3]
        t = tela[0] * mundo[0] + tela[1] * mundo[1] + tela[2] * mundo[2] + tela[3] * mundo[3]
        if abs(t[3]) < 1e-9:
            vs.append(None); continue
        vs.append((t[0] / t[3] - a.x0, t[1] / t[3] - a.y0, t[2] / t[3], flag, tuple(int(min(255, max(0, c * 2))) for c in cor)))
    # tipo de primitiva na tag GIF do lote (PRE no bit 46, PRIM nos bits 47-57): 4 = faixa, 5 = leque
    w1 = int(memi[(top & 0x3FF) * 4 + 1]) & 0xFFFFFFFF
    prim = ((w1 >> 15) & 0x7FF) & 7 if (w1 >> 14) & 1 else 4
    tipos[prim] = tipos.get(prim, 0) + 1
    lim = 1024
    for k in range(2, len(vs)):
        if vs[k] is None or vs[k][3]:
            continue
        a0 = vs[0] if prim == 5 else vs[k - 2]
        if a0 is None or vs[k - 1] is None:
            continue
        tri = (a0, vs[k - 1], vs[k])
        if any(v[0] < -lim or v[0] > a.w + lim or v[1] < -lim or v[1] > a.h + lim for v in tri):
            continue                                   # vértice recortado: fora da área de guarda
        corp = {"2cfd": (230, 80, 60), "4dfe": (80, 220, 90), "390a": (240, 220, 40), "cd8f": (90, 140, 255)}[h] if a.porprog else tri[2][4]
        tris.append((sum(v[2] for v in tri) / 3, [(v[0], v[1]) for v in tri], corp))
print(f"field {a.field}: execuções por programa {est}; tipos de primitiva {tipos}; triângulos {len(tris)}")
img = Image.new("RGB", (a.w, a.h)); dr = ImageDraw.Draw(img)
for z, pts, cor in sorted(tris, key=lambda t: t[0]):       # Z menor (mais longe) primeiro
    dr.polygon(pts, fill=cor)
img.save(a.saida)
