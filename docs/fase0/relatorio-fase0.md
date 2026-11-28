# FASE 0: teto de desempenho e viabilidade do renderizador nativo (God Hand no R36H)

Relatório de 28/11/2026. **Sem commits e sem alteração no projeto, no runtime, nos patches, nos binários A/B ou nos
saves.**
- Os experimentos rodaram numa cópia descartável (`scratchpad/clean`) e numa pasta própria do cartão
  (`ports/godhand-fase0`, executada em `~/godhand-fase0-run`).
- Dados brutos do aparelho em `scratchpad/fase0/r36h/`.
- **Tudo o que diz "R36H" foi medido no aparelho.** Os números do PC aparecem só onde estão marcados.

---

## 1. Resumo executivo

| Medida no R36H (luta, 90 s medidos, 2 execuções cada) | GameThread por field | fps da luta |
|---|---|---|
| **B (produção)** | **244,6 ms** | **2,1** |
| **N1: sem VIF e sem VU1** (lógica validada, igual byte a byte) | **82,6 ms** | **6,0** |
| **N2: N1 e também sem a função `Trans`** (lógica **não** validada) | **69,9 ms** | **7,1** |

- **Tirar o pipeline gráfico emulado** (VIF, VU1 e, por consequência, o GIF do PATH1 e o GS) multiplica o fps por
  **~2,9x**, mas **o teto fica em ~6 fps**. Com a preparação de desenho do jogo também removida (N2, sem garantia de
  lógica), fica em **~7 fps**.
- **Um segundo limite apareceu:** nas variantes N, a **thread do IOP chega a ~96–100% de um núcleo**. Ela gasta
  ~70–80 ms de CPU por field, um custo que não cai junto com o desenho. Se for trabalho real, e não espera ativa, ela
  limita a ~13–14 fields/s (~7 fps), qualquer que seja o renderizador.
- **Pelo critério combinado, < 8 fps significa suspender a estratégia e reavaliar.** O resultado sem renderização
  ficou em **6,0 fps validado** (7,1 sem validação).
- **Recomendação:** não iniciar o renderizador nativo com a meta de 30 fps no R36H. Os motivos e as alternativas
  estão na seção 13.

---

## 2. Configuração real do R36H (`fase0-ambiente-20211106-103837.txt`)

