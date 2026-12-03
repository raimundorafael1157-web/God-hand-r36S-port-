# Renderizador nativo — fase 1: mapa do caminho de desenho (29/11/2026)

Autorizado pelo usuário em 29/11, ciente do teto da Fase 0 (~6 fps na luta sem nenhum custo gráfico). Tudo aqui é no
PC (llvmpipe), a partir do código gerado do disco do usuário (fora do git). Rótulos: medido, código, hipótese.

## Ferramentas (`tools/fase1/`, só leitura ou diagnóstico)
- `callgraph.py <generated> <endereço>`: árvore de chamadas pelo código gerado (comentários `jal`).
- `vifcodes.py <generated>`: funções que montam comandos do VIF (constantes `lui` no byte alto).
- Captura `PS2X_VU1_TRACE=<arquivo>` (`patches/R2-vu1trace.patch`, desligada por padrão): grava cada MSCAL/MSCALF e
  cada UNPACK do VIF1 com o **endereço de origem na RAM** (inclusive quando a cadeia de DMA é copiada antes de ir ao
  VIF). `PS2X_VU1_TRACE_AFTER_S` (padrão 20) e `PS2X_VU1_TRACE_MAX` (padrão 200 mil linhas).
- `vu1trace_an.py <captura>`: regiões da RAM, formatos de UNPACK, entradas de MSCAL.

## Achados
1. **`func_0030AC40` é o laço principal** (código): chama som (`cSnd_update`), tarefas, DVD, filtros de tela
   (`classCFILTER_TAG_Filter_main`), `sceDmaSend` e a troca de quadro. As funções grandes ligadas ao desenho ficam
   abaixo dela: `func_0030B870` (3.959 linhas, via `func_0030CAA0`, perto de `sceGsSwapDBuffDc`), `func_0031A808`
   (2.605), `func_0030DAD8` (2.190), `func_002D3750` (1.553).
2. **Quase nenhuma função monta comandos de VIF** (medido, `vifcodes.py`): 16 funções, poucas constantes cada (as
   maiores: `func_00154E98`, `func_00155800`, `func_003099D8`). Hipótese: os pacotes do VU1 já vêm prontos nos dados
   dos modelos e o jogo só os encadeia por DMA.
3. **Captura do VIF1 (medido, ~2 s de luta, 200 mil registros):**

| região da RAM | tamanho | UNPACK | vetores | leitura (hipótese) |
|---|---|---|---|---|
| R0 0x03fdd40–0x0407690 | 38 KB | 0 (só os 3.438 MSCAL) | — | pacote montado a cada quadro pelo código |
| R1 0x150f2ec–0x15913bc | 520 KB | 3.438 (1 por MSCAL) | 41 mil | matrizes e parâmetros por lote |
| **R2 0x1628d0c–0x16fb77c** | **842 KB** | **117.895** | **3,33 mi** | malhas prontas (modelos carregados) |
| R8 0x1e587ac–0x1e935fc | 235 KB | 29.348 | 0,90 mi | malhas prontas |
| R9 0x1edd3ec–0x1efa43c | 116 KB | 24.717 | 0,76 mi | malhas prontas |
| R3–R7 | 4–111 KB | 1.364–7.392 | 40–209 mil | outros modelos ou efeitos |

   - Formatos de UNPACK: V4-8 75 mil, V4-32 64 mil, V2-16 38 mil, V4-16 19 mil.
   - MSCAL só nas entradas 0x0 (2.289) e 0x2000 (1.149). **Falta capturar o MSCNT** (a maioria das execuções do VU1
     deve continuar por MSCNT) e o programa carregado (`4dfe`, `2cfd`…) de cada execução.

## Próximos passos da fase 1
1. Capturar também MSCNT e o identificador do microprograma, para ligar cada região a `4dfe`/`2cfd`/`cd8f`.
2. Descobrir de que arquivo do disco vem cada região (R2, R8, R9): gravar a RAM e procurar os mesmos bytes nos
   arquivos extraídos do jogo. Isso dá o arquivo e o formato do modelo.
3. Decodificar o layout de um pacote de malha (o que é posição, UV, normal, peso de osso) lendo uma amostra e o
   microprograma que a consome (`tools/r2/vudis.py`).
4. Achar quem encadeia esses pacotes: o endereço de retorno de `sceDmaSend` e as tags de DMA (call/ref) que apontam
   para R2/R8/R9.

## Parte 2 (29/11 noite): programas do VU1, arquivos do disco e compressão (medido no PC)
- **Captura com MSCNT e programa** (`PS2X_VU1_TRACE` agora grava `C` = MSCNT e `P` = carga de microprograma com o
  mesmo hash FNV-1a 64 do registro de programas), ~25 s de luta:

| programa:entrada | execuções | de onde vêm os vetores | formatos |
|---|---|---|---|
| `2cfd:0` | 21.882 | R9 1,43 mi, R10 0,94 mi, R3 0,40 mi | V4-8, V4-32, V2-16 |
| `cd8f:2000` e `cd8f:0` | 32.914 | R3 3,33 mi | V4-32, V4-16, V4-8, V2-16 |
| `4dfe:0` | 10.295 | R3 1,45 mi, R10 0,29 mi | V4-8, V4-32, V2-16 |
| `390a:0` | 525 | R3 | — |

  Cargas de microprograma no período: `cd8f` 5.061, `2cfd` 1.075, `4dfe` 66, `390a` 35 (o jogo troca de programa o
  tempo todo). Hipótese: R3 = personagens (usada por `cd8f`/`4dfe`), R9/R10 = cenário (`2cfd`).
- **Disco:** tudo vem do `_DATA.AFS` (1.445 entradas com nome no `GODHAND.FST`; leitura com
  `source/godhand-recomp/tools/snr2/snr2disc.py`). Pastas: `pl` (jogador, 15 arquivos), `em` (inimigos, 91),
  `st0`–`st8` (salas `rNNN.dat`), `om` (objetos, 195), `el` (efeitos/texturas TM3), `event`, `etc`, `id`, `subscr`.
  Os `.dat` começam com a quantidade de itens e uma tabela.
- **Os modelos estão comprimidos no disco:** regiões da RAM têm 129–209 comandos de VIF por mil palavras e entropia
  4,1–4,4 bits/byte; `pl/em/st0/om` têm 1–2,6 e entropia 6,3–6,8. `etc/core.dat` (entropia 3,4) vai sem compressão
  para a RAM (R5 achada direto nele). Amostras de 16–48 bytes de R3/R9/R10 não aparecem no disco.
- Ferramentas novas em `tools/fase1/`: `origem.py` (procura regiões da RAM na ISO), `afsnomes.py`, `afspastas.py`,
  `vifnosarquivos.py`.

## Próximos passos (atualizado)
1. Achar a rotina de descompressão no código gerado (quem lê os `.dat` de `pl/em/st` e escreve em R3/R9/R10) e
   rodá-la no PC para obter os modelos como ficam na RAM.
2. Com os arquivos descomprimidos: decodificar o pacote de malha de `cd8f` e `2cfd` (posição, UV, normal/cor, pesos)
   junto com o microprograma (`tools/r2/vudis.py`).
3. Achar quem encadeia os pacotes (tags de DMA para R3/R9/R10) e de onde vêm as matrizes (R1).

