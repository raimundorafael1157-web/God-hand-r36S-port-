# God Hand no R36H: viabilidade de um renderizador nativo

Investigação de 28/11/2026. **Nada foi alterado no projeto e nada foi commitado.**
- Os experimentos rodaram numa cópia descartável da base, fora do repositório (scratchpad), e no PC.
- Os números do R36H citados vêm das medições já feitas no aparelho, em 27 e 28/11.
- **Medido** e **estimado** estão marcados separadamente. Nenhuma projeção aqui é medição.

---

## Resposta direta

**É parcialmente viável.**
- **O que dá para preservar:** um renderizador nativo pode manter **toda a lógica do jogo** executando o código original
  recompilado: IA, combate, física, colisão, animação, câmera, progressão e eventos.
- **Teto do renderizador sozinho:** eliminando o pipeline gráfico emulado (VU1, VIF, GIF, GS e a preparação gráfica
  no EE), o teto é **~14–17 fps na luta**. Essa estimativa usa a divisão do EE medida no PC e precisa ser confirmada no
  aparelho.
- **Para 30 fps** seria preciso, além do renderizador, deixar o código de lógica do EE **~2x mais rápido** no A35.
  Isso não está demonstrado. Os caminhos conhecidos (PGO, memória espelhada, passagens no gerador) prometem 10–30%,
  não 2x.
- **Conclusão:** **30 fps não é uma meta realista com o que se sabe hoje.** **~15 fps** é uma meta plausível, mas exige
  um projeto de vários meses. Existe um experimento barato que mede esse teto no aparelho antes de qualquer
  investimento (seção 7, fase 0).

---

## 1. Diagnóstico da arquitetura gráfica atual

### 1.1 Como os componentes se comunicam (runtime atual)

| Etapa | Onde está | O que faz |
|---|---|---|
| EE: o jogo monta listas de desenho | Código gerado do jogo (`generated/`), principalmente `func_0030AC40` e as funções `Trans`/`ObjTrans`/`cModel_Trans` | Percorre os objetos, calcula matrizes e monta cadeias de DMA com códigos VIF e pacotes GIF em RAM |
| DMA canal 1 (VIF1) | `sceDmaSend_0x3973e8` (biblioteca da Sony no jogo) → escrita nos registradores DMA, tratada em `runtime/ps2xRuntime/src/lib/ps2_memory.cpp` | Inicia a transferência da cadeia |
| VIF1 | `runtime/ps2xRuntime/src/lib/ps2_vif1_interpreter.cpp`, `ps2_async_vif.cpp` | Descompacta vértices, matrizes e parâmetros para a memória do VU1; `MSCAL` inicia o microprograma |
| VU1 | `runtime/ps2xRuntime/src/lib/vu/ps2_vu1_core.cpp`, `ps2_vu1_impl.inl`, `generated/vu1/*.cpp` (5 microprogramas pré-compilados) | Transforma, ilumina, recorta e monta pacotes GIF; `XGKICK` envia ao GIF (PATH1) |
| GIF | `runtime/ps2xRuntime/src/lib/gs/ps2_gif_arbiter.*`, `gs/gs_frontend.cpp` (`GS::processGIFPacket`, `writeRegisterUnlocked`, `vertexKick`) | Decodifica tags e registradores do GS e monta primitivas |
| GS | `gs/gs_threaded_backend.cpp` (fila para a GSThread), `gs/gs_cpu_backend.cpp` (rasterizador de CPU); experimental: `renderer/gles/gs_gles_backend.cpp` | Rasteriza na VRAM emulada (4 MB); apresentação via raylib DRM |
| Texturas | PATH3/IMAGE pelo GIF (337 tags IMAGE por field), `uploadImage` no backend | Envio de texturas para a VRAM do GS |

