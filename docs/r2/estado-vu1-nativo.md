# R2 — VU1 nativo: estado do trabalho (em andamento, experimental)

**Status:** a versão nativa do `4dfe:520` **bate 100% com o original no PC** (medido, ver abaixo). Ela ainda **não
substitui** o original: o modo de troca não foi feito, então **não há ganho de desempenho medido**. Este arquivo serve para
continuar o trabalho em outra sessão.

## Resultado do modo de checagem (medido no PC, 28/11/2026)
- Comando: `tools/r1/run_pc.sh vn <godhand x64 do r1tree> 90 PS2X_VU1_NATIVE=check`. Carrega o state da luta
  (field 4931) e roda 90 s.
- Resultado: **44.032 chamadas, 44.032 idênticas, 0 abortadas**, com 1.082.703 vértices. São comparados memória do VU
  (16 KB), vf1–31, vi1–15, ACC, Q/P/I, clip, MAC e status.
- 87.534 operações caíram no caminho exato (`fmacExact`), ~8% dos vértices, e também bateram.
- Isso confirma, na prática, a resolução estática das flags (FMAND, FCAND) e do Q.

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
  - `native4dfeCheck(...)` em `ps2_vu1_core.cpp`, ligado por `PS2X_VU1_NATIVE=check` dentro de `runLoopWith`.
    Compila no x64; o aarch64 ainda não foi testado.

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
1. ~~Checagem~~ **feita e 100% idêntica** (acima). Fórmula do status usada:
   `((statusIn & 0xFF0) & ~0x30) | nibbles(lastMac) | (sticky << 6)`.
2. Modo de troca: rodar o nativo no lugar do original. Para isso:
   - calcular os ciclos com uma fórmula ajustada aos dados do original. **Medido no PC** (3.000 chamadas, ciclos do
     original do início ao fim do programa, no log `[vu1-native-cyc]`): **ciclos = 66 × vértices + 88 ou 89**. Foram
     2.097 chamadas com +89 e 903 com +88. O número de ADCs pulados não influi (coeficiente ~0). Falta descobrir o que
     decide 88 ou 89; provavelmente o caminho do último vértice. Para isso, registrar `taken`/`skipAdc` do último
     vértice. Em nenhuma das chamadas havia XGKICK ativo no início;
   - fazer o XGKICK;
   - zerar as filas do pipeline;
   - invalidar o `vu1NormShadow`;
   - se abortar, restaurar os QW 215 e 216 e voltar ao código original.
3. Medir no R36H: tempo do VU1 por field com e sem a troca, fields/s e tempo por field. Depois, seguir para os programas `2cfd` e `cd8f`.

## Atualização: modo de troca feito (medido no PC, 28/11/2026)
- **Ciclos (medido):** 66 × vértices + 89, ou **+ 88 quando o último vértice pula o ISW do ADC**. A regra bate com
  todas as 3.000 chamadas registradas. Implementado em `native4dfeReplace` (`PS2X_VU1_NATIVE=replace`).
  - O programa termina com pc = 0x520 e ebit = 0 (medido).
  - A troca só acontece com o pipeline vazio, sem XGKICK ativo e com orçamento de ciclos suficiente. Nos outros
    casos, ou se a versão nativa abortar, roda o original (os QW 215 e 216 são restaurados antes).
- **Equivalência (medido):** a luta roda 70 s com e sem a troca. Os 51 fields (4940–4990) e a VRAM no 4990 são
  **idênticos byte a byte**. 100% das chamadas foram trocadas (16.384 de 16.384 numa rodada de 50 s).
- **Desempenho (medido no PC): ainda sem ganho.**
  - Versão nativa: ~22–28 µs por chamada.
  - Original: ~23 µs por chamada, estimado pelo `PS2X_VU1_PROGSTATS` (751 ms / 32.990 chamadas do 4dfe, incluindo as
    outras entradas).
  - Causa provável (código): a versão nativa ainda faz, em toda FMAC, os testes de faixa do `fmacCore`, mais um `vnorm`
    a cada leitura de operando e leituras escalares via memória (`lane()`).
  - O ganho no A35 não foi medido.
- **Próximos passos para ter ganho:**
  1. Guardar os registradores já normalizados (`vnorm` só na escrita, como o código gerado faz).
  2. Trocar `lane()` por extração direta.
  3. Testar o caminho rápido sem os testes de faixa (`fmacFastImpl`, como o runtime faz quando as flags estão
     mortas). A checagem `PS2X_VU1_NATIVE=check` precisa continuar 100%.
  4. Medir no R36H.