## Parte 3 (29/11 noite): formato dos pacotes de malha (medido no PC, mesma rodada: captura + RAM)
- As regiões R2–R10 são **listas de tags de DMA**: cada UNPACK vem no campo de VIF da tag (TTE) e os **dados ficam em
  outro endereço**, apontado pela tag REF (ex.: `0x30000008` = REF de 8 qwords, seguido do endereço `0x017CC0A0`). A
  captura agora grava os dois: `U opcode num imm endereço-do-comando endereço-dos-dados` (`patches/R2-vu1trace.patch`).
- Ferramenta `tools/fase1/lote.py <captura> <ramdump> <programa> [lote] [n]`: decodifica um lote.
- **Lote do `2cfd` (personagem com esqueleto, hipótese forte):** V4-32 ×2 (cabeçalho com modelos de tag GIF);
  V4-32 ×32 posição em float (+ 4º valor 0/1/0x8000 de marcador); V4-8 ×32 com sinal (normal); V4-8 ×32 (cor RGBA,
  128 = 1,0); V2-16 ×32 (UV em 4.12: 2048 = 0,5); **V4-8 ×64 (2 por vértice: índices/pesos de osso, ex. 100,0,0,0)**.
  Dados em ~0x17cb000.
- **Lote do `cd8f` (malha sem esqueleto, cenário/objetos, hipótese):** V4-32 ×2 (cabeçalho); V4-16 ×40 posição em
  inteiro de 16 bits (4º valor −32768 = 0x8000: provável "não desenhar"/início de faixa); V4-8 ×40 cor com a luz já
  aplicada (12,12,12,128); V2-16 ×40 UV. Dados em ~0x12b9000.
- **Correção do palpite anterior:** o `2cfd` é o que tem esqueleto (personagens); o `cd8f` é o mais simples.

## Próximos passos (atualizado)
1. Ler os microprogramas `2cfd` e `cd8f` (`tools/r2/vudis.py`) para confirmar cada campo (escala da posição inteira,
   formato dos pesos, onde entram as matrizes dos ossos e a da câmera) e ver o que o VU1 calcula (luz, recorte).
2. Achar as matrizes: o UNPACK por lote da R1 e o que o `2cfd` lê além da malha (paleta de ossos).
3. Prova de conceito no PC: com a captura de um quadro, desenhar só as malhas do `2cfd` com GLES (posição × matriz)
   e comparar a silhueta com o quadro original.

## Parte 4 (29/11 noite): o que os microprogramas fazem (código, `tools/r2/vudis.py`)
- **`2cfd` (pele com esqueleto):**
  - Entrada 0: carrega da memória do VU1 a partir do qword 192: `vf1`–`vf4` (matriz da tela/projeção, usada com
    `DIV Q` por w), `vf9`–`vf12` (matriz de recorte, usada no `CLIPw`) e 8 vetores `vf25` (luz? hipótese).
  - Por vértice: **3 índices de osso** (`ILW.y/z/w`), **3 pesos inteiros × 0,01** (100 = 1,0), mistura das 3 matrizes
    de osso (cada uma com 4 qwords na memória do VU1, no endereço do índice), posição float transformada, **normal
    inteira × 1/127** (`0.00787402`) normalizada com `ERLENG`, UV em 4.12 (`ITOF12`), projeção e recorte.
- **`cd8f` (sem esqueleto):**
  - Entrada 0: carrega a partir do qword **0**: `vf1`–`vf4` e `vf9`–`vf12` (as mesmas duas matrizes), `vf15`–`vf17`
    e constantes.
  - Por vértice: posição inteira `ITOF0` × 0,01 multiplicada direto por `vf1`–`vf4` (hipótese: essa matriz já é
    modelo × câmera × projeção do objeto), cor `ITOF0`/`FTOI0`, UV 4.12, recorte, `XGKICK`.
- **Matrizes:** vêm no UNPACK por lote da região R1 (montada a cada quadro): para o qword 0 (`cd8f`) e 192 (`2cfd`).
  Ossos: matrizes na memória do VU1 apontadas pelos índices de cada vértice (de onde vêm: falta capturar).

## Próximos passos (atualizado)
1. **Prova de conceito no PC:** para um quadro capturado, reconstruir a memória do VU1 de cada lote (UNPACKs na
   ordem) e desenhar os vértices com GLES usando as próprias matrizes do lote (`vf1`–`vf4`), sem rodar o VU1.
   Comparar a silhueta com o quadro original (`gsfield-4945.ppm`).
2. Capturar de onde vêm as matrizes dos ossos do `2cfd` (UNPACKs fora da malha).
3. Medir quanto do tempo do VU1 é cada programa no R36H (para escolher por onde começar o nativo).

## Parte 5 (29/11 noite): primeira prova visual — vértices calculados SEM o VU1 (medido no PC)
- **Captura `PS2X_VU1_SNAP=<arquivo>`** (`patches/R2-vu1trace.patch`, desligada por padrão): antes de cada
  MSCAL/MSCNT grava a memória de dados do VU1 (16 KB) com o programa, TOP e ITOP. Registro de 24 + 16.384 bytes.
  `PS2X_VU1_SNAP_AFTER_S`, `PS2X_VU1_SNAP_MAX`. 6.000 registros logo depois da carga do state = 98 MB.
- **`tools/fase1/reconstroi.py`** refaz em Python a conta dos dois programas, a partir dessas entradas: pele com 3
  ossos (`2cfd`, matrizes no qword 192, vértice de 6 qwords) e malha sem esqueleto (`cd8f`, matrizes no qword 0,
  vértice de 3 qwords, posição × 0,01); projeção `(vf1*x + vf2*y + vf3*z + vf4) / w`.
- **Resultado:** 1.842 lotes do `2cfd` (44.520 vértices) e 3.103 do `cd8f` (103.288 vértices). Desenhados como pontos,
  **os personagens aparecem com forma e posição certas** (Gene e o inimigo), e o cenário mostra a fachada e o
  letreiro. Imagem: quadro 4930 | pontos | sobreposição (`prova/lado-4930.png`, fora do git).
- Limites desta prova: 6.000 registros cobrem vários quadros (os pontos se acumulam); o deslocamento da tela foi
  suposto (2048 − 256, 2048 − 224) e há uma pequena diferença de posição; o chão não aparece (deve ser outro
  programa, `4dfe`); ainda são pontos, não triângulos com textura.
- **Conclusão (medido):** o formato e as contas dos dois microprogramas principais estão entendidos o suficiente
  para gerar a geometria fora do VU1. É a base do renderizador nativo.

## Próximos passos (atualizado)
1. Separar exatamente um quadro na captura (marcar o fim do quadro no snapshot) e acertar o deslocamento da tela
   pelo XYOFFSET do GS; comparar ponto a ponto.
2. Desenhar triângulos (faixas, com o marcador 0x8000 de "não desenhar") e depois com textura e cor.
3. Incluir o `4dfe` (chão?) e o `390a`.
4. Levar a conta para um shader GLES dentro do runtime, atrás de uma variável, e medir no R36H.

## Parte 6 (29/11 noite): um quadro exato com triângulos, sem o VU1 (medido no PC)
- `PS2X_VU1_SNAP_FIELDS=<de>,<até>`: captura só os fields pedidos e grava uma marca ('V', startPC = vsync tick) a
  cada vblank, no mesmo ponto do `PS2X_GS_FIELD_DUMP` (`EeScheduler.cpp`); escritas sob trava.