### 1.2 Onde está o tempo (R36H, medido, GameThread, ms por field)
- **VU1:** 137 ms (53%).
- **EE:** ee 59 + dispatch 22 + sched 7 = 88 ms (34%).
- **GIF:** 22 ms (9%).
- **VIF:** 7 ms (3%).
- **Total:** 256,9 ms. Nenhuma espera (gs-wait, vu-wait e idle = 0).
- **Fora da GameThread:** GSThread 37,5 ms e IOP 87 ms de CPU por field, em outros núcleos. Não limitam hoje.

### 1.3 O que é gráfico dentro do EE (medido no PC, amostragem com pilha)

**Método:** amostrador por sinal na GameThread (~1 amostra por ms de CPU), com a pilha de chamadas. Foram 9.573
amostras em 60 s de luta, no build descartável. Resultado bruto em
`scratchpad/hp/hostprof.txt`.

| Raiz da pilha (amostras de ee + dispatch + sched) | % do EE | Natureza |
|---|---|---|
| `func_0030AC40` (rotina de desenho do quadro: percorre a fila de desenho e monta e envia DMA) | **56,6%** | **Gráfica.** 61% disso é o próprio corpo da função (montagem de pacotes); o resto são `func_002B4BC0`, `func_0031A538` (envio que dispara VIF/VU1) e filtros de tela (`classCFILTER_TAG_Filter_main`) |
| `cGame_gameLoop` → `Trans_0x15fba8` → `ObjTrans`, `TransEsp`, `cModel_Trans` | ~12% | **Gráfica:** preparação por objeto (matrizes do modelo, tags de tela, sombra `cObjBase_KageDraw`) |
| `Move_0x30eee8` → `MoveObj` (`func_00208BE0`, `func_00108AB0`…), `ChkLine`, `cCamera_move`, `MoveEffect`/`MoveEsp`/`MoveEmitter`, `cWorldLight_Move` | **~19%** | **Lógica:** objetos, colisão, câmera, efeitos |
| Outros (`cSnd_update`, tarefas, sem raiz) | ~10% | Lógica e serviços |

- **Leitura:** no PC, **~65–70% do tempo do EE é preparação gráfica e ~30–35% é lógica.**
- **Ressalva:** a proporção no A35 não foi medida. O mesmo amostrador compila para aarch64; medir no aparelho é a
  fase 0.
- **Cuidado:** parte da preparação gráfica calcula dados que o renderizador nativo também vai precisar (matrizes dos
  ossos, por exemplo). Não dá para descartar tudo.

### 1.4 Programas do VU1 (medido no PC, `PS2X_VU1_FRAMESTATS`)

Por quadro: **516 execuções**, 101 leques e 475 strips.

| Programa:entrada | Execuções por quadro | Leitura provável |
|---|---|---|
| `4dfe:520` | 214 | Malha principal (personagens?) |
| `2cfd:520` | 129 | Malha principal (cenário?) |
| `cd8f:358`, `cd8f:c8` | 66 + 13 (com leques) | Sprites, partículas, interface |
| `390a:6f8` | 13 | Pouco usado |
| Entradas 0 e b8 de cada programa | inicialização | |

**Dois programas fazem 66% das execuções.** Que fração dos 1,49 milhão de ciclos do VU cada um consome ainda não foi
medido.

### 1.5 Mapa de responsabilidades (o que encontrei e o que falta)

