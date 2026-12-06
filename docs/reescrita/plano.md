# Reescrita das funções quentes do God Hand (decidido pelo usuário em 30/11)

Rótulos: **medido**, **código**, **terceiros** (fonte externa), **hipótese**.

## Por que este caminho
- **Fase 0 (medido):** sem nenhum gráfico, a GameThread gasta 82,6 ms por field e para em ~6 fps. Melhorar só o
  gráfico não passa disso.
- **Celosia (terceiros, `amarqs182/celosia`, GPL-3.0):** o SotC chega a ~32 fps no R36S porque reescreveu à mão as
  funções quentes do jogo (2.666 de 9.024 funções; 91,7% das chamadas; 79,6% do tempo da thread do jogo em código
  nativo), cada uma provada igual à original por teste diferencial, e trocou GS/VU1/VIF por um renderizador próprio.
  O recompilador "enxuto" (cache de registradores) deu menos de 1% para eles.
- O God Hand tem nomes em 4.452 das 10.603 funções geradas (código): `cModel_Trans`, `ObjTrans`, `MoveObj`,
  `IK_InverseKinematics`, `sceVu0*`...

## As três ferramentas
1. **Perfil das funções do jogo** (`PS2X_GUEST_PROFILE=<arquivo>`, `include/ps2_guest_profile.h`; feito 30/11): uma
   thread lê 1.000 vezes por segundo o `pc` e o `ra` do contexto do EE que está rodando e, com `PS2X_PROF=2`, a seção
   da GameThread (ee, vu1, gif, vif, gs-wait...). `tools/reescrita/perfil_funcoes.py` dá os nomes: tempo próprio de
   cada função, quem a chama e quanto VU1/GIF/espera ela dispara.
2. **Registro das funções nativas:** cada função reescrita entra no lugar da recompilada pelo endereço, pela tabela de
   despacho (`FunctionHooks::replace`, que já existe em `src/godhand/function_hooks.h`). Variável para desligar todas
   e para deixar algumas de fora.
3. **Teste diferencial:** na chamada testada, guarda registradores, os 32 MB da RAM e a scratchpad; roda a nativa;
   guarda o resultado; restaura; roda a recompilada (que segue valendo) e compara retorno (v0, v1, f0), os
   registradores que a função tem de preservar (s0–s7, fp, gp, sp, ra) e cada byte de memória. Todas as chamadas no
   começo, depois uma a cada N. **0 diferenças** é a condição para uma função ficar ligada.

## Como cada função é feita
1. Escolher pelo perfil do aparelho (tempo próprio, não as que só disparam VU1/espera).
2. Ler o código gerado (comentários com cada instrução MIPS) e a desmontagem; escrever a versão em C++ que faz o mesmo
   trabalho, lendo e escrevendo a RAM do jogo do mesmo jeito.
3. Teste diferencial no PC até 0 diferenças; RAM do EE igual byte a byte em +300/+900 fields (método da Fase 0).
4. Pacote no aparelho com a função ligada e desligada (rodadas intercaladas).

## Critérios
- Uma função só fica se: 0 diferenças no teste diferencial, quadro 4945 certo, e ganho medido (ou neutra e
  necessária para outra).
- Revisão a cada lote: se o tempo próprio do jogo não cair como o perfil previa, parar e reavaliar.
- O tempo que as funções **disparam** (VU1, GIF, VIF, espera do GS) não sai com esta reescrita: precisa do
  renderizador nativo (fase seguinte, a decidir).

## Estado
- 30/11: perfil feito e validado no PC (no PC a GameThread passa 96% esperando o GS: a lista certa vem do aparelho).
  Sinal no PC (hipótese): `func_002B4BC0` (10 instruções: lê um byte e chama outra), chamada pela `main`, com 18,7% do
  tempo próprio do jogo: pode ser o laço de espera da `main`.
- Pacote **GodHand-R2-raster-68896935.zip** (~4 min): G (perfil das funções + IOP real) e D (thread do GS e GPU).
- 30/11: **registro e teste diferencial feitos** (`include/runtime/godhand_nativas.h`,
  `src/lib/Kernel/godhand_nativas/`; instalados em `PS2Runtime::run`, com a tabela do jogo completa). Desligados por
  padrão: `PS2X_NATIVAS=1` liga, `PS2X_DIFFTEST=all` testa. Todo o código está em `patches/R2-reescrita.patch`.
