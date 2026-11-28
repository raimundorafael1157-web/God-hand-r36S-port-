# God Hand no R36H: arquitetura de renderização nativa

Investigação de 28/11/2026. **Nada foi implementado, nada foi commitado e o projeto não foi alterado.**
- Os experimentos de leitura rodaram na cópia descartável (`scratchpad/clean`).
- A linha de base é a Fase 0 (`scratchpad/fase0/r36h/`, `scratchpad/fase0/RELATORIO-FASE0.md`).

**Rótulos de evidência usados em cada conclusão:**

| Rótulo | Significado |
|---|---|
| **[código]** | Comprovado no código-fonte |
| **[medição]** | Medido (sempre diz onde: R36H ou PC) |
| **[terceiros]** | Documentado pelo projeto de referência, não reproduzido por nós |
| **[hipótese]** | Ainda não validado |

**Correção de premissa:** o nosso port **não é o PCSX2**. É uma **recompilação estática** (PS2Recomp): o código do EE já roda como C++ nativo. O que ainda é emulado são o VIF, o VU1, o GIF, o GS, o IOP e o áudio. O projeto de referência (Celosia) usa a mesma ferramenta, então a comparação é direta.

---

## 1. Investigação da solução do Shadow of the Colossus

| Pergunta | Resposta | Evidência |
|---|---|---|
| Projeto e versão | `amarqs182/celosia` (fork do `HenryKun55/celosia`), HEAD `39ab080` de 27/11/2026, 758 commits; GPL-3.0 | [código] clone local |
| Emulador ou fork modificado | Não é emulador: é o **PS2Recomp** (mesma família do nosso) com runtime próprio | [código] |
| Como funciona o nativo | **Ganchos nas funções de desenho do próprio jogo** via `runtime.registerFunction(endereço, gancho)`: `modelDisp`, `shadowDisp`, `meshDisp`, `gsReg`, pedidos de textura, camadas da lista de desenho, contexto de câmera. O gancho lê as estruturas do jogo na RAM (cabeçalho de modelo, superfícies, pacotes, matrizes) e entrega malha + matriz + estado a um backend GL/GLES | [código] `game/overrides/sotc_native.cpp` (14.406 linhas, ganchos nas linhas ~14.248–14.290) |
| O que foi substituído | Rasterização do GS (`GS::skipRaster`), VIF/VU1 para modelos (as malhas ficam em buffers da GPU, guardadas pelo endereço), decodificação do GIF | [código] `gs_frontend.cpp`; [terceiros] `native_port_plan.md` |
| O que continua emulado | A **lógica do EE** (recompilada, com 351 funções reescritas à mão). As **cadeias de DMA continuam sendo percorridas**: o código lê os pacotes do GIF no lugar só para os eventos `SIGNAL`, `FINISH` e `LABEL`, que são o que o jogo espera (`Vif1Compactor`, `GifEventScanner`) | [terceiros] `native_port_plan.md` §4 |
| IOP e áudio | **Também substituídos:** driver de som nativo (SG2) e mixer; depois do GAMECORE, o IOP emulado "não roda mais código" (`IopSubsystem::enterNativeMode`) | [terceiros] `native_port_plan.md` §6 |
| Origem da geometria | Estruturas do modelo do SotC (offsets mapeados no Ghidra; **o ELF do SotC tem os nomes das funções**) | [terceiros] `native_renderer_map.md` |
| Transformações | Matriz da câmera (contexto + `0x5a0`) × matriz do modelo; pele com ossos na GPU (`uBones[192]` via `glUniform4fv`) | [terceiros] + [código] `native_renderer_mali.cpp` |
| Texturas, luz, transparência, efeitos | Texturas enviadas pelo jogo, interceptadas e guardadas por conteúdo (texture arrays por tamanho, RGB565/ASTC); efeitos refeitos um a um como passes do SotC (bloom da camada 8, água da 9, espelho da 15, sombras por volume de stencil, DOF em fatias); dois passes de alpha-test | [terceiros] `native_renderer_map.md`, `r36s_render_merge_audit.md` |
| API | OpenGL ES 3 sobre **SDL2 KMSDRM** (shim que imita a API do raylib); backend Mali dedicado | [código] `raylib_linux.cpp`, `native_renderer_mali.cpp` |
| CPU × GPU | Thread de render própria com caixa de quadros e triple buffer; jogo travado a 30 com limitador `clock_nanosleep`; resolução dinâmica | [código] + [terceiros] |
| Otimizações específicas | Agrupamento de malhas estáticas, meshoptimizer, texture arrays, VAO estático, `DrawRange`, ordenação por programa, culling por oclusão; e na lógica, 351 funções nativas | [terceiros] |
| Limitações | Não trata painel a 77 Hz; EGL direto no GBM (`renderD128`) trava o kernel; efeitos refeitos à mão | [terceiros] `r36s_port.md` |
| Desempenho no R36S | ~33 fps de mediana num trajeto fixo, depois travado em 30; a thread do jogo continua sendo o limite (27–33 ms) | [terceiros], **não reproduzido por nós** |
| Esforço | Nativo iniciado no upstream em 14/10; R36S de 11/11 a 27/11; ~42 mil linhas de renderizador + alimentação; ~337 commits nessa área; muito trabalho de agentes | [terceiros] / [código] histórico do git |