| Tema | Funções e estruturas encontradas | O que falta saber |
|---|---|---|
| Modelos e malhas | `cModel_setupModel`, `cModel_addMesh`, `cModel_getMeshPtr`, `cModel_setMeshDisplay`, `cModel_setLayerDisplay`, `cModel_calcParts`/`calcWorldParts` | Formato da malha na RAM (vértices, índices, pesos de ossos) |
| Transformações | `Mtx*` (`MtxMultiply`, `MtxInverse`, `MtxBuildTransRotScale`…), `sceVu0MulMatrix`, `sceVu0ApplyMatrix`, `Trans_Clipmatrix_set`, `cModel_Trans`/`Trans_screen` | Onde fica a matriz final de cada parte |
| Câmera e perspectiva | `cCamera_calcViewMatrix`, `cCamera_getScreenPos`, `cCamManager_*`, `cPlCamera_*`, `cMotCamera_setMotion` | Onde a projeção é aplicada: no VU1 ou no EE |
| Animação | `moveMotion`, `setMotionInfo`, `SetMotionStep`, `MotionGetParam`, `IK_InverseKinematics`, `cModel_aimIkPart` | Se a deformação da pele é no VU1 (provável `4dfe`) |
| Texturas e materiais | `cModel_setTextureExchange`, `cModel_ScrollTexture`, `cModel_setNodeMaterial` | Formato das texturas (CLUT/paletas) e onde ficam antes de ir à VRAM |
| Iluminação | `cWorldLight_Move`; a luz é provavelmente aplicada no VU1 | Modelo de luz nos microprogramas |
| Efeitos | `classCFILTER_TAG_Filter_main` (filtros de tela, incluindo a profundidade de campo), `cObjBase_KageDraw` (sombra), `MoveEffect`/`MoveEsp`/`MoveEmitter`, `Gp_draw_*` (2D e interface) | Formato das partículas |
| Transparência e blending | Registradores `ALPHA`/`TEST`/`FBA` do GS, visíveis no GIF; o inventário de 26/11 mostra ~99% dos triângulos com transparência e 7 alvos de renderização | Ordem de desenho e dependências entre alvos (a profundidade de campo lê o depth como textura) |

**Limitação importante:** das 10.554 funções do jogo, **6.151 não têm nome** (`func_XXXXXXXX`). As mais quentes do
desenho (`func_0030AC40`, `func_0031A538`, `func_002B4BC0`) estão entre elas. O SotC tinha símbolos; o God Hand não.

---

## 2. Fluxo completo dos dados gráficos

```
lógica do EE (Move…) ─► estado dos objetos na RAM
      │
      ▼
Trans/ObjTrans/cModel_Trans: matrizes por parte, ossos, tags de tela
      │
      ▼
func_0030AC40: fila de desenho ─► monta cadeia DMA (VIF + GIF) na RAM
      │
      ▼  sceDmaSend → DMA canal 1
VIF1: UNPACK de vértices/matrizes/parâmetros → memória do VU1; MSCAL
      │
      ▼
VU1 (5 microprogramas): transforma, ilumina, deforma(?), recorta → monta pacote GIF
      │
      ▼  XGKICK (PATH1)
GIF: tags + registradores → vértices (16.022 a 26.107 por field), 2.050 pacotes por field
      │
      ▼
GS: rasteriza na VRAM emulada (CPU) → apresentação
```

### O que existe em cada ponto e pode ser interceptado (seção B)

| Ponto de interceptação | Dados disponíveis | Reaproveitável direto | Precisa reconstruir |
|---|---|---|---|
| **GS/GIF** (já feito: `renderer/gles`) | Vértices já transformados (posição de tela + Z), STQ/UV, cores RGBA por vértice (luz já aplicada), registradores de textura, blending e alvo | Tudo para desenhar igual ao PS2 | Nada, mas **não economiza o VU1 nem o EE**. Ganho de fps ~0 (o GS não é o gargalo) |
| **Entrada do VU1** (VIF UNPACK + MSCAL) | Vértices em espaço do modelo, normais, UV, cores, **matrizes e paletas de ossos** e parâmetros de luz enviados por lote; o programa e a entrada chamados | Geometria, UV, normais, matrizes | Semântica de cada microprograma (luz, deformação, recorte, neblina) reescrita em shader |
| **Estruturas do jogo** (antes da DMA) | Objetos, malhas, matrizes por parte, materiais, câmera, estado da animação | Tudo, se os formatos forem decifrados | Formatos de malha, material e textura, sem símbolos |

