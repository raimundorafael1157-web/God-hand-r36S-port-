#!/usr/bin/env python3
# Prova de conceito do renderizador nativo (fase 1): refaz SEM o VU1 a transformação dos vértices dos programas 2cfd
# (pele, 3 ossos) e cd8f (sem esqueleto) a partir das entradas gravadas por PS2X_VU1_SNAP, e desenha os pontos.
# Layout lido no microcódigo (docs/renderizador-nativo/fase1-mapa.md, parte 4):
#   comum: XTOP -> vi4; 0(vi4) tag GIF (NLOOP nos 15 bits baixos) e 2 qwords de cabeçalho; vértices a partir de vi4+2.
#   2cfd: matrizes no qword 192 (vf1-vf4 tela, vf9-vf12 recorte). Vértice com 6 qwords: +0 posição float,
#         +1 cor, +2 UV, +3 índices de osso (y,z,w = endereço do osso), +4 pesos inteiros (x,y,z; 100 = 1,0),
#         +5 normal. Osso = 4 qwords (colunas). pos_mundo = c0*x + c1*y + c2*z + c3 (mistura pelos pesos).
#   cd8f: matrizes no qword 0. Vértice com 3 qwords: +0 posição int16 (já expandida para 32 bits, × 0,01),
#         +1 cor, +2 UV.
#   tela = (vf1*x + vf2*y + vf3*z + vf4) / w
# Uso: reconstroi.py <vu1snap.bin> <saída.ppm> <primeiro registro> <quantos> [largura altura]
import struct, sys
import numpy as np
REC = 24 + 16384
arq, saida, ini, qtd = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
W, H = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (512, 448)
dados = open(arq, "rb").read()
n_rec = len(dados) // REC
mats = {}                                  # programa -> (tela 4x4, recorte 4x4) da última inicialização (MSCAL)
pontos = {"2cfd": [], "cd8f": []}
estat = {"2cfd": 0, "cd8f": 0, "outros": 0}
def qw(mem, a):
    return mem[(a & 0x3FF) * 4:(a & 0x3FF) * 4 + 4]
for i in range(min(n_rec, ini + qtd)):
    off = i * REC
    tipo = chr(dados[off + 2])
    pc, top, itop = struct.unpack_from("<III", dados, off + 4)
    h = struct.unpack_from("<Q", dados, off + 16)[0]
    prog = f"{h:016x}"[:4]
    memf = np.frombuffer(dados, dtype="<f4", count=4096, offset=off + 24)
    memi = np.frombuffer(dados, dtype="<i4", count=4096, offset=off + 24)
    base = {"2cfd": 192, "cd8f": 0}.get(prog)
    if base is None:
        estat["outros"] += 1
        continue
    if tipo == "M" and pc == 0:
        tela = np.array([qw(memf, base + k) for k in range(4)])        # linhas = vf1..vf4
        mats[prog] = tela
        continue
    if i < ini or prog not in mats:
        continue
    tela = mats[prog]
    nloop = int(memi[(top & 0x3FF) * 4]) & 0x7FFF
    v0 = top + 2
    estat[prog] += 1
    for k in range(min(nloop, 128)):
        if prog == "2cfd":
            a = v0 + k * 6
            p = qw(memf, a)[:3]
            idx = qw(memi, a + 3)
            pesos = qw(memi, a + 4)[:3].astype(np.float64) * 0.01
            m = np.zeros((4, 4))
            for b in range(3):
                osso = np.array([qw(memf, int(idx[1 + b]) + r) for r in range(4)])
                m += osso * pesos[b]
            mundo = m[0] * p[0] + m[1] * p[1] + m[2] * p[2] + m[3]
        else:
            a = v0 + k * 3
            p = qw(memi, a)[:3].astype(np.float64) * 0.01
            mundo = np.array([p[0], p[1], p[2], 1.0])
        t = tela[0] * mundo[0] + tela[1] * mundo[1] + tela[2] * mundo[2] + tela[3] * (mundo[3] if prog == "2cfd" else 1.0)
        if abs(t[3]) < 1e-9:
            continue
        pontos[prog].append((t[0] / t[3], t[1] / t[3]))
print(f"registros no arquivo: {n_rec}; lotes desenhados: " + ", ".join(f"{k} {v}" for k, v in estat.items()))
img = np.zeros((H, W, 3), np.uint8)
for prog, cor in (("cd8f", (80, 160, 255)), ("2cfd", (255, 90, 60))):
    if not pontos[prog]:
        continue
    xy = np.array(pontos[prog])
    print(f"{prog}: {len(xy)} vértices, x {np.percentile(xy[:, 0], 2):.1f}..{np.percentile(xy[:, 0], 98):.1f}, "
          f"y {np.percentile(xy[:, 1], 2):.1f}..{np.percentile(xy[:, 1], 98):.1f}")
    # coordenadas do GS: o jogo usa o centro em 2048 (XYOFFSET); a tela de 512x448 começa em 2048 - 256, 2048 - 224
    x = (xy[:, 0] - (2048 - W / 2)).astype(int)
    y = (xy[:, 1] - (2048 - H / 2)).astype(int)
    ok = (x >= 0) & (x < W) & (y >= 0) & (y < H)
    img[y[ok], x[ok]] = cor
    print(f"   dentro da tela: {ok.sum()} de {len(xy)}")
with open(saida, "wb") as f:
    f.write(f"P6 {W} {H} 255\n".encode())
    f.write(img.tobytes())