- O jogo desenha em fields alternados (4941, 4943, 4945…): **876 lotes `cd8f` + 614 `2cfd` e 24,5 mil triângulos por
  quadro**; o quadro desenhado no field N aparece no dump do field N+1.
- **`tools/fase1/reconstroi2.py`**: um field exato; triângulos em faixa (tipo lido na tag GIF do lote: todos os 1.490
  lotes eram faixa, PRIM 4); marcador 0x8000 = não fecha triângulo; vértices fora da área de guarda (±1024 px)
  descartados; ordem por profundidade; cor do vértice.
- **Resultado (`prova/tri-4943.png`):** o quadro inteiro aparece com a geometria certa e no lugar certo: Gene e o
  inimigo (silhuetas e pose), as fachadas, o letreiro SALOON, as janelas, o caixote e o chão. O deslocamento da tela
  suposto (2048 − 256, 2048 − 224) bate com o quadro do jogo.
- Ainda faltam: texturas (tudo branco/cinza: só a cor do vértice), o `4dfe` (1.008 execuções por quadro: maior
  número de lotes; não incluído) e o `390a` (60).

## Próximos passos (atualizado)
1. Ler os registradores de textura de cada lote (tags GIF do cabeçalho) e aplicar a textura (da VRAM do GS).
2. Decodificar o `4dfe` e o `390a` (microcódigo + lote) e incluí-los.
3. Levar a conta para shaders GLES no runtime (atrás de uma variável) e medir o tempo no R36H.

## Parte 7 (29/11 noite): os quatro programas no mesmo quadro (medido no PC)
- **`4dfe` (código):** o início do microprograma é idêntico ao `2cfd` (matrizes no qword 192, vértice de 6 qwords,
  pele com 3 ossos); a diferença deve estar na parte de luz/cor do fim do laço. Reconstruído com o mesmo formato, ele
  cai exatamente no lugar. `390a` também foi desenhado com esse formato (14 lotes no quadro).
- **Quadro 4943 por programa** (`prova/prog-4943.png`, `reconstroi2.py --porprog`): `cd8f` 876 lotes = cenário de
  fundo; `2cfd` 614 = o inimigo, o corpo do Gene **e** peças fixas do cenário (sacada, janelas, vigas); `4dfe` 233 =
  partes do Gene (frente do casaco); `390a` 14 = um detalhe nas costas/mão do Gene. Total: 1.737 lotes, 27,4 mil
  triângulos, todos em faixa.
- **Texturas não vêm nos lotes (código):** o cabeçalho de cada lote é uma tag GIF com PRE=1, PRIM = faixa com
  IIP/TME/FGE/ABE (0x7C) e 3 registradores (ST, RGBAQ, XYZF2). TEX0/CLAMP/ALPHA são enviados antes, por outros pacotes
  (PATH2 `DIRECT` ou PATH3). Próximo passo: capturar esses registradores por lote.

## Parte 8 (29/11 noite): de onde vem o estado de textura (medido no PC)
- O snapshot grava também cada pacote `DIRECT` do VIF1 (registro 'D'; `tools/fase1/direct_an.py` decodifica as
  escritas A+D). No quadro 4943 (1.837 lotes): `TEX0_1` 375, `TEXFLUSH` 375, `TEST_1` 222, `ALPHA_1` 221,
  `CLAMP_1` 213, `TEX1_1` 198, `ZBUF_1`/`PRIM` 58, `FRAME_1` 44; e **321 envios de imagem à VRAM** no mesmo quadro
  (`BITBLTBUF`/`TRXPOS`/`TRXREG`/`TRXDIR` + IMAGE: paletas 8×2 e texturas 32×32 a 128×64).
- Conclusão: o estado de textura/blend é escrito pelo PATH2 entre os lotes, na mesma ordem, e as texturas são
  trocadas na VRAM durante o quadro. Reproduzir isso em Python exigiria refazer a VRAM do GS; o GS raster do runtime
  já faz isso.
- **Próximo passo proposto (fase 2):** dentro do runtime, nos lotes de `2cfd`/`4dfe`/`390a`/`cd8f`, calcular os
  vértices com a conta validada (em C++ ou shader) e entregá-los direto ao GS raster como primitivas, com o estado
  atual do GS (TEX0, ALPHA, TEST…), sem executar o microprograma nem montar o pacote GIF. É o "cenário 2" da Fase 0
  (o VU1 era 53% da GameThread no R36H: 137 ms de 257 ms por field). Validar quadro a quadro contra o caminho atual.

# Fase 2 (29/11 noite): ponto de partida

- **Já existe VU1 nativo** (`docs/r2/estado-vu1-nativo.md`): `2cfd:520`, `4dfe:520`, `cd8f:20c0/2338/2378` em C++,
  idênticos byte a byte, ligados com `PS2X_VU1_NATIVE=replace` (usado em todas as rodadas). Ganho medido no PC: −7,7%
  no VU1. Falta `cd8f:358` (~25% do VU1).
- **Medido no PC (llvmpipe, perfil por seções, `PS2X_BENCH=1 PS2X_PROF=1`):** GameThread **gs-wait 95,3%**, vu1 2,0%,
  ee 1,6%. No PC o gargalo é inteiro no GS (thread do GS + GPU emulada).
- **Medido no aparelho (logs da N, 100 s):** GameThread ~52%, GSThread ~38% de um núcleo, GPU 62–75%: ninguém no
  limite, sinal de espera entre as partes (hipótese).
- **Consequência para a fase 2:** acelerar o VU1 sozinho não ajuda; o alvo é tirar trabalho da thread do GS (conversão
  de vértices na CPU, decodificações, esperas). A forma proposta: para os lotes dos programas conhecidos, mandar ao GS
  raster os dados de entrada do VU1 e fazer pele/transformação/projeção no **vertex shader** da Mali, sem pacote GIF e
  sem conversão por vértice na CPU. Primeiro medir no aparelho onde a GameThread espera.
- **Pacote GodHand-R2-raster-823217fd.zip** (~7,5 min, 5 rodadas de 60 s): N (controle), P (perfil por seções),
  S (`CLUTSKIP`), C (`CLUTSKIP` + `CLUTBAR`), C2 (repetição de C).

## Resultado no aparelho — 823217fd (29/11 noite; medido)
| rodada | fields/s | ms/field | imagem |
|---|---|---|---|
| N (controle) | 1,866 | 535,8 | certa |
| S (`CLUTSKIP`) | 1,855 | 539,1 | certa |
| C (`CLUTSKIP` + `CLUTBAR`) | 1,872 | 534,3 | certa |
| C2 (repete C) | 1,866 | 536,0 | certa |
| P (perfil, `PS2X_BENCH=1 PS2X_PROF=1`) | 0,5 | — | — |

- **CLUT: sem ganho** (dentro do ruído). `CLUTSKIP` corta flushes vazios (622 → ~185), mas o tempo não muda. Ficam
  desligados.
- **Rodada P não representa o modo normal:** com `PS2X_BENCH=1` o GS foi para a CPU (GPU 0%, GSThread 100%). Ainda
  assim: GameThread `gs-wait` 90,4%, vu1 4,1%, ee 2,6%, dispatch 1,1%, gif 1,1%. Para medir as seções com o GS raster
  é preciso separar o perfil do modo bench (o bench muda o GS).