**Câmera e matrizes de transformação:** aparecem nas duas últimas camadas (matriz enviada ao VU1 e funções
`cCamera_*`). **Animação:** a pose (ossos) é calculada no EE; a aplicação na malha é provavelmente no VU1.

---

## 3. Hardware do R36H (medido no aparelho; nada presumido)

| Item | Medido | Fonte |
|---|---|---|
| CPU | 4× Cortex-A35 (part 0xd04 r2), 1512 MHz; fp, asimd, aes, pmull, sha1/2, crc32 | `mb-r36h`, `hw` |
| Sistema | ArkOS (Ubuntu 19.10), kernel 4.4.189, glibc 2.30 | `hw` |
| RAM | 897 MB, sem swap; o jogo usa ~120 MB | `hw`, rodada M |
| Memória | Controlador a 786 MHz; **4% de uso durante a luta** | rodada M |
| GPU | Mali-G31, 520 MHz, blob `r13p0`, **OpenGL ES 3.2** | `gles_replay --gl-info` (27/11) |
| Biblioteca | `libmali-bifrost-g31-rxp0-wayland-gbm`; `libgbm` presente | `hw` |
| Tela | 640×480 a **78 Hz** | `hw` |
| Desempenho da GPU | **3,8 ms por quadro** reproduzindo a luta gravada (433 chamadas de desenho, 14,2 mil triângulos) | replay (27/11) |
| Contadores de CPU | `perf_event_open` funciona (ciclos e instruções) | microbenchmark |

### Limitações reais conhecidas
- **Vulkan:** o Vulkan da libMali não apresenta imagem nesse firmware (Celosia); **não usar**.
- **EGL/GBM no `renderD128`:** derruba o kernel (Celosia). O nosso `gles_replay` já foi corrigido para usar `card0`.
- **Swap interval:** o driver ignora `swap interval 0` (Celosia), então o ritmo tem que ser controlado por relógio.
- **Custo por chamada de desenho no driver:** 25–40 µs, segundo Celosia e NFSHP2. No nosso replay, o tempo de GPU foi
  baixo, mas o custo de CPU do driver por chamada não foi isolado.

### Não verificado
- **A imagem do jogo na tela do R36H nunca foi testada.** Todos os testes rodaram sem tela. Isso é um risco.
- A lista completa de extensões GL está no `hw.txt` bruto, que eu não recebi.

---

## 4. Celosia e outras referências (seção D)

| Aspecto | Celosia (SotC) | God Hand |
|---|---|---|
| Ponto de interceptação | **Estruturas do jogo:** ganchos em funções de desenho do SotC, com GS, VIF e VU1 desligados (`GS::skipRaster`) | O mesmo seria possível, mas as funções-chave não têm nome |
| Tamanho | ~42 mil linhas (backend GL de 13,5 mil + Mali de 7 mil, quase genéricos; alimentação de 14,4 mil, 100% do SotC), 337 commits, ~6 semanas | Base de comparação |
| Ponto de partida | ~25 fps em jogo com GS emulado no Mac/Vita; símbolos no ELF; decompilação parcial | 2 fps; sem símbolos nas funções gráficas |
| GPU | GLES 3 via SDL2 KMSDRM; texture arrays, VAO estático, `glDrawRangeElements`, ordenação por programa, `glInvalidateFramebuffer`, cache de shader binário, thread de render com fila | Tudo isso é **adaptável** ao nosso backend GLES |
| Lógica | Mantida recompilada, com 351 funções reescritas à mão para chegar a 33 fps | No God Hand, a lógica pesa ~30–35% do EE: o mesmo tipo de trabalho seria necessário para passar de ~15 fps |

**Lições sem copiar:**
1. O ganho grande veio de tirar o VU1/GS do caminho **e** de reescrever lógica quente.
2. O backend GLES e as técnicas para a Mali são reaproveitáveis (GPL-3.0).
3. A "alimentação" é específica de cada jogo: a nossa seria escrita do zero.

