# Renderizador próprio (troca GS + VU1 + VIF), receita do SotC

Branch: `claude/project-thread-lpcwwr` (sai do `claude/artifact-session-5x53uj`). Frente paralela à do caminho de
texturas do GS atual. Pedido do usuário em 04/12: fazer as duas coisas ao mesmo tempo.

## Por que (medido, pacote a6b0d3bc, 04/12)
- Todas as rodadas ~0,55 fps; nenhuma mudança saiu do ruído.
- Thread do jogo: 44% esperando o GS, 27% VU1, 20% código do jogo, 7% GIF/VIF.
- 99,9% das primitivas passam pelo caminho lento de texturas do GS emulado.
- Os passos 3a–3d (cd8f como malha nativa **dentro** do GS emulado) não renderam: o desenho continua no raster do GS,
  com a mesma textura lenta. O Celosia (terceiros) só ganhou quando o GS deixou de desenhar (`PS2X_GS_NODRAW`) e um
  renderizador próprio passou a desenhar malhas guardadas com texturas decodificadas no upload.

## Etapas
1. **Leitor da lista reaproveitável** (feito, `patches/R2-nativo-leitor.patch`)
   - `include/runtime/nativo/vif1_leitor.h`: fluxo sem cópia, memória do VU1 (mesmas regras do VIF, já conferida
     1.836/1.836), caminhada pelos VIFcodes com ouvinte, e leitor de pacotes GIF (PACKED, REGLIST, IMAGE).
   - `nativo_lista.cpp` passou a usar o header; o texto do `PS2X_NATIVO_LISTA` é o mesmo de antes (código).
   - `tools/nativo/quadro.cpp`: inventário de um quadro a partir de um `PS2X_RAMDUMP`, com o mesmo leitor.
   - **Falta (PC do usuário):** conferir os números contra o `otwalk.py` no dump +40 (1.901 execuções, 9.012 UNPACK,
     1.728 DIRECT, 331 IMAGE, PRIM 613, TEX0_1 395) e o `compara_lista.py` contra o `PS2X_VU1_TRACE`.
2. **Renderizador fora do jogo:** captura do quadro 4945 (`PS2X_RAMDUMP` + `PS2X_GS_VRAM_DUMP` do field anterior).
   Desenhar com GLES (EGL sem janela): malhas dos REF guardadas uma vez, conta do cd8f/4dfe/2cfd/390a no vertex shader
   (as contas já existem em C++ no `vu1_native_4dfe.inl` e em GLSL no compute da malha), texturas decodificadas dos
   uploads IMAGE (e da VRAM do quadro anterior para as 57% que não sobem no quadro) para texturas GL, por conteúdo.
   Comparar com `analises/referencias/pc-compute-gsfield-4945.ppm`. Ordem: cenário (cd8f) → personagens (4dfe) →
   2cfd/390a → 2D do DIRECT.
3. **Dentro do jogo** (`PS2X_PROPRIO=1`, desligado por padrão): o leitor no lugar da cópia e do VIF; programas
   conhecidos não rodam no VU1; thread de render própria; GS sem desenhar o que o nativo cobre (registradores e uploads
   seguem); o que não for coberto segue pelo GS atual, na ordem.
4. **Aparelho:** pacote N × próprio, imagem do 4945 primeiro.

## Riscos (hipótese)
- Mistura de ordem entre o que o nativo desenha e o que fica no GS (efeitos que leem o quadro anterior, RTTEX).
- Texturas que vêm da VRAM de quadros anteriores ou de desenho na VRAM (render-to-texture).
- O estado do VU1 depois de pular a conta (já visto no passo 3d: só os 4 últimos vértices importam no cd8f).