| Item | Valor medido |
|---|---|
| Modelo | Game Console R35S/R36S fix by lxc |
| SO | Ubuntu 19.10 (ArkOS), kernel 4.4.189, glibc 2.30 |
| CPU | 4× ARM Cortex-A35 (0x41/0xd04 r2), fp, asimd, aes, pmull, sha1/2, crc32 |
| Frequências | 1008/1200/1248/1296/**1512 MHz**; durante todas as execuções **1512 MHz** fixo (`performance`), **0 s de throttling** |
| Memória | 897 MB (170 usados no início, sem swap); controlador de memória a 786 MHz (`performance`) |
| GPU | Mali-G31, 520 MHz; `libmali-bifrost-g31-rxp0-wayland-gbm` |
| Armazenamento | Partição do sistema 93% cheia (502 MB livres) |
| Temperatura | 48–53 °C no início, até 81 °C no fim, **sem queda de clock** |
| Contadores | `perf_event_paranoid=1`, root: contadores de hardware disponíveis (usados nos microbenchmarks) |
| Amostragem de pilha | **Funciona**: timer de CPU por thread + sinal + `backtrace` no aarch64, ~22.400 amostras por execução |

---

## 3. Metodologia

**Binários:**

| Binário | sha256 | Observação |
|---|---|---|
| `godhand-B` | 56db0e17… | Produção, sem mudança |
| `stage1.state` | f6891619… | Save da luta, só lido |
| `godhand-X` | 0b9f78a7… | Cópia descartável: B + medição M01–M03 + amostrador + gravação de RAM + chaves `PS2X_NOVIF`, `PS2X_NOGIF3`, `PS2X_STUB`, todas inativas sem variável de ambiente |
| `run_bench_f0.sh` | 7b709798… | Igual ao `run_bench.sh`, mas com 30 s de estabilização depois do carregamento |

**Execuções:** a ordem foi B1 R1 P1 N1a N2a B2 N2b N1b P2 R2.
- Cada uma durou 135 s: o save foi carregado aos 15 s, houve 30 s de estabilização, e os outros 90 s foram medidos.
- Entre execuções: 60 s de pausa mais espera térmica.
- GS nulo (sem desenhar na tela), nenhum botão.
- **Medidor de seções desligado** (`PS2X_PROF` não usado), para não somar custo. O tempo de cada thread vem de
  `/proc`.

**Validação funcional:** a RAM inteira do EE (32 MB) foi gravada no mesmo field depois do carregamento e comparada
byte a byte no próprio aparelho.
- **No aparelho:** só em +300 fields. Nas execuções R, o jogo a 7% de velocidade não chega a +900 dentro de 135 s.
- **No PC:** +300, +900, +1800, +2700 e +3600.

**Perfil:** P1 e P2 amostraram o PC (registrador de programa) da GameThread e a pilha a cada 2 ms de CPU, a partir de
45 s. Símbolos tirados do binário sem strip (`godhand-X.unstripped`, 2128b1dd…).

---

## 4. Perfil de desempenho no aparelho

### 4.1 Tempo por field (tempo de CPU de cada thread / fields emulados)

| Execução | GameThread | GSThread | IOPThread | fps | Pior intervalo | Temperatura | RSS |
|---|---|---|---|---|---|---|---|
| B1 / B2 | 244,5 / 244,7 | 38,0 / 38,1 | 76,7 / 76,6 | 2,1 / 2,1 | 514 / 501 ms | 60–74 °C | 119–121 MB |
| R1 / R2 (X sem chaves) | 310,4 / 305,8 | 40,9 / 40,2 | 77,8 / 76,7 | 1,7 / 1,7 | 684 / 685 ms | 62–77 °C | 120 MB |
| P1 / P2 (X + amostrador) | 325,3 / 324,3 | 40,6 / 40,8 | 80,1 / 79,7 | 1,7 / 1,7 | 639 / 631 ms | 64–78 °C | 125–126 MB |
| **N1a / N1b** | **82,6 / 82,7** | 0 | 79,6 / 79,8 | **6,1 / 6,0** | 276 / 179 ms | 68–81 °C | 117–118 MB |
| **N2a / N2b** | **70,1 / 69,7** | 0 | 70,0 / 69,6 | **7,1 / 7,2** | 250 / 150 ms | 71–80 °C | 115 MB |

**Consistência:** a diferença entre as duas execuções de cada tipo é ≤1,5% (≤0,2% em B e N1).

### 4.2 Uso de CPU por núcleo e thread (segundos representativos)

| Execução | CPU total | GameThread | IOPThread |
|---|---|---|---|
| B | ~150% | 100% | ~30% |
| N1 | ~200% | 100% | **~96%** |
| N2 | ~200% | 100% | **~100%** |

### 4.3 Onde a GameThread gasta tempo (P1/P2, 22.446 e 22.444 amostras)

| Categoria | P1 | P2 |
|---|---|---|
| VU1 (blocos pré-compilados, flags) | **53,4%** | **54,2%** |
| Código do jogo (EE recompilado) | 12,8% | 13,3% |
| Runtime: outros (inclui `bcmp` 3,6% e `memmove`) | 7,6% | 7,4% |
| dispatch | 6,1% | 6,1% |
| **Instrumentação inativa do binário X** (`measOn`) | 6,0% | 5,9% |
| agendador (`checkpointDue`, `accountCycles`) | 5,6% | 5,1% |
| GIF/GS frontend | 4,5% | 4,7% |
| IOP na GameThread | 1,4% | 0,7% |
| VIF | 0,6% | 0,6% |
| Sem símbolo (bibliotecas do sistema) | 1,4% | 1,5% |

**Funções mais custosas (P1):**
- **Os 4 blocos do VU1 mais quentes somam 37%** da GameThread: os programas `2cfd…` (entradas 0 e 1), `cd8f…`
  (entradas 0 e 8) e `4dfe…`.
- Depois vêm `dispatchGuestBranch` (6,1%), `measOn` (6,0%, só no binário X), `compiler_rt.bcmp` (3,6%) e
  `checkpointDue` (3,1%).
- Do código do jogo, aparecem `func_002B4BC0` (2,1%) e a `main` (`func_0030AC40`, 1,4%).

**Limitação:** com o medidor de seções desligado, a divisão entre preparação gráfica e lógica **dentro do código do
jogo** não sai do perfil. A pilha no aarch64 vem curta (7–9 níveis). Essa divisão foi medida pelo experimento N2
(seção 6).

**Custo de medir:**
- A instrumentação inativa do binário X custa **+26%** (R contra B: +63 ms por field), quase toda no VU1 e no GIF.
- O amostrador custa **+5%** (P contra R: +15 ms por field).
- **Por isso os tempos de referência deste relatório vêm de B.** As execuções N, que não rodam VU1 nem GIF do PATH1,
  quase não pagam esse custo.

---

## 5. PC × R36H

| | PC (Xeon 2,3 GHz, contêiner) | R36H |
|---|---|---|
| Determinismo (RAM igual entre duas execuções) | 0 bytes em +300/+900; 0 até +3600 | **1 byte** em +300 |
| N1 contra referência | 2–3 bytes (+300/+900), 9 bytes em +3600 | **2 bytes** em +300 |
| N2 contra referência | ~106 mil bytes (+300), cresce até ~176 mil (+3600) | **~107 mil bytes** em +300 (mesmo padrão) |
| Ganho de velocidade das variantes | **Não mensurável**: o PC roda a 100% com ritmo de tempo real | **N1: ×2,96; N2: ×3,5** |
| Peso do VU1 na GameThread | ~19–35% (com ociosidade) | **~54%** |
| Código do jogo na GameThread | ~22% (seção ee) | ~13% (amostras) |

O relatório de viabilidade anterior estimou "65–70% do EE é gráfico" no PC. **Essa estimativa está superada**: a
função raiz era a `main` do jogo, e a pilha vinha truncada.

---

## 6. Resultados do experimento sem renderização

| Variante | O que foi removido | Lógica | fps medido |
|---|---|---|---|
| **N1** | VIF1 descarta os dados → VU1 não roda → nada de GIF PATH1 → nada a desenhar no GS. A DMA continua percorrendo a cadeia e terminando, e os eventos chegam ao jogo normalmente | **Preservada** (RAM igual, exceto 2 bytes) | **6,0** |
| **N2** | N1 + `Trans_0x15fba8` vira retorno imediato (preparação de desenho por objeto) | **Alterada** (seção 7) | **7,1** |

**Conclusões:**
1. O pipeline gráfico emulado custa **~162 ms por field** (244,6 − 82,6), ou 66% da GameThread.
2. O `Trans` custa **~12,7 ms** a mais.
3. **O que sobra em N1 (82,6 ms)** é a lógica do jogo, a montagem das listas de desenho na `main`, o dispatch, o
   agendador, o GIF do PATH3 e o runtime.

**Sinalizações que precisam continuar funcionando para não travar:**
- Fim de DMA do canal 1, mantido em N1/N2.
- Eventos de vsync.
- Variáveis globais que a `main` espera (por exemplo `0x753D80`, verificada em laço).

Nas 4 execuções N não houve travamento, erro nem queda de fields por segundo (12 e 14 por segundo, estáveis).

---

## 7. Validação funcional

**Método:** RAM inteira do EE no mesmo field, comparada byte a byte. O jogo é determinístico (R1 × R2 = 1 byte no
aparelho, 0 no PC), então qualquer diferença vem da variante.

### N1 (sem VIF/VU1)
- 2 bytes no aparelho; 2–3 no PC até +900; 9 em +3600.
- Os bytes que diferem são `0x752CE4–E6`: a `main` grava ali a leitura do timer 1 (medidor de tempo de quadro do
  próprio jogo).
- No PC, um byte transitório em `0x3E90BD` aparece em +300 e some em +900.
- **Conclusão:** IA, combate, colisões, golpes, animação, câmera e progressão seguem **idênticos**. Isso é mais forte
  que olhar a tela: o estado inteiro é o mesmo.

### N2 (sem `Trans`)
**No PC, ao longo do tempo:**

| Field | Palavras diferentes | Escritas com outro valor |
|---|---|---|
| +300 | 41.259 | 1.639 |
| +900 | 40.019 | 1.573 |
| +1800 | 58.256 | 1.348 |
| +2700 | 65.368 | **8.200** |
| +3600 | 63.397 | 6.399 |

- ~90% das diferenças são buffers que o `Trans` deixa de escrever:
  - dois blocos de ~50 KB em `0x4ABF54` e `0x50BF54`, separados por `0x60000`, com cara de listas de desenho em
    buffer duplo;
  - uma série de blocos de 4.524 bytes em `0x1E6xxxx–0x1EFxxxx`.
- O salto entre +1800 e +2700 mostra que **algum dado calculado no `Trans` é usado por outra parte do jogo**.
- **Conclusão:** o `Trans` não é só desenho, e N2 **não preserva a lógica**. O número do N2 vale como teto otimista,
  não como resultado funcional.

**O que não foi validado:** a jogabilidade com controle na mão e a imagem na tela (o experimento roda sem tela e sem
botões, a IA lutando sozinha).

---

## 8. Estruturas internas (o que está sustentado por evidência)

Nada aqui é suposição de offset: cada item vem do código, de símbolos ou de experimento.

| Item | Evidência | O que se sabe | O que falta |
|---|---|---|---|
| Laço principal | `_start` chama `func_0030AC40` (código gerado) | É a `main`: chama `sceGsSyncV` (2×), `sceDmaSend`, `cSnd_update`, `cTaskManager_runAllMatching`, `irand` e tem laços que esperam variáveis globais (`0x753D80`) | Rotular os ~35 alvos que ela chama |
| Atualização × desenho | Nomes (`Move_0x30eee8` → `MoveObj`, `ChkLine`, `cCamera_move`, `MoveEffect`; `Trans_0x15fba8` → `ObjTrans`, `TransEsp`, `cModel_Trans`) e o experimento N2 | Padrão Move/Trans da engine | O `Trans` tem efeito colateral sobre a lógica; falta achar qual dado |
| Buffers de desenho | Diferença de RAM no N2 | Dois blocos de 50 KB em `0x4ABF54` e `0x50BF54` (provável buffer duplo de listas); blocos de 4.524 B em `0x1E6–0x1EF…` | Formato interno |
| Medidor de quadro | Diferença de RAM no N1 e código da `main` | `0x752CE4` recebe o timer 1 | — |
| Personagens e modelos | Símbolos `cModel_*` (`setupModel`, `addMesh`, `getMeshPtr`, `calcParts`, `calcWorldParts`, `setNodeMaterial`, `setTextureExchange`) | Existe uma classe de modelo com malhas, partes e materiais | **Layout das estruturas, formato das malhas, hierarquia**: nada verificado |
| Animação | `moveMotion`, `setMotionInfo`, `SetMotionStep`, `MotionGetParam`, `IK_InverseKinematics` | A pose é calculada no EE | Formato do esqueleto e das matrizes |
| Geometria no VU1 | `PS2X_VU1_FRAMESTATS` (PC) e perfil do R36H | ~516 execuções de microprograma por quadro; 4 blocos somam 37% da GameThread no R36H | O que cada microprograma faz (pele, luz, recorte) |
| Câmera | `cCamera_calcViewMatrix`, `cCamera_getScreenPos`, `cCamManager_*` | Matriz de visão no EE | Onde fica a projeção |
| Efeitos | `MoveEffect`, `MoveEsp`, `MoveEmitter`, `classCFILTER_TAG_Filter_main`, `cObjBase_KageDraw`, `Gp_draw_*` | Existem caminhos separados para partículas, filtros de tela, sombra e 2D | Formatos |

**Integração** (como e quando ler os dados): o momento seguro de leitura existe e foi usado. É o **gancho de vblank
do runtime** (`ps2x::pnach::applyContinuous` → ganchos de quadro), que roda **na própria thread do EE**, entre
quadros. Lá, ler ou copiar as estruturas não tem condição de corrida com a lógica. Foi assim que as 32 MB foram
gravadas em fields exatos.

---

## 9. Leitura entre threads

| Mecanismo | Testado | Resultado |
|---|---|---|
| Ler o contexto do EE (`ctx->pc`) de outra thread | Analisado | Inseguro: o contexto muda por thread do jogo (`EeScheduler::currentThread()->activeContext()`), e não há ponto de leitura consistente |
| Amostragem por sinal na própria GameThread (timer de CPU + `SIGPROF` + `backtrace`) | **Sim, no R36H** | Funciona: 22,4 mil amostras por execução, +5% de custo a 500 Hz. Pilha curta no aarch64 (7–9 níveis) |
| Instrumentação controlada (contadores) | Sim | Exata, mas custa: +26% mesmo inativa no VU1. Para medir, não para produção |
| **Ponto de sincronização (gancho de vblank na thread do EE)** | **Sim** | **Melhor caminho para o renderizador:** copia o estado entre quadros, sem corrida, e só o que for necessário |

---

## 10. Arquitetura proposta (se a estratégia continuasse)

1. **Captura no vblank:** na thread do EE, copiar o que o renderizador precisa (matrizes, poses, lista de objetos
   visíveis, câmera) para um buffer duplo.
2. **Thread de render separada**, num núcleo livre, desenhando o quadro anterior com GLES 3.2 na Mali (técnicas do
   Celosia: agrupamento por estado, VAO estático, cache de texturas).
3. **Pipeline emulado desligado** (como em N1), mantendo a DMA, o vsync e as variáveis que a `main` espera.
4. **Preparação de desenho do jogo** (`Trans`/`main`): só pode ser removida depois de identificar e preservar o dado
   que a lógica consome.

### Estimativas, com as incertezas explícitas
- **CPU:** a GameThread **não cai abaixo de ~70–83 ms por field** (medido em N1/N2), porque é lógica mais preparação
  mais runtime.
- **Thread do IOP:** ~70–80 ms por field. **Pode limitar a ~7 fps** se for trabalho real; se for espera ativa
  (`PS2X_IOP_SPIN_US=2000`), não limita. **Não medido.**
- **GPU:** folgada (3,8 ms por quadro no replay de 27/11).
- **Memória:** ~120 MB hoje, mais um cache de malhas e texturas. Folgado em 897 MB.
- **Reconstrução de modelos e animações:** alta dificuldade (seção 8: os formatos não foram identificados).

## 11. Cenários (estimados a partir do teto medido; nada disto é medição)

| Cenário | Conteúdo | fps estimado no R36H | Incerteza |
|---|---|---|---|
| 1. Conservador | GLES no nível do GS + recriar em código nativo só os 2 programas principais do VU1 | ~3,5–4,5 | Fração de ciclos dos 2 programas não medida |
| 2. Intermediário | Todos os programas do VU1 substituídos (equivale ao N1 com desenho na GPU) | **≤ ~6** (teto medido em N1, menos o custo de enviar os dados à GPU) | Custo de captura e envio no A35 |
| 3. Completo | 2 + preparação gráfica do jogo substituída | **≤ ~7** (teto do N2) e **limitado pelo IOP** se ele for trabalho real | O N2 não preserva a lógica; o IOP não foi medido |

**30 fps:** **nenhum cenário chega perto.** Mesmo com custo de desenho zero, a GameThread gasta ~70–83 ms por field,
e 30 fps exigem 16,7.

## 12. Riscos técnicos

1. A lógica depende de dados do `Trans` (comprovado em N2).
2. A thread do IOP satura um núcleo nas variantes rápidas. A causa (trabalho ou espera) não foi medida.
3. Os formatos de modelo, animação e material não foram identificados, e as funções gráficas quentes não têm nome.
4. A imagem na tela do R36H nunca foi testada (todas as medições rodaram sem tela).
5. Estes números são da luta da fase 1; outras cenas podem ser mais pesadas.

## 13. Recomendação fundamentada

**Suspender o renderizador nativo como caminho para 30 fps no R36H.** O critério combinado manda isso: sem
renderização, o teto validado é **6,0 fps**, abaixo de 8. A reavaliação aponta três frentes, em ordem de custo:

1. **Entender o resto da GameThread em N1** (82,6 ms). Pelo perfil, uma parte é runtime, e não o jogo: dispatch ~6%,
   agendador ~5,5%, `bcmp` 3,6%, `memmove`. Medir isso em N1 (variante X sem VIF/VU1 + amostrador, só medição) mostra
   se o teto pode subir para ~8–10 fps antes de qualquer decisão.
2. **Medir o IOP:** N1 com `PS2X_IOP_SPIN_US=200` (configuração existente, só medição). Se a CPU do IOP cair, era
   espera; se não cair, o IOP é um segundo teto de ~7 fps.
3. **Hardware:** o mesmo port num aparelho com núcleos mais fortes (RK3566 ou H700, com Cortex-A55) teria outra
   escala. Não foi medido aqui, e não estou propondo comprar nada. Fica só registrado como alternativa a considerar.

## 14. Próximas fases sugeridas (dependem da sua decisão)

| Fase | O quê | Tipo |
|---|---|---|
| 0.1 | N1 + amostrador e N1 + `PS2X_IOP_SPIN_US=200` no R36H | Só medição, ~30 min no aparelho |
| 0.2 | Achar o dado que o `Trans` entrega à lógica, por comparação de RAM com gravações mais frequentes | Só investigação |
| Decisão | Com 0.1 e 0.2: se o teto validado subir para ≥8 fps, redimensionar o objetivo (renderizador para ~8–12 fps); senão, encerrar a frente do renderizador no R36H | — |

---

### Anexo: arquivos e hashes
- `scratchpad/fase0/inventario.txt`: hashes de produção, da cópia descartável, do `godhand-X` e do pacote
  (`GodHand-fase0.zip`, sha256 3b60deb0…).
- `scratchpad/fase0/r36h/`:
  - os 10 `bench-cpu-*.log`;
  - `fase0-ambiente`, `fase0-execucao`, `fase0-validacao` e `fase0-resumo` (`.txt`), mais `fase0-atalho.log`;
  - `hostprof-P1.txt`, `hostprof-P2.txt` e `syms-arm.txt`.
- **PC:** `scratchpad/fase0/det-*`, `n1-*`, `n2-*`, `n2T-*`, `refT-*` (gravações de RAM e logs) e `scratchpad/hp/`
  (perfil com pilha).
- **Mudanças na cópia descartável** (`scratchpad/clean`, fora do repositório): amostrador e gravação de RAM em
  `ps2_prof.h` e `ps2_runtime.cpp`; chaves `PS2X_NOVIF` (`ps2_vif1_interpreter.cpp`), `PS2X_NOGIF3`
  (`ps2_memory.cpp`) e `PS2X_STUB` (`ps2_runtime.cpp`); medição M01–M03.