**Incompatível:** os ganchos do SotC, os formatos de modelo e as funções nativas do SotC.

---

## 5. Comparação das quatro arquiteturas

Os ganhos são **estimados** a partir de medições: o tempo de B no R36H e a divisão do EE medida no PC.

| | 1. Interceptar no GS (GLES no nível do GS) | 2. Reconstruir a partir da entrada do VU1 (HLE dos microprogramas) | 3. Híbrido: HLE dos 2 programas principais + GS emulado no resto | 4. Reimplementação ampla (estruturas do jogo, como o Celosia) |
|---|---|---|---|---|
| O que sai da GameThread | Nada (o GS já está em outra thread) | VU1 (137) + GIF (~22) + VIF (~5) | VU1 dos 2 programas (~66% das execuções) + o GIF correspondente | VU1 + GIF + VIF + preparação gráfica do EE (~60 ms) |
| GameThread estimada | ~257 ms | **~95 ms** | ~120–150 ms (depende da fração de ciclos dos 2 programas) | **~30–35 ms** |
| fps estimado da luta | **~2** | **~5** | ~3,5–4 | **~14–17** |
| Fidelidade visual | Alta (já comprovada: diferença média de ~8/255) | Alta, se cada programa for reproduzido fielmente | Alta | Média-alta: cada efeito precisa ser refeito |
| Complexidade | Baixa (existe) | Alta: entender 5 microprogramas | Média | **Muito alta** |
| Compatibilidade com o código atual | Total | Boa: o EE e a lógica ficam intactos; precisa fingir o fim da DMA e do VU1 | Boa | Exige ganchos em funções sem nome e fingir o estado do pipeline |
| Memória | Baixa | Baixa: buffers de lote | Baixa | Média: cache de malhas e texturas na GPU |
| Riscos técnicos | Baixos | Microprogramas com comportamento sutil (recorte, flags) | Mistura dos dois caminhos na mesma cena (ordem de desenho, profundidade) | Formatos sem documentação, efeitos e alvos encadeados, timing do jogo dependente do pipeline |
| Manutenção | Boa | Média | Média | Difícil (código específico do jogo) |
| Esforço estimado | Feito; falta só a integração no jogo | 2–4 meses | 1–2 meses para o primeiro ganho medível | **6–12+ meses** |
| Chance realista de 30 fps | Nenhuma | Nenhuma | Nenhuma | **Baixa**: exige ainda ~2x de velocidade na lógica do EE |

**Arquitetura recomendada:** o caminho em degraus **3 → 2 → 4**, com o GLES do nível do GS (1) como base de
apresentação e de comparação visual.
- **3:** os dois programas principais do VU1 em HLE, com o resto emulado.
- **2:** todos os programas do VU1 em HLE.
- **4:** ganchos nas estruturas do jogo, só se os degraus anteriores provarem o teto.

**Motivo:** cada degrau entrega fps medível e reaproveita o anterior. O degrau 4 é o único que se aproxima de
~15 fps, mas só deve começar depois da fase 0 medir o teto real.

---

## 6. Preservação da lógica original (seção E)

| Sistema | Preservável executando o código original? | Observação |
|---|---|---|
| IA, combate, física, colisão (`MoveObj`, `ChkLine`, `cArea_HitCheck`…), movimentação | **Sim** | Não dependem do pipeline gráfico, pelo perfil |
| Câmera (`cCamera_*`) | **Sim** | O renderizador lê a matriz da câmera |
| Animação (`moveMotion`, IK) | **Sim, a pose.** A deformação da malha (provavelmente no VU1) vira shader | |
| Progressão, eventos e estados | **Sim** | |
| Ritmo do jogo (vsync, fim de DMA, `FINISH` do GS) | **Precisa ser simulado** | Se o VU1/GS deixarem de rodar, o runtime precisa continuar sinalizando os eventos que o jogo espera |
| O que precisaria ser reimplementado | A semântica dos microprogramas do VU1 (opções 2 e 3) ou, na opção 4, a leitura de malha, material, textura e efeitos e o desenho de cada tipo de objeto | |