- **Onde vai a thread do GS (N, ~60 s de luta):** 22,9 s esperando a fila do compute; **14,9 s pelo motivo 1** (sprites
  de pós-processamento que leem o próprio alvo, ainda no compute) e 7,8 s pelo motivo 6 (CLUT e uploads).
- **Leitura para a fase 2:** o renderizador nativo de malhas não remove o motivo 1 (são pós-efeitos, não malhas do
  VU1). O maior custo medido hoje é esse motivo 1. Caminho conhecido: ler o alvo direto na GPU (técnica do PCSX2,
  `docs/r2/pcsx2-aproveitamento.md`), sem gravar na VRAM e sem redecodificar — o que fez o REGIONTEX perder.

## Sprites que leem a própria imagem: RTTEX (29/11 noite; `patches/R2-rttex.patch`)
- **O que são (medido, `PS2X_GS_RASTER_WHY8=1`):** 52 de 60 primitivas do motivo 8 leem o próprio alvo
  (`tbp0 0x2800` = `fbp 0x140`, `tbw 8`) como **PSMT8H** com paleta em `0x1C04` (CT32) e escrevem só o alfa
  (`fbmsk 00FFFFFF`), tela inteira em faixas: **alfa novo = paleta[alfa antigo]**. Os outros 8 leem o Z (`0x1F00`,
  PSMZ16S) como textura.
- **`PS2X_GS_RASTER_RTTEX=1` (código):** quando a textura é o próprio alvo (mesmo endereço e largura; PSMCT32 ou
  PSMT8H), um compute gera as 256 cores com o mesmo `rClut` da decodificação, e um passe de fragmento monta a textura
  lendo o alvo (cor, ou paleta[alfa]); o sprite segue pelo raster com REGION_CLAMP no shader. Sem gravar na VRAM do
  PS2 e sem o compute.
- **PC (medido):** motivo 1: 3.795 flushes (7,0 s) → 0; primitivas no compute 5.520 → 1.368. O passe custou 14 s
  (3.192 vezes, ~4,4 ms cada no llvmpipe). Imagem: 4945 com o perfil certo; faixa 4940–4960 contra o padrão: máx 83
  níveis, 0,008% > 16 (ruído A/A desta rodada: máx 2) — muda ~18 pixels por quadro.
- **`RTTEX=2` (reaproveitar a cópia entre as faixas): descartado** — custo cai para 0,6 s, mas a imagem quebra
  (1,69% > 16, máx 223): as faixas dependem umas das outras.
- **Pacote GodHand-R2-raster-a5f3d8e7.zip:** N, T (`RTTEX=1`), Tb; 60 s cada, ~4,5 min.

### Resultado no aparelho — a5f3d8e7 (RTTEX; 29/11 noite; medido)
| rodada | fields/s | ms/field | quadros/s | quadro 4945 |
|---|---|---|---|---|
| N (padrão) | 1,920 | 520,9 | 1,037 | certa |
| T (`RTTEX=1`) | **2,126** | **470,3** | 0,891 | certa, **idêntica à N** |
| Tb (repete T) | 2,102 | 475,9 | 0,880 | certa, idêntica à N |

- **Ganho: +10,1%** (média T/Tb 2,114 contra 1,920 na mesma sessão), bem acima do ruído T×Tb (1,2%).
  **Novo melhor resultado com imagem certa: 2,114 fields/s (473 ms/field).**
- Motivo 1: 2.035 flushes, **14,8 s → 0**. Primitivas no compute 2.960 → 984. Flush do compute total 22,6 s → 12,9 s.
- O passe novo custou **3,3 s** no Mali (2.296 vezes, ~1,45 ms cada; no PC eram ~4,4 ms).
- O que pesa agora: **motivo 6** (CLUT e uploads antes de decodificar) subiu para 12,8 s (CLUT 8,0 s).
- Próximos passos: tornar `RTTEX=1` padrão e incluir no cumulativo; atacar o motivo 6 (paleta na GPU, técnica do
  PCSX2) e os 8/60 sprites que leem o Z como textura.

## Medição para a fase 2 — e323df36 (RTTEX padrão; 29/11 noite; medido no R36H)
- `PS2X_PROF=2` (`ps2_prof.h` + relatório `[gs-prof]` no raster): contadores por seção da GameThread **sem** o modo bench
  (o bench roda sem janela e sem GPU). Custo medido: ~7% (P2 2,182 contra N 2,334).
- **N (padrão com RTTEX): 2,334 fields/s, 428,5 ms/field** nesta sessão; quadro 4945 certo (P2 idêntico a N).
- **GameThread na luta (linhas estáveis):** gs-wait 43–44%, **vu1 25,5%**, ee 21–22% (dispatch/sched dentro), **gif
  6,2%**, **vif 2,5%**, iop 0,5–0,7%. GSThread 49,8% de um núcleo; "conversão (só CPU)" 11,7 s em ~60 s; flush do
  compute 12,3 s (motivo 6: CLUT/uploads).
- **Leitura:** no aparelho o caminho das malhas pesa (~34% da GameThread em VU1+GIF+VIF; no PC era ~2%), e a thread do
  GS gasta muito convertendo vértices. As malhas na GPU atacam as duas pontas.

## Fase 2: desenho das malhas na GPU (proposta)
1. **Onde entra:** no lugar da execução nativa dos lotes `2cfd:520`/`4dfe:520` (e depois `cd8f`), em vez de calcular os
   vértices e fazer XGKICK, a GameThread empacota a **entrada do VU1** do lote (vértices de 6 qwords, matrizes dos ossos
   usadas, matrizes e luzes do cabeçalho, tag GIF) e manda pela mesma fila do GS, na ordem, com o estado atual do GS.
2. **Na thread do GS:** um compute shader faz a conta do microprograma (pele de 3 ossos, normal, 3 luzes, projeção,
   recorte e bit ADC/face) e grava os vértices já no formato dos runs do raster (11 floats) num buffer, mais a lista
   de triângulos (faixa com ADC). O raster desenha com esse buffer, pelo mesmo caminho de textura/blend/Z.
3. **Validação:** o caminho atual continua sendo a referência (troca por variável); comparar quadros na faixa
   4940–4960 contra o ruído A/A; o resultado do compute não precisa ser bit a bit (tolerância de imagem certa).
4. **Primeira fatia:** `2cfd:520` e `4dfe:520` (mesmo código; personagens e peças), atrás de `PS2X_GS_NATIVE_MESH=1`.
   Depois `cd8f`.

## Fase 2 — especificação por vértice do `2cfd:520`/`4dfe:520` (código: `vu1_native_4dfe.inl`, sem o pipelining)
Memória do VU1 em qwords; `b = TOP + 2 + 6k` é o registro do vértice k; `C[n]` = qword n do cabeçalho.
- **Entrada do vértice k:** `P = b+0` (posição float xyz; `P.w` bruto: bit 0x8000 = ADC de entrada, bits 0x7FFF =
  paridade da faixa), `col = b+1` (RGBA inteiro), `uv = b+2` (xy inteiro 4.12), `ossos = b+3` (y, z, w = endereços
  de 3 matrizes de 4 qwords), `pesos = b+4` (xyz inteiro × 0,01), `nrm = b+5` (xyz inteiro × 1/127).