**Não é um hack de desempenho:** os modelos são desenhados a partir das estruturas do jogo, e o pipeline do PS2 não é executado para eles [código].

---

## 2. Investigação do pipeline gráfico do God Hand

| Tema | O que foi encontrado | Evidência |
|---|---|---|
| Laço principal | `func_0030AC40` é a `main()` (chamada pelo `_start`): chama `sceGsSyncV`, `sceDmaSend`, `cSnd_update`, `cTaskManager_runAllMatching`; tem laços de espera sobre variáveis globais (`0x753D80`) | [código] |
| Atualização × desenho | Padrão Move/Trans: `Move_0x30eee8` (objetos, colisão `ChkLine`, câmera `cCamera_move`, efeitos `MoveEffect`/`MoveEsp`/`MoveEmitter`) e `Trans_0x15fba8` (`ObjTrans`, `TransEsp`, `cModel_Trans`) | [código] nomes e chamadas |
| Envio de geometria | O EE monta cadeias de DMA para o VIF1; `sceDmaSend_0x3973e8` | [código] |
| Dados no VIF/VU1 por field | **~865 lotes**. Cada lote tem `UNPACK V2-16` (28,3 mil vetores por field), `UNPACK V4-8` (66,9 mil), `UNPACK V4-16` (15,4 mil), `UNPACK V4-32` (17,6 mil), `MSCNT`, e ~877 `DIRECT` (estado do GS pelo PATH2). 78 `MSCAL` (entradas `0x0000` e `0x2000`) e **92 `MPG`** (troca de microcódigo) | [medição] PC, censo do VIF em 600 fields da luta |
| Microprogramas | 5 imagens. **3 quentes quase idênticas** (`2cfd`, `4dfe`, `390a`: ~1.280 pares, 31–39 `DIV`, 11 `CLIP`, 5–6 `XGKICK`), uma diferente (`cd8f`: 22 `CLIP`, mais escritas, desenha leques), uma rara (`5dce`). Na luta: ~516 execuções por quadro; `4dfe:520` (214) e `2cfd:520` (129) dominam | [código] código gerado; [medição] PC |
| Transformação | Por field: ~850 mil FMAC, ~27,6 mil `DIV`, ~54,6 mil `CLIP` para ~28 mil vértices → ~30 FMAC, 1 divisão de perspectiva e ~2 testes de recorte por vértice | [medição] R36H (rodada M); transformação + luz + pele = **[hipótese]** |
| Saída | 26,1 mil vértices por field ao GIF, ~7 mil envios de ~3,7 vértices, 2.050 pacotes | [medição] R36H |
| Texturas | Enviadas à VRAM do GS (337 tags `IMAGE` por field); no inventário de 26/11, 120 texturas por quadro, **100% repetidas** entre quadros | [medição] |
| Transparência e profundidade | Estado via registradores do GS (`ALPHA`/`TEST`/`ZBUF`) que chegam pelo `DIRECT` e pelos pacotes do VU1; ~99% dos triângulos com transparência; 7 alvos de render; DOF lendo o depth como textura | [medição] gravação do GS (26/11) |
| Animação | Pose no EE (`moveMotion`, `IK_InverseKinematics`); aplicação na malha provavelmente no VU1 | [código] nomes; aplicação = **[hipótese]** |
| Efeitos | Partículas (`MoveEsp`/`MoveEmitter`), filtros de tela (`classCFILTER_TAG_Filter_main`), sombra (`cObjBase_KageDraw`), 2D (`Gp_draw_*`) | [código] nomes |
| **O que a lógica precisa** | **Sem VIF e sem VU1, a RAM do jogo fica idêntica** (2 bytes, o medidor de quadro): a lógica não depende do VU1. **Sem o `Trans`, a lógica muda** a partir de ~30–45 s de luta (alguns dados do `Trans` são usados) | [medição] R36H e PC, RAM comparada byte a byte |
| **Onde interceptar** | (a) **Entrada do VU1**: `PS2Memory::processVIF1Data` (`ps2_vif1_interpreter.cpp`), nos `MSCAL`/`MSCNT`, com a memória do VU1 já descompactada e o estado do `DIRECT`. (b) Funções de desenho do jogo: `Trans`/`ObjTrans`/`cModel_Trans`, que não têm nome nas partes quentes. (c) Ponto seguro de leitura: gancho de vblank na thread do EE (`ps2x::pnach::applyContinuous`) | [código] e [medição] |