## Atualização 2: primeira otimização (medido no PC, 28/11/2026)
- **Mudanças:**
  - registradores normalizados guardados (`vnorm` só na escrita);
  - extração direta de lanes;
  - FMAC em float simples, sem os testes de faixa. Continua indo ao caminho exato quando o produto satura, como no
    `fmacFastImpl`. Desliga com `PS2X_VU1_NATIVE_FAST=0`.
- **O OPMSUB do teste de face precisa do caminho exato (medido):** com o float simples, o sinal de z errou em
  4.955 de 17.408 chamadas, por cancelamento, e o bit ADC 0x8000 saiu diferente. Com o OPMSUB no caminho exato,
  a checagem volta a dar **19.456 de 19.456 chamadas idênticas**.
- **Troca, 70 s de luta:** 24.576 de 24.576 chamadas trocadas. Os 51 fields e a VRAM continuam **idênticos** à rodada sem
  troca.
- **Desempenho no PC:** **14,8 µs por chamada nativa**, contra ~23 µs estimados para o original. Isso dá **~1,5× no
  4dfe:520**.
  - O 4dfe responde por ~12% do tempo do VU1 no PC (`PS2X_VU1_PROGSTATS`).
  - O ganho total do VU1 é pequeno até os programas `2cfd` e `cd8f` (~85% do tempo) também terem versão nativa.
  - O ganho no A35 ainda não foi medido.

## Atualização 3: 2cfd:520 e onde está o tempo (medido no PC, 28/11/2026)
- **O 2CFD tem o mesmo código do 4DFE de 0x0B8 a 0x528** (desmontagem comparada, nenhuma diferença). A mesma rotina
  nativa agora cobre os dois na entrada 0x520.
  - Checagem: **62.464 de 62.464 chamadas idênticas** (1,5 milhão de vértices).
  - Troca: 90.112 de 90.112 chamadas trocadas. Os 51 fields e a VRAM continuam **idênticos**.
- **Participação no tempo do VU1** (`PS2X_VU1_PROGSTATS`, agora por pc no início de cada chamada):
  - 2cfd:520 ~22%, 4dfe:520 ~14%;
  - cd8f:358 ~22–28%, cd8f:2378 ~18–21%, cd8f:2338 ~4–10%, cd8f:20c0 ~4%;
  - o resto < 3%.
- **Velocidade por ciclo do VU** (mesmo binário, 60 s, com e sem a troca):
  - 4dfe:520: 24,4 → **17,5 ns/ciclo**;
  - 2cfd:520: 17,4 → 17,3 ns/ciclo, sem ganho. O código gerado do 2cfd já era mais leve (92 contra 133 `fmacV`).
- **Onde está o tempo de uma chamada nativa:**
  - **só a conta: 8,9 µs** (369 ns por vértice);
  - **XGKICK e o processamento GIF/GS do pacote: 18,9 µs**.
  - O VU1 "caro" das medições anteriores inclui o envio ao GS, que é mais que o dobro da conta do programa.
- **Conclusão para os próximos passos** (medido no PC; a proporção no A35 não foi medida):
  1. O próximo alvo de maior ganho é o caminho XGKICK → GIF → GS (`xgkickAdvance`, cópia do pacote e
     `processGIFPacket`), não só o microcódigo.
  2. Depois, versão nativa do cd8f:358 e do cd8f:2378 (cerca de 40–50% do VU1).

## Atualização 4: o "custo do XGKICK/GIF" era espera pelo GS (medido no PC, 28/11/2026)
- **Cronômetros novos:**
  - em `finishXgkick`, em volta do `submitGifPacket`;
  - em `GS::processGIFPacket`, separando a leitura dos registradores do `RawGif` e do `Flush`.
  - O patch dos cronômetros do GS está em `patches/R2-gif-prof-WIP.patch`.
- **Mesma cena** (state da luta), **mesmo binário**, troca nativa ligada, 45–50 s, mudando só o backend do GS:

| Backend do GS (PC) | Conta do microcódigo | XGKICK + GIF por chamada | Entrega por pacote (todos) | Leitura dos registradores no GS |
|---|---|---|---|---|
| padrão (GPU, llvmpipe) | 8,4 µs | 18,7 µs | 21,8 µs | 84 µs |
| `PS2X_GS_GPU=0` (CPU) | 7,9 µs | 26,0 µs | 45,3 µs | 88 µs |
| **`PS2X_GS_NULL=1`** (GS nulo) | **7,1 µs** | **1,7 µs** | **1,4 µs** | **0,8 µs** |

- **Leitura (medido):** o caminho VU1 → XGKICK → GIF → leitura dos registradores custa ~1,7 µs por chamada.
  - Os 18,7–26 µs das medições anteriores são **o próprio GS desenhando**: rasterização, ou a fila cheia esperando a
    thread do GS. Eles aparecem dentro da chamada porque o processamento do pacote espera o backend.
  - Com o GS nulo, a **conta do microcódigo** (7,1 µs) volta a ser a maior parte do custo do VU1.
- **Consequência:** otimizar a cópia do XGKICK ou o árbitro do GIF rende no máximo ~1–1,5 µs por chamada no PC. O
  peso real está no backend do GS. No R36H esse backend é outro (GS em GPU no Mali, ou na CPU), então a proporção
  precisa ser medida lá com os mesmos cronômetros.
- **Próximo passo:**
  - no R36H, medir os mesmos números com `PS2X_GS_NULL=1` e com o GS normal;
  - no PC, seguir com a versão nativa do cd8f:358/2378, porque com o GS nulo o microcódigo domina;
  - o GS tradicional em GLES continua sendo a frente que ataca o custo do desenho.

## Atualização 5: cd8f 20c0/2338/2378 nativo e medição com GS nulo (medido no PC, 28/11/2026)
- **cd8f, entradas 0x20C0, 0x2338 e 0x2378:** malha sem skinning. As entradas 0x2338 e 0x2378 são `B 0x20C0`. São 87
  pares de instruções, transcritos em `nativeCd8fRun`.
  - **Checagem:** 30.720 de 30.720 chamadas idênticas (1,0 milhão de vértices) na primeira tentativa. Isso inclui o pc
    final, 0x2338 ou 0x2378, conforme o caminho do último vértice.
  - **Ciclos:** a fórmula bateu exatamente em 3.000 chamadas.
    - 52 + 30 por vértice marcado (vi11), 32 por recortado, 34 por virado de costas e 33 por desenhado;
    - mais 2 se a entrada for 0x2338 ou 0x2378;
    - o último vértice não influi.
  - **Troca, 70 s de luta:** 155.648 de 155.648 chamadas (4dfe, 2cfd e cd8f). Os 51 fields e a VRAM continuam
    **idênticos** à rodada sem troca.
- **Velocidade com `PS2X_GS_NULL=1`** (sem o tempo do desenho; mesmo binário, 45 s, sem e com a troca):

| Programa:entrada | Original ns/ciclo | Nativo ns/ciclo |
|---|---|---|
| 2cfd:520 | 5,6 | 5,0 |
| 4dfe:520 | 5,6 | 5,0 |
| cd8f:20c0 | 6,8 | 5,7 |
| cd8f:2338 | 6,5 | 5,3 |
| cd8f:2378 | 6,3 | 5,1 |
| cd8f:358 (não trocado) | 4,6 | 4,7 |
| **VU1 total (host, 45 s)** | **12.161 ms** | **11.224 ms (−7,7%)** |

- **Leitura:**
  - Sem o desenho, o código gerado já roda a ~5–7 ns por ciclo do VU no PC. Os 17–24 ns de antes incluíam a espera
    pelo GS.
  - A versão nativa ganha **~10–20%** por programa trocado, ou **−7,7% no VU1 inteiro**, no PC.
  - Ganho modesto: a transcrição ainda faz em ordem todas as operações do microcódigo, inclusive lanes que não são
    usadas.
  - **No A35 não foi medido.** Na rodada M o original estava em ~140 ns/ciclo, 25× o PC; a proporção do ganho lá pode
    ser outra.
- **Próximos passos:**
  - medir no R36H (pacote R2; recompilar para incluir o cd8f);
  - ganhar mais na versão nativa: eliminar lanes mortas (ex.: w dos produtos que nunca são lidos), processar 4
    vértices por vez em SoA. Manter a checagem em 100%;
  - cd8f:358 (548 pares, com recorte): o maior programa restante, ~25% do VU1. Melhor fazer com um gerador
    automático do que à mão.