- **1ª nativa: `sceVu0MulMatrix` @0x30A2E0** (escolhida para provar o caminho, não pelo ganho). PC, 60 s de luta,
  `PS2X_DIFFTEST=all PS2X_DIFFTEST_ALLREGS=1` (medido): 97.000 chamadas, **297 checagens completas, 297 iguais, 0
  diferentes** (todos os registradores, VU0 e os 32 MB de RAM).
- **Cuidado para as próximas:** o teste roda a nativa e depois a recompilada. Uma nativa que chama outras funções do
  jogo com efeito fora da RAM (DMA, GS, IOP, temporizadores) faria esse efeito duas vezes. Começar pelas funções que
  não chamam outras (folhas) e, nas outras, só quando as chamadas forem a funções sem esse efeito.

## Perfil no PC sem gráfico (03/12, medido no PC; não é o R36S)
- **Rodada:** árvore de 30/11 (`R2-arvore-completa.patch`), 150 s de luta (state antigo, field 4931).
  - Variáveis: `PS2X_GS_NULL=1 PS2X_VU1_NATIVE=replace PS2X_PROF=2 PS2X_GUEST_PROFILE=... PS2X_GUEST_PROFILE_START=25`.
  - 86.883 amostras; o EE rodou em 54,8% delas.
  - Por seção: ee 63,0%, vu1 28,9%, gif 4,6%, vif 2,6%, iop 0,9%.
- **As 2 primeiras (63,5% do tempo próprio) são espera, não trabalho (código).**
  - `func_0030AC40` (laço principal) gira em 0x30add8–0x30adec chamando `func_002B4BC0`, até o contador em
    `0x753D80` alcançar o alvo em `s0+0x569`: é o limitador de quadros (espera de vblank).
  - No PC, sem gráfico, o jogo vai mais rápido que o tempo real e fica girando ali. Reescrever não ganha nada.
  - **Hipótese:** no aparelho, que é lento, esse laço quase não gira.
- **Trabalho de verdade (sem as 2 de espera): 10.958 amostras próprias**, contra 13.755 no VU1 nativo, que é maior que
  qualquer função do jogo.
  - A cauda é longa: 10 funções cobrem 26,1%, 50 cobrem 50,2%, 100 cobrem 65,2% e 200 cobrem 80,1%.

| # | função | % do trabalho próprio | instruções | chama outras? |
|---|---|---|---|---|
| 1 | `func_0031A538` (dispara o VU1: 13.755 amostras de vu1) | 9,52 | 50 | sim (3) |
| 2 | `func_00332398` | 3,84 | 104 | sim, incluindo indiretas (`jalr`) |
| 3 | `func_0012F750` | 2,11 | 307 | sim (5) |
| 4 | `sceVu0MulMatrix` (já reescrita) | 1,99 | — | — |
| 5 | `_send_to_iop` | 1,93 | — | — |
| 6 | `cIDBase_calcEntries` | 1,55 | 215 | sim (3) |
| 7 | `func_001F8AD8` | 1,41 | 200 | sim (5) |
| 8 | `cWorldLight_Move` | 1,29 | 570 | sim (14) |
| 9 | `sceVu0ApplyMatrix` | 1,26 | — | — |
| 10 | `ObjTrans` | 1,25 | — | — |
| 11 | `func_002A3930` | 1,17 | 29 | **não (folha)** |
| 12 | `cModel_Trans` | 1,08 | — | — |

- **Leitura (hipótese):** cada função vale ~1–4% do trabalho do jogo. Ganho grande exige dezenas ou centenas de
  funções, como no Celosia. O VU1 pesa mais que tudo isso junto: 13.755 amostras contra 10.958.
- A lista certa continua sendo a do aparelho (a rodada G do pacote 68896935 mede isso no R36S).

## Lote 1 (03/12, PC): `func_002A3930` e o que ela ensinou
- **Nativa nova:** `func_002A3930` @0x2A3930, uma folha de 29 instruções. Transforma um ponto pela matriz em
  vf4..vf7 e grava os flags de clipping em v0.
  - Código em `patches/R2-reescrita-lote1.patch`, aplicado por cima do cumulativo:
    `R2_EXTRA="R2-reescrita-lote1.patch" scripts/r2/r2.sh montar`.
- **Teste diferencial (medido, PC, 90 s, `PS2X_DIFFTEST=all PS2X_DIFFTEST_ALLREGS=1`):**

  | função | chamadas | checadas | diferentes |
  |---|---|---|---|
  | `func_002A3930` | 1.486.191 | 1.686 | **0** |
  | `sceVu0MulMatrix` | 2.153.000 | 2.353 | **0** |