**Funções gráficas quentes sem nome:** 6.151 das 10.554 funções do jogo são `func_XXXXXXXX` [código]. O God Hand **não tem** o atalho dos símbolos que o SotC tinha.

---

## 3. Comparação arquitetural

| Componente | Shadow of the Colossus (Celosia) | God Hand | Compatibilidade |
|---|---|---|---|
| Geometria | Lida das estruturas de modelo do jogo (offsets via Ghidra, ELF com nomes) [terceiros] | Chega ao VU1 em ~865 lotes por field, compactada [medição]; estruturas de modelo não mapeadas | **Conceito sim, implementação não.** O nível de interceptação mais barato para nós é a **entrada do VU1**, não o modelo |
| Vértices | Desenrolados de strips e guardados na GPU pelo endereço [terceiros] | `V4-16` (posição?), `V2-16` (UV?), `V4-8` (cor, normal ou peso?) [medição], semântica a confirmar [hipótese] | Parcial: o cache por endereço e conteúdo vale; o decodificador é nosso |
| Transformações | Câmera × modelo na GPU; ossos em `uBones[192]` [código] | ~30 FMAC, 1 `DIV` e 2 `CLIP` por vértice no VU1 [medição]; matrizes em `V4-32` [hipótese] | **Alta**, se o microprograma for traduzido para shader |
| Texturas | Interceptadas no pedido do jogo; texture arrays; cache [terceiros] | VRAM do GS via `IMAGE`; 100% repetidas [medição]; nosso backend GLES já decodifica com cache por hash [código] | **Alta**: reaproveitar o nosso decodificador + as técnicas de array do Celosia |
| Iluminação | Refeita por passe do SotC [terceiros] | Provavelmente no VU1 [hipótese] | Média: depende de ler o microcódigo |
| Transparência | 2 passes de alpha-test, ordem de camadas do SotC [terceiros] | Registradores `ALPHA`/`TEST`/`ZBUF` do GS; ~99% com transparência [medição] | **Alta** no nível de estado do GS (já implementado no nosso GLES, com diferença média ~8/255) |
| Animações | Pele na GPU com ossos [código] | Pose no EE; aplicação no VU1 [hipótese] | Alta, **se** `4dfe` for o programa de pele |
| Efeitos | Reescritos por tipo de efeito do SotC [terceiros] | Partículas (`cd8f`?), filtros e DOF (CPU no nosso híbrido), sombra | Baixa: cada efeito do God Hand é trabalho próprio |
| Sincronização | Cadeias percorridas só para `SIGNAL`/`FINISH`/`LABEL`; thread de render; IOP/áudio nativos [terceiros] | A DMA tem que continuar terminando e o vsync tem que continuar chegando (N1 manteve isso) [medição]; o IOP satura um núcleo nas variantes rápidas [medição] | **Alta para o vídeo; e mostra que o IOP também precisa virar nativo** |

