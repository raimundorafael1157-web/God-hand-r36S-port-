# R2 — VU1 nativo: estado do trabalho (em andamento, experimental)

**Status:** começou, mas **ainda não foi compilado nem testado**. Nenhum ganho medido. Este arquivo serve para continuar o
trabalho em outra sessão.

## O que existe
- `tools/r2/vudis.py`: desmontador do microcódigo do VU1, baseado no formato público da ISA.
  Uso: `python3 vudis.py vu1_<hash>.bin 0 0x4000`. As imagens `.bin` são capturadas com `PS2X_VU1_CAPTURE=<pasta>`.
  São dados do jogo e não vão para o repositório.
- `patches/R2-vu1-nativo-WIP.patch`: diff de `r0tree` para `r1tree` em `runtime/ps2xRuntime/src/lib/vu`, com três
  peças:
  - `PS2X_VU1_PROGSTATS=1` em `ps2_vu1_core.cpp`: chamadas, ciclos do VU e tempo do host por (programa, entrada),
    impressos a cada 10 s.
  - `vu1_native_4dfe.inl`, incluído no fim de `VU1InterpreterAccess` em `ps2_vu1_impl.inl`. É a transcrição em C++,
    instrução por instrução, do programa `4DFEF01657B65F6A`, entrada `0x520` (0x0B8..0x518). Não simula o tempo do
    pipeline e usa a mesma aritmética do código gerado (`fmacCore`/`fmacExact`, `vnorm`, `itof`/`ftoi`, CLIP sobre o
    valor cru).
  - A declaração `native4dfeCheck(...)` em `ps2_vu1_impl.inl`. **Falta implementar em `ps2_vu1_core.cpp`.** A tentativa
    de inserção falhou e o arquivo ficou sem a função. É preciso escrevê-la, ou tirar a declaração, antes de compilar.

## Leitura do programa 4dfe:520 (código)
- **Entrada:** `XTOP vi4`. O registro GIF em `vi4` é copiado para `vi5 = vi4 + 256`. A contagem de vértices é
  `ILWR.x (vi4) & vi8`.
- **Cada vértice ocupa 6 QW:** posição, cor, UV (12.4), índices de 3 ossos, pesos (×0,01) e normal (×1/127).
- **A saída de cada vértice tem 3 QW em `vi6`:** ST×Q, RGBA (FTOI0) e XYZ (FTOI4). O bit ADC vai no w por `ISW`,
  quando a soma de clip (FCAND 0x3FFFF), flag do vértice e lado de trás (FMAND 32 = sinal z do OPMSUB) dá diferente
  de zero.
- **Laço:** 0x2E0..0x500, com software pipelining entre dois vértices. Os QW 215 e 216 guardam os vértices anteriores
  para o produto vetorial.
- **Iluminação:** 3 luzes (200–202), cores (204–206), ambiente `vf25` e limite 255. `XGKICK vi5` no fim.
- **Pontos de tempo resolvidos estaticamente** (precisam ser confirmados no teste):
  - FMAND lê a MAC do OPMSUB, 4 ciclos antes;
  - Q vem do DIV anterior em ordem de programa (distância ≥ 7);
  - FCAND inclui o CLIP do vértice atual.

## Por que o VU1 custa caro hoje (código)
- O código gerado usa `fmacV` (flags exatas) em quase todas as FMAC: 201 contra 34 rápidas no `4dfe`.
- Calcula `rmax` de prontidão de registrador ~2.500 vezes ao longo do código do `4dfe`.
- Medido na rodada M: ~140 ns por ciclo do VU no A35, contra ~7 ns no PC, ou ~208 ms por field.

## Próximos passos
1. Escrever `native4dfeCheck` (comparar memória, vf, vi, ACC, Q/P/I, clip, MAC e status). Ligar com
   `PS2X_VU1_NATIVE=check` em `runLoopWith`: guardar o estado e a memória antes, rodar o original e comparar quando
   o programa terminar.
   - Fórmula do status final: `((statusIn & 0xFF0) & ~0x30) | nibbles(lastMac) | (sticky << 6)`.
2. Rodar a luta no PC até 100% das chamadas baterem.
3. Modo de troca: rodar o nativo no lugar do original. Para isso:
   - calcular os ciclos com uma fórmula ajustada aos dados do original;
   - fazer o XGKICK;
   - zerar as filas do pipeline;
   - invalidar o `vu1NormShadow`;
   - se abortar, restaurar os QW 215 e 216 e voltar ao código original.
4. Medir no R36H. Depois, seguir para os programas `2cfd` e `cd8f`.
