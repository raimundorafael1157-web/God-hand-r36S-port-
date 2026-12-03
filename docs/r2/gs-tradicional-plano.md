# R2 — GS tradicional (vertex/fragment) em GLES 3.2: plano e ponto de partida

**Status (29/11/2026):** etapa 1 implementada e testada no PC: a classe, a escolha por variável, o repasse para o
compute e a classificação das primitivas. **O desenho por raster ainda não existe.** Ver "Resultado da etapa 1".

## Resultado da etapa 1 (medido no PC)
- **Código:** `GSRasterGlesBackend` (`include/runtime/gs/gs_raster_backend.h`, `src/lib/gs/gs_raster_backend.cpp`),
  escolhido por `PS2X_GS_RENDERER=raster` em `gs_threaded_backend.cpp`. Patch em `patches/R2-gs-raster-WIP.patch`.
  - Hoje repassa **todas** as chamadas ao `GSGpuBackend` (compute da R1-A), na ordem original, inclusive a leitura
    assíncrona de VRAM do `GSThreadedBackend`.
  - Classifica cada primitiva: pronta para o raster só com cor, ou o motivo pelo qual não está.
  - Mede o tempo de submit, flush, sync, present e transferências, por apresentação.
- **Equivalência:** 70 s de luta com `PS2X_GS_RENDERER=raster`. Os 51 fields (4940–4990) e a VRAM no 4990 são
  **idênticos** à rodada normal.
- **Classificação da luta: 1.598.031 primitivas, só 336 (0,02%) sem textura.**
  - 1.596.807 têm textura, 516 usam blending e 372 testam ou escrevem Z.
  - Por tipo: 1.525.396 triângulos em faixa, 50.533 leques, 22.102 sprites (só 336 deles sem textura).
- **Consequência:** a etapa "primitivas só com cor" sozinha **não muda o desempenho** de God Hand. O raster só passa a
  render quando desenhar **triângulos em faixa com textura**, que são 95% das primitivas. Isso exige:
  - cache de texturas (PSMCT32/16 e PSMT8/4 com CLUT);
  - Z;
  - o blending usado pelo jogo;
  - sincronizar o alvo de desenho com a VRAM do compute.
- **Barreira conhecida (código):** o caminho por hardware que já existe no `GSGpuBackend` (`setupHardwareRaster`)
  exige OpenGL 4.6 com `GL_ARB_fragment_shader_interlock`. O GLES 3.2 do Mali não tem isso. No GLES, o desenho precisa
  ir para um framebuffer de verdade e ser "resolvido" para a VRAM (SSBO) antes de qualquer operação do compute que leia
  essa região.


## Interface que o backend precisa implementar (código)
`runtime/ps2xRuntime/include/runtime/gs/gs_backend.h`, classe `GSRasterBackend`:
- `Initialize`, `Reset`;
- `Submit(GSPrimitiveBatch)`: primitivas já montadas pelo frontend;
- `LoadClut`;
- `BeginTransfer`, `UploadImage`: envio da EE para a VRAM;
- `Flush`, `TextureFlush`, `Sync`;
- `Present`;
- `ClearFramebuffer`;
- `ConsumeLocalToHostBytes`: leitura da VRAM pela EE;
- `ReadVram`, `WriteVram`, `SnapshotVram`;
- `GetTransferSnapshot`.

O backend roda dentro do `GSThreadedBackend`, na thread do GS. Há também o caminho `WantsRawGif()`/`RawGif()`: o
backend recebe o fluxo GIF cru, sem passar pela montagem de primitivas do frontend.

## Descoberta: o projeto base já tem um backend de "GS do PCSX2" (código)
- `gs_pcsx2_backend.h/.cpp` carrega o `pcsx2gs.dll` no Windows: o renderizador por hardware do PCSX2, recebendo o GIF
  cru e os vsyncs. É o renderizador padrão do projeto base no Windows.
  - O comentário cita `docs/GS_PCSX2.md`, que não existe nesta cópia.
- **No R36H isso não serve direto (hipótese forte):**
  - o renderizador por hardware do PCSX2 atual usa OpenGL de desktop ou Vulkan;
  - a Mali-G31 deste firmware só tem OpenGL ES 3.2 e não tem driver Vulkan (pesquisa de God of War, `ico-pc #201`);
  - os ports para Android (AetherSX2/NetherSX2) tinham um GLES próprio, mas são de código fechado ou derivados sem
    fonte confiável.
- **O que se aproveita:** o modelo de integração. Um backend que recebe o GIF cru (`WantsRawGif`) e mantém a própria
  VRAM e as próprias texturas já tem lugar no runtime. O caminho por `Submit` (primitivas montadas) também serve e é
  mais simples para começar.

## Plano
1. **Primitivas sem textura:** triângulo, strip, fan e sprite com cor Gouraud/flat, em `Submit`.
   - Cada lote vira um buffer de vértices: posição 12.4 menos o offset do contexto, Z de 24/32 bits, cor.
   - Desenho num FBO ligado à região da VRAM (FBP/FBW/PSM) e scissor do contexto.
2. **Alvos de desenho:**
   - o frame e o Z de cada contexto viram texturas GL, chaveadas por (base, largura, PSM);
   - a VRAM do PS2 continua existindo e é a fonte da verdade nas transferências: as texturas são escritas de volta na
     VRAM quando algo a lê (`Sync`, cópia, `ReadVram`, `Present` via VRAM, se for preciso).
3. **Texturas:**
   - decodificar a VRAM (PSMCT32/24/16, PSMT8/T4 com CLUT) para uma textura RGBA8, chaveada por TEX0 e invalidada por
     página escrita (`gs_texture_page_cache.h` já existe no runtime);
   - textura que é um alvo de desenho: usar a própria textura GL do alvo.
4. **Shader de fragmento:**
   - TFX (modulate, decal, highlight, highlight2), TCC;
   - alpha test (ATST/AREF/AFAIL);
   - FOG;
   - FBA/PABE, se aparecerem.