**Diferença decisiva:** no SotC, depois do renderizador nativo, a thread do jogo ficou em 27–33 ms [terceiros]. No God Hand, **sem desenho nenhum**, a GameThread ainda gasta **82,6 ms por field** e o IOP satura um núcleo [medição R36H]. Ou seja: o renderizador nativo resolve a parte gráfica, mas o teto de fps depende também do EE, do runtime e do IOP.

---

## 4. Componentes reaproveitáveis

| Do Celosia (GPL-3.0, compatível) | Uso no God Hand |
|---|---|
| Backend GLES/Mali: texture arrays, VAO estático, `DrawRange`, ordenação por programa, cache de shader, `glInvalidateFramebuffer`, resolução dinâmica, thread de render + caixa de quadros | Backend do renderizador (adaptar; o `DrawState` é do SotC) |
| Plataforma SDL2 KMSDRM + limitador `clock_nanosleep` + regras do aparelho | Apresentação na tela (nunca testada no God Hand) |
| Percorrer as cadeias de DMA só para `SIGNAL`/`FINISH`/`LABEL` | Manter a sincronização com o GS desligado |
| IOP e áudio nativos (o conceito; o driver é do SotC) | **Necessário para passar de ~7 fps** |
| Método: interruptores por função, `CHECK`/difftest, rota fixa | Junto com a nossa comparação de RAM byte a byte |

**Do nosso próprio projeto:**
- `renderer/gles/` (estado do GS → GLES, cache de texturas por hash, alvos de render, DOF híbrido);
- `PS2X_NOVIF` (N1);
- gravação de RAM e amostrador (cópia descartável).

---

## 5. Arquitetura proposta

| Opção | O que faz | Preserva lógica? | Teto de fps (base: Fase 0) | Esforço |
|---|---|---|---|---|
| Substituição completa do pipeline (estilo Celosia, por estruturas do jogo) | Ganchos em `Trans`/modelos; VU1, VIF e GIF fora | **Risco:** o `Trans` alimenta a lógica [medição] | ≤ ~7 (N2) [medição] | Muito alto: sem símbolos |
| **Substituição do VU1 (troca por código nativo por microprograma)** | Na entrada do VU1, cada lote vira um desenho na GPU, com shader equivalente ao microprograma | **Sim** (equivale ao N1, validado) [medição] | ≤ ~6 (N1) menos o custo de captura [medição + hipótese] | Médio-alto: 3 programas parecidos + 1 de efeitos |
| Interceptação das listas de desenho | Ler a cadeia de DMA inteira e converter | Sim | Igual à anterior | Igual à anterior (é a mesma coisa num nível acima) |
| Extração de geometria para render externo | Copiar as malhas uma vez, desenhar por endereço | Sim | Igual, com menos CPU por quadro | Alto (cache por endereço e conteúdo) |
| Render específico de elementos do God Hand | Personagens e cenário nativos; resto emulado | Sim | Entre 2 e 6 | Médio |
| **Híbrida (recomendada)** | **Troca do VU1 por código nativo nos 3 programas de malha** + GLES no nível do GS para o resto (`cd8f`, 2D, efeitos) + sincronização mantida + **IOP e áudio nativos** + redução do custo do runtime no EE | **Sim** | Seção 7 | Fases (seção 8) |