---

## 7. Prova de conceito proposta (em degraus, cada um com critério objetivo)

| Fase | O que demonstra | Critério de aprovação | Critério de abandono |
|---|---|---|---|
| **0a. Divisão do EE no A35** | O amostrador com pilha, para aarch64, na luta | Divisão gráfica × lógica medida no aparelho | — (medição) |
| **0b. Teto da lógica** (experimento decisivo, binário descartável) | O jogo rodando a luta **sem desenhar nada**: a rotina de desenho retorna sem montar DMA, e o runtime finge o fim do VU1/GS | O jogo continua estável (sem travar nem divergir) por 5 min; fps medido | **Se o teto ficar abaixo de ~10 fps, abandonar a meta de renderizador nativo para jogabilidade** |
| 1. API gráfica no R36H | Janela EGL/GLES pelo caminho do jogo (raylib DRM em `card0`/`card1`), apresentação a 78 Hz, ritmo por relógio | Imagem estável, sem travar o kernel | O driver não apresenta imagem pelo DRM |
| 2. Cenário simples | Triângulo e texturas, medindo o custo por chamada de desenho na CPU | ≤40 µs por chamada | — |
| 3. Geometria do pipeline atual | Capturar os lotes dos 2 programas principais (entrada do VU1) e desenhar com shader equivalente | Diferença de imagem ≤ a do GLES no nível do GS, contra o rasterizador de CPU | Microprograma impossível de reproduzir com fidelidade |
| 4. Texturas | Cache por conteúdo (o jogo reenvia 100% repetido) | Zero reenvios em regime | — |
| 5. Materiais e luz | Reproduzir a luz do microprograma em shader | Diferença visual dentro do limite | — |
| 6. Personagem | `4dfe` (provável pele com ossos) em shader | Pose idêntica, comparada quadro a quadro | — |
| 7. Animação | Sequência de golpe | Sem divergência de pose por 60 s | — |
| 8. Cena de luta | Luta completa com HUD e efeitos | fps medido; estável por 15 min | **fps < 2x o B após as fases 3–8** |

---

## 8. Benchmark e validação (seção 6)

**Três binários no R36H, na mesma rodada intercalada:**
- emulador atual (B);
- B com as otimizações aprovadas;
- binário experimental nativo.

As condições são as mesmas da rodada M: save da luta, nenhum botão, governors em `performance`, pausa e espera
térmica, 4 execuções de cada.

| Medida | Como |
|---|---|
| fps médio, frametime médio, p1 e p99 | Hoje o `[bench]` mede por segundo. Para p1/p99 é preciso registrar cada quadro (a acrescentar ao modo benchmark) |
| Uso por núcleo | `/proc/self/task/*/stat` (já existe por thread) e `/proc/stat` por núcleo (a acrescentar) |
| GPU | devfreq da GPU (`ff400000.gpu`, já lido) e tempo de GPU com `glFinish` ou timer queries, se a extensão existir |
| Memória / temperatura / throttling | Já medidos (`rss`, zonas térmicas, teto de clock) |
| Fidelidade visual | Capturas nos mesmos quadros, comparadas com o rasterizador de CPU (diferença média e máxima por pixel, ignorando a borda de 3 px) |
| Estabilidade | 15 min de luta sem divergência: hash do estado do jogo e posição dos lutadores em quadros fixos |

---

## 9. Riscos e incógnitas

