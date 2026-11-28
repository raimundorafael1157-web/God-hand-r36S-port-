# R1-A — GS nativo em OpenGL ES 3.2 no R36H (Mali-G31): estado em 28/11/2026

**Status: em andamento.** Compila e funciona no PC. No R36H o contexto GLES 3.2 já sobe, mas a GPU ainda não
desenhou um quadro: a última rodada morreu porque o compilador de shaders do Mali esgotou a memória. A correção
(shader de rasterização reorganizado, 6,3× menor depois do inlining) foi entregue e aguarda teste no aparelho.

Rótulos: **[código]** comprovado por código · **[medição]** comprovado por medição · **[hipótese]**.

## 1. O que foi implementado

O projeto já tinha um GS em GPU completo, mas só para Windows (`runtime/ps2xRuntime/src/lib/gs/gpu/`). Ele não
usa o rasterizador fixo da GPU: emula a VRAM do PS2 num SSBO e rasteriza em *compute shaders* (tiles 16×16, todos os
formatos PSMCT/PSMZ/PSMT8/PSMT4, CLUT, blending, testes de Z/alfa/destino, fog, TEXA, cópias local↔host). A R1-A
porta esse backend para Linux + EGL + OpenGL ES 3.2, em vez de reescrevê-lo [código].

| Parte | Mudança |
|---|---|
| Contexto | `gs_gl_egl.inc` (novo): EGL carregado com `dlopen`; contexto ES 3.2 **no display EGL do raylib** (o DRM/GBM do R36H), compartilhado com o dele, *surfaceless* (ou pbuffer); no PC, display *surfaceless* do Mesa |
| API de desktop ausente no ES | `glGetBufferSubData` → `glMapBufferRange`; `glClearBufferData` → `glBufferSubData`; `glBufferStorage` → `glBufferStorageEXT` (ou buffers comuns, com o anel de upload por `glBufferSubData`); consultas de tempo → EXT ou nulas |
| Shaders | Conversão automática GLSL 4.60 → GLSL ES 3.20 (versão, precisão, `GS_GLES`); remapeamento de *bindings* de SSBO quando o driver tem menos que 13 (não foi preciso no Mali: 70) |
| Z sem `double` | ES não tem `double`: usa o caminho que o backend já tinha para resolução alta (base inteira + deslocamento `float`), também a 1x |
| Mali: `readonly` | O compilador do Mali recusa passar elemento de buffer `readonly` a uma função (S0001); no ES o `readonly` é retirado (é só uma dica) |
| Mali: memória do compilador | `drawPoint/drawSprite/drawTriangle` viraram `fragPoint/fragSprite/fragTriangle` (só calculam Z, cor, fog e coordenadas); `sampleTexture` e `writePixel` aparecem uma vez; as 4 amostras bilineares são um laço. Mesmas contas. SPIR-V com tudo inlinado: **54.768 → 8.734 instruções** [medição] |
| Plano B | Sem contexto de GPU, o próprio `GSGpuBackend` passa o trabalho ao rasterizador de CPU (sem tela preta). Antes de a janela abrir, a criação do contexto espera (o display do R36H só existe depois do `InitWindow`) |
| Diagnóstico | Todos os programas são compilados mesmo quando um falha; o log mostra o trecho de código de cada erro; tempo de compilação dos shaders |
| Medição | `PS2X_GS_FIELD_DUMP=<de>,<até>,<pasta>`: grava o quadro exibido no vblank do field pedido, na linha do tempo do jogo (determinístico) |

Arquivos: `patches/R1A-gs-gles.patch` (sobre a árvore da R0), `patches/R0-tela.patch` e `patches/R0-raylib-rcore_drm.patch`
(sobre a base 14e956a + 0001–0010).

## 2. Equivalência visual no PC (Mesa llvmpipe, GLES 3.2) [medição]

Captura determinística (`PS2X_GS_FIELD_DUMP`), save da luta, fields 4935–4990 (56 quadros):

| Comparação | Pixels idênticos | Diferença ≤ 8 níveis |
|---|---|---|
| GPU (GLES) × CPU | 99,89% a 99,95% em todos os fields | 100% |
| GPU sem `EXT_buffer_storage`, com remapeamento ou com pbuffer × CPU | iguais ao caminho padrão | 100% |
| Plano B (GPU indisponível) × CPU | 100% | 100% |
| CPU do R36H × CPU do PC | mediana 99,99% | 100% |

A captura pela janela (`PS2X_SCREENSHOT_FIELDS`) não serve para comparar: duas execuções só de CPU já diferem, porque
ela pega o GS no meio de um quadro.

## 3. Rodadas no R36H [medição]

| Rodada | O que aconteceu | Causa | Correção |
|---|---|---|---|
| 1 (`rodada1-cpu-fallback`) | As 3 etapas usaram a CPU | A disponibilidade da GPU era testada antes de a janela abrir (sem display EGL) → `eglInitialize failed` | Esperar a janela; plano B dentro do backend |
| 2 (`rodada2-shader-readonly`) | Contexto ok (display do host, compartilhado, surfaceless; 70 bindings, 35 blocos por compute, `buffer storage` sim); shader recusado | `0:827: S0001: Function call discards 'readonly' access qualifier` | Retirar `readonly` no ES |
| 3 (`rodada3-oom-compilador`) | O processo morreu 10–16 s depois de criar o contexto | Compilador do Mali: RSS de 207 → 580 → 770 MB em 5 s (897 MB no total) | Shader de rasterização reorganizado (6,3× menor) |

Ambiente medido: Mali-G31, OpenGL ES 3.2 `v1.r13p0-01rel0`, GPU fixa em 520 MHz, painel DSI 640x480p78, kernel 4.4.189.
Antes da rodada 1 a partição `/home/ark` estava cheia (0 MB) com cópias de testes antigos; o atalho agora apaga só as
pastas de execução dos nossos testes e roda direto do cartão.

## 4. Ainda não medido

- Desempenho da GPU no R36H (fps de apresentação, fields/s, CPU por thread, carga da GPU): nenhuma rodada chegou a desenhar.
- Equivalência visual no Mali.
- Tempo de compilação dos shaders no Mali e reaproveitamento do cache (`PS2X_GS_SHADER_CACHE_DIR`).

## 5. Riscos conhecidos [hipótese]

- O compilador do Mali ainda pode precisar de mais memória do que há. Próximo passo, se for o caso: variantes do
  shader por tipo de primitiva ou por formato de textura (cada uma bem menor).
- Rasterizar em *compute* numa GPU pequena (Mali-G31) pode ficar lento; o ganho depende de quanto a GPU segura o
  trabalho que hoje ocupa um núcleo inteiro (GSThread 100% na R0).
- Mesmo com o GS na GPU, VIF/VU1 e IOP continuam na CPU; o teto estimado na Fase 0 era ~6 fps.

## 6. Como reproduzir

- PC: `tools/r1/run_pc.sh <tag> <binário> <segundos> [variáveis]`, comparação com `tools/r1/cmp3.py <ref> <teste>`.
- R36H: `scripts/r1/` (atalho "GodHand - 9 GS GPU R1", `run_r1.sh`, `monitor_r1.sh`); ~8 min; resultados em
  `ports/godhand-r1/ENVIAR`.
- Árvore de trabalho: base 14e956a + `patches/0001–0010` + `R0-tela.patch` + `R1A-gs-gles.patch`; raylib 5.5 com
  `R0-raylib-rcore_drm.patch`.