- **Pele:** `M = Σ peso_i × Osso_i` (4 linhas); `mundo = M0·x + M1·y + M2·z + M3`; `n = M0·nx + M1·ny + M2·nz`
  (w = 1).
- **Tela:** `t = C192..195 × mundo`; `Q = 1 / t.w`; `tela = t × Q`; recorte: `c = C196..199 × mundo`, flags CLIP de
  `c` contra `|c.w|` (6 bits por vértice).
- **Luz:** `l = max(L × n, 0)` com `L` = colunas `C200`, `C201`, `C202` (3 luzes); `luz = C204·l.x + C205·l.y +
  C206·l.z + amb`, `amb = C207` (o prólogo faz 8 LQI seguidos em vf25, de C200 a C207, e fica o último; código);
  `cor.rgb = min(col.rgb × C203.rgb × luz, 255)`; `cor.a = min(col.a × C203.a × amb.w, 255)`; FTOI0.
- **ST:** `st = (uv × 1/4096 + C211.xyz) × Q` (z = 1 + C211.z antes do × Q).
- **XYZ:** `FTOI4(tela.xyz)`, `w = FTOI4(C201.w)` (neblina).
- **Não desenhar (ADC):** `vi1 = (flags CLIP dos vértices k, k−1, k−2 & 0x3FFFF) ≠ 0` OU `P.w & 0x8000` OU face:
  `d20 = tela(k−2) − tela(k−1)`, `d21 = tela(k) − tela(k−1)`; produto vetorial na ordem (d20 × d21) se
  `P.w & 0x7FFF == 0`, senão (d21 × d20); o **sinal de z** marca de costas. Com ADC, `XYZ.w = (FTOI4 C201.w + 0x8000)`.
  Os dois primeiros vértices usam as telas anteriores guardadas nos qwords 215/216 e o registrador de clip do VU.
- Para o shader: cada vértice depende só dos seus dados, das duas telas anteriores e dos clips anteriores →
  um invocation por vértice, lendo também k−1 e k−2.

## Fase 2, fatia A — faixa nativa (`PS2X_GS_NATIVE_STRIP=1`; `patches/R2-faixa-nativa.patch`; 30/11)
- **Por que antes da pele na GPU (código):** o VU1 guarda estado entre lotes (qwords 215/216, registrador de clip,
  vf/vi finais), então tirar a conta da CPU exige cuidar desse estado. A fatia A mantém o VU1 nativo calculando e
  ataca só o caminho do pacote: leitura do GIF registrador por registrador na GameThread (gif 6,2%), um registro da
  fila por vértice e a conversão por primitiva na thread do GS (11,7 s em ~60 s). O encanamento (comando na fila,
  estado do GS, run do raster) é o mesmo que a fatia B (pele na GPU) vai usar.
- **Como funciona (código):**
  1. `native4dfeReplace` liga `g_vu1NativeStripKick` em volta do XGKICK; `finishXgkick` manda o mesmo pacote pelo
     mesmo caminho (`submitGifPacket` PATH1, mesma ordem com PATH2/PATH3) com um qword de marca na frente
     (`kGsNativeStripMarkLo/Hi` em `gs_types.h`).
  2. `GS::processGIFPacket` reconhece a marca. Se o pacote é um tag só, PACKED, EOP, PRE, 3 registradores ST/RGBAQ/XYZF2
     e triângulo/faixa/leque, `processNativeStripUnlocked` escreve o PRIM, monta o estado (`buildDrawBatch(0)`), chama
     `SubmitNativeStrip` e deixa ST/RGBAQ e a fila de vértices como o caminho normal deixaria. Senão, tira a marca e
     segue pelo caminho normal.
  3. `GSThreadedBackend` leva a faixa num registro só (`Op::NativeStrip`: estado + NLOOP × 48 bytes).
  4. `GSGpuBackend::SubmitNativeStrip`: com o estado pronto para o raster, o 1º triângulo passa pelo `rasterSubmit` e os
     outros só são convertidos e somados ao mesmo run (`rasterAppendTriangle`, mesma conta). Fora disso (compute,
     shadow, field skip), um `Submit` por triângulo, igual ao frontend (`GSNativeStrip::forEachTriangle`).
- **Esperado (hipótese):** menos GameThread (gif) e menos conversão na thread do GS; imagem idêntica (mesmos números
  por vértice).
- **PC (medido, 90 s cada, `GLCHECK=1`):** 65.537 faixas aceitas (27,2 vértices cada), **0** pelo caminho normal;
  GLCHECK 0 problemas. 4945 contra a referência do compute: 0,097% > 16 (o perfil certo do PC). Faixa 4940–4960 N × F:
  6 idênticos, 15 diferentes, máx 47 níveis, pior 0,003% > 16 (ruído A/A medido antes: máx 36–73, ≤ 0,005%). A
  "conversão (só CPU)" por primitiva ficou igual no llvmpipe (~45 µs, inclui decodificar texturas): no PC não dá para
  ler ganho; vale o aparelho.
- **Pacote GodHand-R2-raster-a5c26cff.zip** (~6 min): N, F (`NATIVE_STRIP=1`), F2 (repete), FP (F + `PROF=2`).
  Instalado direto no cartão.

### Resultado no aparelho — a5c26cff (faixa nativa; 30/11; medido no R36H)
| rodada | fields/s | ms/field | quadros/s | quadro 4945 |
|---|---|---|---|---|
| N (padrão) | 2,204 | 453,7 | 1,102 | certo (0,079% > 16) |
| F (`NATIVE_STRIP=1`) | **2,293** | **436,2** | 0,970 | **idêntico ao N** |
| F2 (repete F) | 2,279 | 438,8 | 0,993 | idêntico ao N |
| FP (F + `PROF=2`) | 2,217 | 451,1 | 0,934 | idêntico ao N |

- **Ganho: +3,7%** (média F/F2 2,286 contra N 2,204, mesma sessão); ruído F × F2: 0,6%. Quadros 4945 e 4946 de
  todas as rodadas idênticos byte a byte ao N.
- **GameThread (FP contra a P2 da e323df36):** gif 6,2% → **3,8%**; vu1 25,5% → 25,4% (esperado: a conta continua);
  XGKICK + entrega por chamada 31 µs → 15–21 µs.
- A N desta sessão (2,204) ficou abaixo da N da e323df36 (2,334): variação entre sessões (temperatura/frequência,
  hipótese); vale a comparação dentro da sessão.
- Thread do GS: "conversão (só CPU)" não caiu de forma legível (N 9,9 s, F 11,2 s, contadores cumulativos com
  durações diferentes); o ganho medido veio da GameThread.
- O que pesa agora na GameThread: vu1 ~25% (a conta da pele/projeção) e gs-wait ~40%. Próximo passo natural: fatia B
  (a conta do `2cfd/4dfe:520` na GPU), que precisa reproduzir o estado que o VU1 guarda entre lotes.
- **Faixa nativa virou padrão (30/11):** `PS2X_GS_NATIVE_STRIP=0` desliga. Cumulativo novo (anterior guardado como
  `R2-arvore-completa-e323df36.patch`); PC: GLCHECK 0 problemas, 4945 igual ao da F.