- **Ganho (medido, PC, 150 s, perfil com nativas desligadas × ligadas, rodadas em paralelo):**

  | função | amostras desligada | amostras ligada | mudança |
  |---|---|---|---|
  | `sceVu0MulMatrix` | 248 | 178 | −28% |
  | `func_002A3930` | 124 | 123 | **0%** |
  | trabalho próprio total (sem o laço de espera) | 14.327 | 14.123 | −1,4% (dentro do ruído) |

- **Lição (código):** numa folha pequena, o código gerado já é quase o mesmo que o escrito à mão. O custo está na
  **chamada entre funções**: todo `jal` do código gerado passa por `runtime->dispatchGuestBranch(...)`, além de gravar
  `ctx->pc`, `in_delay_slot` e `branch_pc`.
  - Por exemplo, `func_001F8AD8` chama `func_2A3930` várias vezes seguidas, cada uma por esse despacho.
  - **Hipótese:** o ganho vem de reescrever as funções que **chamam** (o pai junto com as filhas, sem o despacho),
    não de reescrever as folhas isoladas.
- **Próximo:** reescrever `func_001F8AD8` (200 instruções, 1,41%) com `func_2A3930`, `sceVu0ApplyMatrix` e as outras
  filhas por dentro. Depois, medir o custo do despacho por chamada (quantas chamadas por field, quanto cada uma custa).

## Perfil do aparelho (rodada F do pacote a6b0d3bc, 04/12; medido no R36H)
- 27.333 amostras da GameThread: gs-wait 44,4%, vu1 27,4%, ee 20,3%, gif 4,1%, vif 2,7%, iop 1,2%.
- Do "ee" (5.538 amostras), 46% é o laço de espera de vblank da `main` (`func_002B4BC0` 34,1% + `func_0030AC40` 12,2%)
  e 5,5% é `func_0031A538`, cujo pc quente (0x31A5F0) é o `sw` em `D1_CHCR` que dispara o DMA do VIF1: o GS/VU1 roda
  síncrono dentro desse store (código). **Código do jogo de verdade ≈ 10% da thread (~40 ms/field).**
- Depois disso a cauda é longa: nenhuma função passa de 1,7%; as 60 maiores somam ~30% do ee.
- **Leitura (hipótese):** com o gráfico de hoje, a reescrita sozinha dá no máximo ~+15% de fields/s. Ela passa a
  decidir o fps depois que o renderizador próprio tirar GS/VU1 do caminho.

## Lote 2 (04–05/12, PC; `patches/R2-reescrita-lote2.patch`)
- Montado sobre `R2-proprio-extras.patch` (a pilha exata do a6b0d3bc não aplica: falha no hunk cd8f de
  `gs_gpu_raster.inc`). Atrás de `PS2X_NATIVAS=1`.
- **Novas (13):** sceVu0ApplyMatrix, sceVu0CopyVector, capVu0Length, _sceVu0ecossin, sceVu0RotMatrixX/Y/Z,
  sceVu0RotMatrix, func_002A38E8, MtxMultiply, Tramp_001F7DF8_00101E28, MtxInitRotVec e func_001F8AD8 (teste da caixa
  do objeto contra o volume de visão, com as filhas chamadas direto em C++). Cada uma tem `corpo_*` (sem o pc final)
  para as mães chamarem sem o despacho.
- **Correção do teste diferencial (código):** dentro da recompilada de uma função testada, as outras da lista rodam
  recompiladas e sem teste (`g_dentroDaRecompilada`). Antes, um teste aninhado sobrescrevia a RAM guardada e dava
  diferenças falsas.
- **Teste diferencial (medido, PC, luta, todos os registradores):** 0 diferenças em todas (ex.: ApplyMatrix 100.867
  chamadas/300 checadas; MtxMultiply 96.000/296; MtxInitRotVec 20.760/220; func_001F8AD8 10.421/210).
- **Imagem (medido):** quadros 4945 e 4946 idênticos desligado × ligado (0 pixels).
- **Perfil no PC (medido, 150 s, dois pares):** o bloco reescrito caiu ~40% (146→87 e 125→77 amostras); o tempo
  próprio total sem a espera caiu 3,4% e 5,3%, dentro do ruído A/A (~6%).
- **Custo do despacho (medido no PC, novo relatório `[gs-prof]` com `PS2X_PROF=2`):** ~112,6 mil
  `dispatchGuestBranch` por field a ~25–35 ns (≈2,8 ms/field) e ~48,2 mil checkpoints do agendador a ~42 ns. Com o
  lote 2 ligado: ~108,0 mil (−4%). **Hipótese:** no A35 isso pesa dezenas de % do código do jogo; não medido no aparelho.