**Arquitetura recomendada (alvo):**
1. **GameThread:** o jogo roda inteiro como hoje, `Trans` incluído, o que mantém a lógica intacta. No `MSCAL`/`MSCNT` de um programa conhecido, em vez de executar o VU1, o lote descompactado (posições, UV, cores, matrizes e estado do `DIRECT`) é **copiado para um buffer de quadro**. O VU1 só roda para programas desconhecidos.
2. **DMA e GIF:** as cadeias continuam terminando e o vsync continua chegando. Os eventos `SIGNAL`/`FINISH`/`LABEL` são preservados.
3. **Thread de render**, em outro núcleo: converte os lotes em desenhos GLES, com um shader por programa. Agrupa por estado, guarda texturas por hash e trata os alvos de render e o DOF como o nosso backend GLES já faz. Apresenta com SDL2 KMSDRM, ritmo por relógio e cadência do painel de 78 Hz.
4. **IOP e áudio nativos** (fase posterior): libera o núcleo que o IOP satura.
5. **Ajustes do EE e do runtime** (dispatch, agendador, PGO, memória espelhada): reduzem os 82,6 ms que sobram.

---

## 6. Gargalos e riscos técnicos

1. **Teto da GameThread sem desenho: 82,6 ms por field (6 fps)** [medição R36H]. O renderizador sozinho não passa disso.
2. **O IOP satura um núcleo** (~70–80 ms de CPU por field) [medição]. Não sei se é trabalho real ou espera ativa [hipótese].
3. **Semântica dos microprogramas** (pele, luz, neblina, recorte, flags) precisa ser decifrada e reproduzida com fidelidade [hipótese].
4. **Custo por chamada de desenho no driver da Mali:** 25–37 µs [terceiros]. Os ~865 lotes por field precisam virar algumas centenas de desenhos.
5. **Os 92 `MPG` por field:** o microcódigo muda dentro do quadro, então a identificação do programa tem que ser por imagem carregada.
6. **Efeitos e alvos encadeados** (DOF lendo profundidade, filtros) [medição].
7. **A tela do R36H nunca foi testada** com o jogo.
8. **Funções gráficas sem nome** [código].

## 7. Estimativa de desempenho

Tudo abaixo é estimado a partir de medições; nada disto é medição.

| Etapa | GameThread por field | Outros núcleos | fps estimado |
|---|---|---|---|
| Linha de base B | 244,6 ms [medição] | GS 38, IOP 77 | 2,1 [medição] |
| Troca do VU1 por código nativo (3 programas) + GLES | ~85–95 ms (N1 82,6 + captura ~2–5 ms + programas não substituídos) [hipótese] | Render ~12–25 ms por quadro (400–600 desenhos × 25–37 µs [terceiros]); IOP ~80 | **~5–6** |
| + IOP e áudio nativos | igual | IOP ~0 | ~5–6 (tira o teto do IOP, não acelera a GameThread) |
| + runtime (dispatch, agendador, PGO, memória espelhada): −20 a −35 ms | ~55–70 ms [hipótese] | | **~7–9** |
| + funções nativas na lógica quente (método Celosia), −15 a −25 ms | ~35–50 ms [hipótese] | | **~10–14** |
| 15–20 fps | exige ~25–33 ms | | Não demonstrado: precisaria cortar ~60% do que sobra |
| 30 fps | exige 16,7 ms | | **Sem caminho demonstrado** |

**Memória:** ~120 MB hoje [medição], mais buffers de lote (~1 MB por field), mais cache de texturas (dezenas de MB). Folgado em 897 MB.

**GPU:** folgada (3,8 ms por quadro no replay de 27/11) [medição].

