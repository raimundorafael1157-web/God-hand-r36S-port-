# R2 — GS tradicional (vertex/fragment) em GLES 3.2: plano e ponto de partida

**Status:** começou a investigação. **Nenhum código escrito.** Este arquivo serve para continuar o trabalho em outra
sessão.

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