- **De fora:** cModel_Trans (jalr e árvore funda) e ChkLine (árvore 12ED60→12F288/12F750...). Plano e árvores
  levantadas em `docs/reescrita/lote3-WIP.txt`.
- **Estado:** sem pacote do aparelho (ganho isolado abaixo do ruído das rodadas). Pausado em 05/12 a pedido do usuário
  para ajudar o renderizador próprio; retomar o lote 3 quando o renderizador sair com a imagem certa.

## Lote 3 (05/12, PC; `patches/R2-reescrita-lote3.patch`, aplica sobre o lote 2)
- **Como montar (código):** `python3 -I runtime/ps2xRuntime/src/lib/Kernel/godhand_nativas/gera_lote3.py <generated>
  runtime/ps2xRuntime/src/lib/Kernel/godhand_nativas/gerado/lote3_copias.cpp` lê o código gerado do disco do usuário
  (a saída é dado do jogo e fica fora do git: `gerado/.gitignore`). Sem o jogo: `gera_lote3.py --vazio <saída>`. Depois
  rodar o cmake de novo (o glob precisa ver o arquivo novo) e `r2.sh build-pc`.
- **O que faz (código):** copia 26 funções com filhas das árvores ChkLine (131E10, 12ED60, 12F288, 12F4C8, 12F750,
  130700, 135EC8, 136030, 1361A0, 136458, 1365B8), 151398 (151990, 151CC0, 151688, 151FA0, 150F68, 151168, 150DC8,
  31A650), 107360 e cModel_Trans (14A3E8, 14D828, 14DFD8, 31A6B0, 31A600). Cada `jal` (132 chamadas, 44 filhas) vira
  `l3Chama()`: mesma cobrança do agendador e mesmas saídas do despacho, sem a busca na tabela. A filha vai por ponteiro
  resolvido na instalação (nativa do lote 1/2, outra cópia ou a recompilada). `jalr` e `jr` por tabela continuam no
  despacho. Auditoria nos READ/WRITE das cópias conta acessos fora da RAM/scratchpad.
- **Teste diferencial (medido, PC, luta, 150 s, todos os registradores):** 41 funções (lotes 1+2+3), 1.726 execuções
  checadas, **0 diferentes**, 0 abandonadas, 0 "nativa parou". Auditoria: 0 acessos fora da RAM/scratchpad.
- **Imagem (medido):** 4945 idêntico desligado × ligado. 4946: 5 pixels com diferença 1, a mesma que aparece entre a
  rodada desligada e a do teste diferencial (que roda só as recompiladas): variação entre rodadas.
- **Perfil no PC (medido):** despacho 112,8 mil → 104,4 mil por field (−7,4%); tempo próprio do lote 3 209 → 142
  amostras (−32%; 12F750 31→14, 12ED60 29→12, 151398 21→10); lotes 1+2 173 → 93; total sem a espera 1.506 → 1.346
  (−10,6%, com ruído A/A ~6%).
- **Ressalva (hipótese):** o despacho também olha um contador interno de `jr` (`g_guestJumpSerial`) no caso pc == alvo;
  `l3Chama` não tem acesso a ele. Nas filhas destas árvores um `jr` pelo despacho sai com pc != alvo.
- **Próximo (hipótese):** medir no aparelho; depois reescrever à mão 12F750, 12ED60 e 151398 (registradores em
  variáveis locais, sem gravar pc a cada instrução), com as cópias como referência no teste diferencial.

## Resultado no aparelho: pacote 0ba06943 (05/12; medido no R36H, janela a partir do field 4945)
Base: renderizador próprio 3d65643 (igual ao d66dc272) + lotes 2 e 3. Rodadas de 55 s.

| rodada | mudança | fields/s | ms/field | quadros/s | CPU MHz méd (mín) |
|---|---|---|---|---|---|
| N | controle (raster) | 2,42 | 413,8 | 1,26 | 1512 (1512) |
| V | `PS2X_NATIVAS=1` | 2,23 | 447,7 | 1,05 | 1512 (1512) |
| N2 | controle (A/A) | 2,35 | 425,6 | 1,10 | 1496 (1296) |
| V2 | `PS2X_NATIVAS=1` (A/A) | 2,32 | 431,8 | 1,09 | 1435 (1248) |
| VP | nativas + `PS2X_PROF=2` | 2,31 | 433,2 | 1,05 | 1420 (1248) |
| PR | renderizador próprio | 3,49 | 286,4 | 1,50 | 1370 (1008) |
| PRV | próprio + nativas | 3,51 | 285,3 | 1,39 | 1433 (1248) |