## Fase 2, fatia B — conta do `2cfd/4dfe:520` na GPU (em andamento, 30/11)
- **Teto (medido no R36H, logs F/FP da a5c26cff):** ~57 mil chamadas por rodada de 60 s; a conta nativa custa
  68–72 µs por chamada (~2,5 µs por vértice), ~3,9 s no total; entrega do pacote ~17 µs.
- **Ideia:** a GPU calcula os vértices; a CPU roda só os **últimos K vértices** de cada lote (a "cauda"), o que basta
  para deixar o estado do VU1 (registradores, clip, QW 215/216) como a conta inteira deixaria. Custo esperado na CPU:
  ~5 vértices em vez de ~27 (hipótese: ~70 → ~20 µs por chamada).
- **Passo 1 feito — `Native4dfe.skip` + `PS2X_VU1_TAILCHECK=K` (código; PC, medido):**

  | K | chamadas | vf | vi | ACC | Q, I | clip | P | sticky | memória |
  |---|---|---|---|---|---|---|---|---|---|
  | 2 | 20.480 | difere | difere | igual | igual | 28 | difere | difere | difere |
  | 3 | 24.576 | igual | igual | igual | igual | 28 | difere | difere | difere |
  | 5 | 16.384 | **igual** | **igual** | **igual** | **igual** | **igual** | difere (90%) | difere (91%) | só saída |

  - A memória com K=5 só difere no bit ADC (0x8000 do XYZ.w) de dois vértices **dentro da saída** (o 1º e o 2º da
    cauda, que olham as telas/clip dos vértices pulados). Na fatia B a saída não vai ao GS (quem desenha é a GPU).
  - **P:** o ERLENG está só no prólogo (comprimento da normal do 1º vértice processado). **Sticky:** as flags de
    zero/sinal acumulam sobre todos os vértices. Hipótese: nenhum programa lê P nem as sticky antes de escrever;
    a ser confirmado pela imagem (o teste final é a imagem).
- **Passo 2 feito — conta rápida + cauda exata (`PS2X_VU1_CAUDA=K`; `patches/R2-cauda-vu1.patch`; código + PC
  medido):** antes da GPU, uma versão "rápida" na CPU: `native4dfeFast` faz cada vértice sem o pipelining e sem as
  flags (menos o teste de face, que usa o mesmo `nF` exato), na mesma ordem de operações. Escreve a saída igual ao
  programa e devolve as telas 215/216, o clip e o P do 1º vértice; a versão exata roda só nos K últimos vértices,
  semeada com esse histórico.
  - `PS2X_VU1_FASTCHECK=1` (rápida contra a exata, 20.480 chamadas, 496.116 vértices): **100% idênticos** (ST, RGBA,
    XYZ, ADC) e telas/clip finais iguais.
  - `PS2X_VU1_TAILCHECK=1` semeado (16.384 chamadas): vf, vi, ACC, Q/P/I, clip, MAC, **status final** e os 16 KB da
    memória do VU **idênticos** em todas. (As sticky internas da versão nativa diferem por lane, mas o status que
    sai é o mesmo.) Com K=1 basta.
  - Quadros (PC, 90 s, `GLCHECK=1`): 4945 com 0,097% > 16 (perfil certo); faixa 4940–4960 N × C: 19 idênticos, 2 com
    1 nível em poucos pixels (ruído do llvmpipe; os vértices são idênticos). GLCHECK 0 problemas.
  - Tempo no PC: conta do 4dfe 9,0 → **5,6 µs por chamada** (rápida 4,3 + último vértice exato ~1,4). No R36H a
    exata custa ~2,5 µs por vértice: o ganho lá ainda não foi medido.
- **Pacote GodHand-R2-raster-f638c28e.zip** (~6 min): N, C (`CAUDA=1`), C2 (repete), CP (C + `PROF=2`). Instalado no
  cartão.
- **Resultado no aparelho — f638c28e (medido):** imagem idêntica ao N em todas as rodadas; conta do 4dfe 66 → 41 µs por
  chamada; fields/s N 2,361, C 2,279, C2 2,278 (CP 2,205 com perfil). O N rodou primeiro e frio (54 °C no início); as
  outras a 76–80 °C, a C2 com a CPU a 1,3 GHz e a GPU a 400–480 MHz: a ordem favorece o N (hipótese). A partir daqui
  as rodadas são intercaladas.

## Fase 2, fatia B — malha na GPU (`PS2X_GS_NATIVE_MESH=1`; `patches/R2-malha-gpu.patch`; 30/11)
- **Como funciona (código):**
  1. `native4dfeReplace` (4dfe/2cfd:520, faixa de triângulos com o tag de sempre): monta a **entrada do lote**
     (cabeçalho de 22 qwords com vf1–4, vf9–12, vf25, C200–C206, C211, vi3/vi8; os registros de 6 qwords; os ossos
     usados) e não faz XGKICK. A versão exata roda só no último vértice, semeada pela conta rápida (P do 1º vértice,
     telas e clip dos 3 anteriores): estado do VU idêntico.
  2. A entrada vai com uma marca própria pelo mesmo `submitGifPacket` (ordem com PATH2/PATH3). O frontend escreve o
     PRIM, monta o estado e chama `SubmitNativeMesh`; a fila leva num registro só (`Op::NativeMesh`).
  3. `GSGpuBackend::SubmitNativeMesh`: com estado de raster, um triângulo degenerado de mentira monta o run (textura,
     alvos) e os vértices do lote ficam **reservados** no VBO; em `rasterDraw`, depois do upload, **um dispatch** do
     compute da malha (um grupo por lote, 64 invocações) calcula os vértices e grava direto no VBO (área suja = scissor).
  4. Fora disso (outro tipo de primitiva, FST, compute, shader que não compilou, ou `PS2X_GS_MESH_GPU=0`): a mesma conta
     na CPU (`GSNativeMesh::compute`, em `gs_backend.h`) e segue como faixa.
- **PC (medido, 90 s cada, `GLCHECK=1`):** 24.872 lotes na GPU (24,6 vértices cada), GLCHECK 0 problemas; conta do VU1
  na GameThread 9,1 → 3,9 µs por chamada. Quadro 4945 contra a referência: 0,099% > 16 (perfil certo 0,097%). Faixa
  4940–4960 N × M: 21 diferentes, pior 0,007% > 16, máx 113 níveis (≈20 pixels por quadro: a GPU arredonda para o mais
  próximo, o VU para zero, e o XYZ muda 1/16 de pixel nas bordas). N × MC (conta na CPU do GS): 15 idênticos, pior
  0,005%.
- **Revisão do código (30/11):** só `rasterDraw` limpa runs e vértices (os vértices reservados não ficam órfãos); o
  Mali tem 70 pontos de ligação de SSBO (35 no compute) e o remapeamento desligado, então os pontos 16–19 valem; o
  shader usa 4 blocos; se não compilar no Mali, o log diz `[gs-malha] ... falhou` e a conta fica na CPU.
- **Pacote GodHand-R2-raster-e98dba04.zip** (~6 min): N, M, N2, M2 (intercalado). Instalado no cartão.