5. **Blending:**
   - `(A−B)·C>>7 + D` com os casos que o `glBlendFunc`/`glBlendEquation` cobrem;
   - os casos que não cobrem: caminho por cópia (o Mali não tem framebuffer fetch: medido no R1, "no framebuffer
     fetch"), com contador no log.
6. **Profundidade:** ZTST/ZTE/ZMSK com `GL_DEPTH_COMPONENT32F` ou 24.
7. **Transferências e cópias:** HOST→LOCAL (upload, já em `UploadImage`), LOCAL→LOCAL e LOCAL→HOST
   (`ConsumeLocalToHostBytes`).
8. **Present:** a partir da textura do alvo correspondente a DISPFB, sem passar pela VRAM quando possível.

## Como verificar
- **Gabarito:** o GS em compute shaders (R1-A), que bate com a CPU salvo 43 bytes.
- **Comparação:** `PS2X_GS_FIELD_DUMP` e `PS2X_GS_VRAM_DUMP` no PC (llvmpipe) com `tools/r1/cmp3.py`.
- **Meta realista:**
  - imagem visualmente igual, com diferenças pequenas e medidas nas bordas (regras de rasterização diferentes);
  - sem promessa de igualdade byte a byte. Cada diferença fica contada e registrada.
- **Desempenho:** só o R36H dá a resposta. No PC o llvmpipe não representa o Mali.

## Ordem sugerida para a próxima sessão
1. Classe `GSRasterGlesBackend` registrada como `PS2X_GS_RENDERER=raster`, com fallback total para o backend de
   compute em tudo o que ainda não estiver implementado. Assim o jogo continua certo o tempo todo.
2. Implementar o passo 1 do plano (sem textura) e comparar.
3. Seguir na ordem do plano, sempre comparando com o gabarito.


## Etapa 2: raster desenhando de verdade (medido no PC, 29/11/2026)
- **Implementação:**
  - fica dentro do `GSGpuBackend` (`src/lib/gs/gpu/gs_gpu_raster.inc`), ligada por `PS2X_GS_RENDERER=raster`, que
    chama `SetRasterMode`;
  - patch em `patches/R2-gs-raster-WIP.patch`.
- **Alvos:**
  - a cor (FRAME PSMCT32) é uma textura RGBA8;
  - a profundidade (ZBUF Z16/Z16S/Z24) é uma textura DEPTH32F, com o valor Z/2²⁴;
  - os dois são carregados da VRAM (SSBO) e escritos de volta por shaders de compute que usam `readPixel` e
    `writePixelRaw` do próprio compute;
  - o Z chega à textura de profundidade por um triângulo de tela cheia com `gl_FragDepth`.
- **Texturas:**
  - PSMCT32/24/16/16S e PSMT8/T4 com CLUT (a versão vem do `clutSlot` do compute) são decodificadas para RGBA8 por um
    shader de compute;
  - um cache as guarda, invalidado por uma geração por página, que sobe a cada upload e a cada descarga do alvo.
- **Desenho:**
  - vértices em lotes, com um "run" por mudança de estado;
  - shader de fragmento com TFX (MODULATE, DECAL, HIGHLIGHT, HIGHLIGHT2), alpha test, AFAIL FB_ONLY em duas passadas
    e fog;
  - blending fixo `(Cs−Cd)·As/128 + Cd` (`ALPHA=0x44`) e teste Z GEQUAL/GREATER/ALWAYS da GPU.
- **Fora do raster, vai para o compute:**
  - sprites com textura;
  - FRAME diferente de PSMCT32 ou com máscara;
  - DATE;
  - outros ALPHA;
  - REGION_CLAMP;
  - Z32.
- **Protocolo:** antes de qualquer operação do compute que leia a VRAM, o raster desenha o pendente e escreve de volta
  o retângulo sujo. Se a operação pode escrever nos alvos, ele os descarta. Uploads fora dos alvos não fazem o raster
  sair.
- **Bug corrigido:** FBP e ZBP estão em páginas e as funções de VRAM em GLSL esperam blocos (×32). A primeira versão
  lia e escrevia a VRAM no lugar errado.
- **Equivalência:**
  - Sem textura (`PS2X_GS_RASTER_NOTEX=1`): o field 4960 sai **idêntico** ao compute (0,00% de pixels diferentes).
  - Com textura, 70 s de luta, 51 fields (4940–4990):
    - **72,9% dos pixels diferem, com diferença média de 1,74** (em 0–255);
    - só **0,110% passam de 16** (no máximo 0,180% num field);
    - visualmente igual.
  - **Classificação:** diferenças de arredondamento do filtro bilinear e da interpolação de cor e Z por hardware.
    Não há área faltando nem trocada.
- **Volume:**
  - 1.269.471 primitivas pelo raster (89.545 runs, 159.304 desenhos) e 34.246 pelo compute;
  - motivos de ir para o compute: 15.768 FRAME diferente, 10.108 ALPHA diferente, 7.634 sprite com textura,
    736 formato de textura.
- **Custos medidos no PC (llvmpipe, não representa o Mali), 70 s:**
  - cargas de alvo: 1.443, 5,1 s;
  - descargas: 1.454, 2,9 s;
  - texturas decodificadas: 26.731, 6,5 s;
  - conversão de primitivas (CPU): 42,7 s;
  - desenho: 10,0 s.
- **A melhorar:**
  1. A conversão de primitivas na CPU é a maior parcela: uma chamada por primitiva, com vetor de floats. O próximo passo
     é agrupar.
  2. Reduzir as idas e voltas: as 1.443 cargas/descargas vêm da alternância com o compute, por FRAME e ALPHA
     diferentes.
  3. Re-decodificação de textura quando a CLUT muda.

## Etapa 3: mais estados no raster (medido no PC, 29/11/2026)
- **Novos no raster:**
  - sprites com textura;
  - ALPHA 0x68 (Cs·FIX+Cd), 0x29 (Cd·FIX+Cs), 0x48 e 0x64, com FIX ≤ 128, por `BlendColor`;
  - máscara do FRAME só na cor (`0xFF000000`) ou só no alpha (`0x00FFFFFF`), por `ColorMask`;
  - texturas T8H, T4HL e T4HH, e Z como textura.
- **Correções:**
  - estado dos lotes zerado antes de comparar;
  - invalidação de texturas quando o compute desenha ou copia em páginas que viram textura.
- **Luta, 70 s, 51 fields (4940–4990):**
  - diferença média de 2,31 níveis;
  - **0,112% dos pixels acima de 16** (no máximo 0,180%);
  - visualmente igual.
- **Primitivas pelo compute:** de 34.246 para 10.080. O raster desenhou 1.786.668 no mesmo tempo, contra 1.297.102
  antes: a luta andou ~38% mais longe no PC.
- **Não-determinismo:** duas rodadas iguais diferem em ~0,01% dos pixels de alguns fields (diferença média de 1 a 7).
  Causa ainda não achada.
- **Pacote para o R36H:** `GodHand-R2-raster.zip`, build `85f280a0`. Roteiro em `scripts/r2/run_r2.sh`: C = compute,
  R = raster, os dois com o VU1 nativo.

## Primeiro teste no R36H (build 85f280a0, 29/11/2026)
- **Velocidade (medida no `present.csv`, depois do field 4945; os dois com o VU1 nativo):**
  - **C (compute): 0,51 field/s, ~1.965 ms por field**;
  - **R (raster): 1,37 field/s, ~730 ms por field (~2,7×)**.
- **Imagem do R no Mali: errada.**
  - A cena 3D sai preta e só o HUD aparece (field 4945: 98% dos pixels diferentes).
  - O C saiu idêntico ao do PC (0,00%).
  - **O ganho não vale enquanto a imagem estiver errada.**
- **Sem erros de GL** e com o framebuffer completo. Custos no R, de todo o teste:
  - decodificação de texturas: 25,2 s para 22.477 texturas;
  - conversão: 24,2 s;
  - desenho: 22,1 s;
  - flush do compute ao entrar no raster: 28,1 s.
- **Hipótese:** a limpeza de tela grava Z = 0, que caía exatamente no plano próximo (z_ndc = −1). O Mali descarta essa
  primitiva; o llvmpipe não. Sem a limpeza, os triângulos (GEQUAL) falham contra o Z velho.
  - **Correção:** profundidade = (Z + 1) / (2²⁴ + 2), sempre dentro de (0, 1), aplicada na carga, no desenho e na
    descarga. No PC, a ida e volta continua exata e a imagem igual (0,10% acima de 16).
- **Próximo teste no aparelho (build 3d52490b):**
  - R normal;
  - Z: sem teste de profundidade, para diagnóstico;
  - T: só primitivas sem textura, para diagnóstico.

## Segundo teste no R36H (build 3d52490b, 29/11/2026)
- **R (raster):** 1,354 field/s, 739 ms por field. Imagem errada: cena preta, field 4945 com 98,31% dos pixels
  diferentes.
- **Z (raster sem teste de profundidade):** imagem igual à do R, com exatamente os mesmos números. **A profundidade não
  é a causa.**
- **T (raster só para primitivas sem textura):** o raster desenhou só 56 primitivas e o compute desenhou o resto.
  **Mesmo assim a cena sai preta.**
  - O problema está na troca entre a VRAM e as texturas da GPU, não no desenho.
- **Hipótese:** no Mali, preencher textura por `imageStore` a partir de compute shader não funciona. Isso afeta tanto o
  alvo carregado quanto as texturas decodificadas, que saem pretas. Qualquer desenho do raster por cima da cena
  (limpeza, efeito de tela cheia) grava preto na VRAM.
  - No PC (llvmpipe) funciona: a ida e volta é exata.
- **Mudança:** o compute escreve num buffer (SSBO, binding 14) e a textura é preenchida por `glTexSubImage2D` a partir
  dele (`GL_PIXEL_UNPACK_BUFFER`). Nenhum `imageStore` sobrou no raster. No PC, a ida e volta continua exata e a imagem
  igual.
- **Próximo teste (build d84d9034):** R e T com `PS2X_GS_RASTER_SELFTEST=1`, ida e volta da VRAM nas 3 primeiras
  cargas. O log diz se a carga funciona no Mali.

## Teste no aparelho — build d84d9034 (carga por PBO), 2026-11-29 (medido, `tools/ia/analisar_rodada.py`)
| rodada | fields/s | ms/field | quadro 4945 vs PC compute |
|---|---|---|---|
| R (raster) | não chegou ao field 4945 (state só carregou aos 84,9 s; field 161 levou 50,7 s) | — | sem dump |
| T (raster sem textura, quase tudo no compute) | 0,5179 | 1930,7 | 0,00% dif. (máx 1) — **imagem certa** |

- Autoteste de ida e volta: 0 palavras diferentes (3 de 3) nas duas rodadas.
- R: "flush do compute ao entrar no raster: 70493.7 ms" (na 3d52490b: 0.2 ms); thread `mali-utility-wo` com 54% de um núcleo, GSThread 7%.
- Conclusão (medido): o PBO corrigiu a imagem (T, antes 97% errado, agora igual ao PC). Hipótese para a lentidão: o
  `glTexSubImage2D` de um buffer escrito pelo compute é resolvido na CPU pelo driver r13p0 e serializa a GPU.

## Build c68f7302: stage -> textura por desenho (sem PBO)
- Fragment shader lê o stage (SSBO binding 14) e escreve a cor (unpackUnorm4x8) ou gl_FragDepth; usado se
  GL_MAX_FRAGMENT_SHADER_STORAGE_BLOCKS > 0, senão PBO. `PS2X_GS_RASTER_STAGE=pbo` força o PBO. O log mostra o modo e
  "stage->textura (...) N vezes, X ms".
- PC (llvmpipe, medido): quadro 4945 vs raster anterior do PC: 0,00% dif., máx 1. Pacote: `GodHand-R2-raster-c68f7302.zip` (R 120 s + T 90 s).

## Teste no aparelho — build c68f7302 (stage->textura por desenho), 2026-11-29 (medido)
| rodada | fields/s | ms/field | quadros/s | quadro 4945 |
|---|---|---|---|---|
| R (raster) | 1,4379 | 695,5 | 0,419 | vs PC compute: 91,32% dif., 0,079% > 16, média 2,27 (mesmo perfil do raster no PC: 92,46% / 0,097% / 2,38); vs raster do PC: 0,021% > 16 |
| T (raster sem textura) | 0,5959 | 1678,2 | 0,224 | = PC compute (máx 1) |

- Imagem do raster certa no aparelho pela primeira vez (antes: 3d52490b R 98,31% / 91,3% > 16).
- R: 2,8x a velocidade do compute (C 85f280a0: 0,509). Comparado à 3d52490b R (1,354, imagem errada): +6%.
- Flush do compute ao entrar no raster: 0,2 ms (R); stage->textura por desenho: 62 vezes em 70 ms no começo.
- Custos restantes do R (CPU da GSThread, 49% de um núcleo): texturas decodificadas 24087 em 21,8 s; "conversao (so CPU)" 24,4 s; cargas 1174 em 5,5 s.

## Teste no aparelho — build b7fad78e (CLUT por conteúdo, transferências repetidas, flush adiado opcional), 2026-11-29 (medido)
| rodada | fields/s | ms/field | quadros/s | rasterDraw | desenho | flush do compute | quadro 4945 |
|---|---|---|---|---|---|---|---|
| R (padrão) | 1,603 | 623,8 | 0,477 | 37.733 | 26,0 s | 19,0 s | idêntico ao da c68f7302 R (certo) |
| L (PS2X_GS_RASTER_LAZYFLUSH=1) | 1,913 | 522,9 | 0,574 | 10.815 | 9,0 s | 12,5 s | sem quadro (erro no script: dump-L não criado) |

- R vs c68f7302 R (1,438): +11,5%. Decodificações 10.546 em ~120 s (antes 24.087), 9.976 ms (antes 21.827 ms).
- L vs c68f7302 R: +33%. Menos chamadas de rasterDraw (-71%) -> desenho de 26,0 s para 9,0 s: confirma no Mali o custo das quebras da passada.
- L ainda tem a diferença de 20 pixels vista no PC (causa não achada); não é padrão.

## Causa dos 20 pixels do flush adiado (PC, medido) e build 58e8b41b
- Sondagem: no modo adiado, só desenhar o pendente nos pontos do flush antigo (sem esvaziar a fila do compute) deixa
  o quadro idêntico; só esvaziar a fila não muda nada. Despejo do cache: protegido (desenha antes de apagar textura), mas não era a causa.
- Causa: runs com AFAIL=FB_ONLY e Z (estado dominante da luta, test 17fd) são desenhados em duas passadas (passa/falha).
  Primitivas sobrepostas no mesmo run saem fora de ordem; lotes maiores (modo adiado) juntam mais primitivas.
  Prova: cortando o run quando a primitiva sobrepõe a área dele (PS2X_GS_RASTER_SPLITORDER=1), adiado = antigo = raster
  anterior. Essa correção exata custa ~10x mais runs (437 mil) e não é o padrão.
- Novo padrão (PS2X_GS_RASTER_FLUSHMODE sem valor): fila do compute só antes de ler a VRAM; desenho do pendente uma vez
  por nova pendência (como o antigo); sem glMemoryBarrier(ALL) no rasterDraw (PS2X_GS_RASTER_DRAWBARRIER=1 volta).
  PC: quadro igual ao raster anterior (máx 1); 1,59 milhão de primitivas em 50 s (antigo 1,17; adiado 1,76);
  flush do compute 17 mil vezes (antigo 42 mil).
- Pacote GodHand-R2-raster-58e8b41b.zip: R (novo padrão) 120 s + B (novo padrão com a barreira) 90 s.

## Teste no aparelho — build 58e8b41b (novo padrão de flush, sem barreira no desenho), 2026-11-29 (medido)
| rodada | fields/s | ms/field | quadros/s | rasterDraw | desenho | flush do compute | stage->textura | quadro 4945 |
|---|---|---|---|---|---|---|---|---|
| R (padrão) | **1,674** | 597,2 | 0,489 | 40.462 | 26,7 s | 14,4 s (12.111 vezes) | 14.096 vezes, 13,4 s | idêntico ao da b7fad78e R (certo) |
| B (+ barreira no rasterDraw) | 1,646 | 607,7 | 0,500 | 33.221 | 22,4 s | 11,9 s | 11.426 vezes, 10,9 s | idêntico ao R |

- R vs b7fad78e R (1,603): +4,5%, com a mesma imagem. A espera da fila do compute caiu de 19,0 s para 14,4 s.
- A barreira custa pouco: B fica 1,7% mais lento. Não era ela que deixava o `rasterDraw` caro.
- O desenho continua caro: ~0,66 ms por `rasterDraw`. L (b7fad78e), com 10,8 mil chamadas, gastava 9 s.
  - Hipótese: cada decodificação desenha em outro FBO (stage). No Mali, isso encerra a passada do alvo, que é
    gravada e relida (cor + Z, 512x448) no próximo `rasterDraw`.
  - O ganho do L vinha de lotes maiores, não da barreira.
- Base nova: 58e8b41b.

## Build 75fc4990: texturas em SSBO (PS2X_GS_RASTER_TEXSSBO=1), 2026-11-29
- **Ideia:** a decodificação (compute) escreve as texturas num pool SSBO de 24 MB (binding 15;
  `PS2X_GS_RASTER_TEXPOOL_MB` muda o tamanho). O fragment shader lê os texels direto do pool, com filtro e repetição
  feitos à mão (nearest/bilinear, repeat/clamp).
  - Não há mais cópia stage→textura nem troca de FBO na decodificação.
  - Quando o pool enche: desenha o pendente, zera o cache e reinicia.
- **PC (medido):**
  - quadro 4945 vs raster anterior: 38,7% dos pixels diferentes, mas 0,001% acima de 16 (média 1,18; é o
    arredondamento do bilinear feito à mão);
  - vs compute: 0,096% acima de 16, média 2,29 (raster com textura GL: 0,097% / 2,38);
  - 8 reinícios do pool em 50 s.
- **Pacote GodHand-R2-raster-75fc4990.zip:** R (TEXSSBO, 120 s) e S (base 58e8b41b, 90 s) na mesma sessão.

## Build a27e2f56 (noite de 29/11): três melhorias e diagnóstico, para testar no aparelho
1. **Novo padrão de flush "break"** (`PS2X_GS_RASTER_FLUSHMODE` sem valor; `draw` = 58e8b41b).
   - Nos pontos em que a 58e8b41b desenhava o pendente, agora só fecha o run. A divisão dos runs e a imagem ficam
     iguais (PC: máx. 1 contra o raster anterior).
   - Tudo vai para a GPU em menos `rasterDraw`: no PC, 1,2% das primitivas em vez de 3,5%.
   - O modo adiado (L), com menos `rasterDraw`, foi o mais rápido no aparelho.
2. **Texturas em SSBO (`PS2X_GS_RASTER_TEXSSBO=1`) com REGION_CLAMP/REPEAT no shader** e decodificação só da região usada.
   - As primitivas que iam para o compute por REGION_CLAMP (motivo 8: sprites de pós-processamento lendo o próprio
     alvo) passam a ir para o raster.
   - PC: primitivas no compute de 4.080 para 368 em 50 s; o flush de motivo 1 (conflito de textura no compute,
     8,3 s de 12,5 s de flush no PC) sumiu.
   - Imagem contra o compute: 0,094% acima de 16 (raster anterior: 0,097%).
3. **Correção: leitura do próprio alvo.** Se uma textura lê páginas do alvo com desenho pendente, o alvo é gravado
   antes de decodificar. Antes, só o compute tratava esse caso. No modo padrão, a imagem ficou idêntica (63 vezes em 50 s).
4. **Diagnóstico no log:**
   - lista de extensões GL (`[gs-gles] extensoes:`), para saber se existe *framebuffer fetch* de profundidade;
   - flush do compute dividido em transferências, CLUT e anel, com número de vezes e tempo por motivo.
- **Pacote GodHand-R2-raster-a27e2f56.zip, três rodadas:**
  - R: SSBO + break, 90 s;
  - N: só break, 80 s;
  - S: base 58e8b41b, 80 s.
  São 14 arquivos na pasta ENVIAR.

## Build 32a6cab7: pulo de quadros opcional (PS2X_GS_FIELDSKIP=N), arriscado, autorizado pelo usuário
- **Achado (medido, PC):** o jogo desenha um quadro a cada 2 fields. Num intervalo chegam ~14 mil primitivas e no
  seguinte nenhuma; ou seja, ele roda a 30 quadros de jogo por segundo. Logo, 1,674 fields/s ≈ 0,84 quadro de jogo/s.
- **Como funciona:** com `PS2X_GS_FIELDSKIP=N`, o frontend avisa o fim de cada field ao GS da GPU (`VSync`). O GS
  conta os quadros (intervalos com primitivas) e desenha 1 a cada N.
  - Nos outros quadros, as primitivas e as limpezas de tela são descartadas.
  - Transferências, CLUT e registradores continuam.
- **Validação da lógica (medido, PC):** `PS2X_RAMDUMP=30,90` (RAM do EE 30 e 90 fields depois da carga do state).
  Com `FIELDSKIP=2`, sai **igual byte a byte** à rodada sem pulo. A lógica do jogo não muda.
- **Imagem (medido, PC):** cada quadro mostrado é idêntico (máx. 1) a um quadro da rodada normal. São os mesmos
  quadros, só que metade deles (o field 4946 com pulo = o 4945 sem pulo). Não há quadro corrompido.
- **Pacote GodHand-R2-raster-32a6cab7.zip:**
  - R: SSBO + break;
  - K: R + FIELDSKIP=2;
  - S: base 58e8b41b.
  Todas com 80 s e dump dos fields 4945 e 4946. São 15 arquivos.
- **Versão segura:** a27e2f56. Ela está em `patches/R2-arvore-segura-a27e2f56.patch` e
  `scripts/r2/run_r2-segura-a27e2f56.sh`, e o zip em `builds/seguras/` (local).
  - O pulo só liga com a variável, então esta build também é segura sem ela.

## Pacote GodHand-R2-raster-32a6cab7-completo.zip (mesmo binário, teste ampliado a pedido do usuário)
- **6 rodadas de 75 s (~9 min):**
  - R: SSBO + break;
  - K: R + pulo 1/2;
  - K3: R + pulo 1/3;
  - N: break sem SSBO, com `PS2X_GS_RASTER_WHY=1`;
  - S: base 58e8b41b;
  - L: SSBO + flush adiado, teto de velocidade.
- **Dados novos no ENVIAR:**
  - `r1-ram-comparacao.txt`: RAM do EE 20 e 60 fields depois do state, comparada byte a byte no próprio aparelho
    (S×R, R×K, R×K3, S×K). Os dumps de 32 MB ficam no aparelho só durante o teste;
  - `r1-sistema.txt`: meminfo, tempo em cada frequência de CPU/GPU/DMC, térmica, dmesg do Mali;
  - `r1-resumo.txt`: linhas-chave de todas as rodadas e a lista de extensões GL.
- São ~27 arquivos.

### Resultado da 32a6cab7-completo no aparelho (medido, 26 arquivos, quadro 4945 comparado com o PC)
| rodada | modo | fields/s | imagem |
|---|---|---|---|
| R | SSBO + break | 1,567 | certa |
| K | R + pulo 1/2 | 2,587 | quadros válidos |
| K3 | R + pulo 1/3 | 3,048 | quadros válidos |
| N | break sem SSBO + WHY | 2,041 | **errada** |
| S | base 58e8b41b (`FLUSHMODE=draw`) | 2,044 | **errada** |
| L | SSBO + lazy | 1,558 | certa |
- RAM do EE: 0 bytes diferentes em S×R, R×K, R×K3 e S×K (**medido**). O pulo não muda a lógica.
- Os quadros de S e N são idênticos ao quadro errado antigo da 54c3a833 E. **Hipótese:** imagem da VRAM da carga do
  state (o desenho não chega à VRAM no caminho sem SSBO). No PC o mesmo caminho dá imagem certa: precisa de bisseção
  no aparelho.
- Flush: dominado pela CLUT. Na R, 21,9 s dos 23,6 s de flush em 75 s (**medido**).
- Extensões GL presentes: `GL_ARM_shader_framebuffer_fetch`, `GL_ARM_shader_framebuffer_fetch_depth_stencil` e
  `GL_EXT_shader_pixel_local_storage`. dmesg: 2 falhas da GPU Mali 0x04. Térmica: até 81,5 °C.
- **Decisão:** o SSBO de texturas fica **desligado por padrão**. Ele foi mais lento no aparelho (R 1,567 contra
  58e8b41b 1,674).

## Em andamento (29/11, só no PC, sem build nova para o aparelho): cópia na escrita e pendência sem desenho
O código está em `patches/R2-cow-pendencia-WIP.patch`, um diff só de `gs_gpu_raster.inc` sobre a árvore da 32a6cab7.
Ele **ainda não entrou** no `R2-arvore-completa.patch`.

**O que foi feito (código):**
- `PS2X_GS_RASTER_COW` (padrão ligado, `=0` desliga): redecodificar uma textura que os runs pendentes usam cria uma
  textura GL nova (ou uma região nova do pool) em vez de desenhar antes. A textura antiga é apagada no fim do
  próximo `rasterDraw` (`deferredDeletes`).
- `PS2X_GS_RASTER_FEEDBACK=0`: desliga a gravação do alvo antes de textura que lê o próprio alvo. É um botão de
  diagnóstico para a bisseção da S/N.
- `rasterStore` agora desenha os runs pendentes mesmo quando o alvo não está sujo (antes retornava sem desenhar).
- `rasterApplyPending(who)`: sem SSBO e com COW, em vez de desenhar só fecha o run atual (`rasterRunBreak`).
  - `PS2X_GS_RASTER_PENDMASK` diz quem ainda desenha: 1 = textura do cache com página pendente, 2 = redecodificar
    textura existente, 4 = textura nova. Padrão: 3.
  - `PS2X_GS_RASTER_PENDDRAW=1` volta a desenhar sempre.
- Novas linhas no log: "redecodificacoes por copia na escrita" e "pendencias sem desenho".

**Medido no PC (llvmpipe, 120–150 s):**
- **COW sozinho:** imagem do 4945 idêntica (cw = cw0), mas só ~300 `rasterDraw` a menos em ~20 mil. O ganho é
  pequeno.
- **Pendência sem desenho em todos os pontos (PENDMASK=0):** `rasterDraw` de 27 mil para 3,9 mil e +10% de
  primitivas, mas a imagem muda (0,25–0,36% dos pixels, até 100 níveis). Não serve.
- **Bisseção:**
  - PENDMASK=1: imagem errada;
  - PENDMASK=2: idêntica;
  - PENDMASK=3: idêntica no 4945 com dump de 1 field, `rasterDraw` 4,7 mil;
  - PENDMASK=5: idêntica (máx. 1).
- **Problema:**
  - com dump de 21 fields (4940–4960), duas rodadas de PENDMASK=3 diferem entre si em 19 quadros, até 73 níveis;
  - a referência (PENDDRAW=1, COW=0) difere de si mesma em 13 quadros, mas no máximo 2 níveis;
  - COW ligado com PENDDRAW=1 dá no máximo 1–2 níveis.
  - Logo o COW está bom. O defeito é **intermitente** e aparece quando uma **textura nova** é decodificada sem
    desenhar o pendente antes (bit 4). A causa ainda não foi achada (**hipótese:** alguma corrida entre a
    decodificação/stage e os runs pendentes).
- **Atenção:** dump de vários fields muda os pontos de flush. Compare sempre a mesma configuração de dump e rode duas
  vezes.

## Achado de código (29/11, sessão nova, sem compilar): bloco SSBO sem buffer no caminho sem SSBO
- **Código:** desde a 75fc4990, o fragment shader de desenho (`fs` em `gs_gpu_raster.inc`) sempre declara e usa o
  bloco `TexPool` (SSBO, binding 15), mesmo sem `PS2X_GS_RASTER_TEXSSBO=1`. Nesse modo `rTexPool = 0`, e o
  `rasterDraw` só liga o ponto 15 `if (rTexPool)`: o programa tem um bloco SSBO ativo sem buffer ligado. No GLES isso
  é indefinido.
- **Código:** sem a variável, o pulo de quadros não age. `GS::vblank` só chama `VSync` com `PS2X_GS_FIELDSKIP>1`
  (ou no caminho do GIF cru, onde `n = 1` deixa `g_fieldSkipping` falso). Esse suspeito sai da lista.
- **Hipótese:** no Mali r13p0, o bloco sem buffer faz o desenho do raster não chegar à VRAM. Isso combina com:
  - S/N mais rápidas (2,04 contra 1,674 fields/s);
  - o quadro igual ao da VRAM antiga;
  - o PC (llvmpipe) certo;
  - R/L/K certas (com SSBO, o ponto 15 está ligado);
  - as 2 falhas Mali 0x04 no dmesg.
- **Atenção:** as rodadas S da 75fc4990 e da a27e2f56 não têm resultado registrado no aparelho. A "versão segura"
  a27e2f56 já tem esse shader e não foi validada no modo sem SSBO.
- **Correção:** `patches/R2-ssbo-bloco-condicional.patch`. O bloco só entra com TEXSSBO; `PS2X_GS_RASTER_POOLBLOCK=1`
  põe o bloco de volta (reproduz o defeito).
- **Rodadas preparadas em `scripts/r2/run_r2.sh` (~5 min):** S0 (defeito), S, N, F (`FEEDBACK=0`),
  D (`DRAWBARRIER=1`) e R (controle).
  - Montagem: `R2_EXTRA="R2-cow-pendencia-WIP.patch R2-ssbo-bloco-condicional.patch" scripts/r2/r2.sh montar`.
- **A conferir nos logs da 32a6cab7 (no cartão):** se `r1-N.log`/`r1-S.log` têm `[gs-raster] erro GL` no desenho.

## Teste no aparelho — build 5c04ba7a (bisseção da imagem errada), 29/11/2026 (medido, 26 arquivos)
Árvore: R2-arvore-completa + R2-cow-pendencia-WIP (neutro: `PENDDRAW=1 COW=0`) + `R2-ssbo-bloco-condicional.patch`.
State refeito nesta sessão (sha256 `480a15f2…`, carrega no field 4920); referência do quadro 4945 gerada com o mesmo
state (GS de compute no PC). Rodadas de 50 s; janela de velocidade a partir do field 4945 (~20 s, ~34–42 fields:
**curta, ruído alto**).

| rodada | modo | fields/s | ms/field | quadros/s | quadro 4945 |
|---|---|---|---|---|---|
| S0 | draw + `POOLBLOCK=1` (shader antigo) | 2,076 | 481,7 | 1,401 | **errada** (95,9% > 16) |
| S | draw (modo da 58e8b41b) com a correção | 1,582 | 632,2 | 0,977 | **certa** (0,079% > 16) |
| N | break (padrão) com a correção | **1,911** | **523,3** | 1,046 | **certa** |
| F | S + `FEEDBACK=0` | 1,705 | 586,7 | 1,203 | certa (= S) |
| D | S + `DRAWBARRIER=1` | 1,560 | 641,2 | 1,055 | certa (= S) |
| R | SSBO de texturas + break | 1,425 | 701,5 | 1,093 | certa (perfil do SSBO) |

- **Causa confirmada (medido):** com o bloco `TexPool` (binding 15) no shader e nenhum buffer ligado, o Mali r13p0
  desenha a imagem errada (S0); sem o bloco, a mesma rodada sai certa (S, N, F, D). A 75fc4990 introduziu o defeito.
- S, N, F e D dão quadros idênticos entre si (0 pixels diferentes). R difere no máximo 3 níveis (bilinear do SSBO).
- **N (break sem SSBO) é o melhor resultado com imagem certa até agora: 1,911 fields/s** contra 1,674 da 58e8b41b.
  **Atenção:** janela curta e state diferente; o ruído A/A medido antes é ~±9%. Repetir com rodadas mais longas.
- A S0 errada é mais rápida (2,076) porque o desenho não chega à VRAM: não conta.
- Temperatura máxima 76,9–82,3 °C.

## Verificador de GL (PS2X_GS_GLCHECK=1), 29/11 — `patches/R2-glcheck.patch`
- Antes de cada desenho do raster confere: todo bloco SSBO ativo do programa tem buffer ligado; framebuffer completo.
  Só lê estado; desligado por padrão. Carrega `glGetProgramInterfaceiv`, `glGetProgramResourceiv` e `glGetIntegeri_v`
  como opcionais (nos caminhos WGL e EGL).
- **Prova no PC (medido, llvmpipe):** S0 → "bloco SSBO ativo sem buffer ligado (bloco 0, binding 15)"; S → 0 problemas
  em 20 mil desenhos. O defeito que só aparecia no aparelho agora é detectável no PC.
- Aplicar depois do WIP e da correção: `R2_EXTRA="R2-cow-pendencia-WIP.patch R2-ssbo-bloco-condicional.patch R2-glcheck.patch"`.

## Confirmação no aparelho — build d3378bc5 (correção do SSBO + verificador desligado), 29/11/2026 (medido, 16 arquivos)
Rodadas de 100 s na ordem N, S, N2; janela de velocidade de ~66–72 s a partir do field 4945 (116–132 fields).

| rodada | modo | fields/s | ms/field | quadros/s | quadro 4945 | temp máx |
|---|---|---|---|---|---|---|
| N | break (padrão) | 1,824 | 548,3 | 0,688 | certa | 72,5 °C |
| S | draw (modo da 58e8b41b) | 1,619 | 617,8 | 0,558 | certa | 79,6 °C |
| N2 | break (repete a N) | 1,837 | 544,5 | 0,668 | certa | 80,4 °C |

- **Ruído A/A (N × N2): 0,7%** nesta janela longa (antes o ruído medido era ~±9% com janelas curtas).
- **N contra S: +12,7%** (média de N e N2 = 1,830 contra 1,619), bem acima do ruído. O modo "break" é mais rápido
  que o "draw" no aparelho (medido).
- **Melhor resultado com imagem certa: 1,830 fields/s (546 ms/field)**, padrão N. Contra a 58e8b41b (1,674): +9,3%,
  com a ressalva de que o state e a janela de medição são outros.
- Os três quadros (4945 e 4946) são idênticos entre si e têm o perfil de imagem certa (0,079% > 16).
- O número da bisseção (N 1,911 numa janela de 20 s) ficou 4% acima do confirmado: janela curta superestima.

## Cumulativo atualizado (29/11, noite)
- `patches/R2-arvore-completa.patch` = cumulativo da 32a6cab7 + `R2-ssbo-bloco-condicional.patch` + `R2-glcheck.patch`.
  O WIP da cópia na escrita continua fora (não está pronto). O anterior ficou em `R2-arvore-completa-32a6cab7.patch`.
- Verificado: base + R0-tela + cumulativo novo reconstrói a árvore byte a byte.
- PC (medido): árvore só com o cumulativo novo, padrão N, quadro 4945 **idêntico** ao da N com WIP neutro (d3378bc5);
  verificador de GL: 0 problemas em 20 mil desenhos. Binário ARM: 65840c31 (ainda não rodou no aparelho).

### Repetição da confirmação (mesmo pacote d3378bc5, outra sessão no aparelho, 29/11 noite; medido)
| rodada | fields/s | ms/field | quadros/s | temp máx |
|---|---|---|---|---|
| N | 1,819 | 549,7 | 0,631 | 75,4 °C |
| S | 1,620 | 617,5 | 0,572 | 80,0 °C |
| N2 | 1,827 | 547,3 | 0,637 | 81,9 °C |

- **Reprodutível:** N em 4 execuções = 1,824 / 1,837 / 1,819 / 1,827 → **média 1,827 fields/s (547 ms/field)**,
  variação máxima 1,0%. S em 2 execuções = 1,619 / 1,620.
- **Break × draw: +12,8%**, confirmado em duas sessões. Imagem idêntica e certa em todas as rodadas.
- Detalhe: o atalho ainda imprime "~9 min no total (6 rodadas)"; texto antigo, só cosmético.

## REGION_CLAMP sem o compute (PS2X_GS_RASTER_REGIONTEX=1), 29/11 noite — `patches/R2-regiontex.patch`
- **Medido no aparelho (d3378bc5, N, 100 s):** flush do compute 39,1 s, dos quais o **motivo 1** (conflito de textura
  no compute) soma **26,0 s** em 3.685 vezes; CLUT 10,8 s; transferências 7,6 s.
- **Causa (medido no PC com `WHY`):** ~7/8 das primitivas que ainda vão para o compute são sprites com REGION_CLAMP
  (`clamp 700007fc00a`, pós-processamento lendo um retângulo do próprio alvo; tpsm 1b/0/3a), motivo 8. Sem o SSBO de
  texturas o raster não fazia REGION_CLAMP.
- **Código:** com a chave, o fragment shader faz REGION_CLAMP/REPEAT por `texelFetch` na textura comum (modo
  `uPool.w == 2`, mesma lógica de `wrapCoord` do caminho SSBO); o motivo 8 deixa de mandar para o compute.
- **PC (medido, llvmpipe, 70 s):** motivo 1: 2.420 flushes (4,6 s) → 0; primitivas no compute 3.520 → 312.
  Quadro 4945 idêntico ao do padrão. Faixa 4940–4960 (21 quadros, mesmo dump): N×N2 e G×G2 variam (máx 36 e 73
  níveis, ≤ 0,005% > 16: não determinismo antigo); N2×G2 **21 de 21 idênticos**. Conclusão: a imagem não muda.
- **Pacote GodHand-R2-raster-a4b55329.zip:** G (REGIONTEX), N (padrão), G2; 80 s cada, ~4,5 min. O atalho agora lê a
  duração da linha `# DURACAO:` do run_r1.sh.

### Resultado no aparelho — a4b55329 (G, N, G2; 80 s; medido)
| rodada | fields/s | ms/field | quadros/s | quadro 4945 |
|---|---|---|---|---|
| G (REGIONTEX) | 1,450 | 689,7 | 0,659 | certa |
| N (padrão) | 1,840 | 543,4 | 0,690 | certa |
| G2 (REGIONTEX) | 1,471 | 680,0 | 0,654 | certa |

- **REGIONTEX é 20% mais lento no aparelho**, apesar de o flush do compute cair de 32,8 s para 15,2 s e o motivo 1 sumir.
- Causa (medido, contadores G × N): os sprites leem o próprio alvo, então no raster cada um grava o alvo
  (2.427 × 60 vezes), decodifica de novo por páginas (2.937 × 779) e reinicia o desenho; desenho 17,7 s × 8,7 s,
  conversão na CPU 18,8 s × 9,4 s. No Mali isso custa mais que o flush do compute que substituiu.
- **Decisão:** `PS2X_GS_RASTER_REGIONTEX` fica desligado (padrão). Não entra no cumulativo; o patch fica registrado.
- Para esses sprites valerem no raster seria preciso ler o alvo sem passar pela VRAM (cópia de região na GPU ou
  framebuffer fetch quando a leitura é 1:1): hipótese, não testada.
- N de novo: 1,840 (5ª execução; média das 5 = 1,830).

## CLUT (PC, 29/11 noite; `patches/R2-clut.patch`, ainda não testado no aparelho)
- `PS2X_GS_CLUTSKIP=1`: só marca a pendência quando a carga entra na fila. PC (medido): 40 mil chamadas, 27 mil na
  fila, 12,7 mil sem pendência; flushes vazios do motivo 6: 1.610 → 219. `PS2X_GS_CLUTBAR=1`: barreira só de SSBO.
- Imagem: faixa 4940–4960 dentro do ruído (máx 54 níveis; A/A 36–73); verificador 0 problemas.
- Próximo: pacote com várias mudanças (controle, CLUTSKIP, CLUTBAR, as duas, repetição).

## Decisão do usuário (29/11 noite): começar o renderizador nativo
- Ciente do teto medido na Fase 0 (~6 fps na luta sem nenhum custo gráfico; IOP pode limitar em ~7 fps).
- Fase 1 (só PC): mapear as funções de desenho do jogo (quem monta os pacotes do VIF/VU1 e o `Trans`), com o
  amostrador e a gravação do GS; ver `docs/fase0/arquitetura-renderizador-nativo.md` e
  `docs/fase0/viabilidade-renderizador-nativo.md`.