- **Imagem:** 4945/4946 idênticos em V×N, PRV×PR, N×N2, V×V2 e VP×N. Linhas `[nativas]`: 26 cópias, 44 filhas, 41
  funções ligadas; nenhuma auditoria nem erro.
- **Funções nativas: sem ganho no aparelho** (V −8% contra N no par com a CPU no máximo; V2×N2 −1%).
- **Despacho no ARM (VP):** ~103 mil chamadas/field a 224–238 ns ≈ 24 ms/field (~5,5%); agendador ~45 mil a
  331–355 ns ≈ 15 ms/field. As nativas tiram ~9 mil chamadas (≈2 ms, <0,5%).
- **Leitura:** reescrever função por função rende pouco enquanto GS/VU1 dominam. Com o próprio, o VU1 é ~25% da thread
  (82–91 µs por chamada): próximo alvo é o VU1 nativo do cd8f:0x358 (`PS2X_VU1_NATIVE_358`).

## VU1 nativo do cd8f:0x358 (05/12, PC; `PS2X_VU1_NATIVE_358`)
- **Patch:** `R2-vu1-nativo-358.patch` (941 linhas, sha256 24a27dc3…747174e; só `ps2_vu1_core.cpp` + `vu1_native_358.inl`
  novo). Aplica sobre base + R0-tela + árvore-completa + `R2-proprio-extras` do f32f62f (sem os lotes de funções), e
  também sobre a árvore combo. Commitado no branch do renderizador próprio: lpcwwr 55ec46a
  (`patches/R2-vu1-nativo-358.patch`); vai no pacote e74c2b50 (rodadas P, PV, PU, N, P2, PV2, PM). No PC o PV saiu
  idêntico byte a byte ao P no 4945, 16,18 µs por chamada.
- **Variável:** `PS2X_VU1_NATIVE_358=1` troca o 0x358 pela versão nativa; `=check` roda o original e compara.
- **Teste diferencial (medido, luta de 100 s):** 28.672/28.672 chamadas idênticas: bytes de cada XGKICK (faixa e
  leques do recorte; 69.470 XGKICKs, 51 MB), memória do VU1 (16 KB), vf/vi/acc/Q/P/I/clip/MAC/status/pc. Sem ±1 ulp.
- **Ciclos (medido):** modelo linear ajustado; exato sem recorte; com recorte o original gasta 0–26 ciclos a mais
  (0,055% do total). Não cai no interpretado.
- **Imagem (medido):** com o próprio, 4945/4946 idênticos ligado × desligado. Com raster, 4946 idêntico e 4945 com 4
  pixels ±1 — a mesma variação que trocar só o caminho do VU1 (check × replace) já dá; o 4945 ligado é idêntico ao do
  VU1 todo interpretado.
- **Tempo (medido, PC):** com o próprio, 21,6 → 17,0 µs por chamada (−22%, inclui a entrega ao GS); só a conta nativa
  ~10 µs. Com raster fica igual (~190 µs/chamada, quase tudo GS).

## 358 rápido e SIF sem join (06/12, PC; pacote b3736a3c)
- **358 rápido** (`PS2X_VU1_NATIVE_358_RAPIDO=1`, `patches/R2-vu1-358-rapido.patch` no lpcwwr 3cbe5b8): MAC calculada só no
  fim da chamada, FMAC rápida sempre em linha, caminho exato numa função fria, sem estáticos com guarda no caminho quente.
  Medido: check 49.152 e 184.320 chamadas idênticas; 4945/4946 iguais; PC 16,8 → 14,8 µs/chamada com o próprio;
  aarch64 −31% de instruções estáticas no caminho quente (código). No ARM o 358 de antes dava ~90 µs (e74c2b50).
- **SIF sem join** (`PS2X_SIF_SEM_JOIN=1`, `patches/R2-sif-sem-join.patch` no lpcwwr 3cbe5b8): sceSifSetDma copia os
  bytes e enfileira com os ciclos de EE anteriores; o worker do IOP aplica no começo do próximo lote; qualquer join
  aplica o resto antes. CallRpc continua com join. Medido no menu (PC, próprio): GameThread 1,97 → 1,62 ms/campo,
  EE join wait 2,7% → 0,1%; imagens do menu e da luta iguais.
- Pacote b3736a3c: rodadas P PV PVF PMO PMS PS P2 (falta o resultado do aparelho).
- Próximo: mixer do ADX_Driver nativo no IOP (82% das instruções do IOP no menu).