## 8. Plano em fases (nada iniciado; cada uma depende da sua autorização)

| Fase | Entrega | Critério para avançar | Critério para interromper |
|---|---|---|---|
| R0. Tela | O God Hand atual (B) desenhando na tela do R36H pelo nosso GLES ou CPU, ritmo por relógio, cadência 78 Hz | Imagem estável por 15 min, sem travar o kernel | O driver não apresenta pela DRM e nem pelo SDL2 KMSDRM |
| R1. Microcódigo | Ler e documentar os 3 programas de malha (entradas, formato do lote, matrizes, luz, recorte) | Para 1 programa: posições de tela calculadas fora do VU1 batem com as do VU1 em 100% dos vértices de 600 fields (comparação automática) | O programa depende de estado que não dá para reproduzir |
| R2. Captura | Interceptação no `MSCAL`/`MSCNT`: lotes capturados, VU1 pulado para o programa coberto | RAM igual à referência (mesmo critério do N1) e custo de captura ≤5 ms por field no R36H | A lógica diverge |
| R3. Render dos lotes | Thread de render com shader do programa 1, cache de texturas e estado do GS | Imagem dos objetos cobertos com diferença média ≤ a do GLES atual (~8/255) contra o rasterizador de CPU, nos mesmos quadros | Diferença visual sem solução |
| R4. Cobertura | Programas 2 e 3 (`4dfe`, `390a`) e agrupamento de desenhos | ≤600 desenhos por quadro; fps ≥ 5 na luta no R36H; RAM igual | Abaixo de 4 fps com tudo coberto |
| R5. IOP e áudio nativos | Áudio sem o IOP emulado | Thread do IOP < 20% de um núcleo; som sem defeitos audíveis | O jogo depende do IOP de jeito não substituível |
| R6. Runtime e EE | PGO, memória espelhada, dispatch e agendador; depois funções nativas medidas | **8–12 fps** medidos | < 8 fps após R6 → reavaliar a meta |

## 9. Testes de validação funcional e visual

- **Lógica:** RAM do EE byte a byte contra a referência em +300/+900/+1800/+3600 fields, a mesma ferramenta da Fase 0, no PC e no R36H. Tolerância: só o medidor de quadro (`0x752CE4`).
- **Visual:** capturas nos mesmos quadros do rasterizador de CPU (referência) e do nativo; diferença média e máxima por pixel, ignorando a borda de 3 px; inspeção dos efeitos (DOF, filtros, sombra, partículas).
- **Sincronização:** número de eventos `SIGNAL`/`FINISH`/`LABEL` e de vsyncs por segundo igual ao da referência; sem travamentos em 15 min; pose dos personagens no quadro N igual (pela RAM) e imagem coerente com ela.
- **Desempenho no R36H:** rodadas intercaladas (como as Fases M e 0), 90 s medidos, fps, frametime médio, p1/p99, uso por núcleo, temperatura e throttling.

## 10. Resposta direta

**Dá para construir um renderizador nativo para o God Hand que preserve a lógica.** O caminho mais seguro é **trocar o VU1 por código nativo para os 3 programas de malha**, e não ler as estruturas do jogo como o Celosia. Isso está **comprovado por medição** no ponto essencial: sem VU1, a lógica fica idêntica.

**Mas ele sozinho leva o jogo de 2 para ~5–6 fps no R36H** [medição + hipótese]. As metas acima disso dependem de trabalho fora da parte gráfica, que o Celosia também precisou fazer (IOP e áudio nativos, funções nativas na lógica):

| Meta | Avaliação |
|---|---|
| 8–12 fps | Plausível com R0–R6, mas **não garantido** |
| 15–20 fps | Exigiria cortar ~60% do custo que sobra no EE e no runtime; sem evidência hoje |
| 30 fps | Sem caminho demonstrado no R36H |

Aguardo a sua autorização antes de iniciar qualquer fase.