### Resultado no aparelho — e98dba04 (malha na GPU; 30/11; medido no R36H)
| rodada | fields/s | ms/field | quadros/s | quadro 4945 |
|---|---|---|---|---|
| N | 2,266 | 441,3 | 1,027 | certo (0,079% > 16) |
| M (`NATIVE_MESH=1`) | 2,194 | 455,7 | 1,379 | certo (0,080%); contra o N: 0,001% > 16, máx 21 |
| N2 | 2,212 | 452,1 | 0,931 | idêntico ao N |
| M2 | 2,110 | 474,0 | 1,417 | idêntico ao M |

- **A malha funciona no Mali** (24.725 lotes, 24,6 vértices cada, dispatch ~0,59 ms) e a imagem está certa, mas ficou
  **−4,0%** (M/M2 2,152 contra N/N2 2,239). Fica desligada.
- GameThread: conta do 4dfe 69 → 33 µs por chamada. Mas a chamada inteira (conta + envio) foi de ~85 para ~350 µs,
  porque o envio passou a esperar a fila do GS: a espera só mudou de lugar.
- **Onde está o limite (medido):** GameThread ~59% de um núcleo, GSThread ~45–48%, GPU 55–60%: ninguém no limite. A
  thread do GS passa **~11–14 s por minuto esperando o compute** antes de CLUT (6,4–8,5 s) e transferências (~4 s), e
  a GameThread espera por ela. Tirar trabalho da GameThread (faixa, cauda, malha) não acelera enquanto essas esperas
  existirem.
- Thread do GS com malha: cada `rasterDraw` ficou ~25% mais caro (0,76 → 0,98 ms). Causa provável (hipótese): o
  `MemBarrier(kAllBarriers)` depois do compute da malha, a mesma barreira geral que o código já evitava antes do
  desenho no Mali. Conserto barato: usar só o bit de atributo de vértice (0x1).
- **Próximo alvo (medido como o maior):** as esperas do motivo 6 (CLUT e transferências antes de decodificar), com a
  paleta na GPU (técnica do PCSX2, `docs/r2/pcsx2-aproveitamento.md`).

## Esperas entre a GameThread e o GS (30/11)
- **Correção da leitura acima (código):** os 11–14 s do "flush do compute" não são espera da GPU ("espera do anel" 0,1
  ms); são tempo de CPU da thread do GS no driver (dispatch, `MemBarrier(ALL)`, uploads), ~1,7 ms por flush, ~48
  flushes por field.
- **Achado (medido + código):** a soma bate com o tempo do field: GameThread trabalha ~53% e espera o GS ~47%; GSThread
  trabalha ~48%. As duas quase não trabalham ao mesmo tempo. Causa provável (código): **todas as rodadas usam
  `PS2X_GS_ASYNC_PRESENT=0`**: cada `Present` vai à fila por `RunOnWorker` (a GameThread espera o GS terminar tudo) e
  faz `readData` (a thread do GS espera a GPU terminar tudo). O padrão do jogo (`main.cpp`) é o modo assíncrono 2.
  O `=0` vinha das rodadas de validação: o `PS2X_GS_FIELD_DUMP` grava a imagem apresentada, que no modo assíncrono sai
  uma apresentação atrasada.
- **Teto se as duas trabalhassem em paralelo (hipótese, dos números medidos):** field ≈ max(GameThread ~240 ms,
  GSThread ~216 ms) em vez de ~450 ms: até ~1,9x (2,2 → ~4 fields/s, ~2 fps de jogo).
- **Rodadas (mesmo binário e98dba04; só o script):** N (`=0`), A (`=2`), N2, A2, com `PS2X_GS_WAIT_STATS=1`. A imagem
  certa é a da N (o desenho é o mesmo nos dois modos).

### Resultado no aparelho — apresentação assíncrona (30/11; medido)
| rodada | fields/s | ms/field | GPU carga média | freq. média da GPU |
|---|---|---|---|---|
| N (`=0`) | 2,273 | 439,9 | 63% | 520 MHz |
| A (`=2`) | 2,228 | 448,8 | 72% | 495 MHz |
| N2 | 2,224 | 449,7 | 82% | 460 MHz |
| A2 | 2,215 | 451,6 | 72% | 482 MHz |

- **Sem efeito** (dentro do ruído): a hipótese da apresentação síncrona estava errada.
- `[gs-wait]` (janelas de 2 s): ~0,9–1,3 s de **fila cheia** (a GameThread esperando a thread do GS ter espaço) e 2
  drains de ~0,9 s cada (as apresentações, da thread da janela). Ou seja: **quem segura é a thread do GS**.
- CPU por thread na luta: GameThread ~50%, GSThread ~57%, IOPThread ~18%. GPU (devfreq do Mali-G31, 2 núcleos, um
  número só para os dois): **63–82% ocupada em média**, picos de 100%, frequência caindo de 520 para 400–480 MHz com
  o calor.
- **Pacote GodHand-R2-raster-c6b2deda.zip** (~3 min, diagnóstico): `[gs-ops]` (tempo da thread do GS por comando,
  relógio e CPU, e sem trabalho) e o perfil de GPU (`PS2X_GS_GPU_PROFILE=1`, agora com os desenhos do raster como
  "raster" e a decodificação de texturas como "rasterCompute"; relatório a cada 20 apresentações). PC: na janela de
  2 s a thread do GS passa ~1,4–1,9 s em `vertices` (conversão/submit) e ~0,45 s na faixa nativa.

## F1 no nível do modelo (03/12; método do Celosia/SotC no R36S; código)
Decisão do usuário em 03/12: seguir para o renderizador nativo, como o fork R36S do Celosia (amarqs182/celosia,
GPL-3.0), que desenha os modelos direto em GLES sem VU1/GIF/GS. Referência: `reports/Ports de SotC Guitar Hero e RE4.md`.

**Como o God Hand monta o quadro (código, lido no gerado):**
- **Lista de desenho = tabela de ordenação (OT) de cadeias de DMA, em camadas, com buffer duplo.** Objeto global em
  `0x754C80`; camadas em `+0xB00 + camada*8 + buf*4` (camada < 10; `buf` = bit 0 de `*0x7476B0`).
- **Inserção:** `func_0031A600(lista, camada, prioridade, pacote)` e `func_0031A650(...)` chamam `func_0014FF00`:
  a entrada da OT (`base + (tamanho − prioridade)*16`) vira um tag DMA NEXT para o pacote, e o tag final do pacote
  recebe o "próximo" antigo (estilo OT do PS1, ordenado por prioridade/profundidade).
- **Envio:** `func_0031A538` (chamada só pela `main`, `func_0030AC40`) escreve `D1_TADR` (0x10009030) com a cabeça da
  lista do buffer atual e `D1_CHCR` (0x10009000) = 0x145 (cadeia, início): **o quadro inteiro vai ao VIF1 numa cadeia
  só, uma vez por quadro**. É aí que o VU1/GIF/GS emulados entram hoje.
- **Quem põe coisas na lista (33 funções):** malhas (`cModel_queuePacket` 0x14C6B8, `cModel_Trans`,
  `cModel_Trans_screen`, `cModel_queueNodeKind4/6`, `cModel_Tag_set_rate`), 2D (`Gp_draw_line/poly3/poly4/polyFT4/
  polyG4`, `BuildGifPacket_2A5930`, `GifPacket_closeAndQueue`), sombra (`cObjBase_KageDraw`) e ~20 de efeitos
  (`func_0014B810`, `func_00150DC8`, `func_0015C410`, `func_002E83D8`, `func_002FA620`, `func_0030DAD8`...).