1. **A divisão do EE no A35** pode diferir do PC. A fase 0a resolve.
2. **O jogo pode depender do pipeline gráfico:** esperar DMA, `FINISH` ou leitura de VRAM (por exemplo,
   `sceGsExecStoreImage` nas cutscenes). Pular o desenho pode travar ou mudar o ritmo. A fase 0b resolve.
3. **Os microprogramas do VU1 não foram decifrados.** Recorte, neblina e flags podem ter detalhes difíceis.
4. **Funções gráficas sem nome**, e sem decompilação do God Hand.
5. **Apresentação na tela do R36H nunca testada** (raylib DRM + libmali).
6. **Efeitos encadeados entre alvos** (a profundidade de campo lê o depth como textura) complicam qualquer
   renderizador.
7. **O custo de CPU do driver da Mali** por chamada pode comer o ganho se não houver agrupamento.

## 10. Esforço por etapa (estimativa, uma pessoa com assistência)

| Etapa | Esforço |
|---|---|
| Fase 0a/0b | **3–5 dias** |
| Fases 1–2 | 1 semana |
| Fases 3–5 (2 programas em HLE) | 4–8 semanas |
| Fases 6–8 | 4–8 semanas |
| Opção 4 completa | +3–6 meses |
| Levar a lógica para perto de 30 fps (funções nativas e otimizações do EE) | **meses, com resultado incerto** |

## 11. Potencial realista de desempenho (estimado; nada disto é medição)

| Cenário | fps estimado da luta |
|---|---|
| Hoje | 2,0 (medido) |
| HLE dos 2 programas principais do VU1 | ~3,5–4 |
| HLE de todo o VU1 | ~5 |
| Renderizador nativo completo, lógica intacta | **~14–17** (se a divisão do EE no A35 se parecer com a do PC) |
| + otimizações de EE já conhecidas (PGO, memória espelhada, gerador) | ~17–22 |
| **30 fps** | **exigiria a lógica ~2x mais rápida; não há caminho demonstrado** |

## 12. Critérios de aprovação ou abandono da estratégia

- **Seguir:** fase 0b mostra ≥12 fps sem desenho e o jogo fica estável sem o pipeline. Fase 3 reproduz os 2
  programas principais com fidelidade.
- **Reduzir a meta** (renderizador nativo para ~10–15 fps, sem prometer 30): fase 0b entre 8 e 12 fps.
- **Abandonar o renderizador nativo:** fase 0b abaixo de 8 fps, ou o jogo não funciona sem o pipeline. O teto não
  compensaria meses de trabalho.

## 13. Plano em fases

| Fase | Conteúdo | Duração |
|---|---|---|
| 0 | Medir no aparelho: divisão do EE e teto sem desenho | 3–5 dias. **Decisão sim/não aqui** |
| 1 | Apresentação na tela e custo por chamada de desenho no R36H | 1 semana |
| 2 | HLE dos 2 programas principais do VU1, com o resto emulado | 1–2 meses. Primeiro ganho real de fps |
| 3 | HLE de todo o VU1 | +1–2 meses |
| 4 | Ganchos nas estruturas do jogo (só se a fase 0 provar o teto) | 3–6 meses |
| 5 | Otimizações da lógica (EE) | Contínuo |

---

### Anexo: o que foi feito nesta investigação (isolado, sem commit)

- **Amostrador por sinal com pilha:** na cópia descartável (`scratchpad/clean`). Binário de PC descartável, 60 s de
  luta, 9.573 amostras.
- **`GODHAND_CALL_PROFILE` e `GODHAND_SAMPLE_PROFILE`:** testados. O segundo só funciona no Windows.
- **`PS2X_VU1_FRAMESTATS`:** com o binário de PC do pacote B, 50 s (`scratchpad/cp/vu1fs.csv`), sem gravar dados do
  jogo.
- **Leitura do código gerado:** só leitura, sem reprodução neste relatório.
- **O projeto (`source/godhand-recomp`, `patches/`, `builds/`, A e B) não foi alterado.**