- `cModel_queuePacket(modelo, ...)`: pega a malha (`cModel_getMeshPtr`), escolhe camada 1/2/13 ou `modelo+0x2AC` pelos
  bits `0x4080` da malha (+0x380) e o tipo `modelo+0x2C0 == 10`, e insere com prioridade `modelo+0x70...`.

**Desenho proposto (hipótese, a validar na F2):**
1. Gancho em `func_0031A538`: em vez de mandar a cadeia ao VIF1, percorrer a OT na ordem (camadas e prioridades).
2. Pacote de malha conhecido (MSCAL para `cd8f`/`4dfe`/`2cfd`): conta nativa já escrita (fase 2) e desenho GLES
   direto, com **texturas em cache por endereço de origem na RAM + TEX0/CLUT** (sem decodificar da VRAM do GS a cada
   quadro: é onde está o grosso dos ~213 ms/field da thread do GS).
3. O resto (2D, efeitos raros) continua pelo GS atual enquanto não for coberto, com a ordem preservada.
4. Prova: quadro do field 4945 contra a referência; variável desligada por padrão.

**Próximos passos da F1:** formato do pacote de malha visto pela OT (registradores A+D de textura, uploads de
textura IMAGE dentro da cadeia), lista dos tipos de pacote por quadro (contagem por produtor) e quanto da tela cada um
cobre.

### Conteúdo de um quadro da lista (03/12; medido no PC; `tools/fase1/otwalk.py <ramdump> [buf]`)
Rodada: binário padrão, `PS2X_RAMDUMP=40,41`, luta (state do field 4931). O leitor percorre a cadeia de DMA a partir
da cabeça em `*(0x754C80 + buf*0x80)` e lê o fluxo do VIF1 e o fluxo do GIF (DIRECT) como contínuos.

| item por quadro | quantidade | bytes |
|---|---|---|
| tags de DMA | 16.283 | — |
| execuções do VU1 (MSCAL 0x0: 105, 0x2000: 52; MSCNT: 1.744) | 1.901 | — |
| UNPACK (dados de malha para o VU1) | 9.012 | 1.543 KB |
| cargas de microprograma (MPG) | 185 | 238 KB |
| DIRECT (GIF direto, sem VU1) | 1.728 | 1.986 KB |
| — dentro dele: **uploads de textura (IMAGE)** | **331** | **1.866 KB** |
| — dentro dele: pacotes PACKED / REGLIST | 1.439 / 110 | 85 KB / 6 KB |

- Registradores A+D mais usados: PRIM 613, TEX0_1 395, TEXFLUSH 388, CLAMP/TEX1 ~340, BITBLTBUF/TRXPOS/TRXREG/TRXDIR
  331 cada (= os 331 uploads).
- **Leitura (medido):** o jogo manda **~1,87 MB de textura por quadro** (331 uploads), quase todo o DIRECT. Na
  rodada do aparelho (e323df36/e98dba04) a thread do GS gasta o grosso em decodificar texturas, CLUT e
  transferências: bate com isto.
- **Hipótese principal da F2:** um cache de textura pelo **conteúdo** (hash dos bytes do upload + formato/CLUT) evita
  decodificar de novo o que o jogo reenvia todo quadro. Vale tanto para o renderizador nativo quanto, como passo
  intermediário, para o GS atual.
- Ressalvas: os dois buffers (0 e 1) e os dumps 40/41 deram a mesma lista; falta conferir em dumps mais distantes se
  a lista muda de quadro a quadro e quantos uploads repetem bytes idênticos (próxima medição).

### As texturas se repetem? (03/12; medido no PC; `otwalk.py <ramdump> 0 hashes.json`)
Mesma luta, dumps em +40, +47, +80 e +160 fields (hash BLAKE2 dos bytes de cada upload IMAGE).

| comparação | uploads | KB no 1º | mesmos bytes no 2º |
|---|---|---|---|
| +40 → +47 | 331 | 1.866 | **100%** |
| +40 → +80 | 331 | 1.866 | **90,1%** |
| +80 → +160 | 323 | 1.694 | **100%** |
| +40 → +160 | 331 | 1.866 | **90,1%** |

- Dentro de um quadro: 247 uploads distintos de 331 (1.156 de 1.866 KB): **~38% dos bytes são repetidos no próprio
  quadro**.
- **Leitura (medido):** o jogo reenvia quase as mesmas texturas todo quadro (90–100% dos bytes iguais entre quadros).
  Um cache por conteúdo decodificaria cada textura uma vez e reaproveitaria nos quadros seguintes.
- **Hipótese a medir no aparelho:** quanto dos ~213 ms/field da thread do GS é decodificação/CLUT/transferência
  desses uploads repetidos (a rodada D do pacote 68896935 tem `[gs-ops]` por comando).

## F2, passo 1 — cache de texturas por conteúdo (`PS2X_GS_RASTER_CONTENTGEN=1`; `patches/R2-texcache-conteudo.patch`; 03/12)
Aplicar por cima do cumulativo: `R2_EXTRA="R2-reescrita-lote1.patch R2-texcache-conteudo.patch" scripts/r2/r2.sh montar`.
Desligado por padrão.

**O que muda (código, `gs_gpu_raster.inc`):**
- A geração de cada bloco de 256 bytes escrito **por inteiro** numa transferência vira um hash do conteúdo
  (bytes + geometria + bloco), não um contador. Quando a mesma textura volta ao mesmo lugar, a geração volta ao valor
  de antes.
- Blocos escritos em parte (as paletas de 16 cores CT32 8x2, 4 por bloco): a identidade é a base + a lista dos
  pedaços escritos (retângulo + hash). Sobreposição parcial ou outro formato: base nova e única.
- A textura confere só os blocos que lê (e a escrita "grossa" das páginas: desenho, store), não a página inteira.

**Resultado no PC (medido, luta, 100 s, llvmpipe; `PS2X_GS_GLCHECK=1` sem problemas):**

| rodada | decodificações | por desenho | ms de decodificação por desenho | motivo "nova" | quadros 4945/4946 |
|---|---|---|---|---|---|
| controle A (cg0) | 33.030 | 0,177 | 0,083 | 30.208 | referência |
| controle A/A (a0) | 32.591 | 0,177 | 0,085 | 29.820 | diferença máx. 1 (ruído) |
| **contentgen (c8)** | 30.095 | **0,157 (−11%)** | **0,074 (−13%)** | **266** | **idênticos ao controle** |

- **Leitura (medido):** o motivo "textura nova por paleta diferente" sumiu (~30 mil → 266), mas quase tudo virou
  "páginas mudaram": o que ainda invalida as texturas são as marcações de página inteira do **store do alvo** e dos
  **desenhos que vão para o compute** (`rasterTouchDraw` marca o quadro inteiro). Parte disso é legítima (o jogo lê
  como textura o que acabou de desenhar).
- **Tentativa descartada:** marcar só o retângulo/os blocos gravados pelo store mudou a imagem (0,01% dos pixels,
  até 8 níveis): textura velha em uso. Desfeita.
- **Próximo:** medir no aparelho (thread do GS e ms/field) antes de investir mais; investigar quais texturas leem o
  alvo (efeitos) e se a marcação do `rasterTouchDraw` pode usar a caixa da primitiva sem perder exatidão.
