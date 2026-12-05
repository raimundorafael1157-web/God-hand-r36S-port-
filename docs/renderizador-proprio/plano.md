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
   - **Conferido no PC (04/12, medido; ramdump-30 e ramdump-25 novo, buffers 0 e 1):** tags de DMA, palavras,
     execuções do VU1 (1.901), UNPACK (9.012), DIRECT (1.756), tags GIF por tipo (1.463/339/110) e volume IMAGE
     (1.878 KB) iguais ao `otwalk.py`; registradores somados por caminho (A+D, REGLIST, PRE) iguais a um script à parte.
     A 1ª versão errava: 330 de 339 uploads IMAGE continuam no DIRECT seguinte e o leitor do GIF recomeçava a cada
     DIRECT. Corrigido com `EstadoGif` (a tag em andamento persiste).
   - Inventário do quadro (ramdump-30): 131 texturas distintas, 178 estados de desenho, **325 desenhos** juntando
     execuções seguidas com o mesmo estado (de 1.901 execuções do VU1), 651 vértices desenhados direto pelo DIRECT.
   - `compara_lista.py` não foi refeito: a árvore do WSL é de 30/11.
2. **Renderizador fora do jogo.** Captura (código, `PS2X_VU1_SNAP_REGS=1` junto do `PS2X_VU1_SNAP`): além da memória
   antes de cada execução ('M'/'C') e dos DIRECT ('D'), grava os registradores do VU1 no começo de cada execução ('R',
   o `VU1State` cru). Para o MSCNT são os que o MSCAL deixou (matrizes e constantes): com eles a ferramenta monta o
   mesmo pacote do `GSNativeMesh` (cd8f e 4dfe) sem rodar o VU1. Ideia para o jogo (hipótese): o VU1 roda só os
   ~157 MSCAL por quadro (preparação) e os ~1.744 MSCNT viram desenho nativo.
   Para montar a árvore no WSL: `R2_EXTRA="R2-proprio-extras.patch" scripts/r2/r2.sh montar` (o patch junta tudo o que
   veio depois do cumulativo de 30/11: reescrita lote 1, espera ociosa, leitor, cd8f, cache de texturas, threads fixas,
   leitor reaproveitável e o snap dos registradores).
   Depois: captura do quadro 4945 (`PS2X_RAMDUMP` + `PS2X_GS_VRAM_DUMP` do field anterior).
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

## Resultados da etapa 2 (04–05/12; medido no PC, fora do jogo, quadro desenhado pela lista do field 4945 → FBP 0x70, comparado com o gsfield-4946)
- Captura: `PS2X_VU1_SNAP` + `PS2X_VU1_SNAP_REGS=1` (registros G estado do GS, R registradores do VU1, K XGKICK), com
  `PS2X_VU1_NATIVE=0 PS2X_GS_NATIVE_STRIP=0`. O quadro do jogo continua idêntico com a captura ligada.
- A lista do field 4945 desenha o **próximo** quadro no buffer de trás (FBP 0x70); 0x0 e 0x70 são os dois buffers da tela.

| variação (`renderiza`) | 0x70 × gsfield-4946: % dif / >16 / média |
|---|---|
| `RENDERIZA_SAIDA=tudo` (saída exata do VU1 em tudo: mede só o desenho) | 99,55 / 31,11 / 19,92 |
| `RENDERIZA_CLIP=1` (conta própria no cd8f 20c0/2338/2378 e 4dfe/2cfd 520; o resto pela saída exata) | 99,55 / 31,34 / 19,98 |
| `RENDERIZA_CLIP=1 RENDERIZA_358=1` | 99,66 / 59,47 / 64,51 (errado) |

- Com a saída exata, a cena aparece inteira e no lugar. O que sobra é do desenho: personagens mais claros e granulados,
  bordas serrilhadas, céu um pouco mais saturado (hipóteses: filtro/amostragem de textura, TFX, neblina, dithering).
- A conta própria fica a 6,56 de média da saída exata (0,84% > 16): quase certa onde cobre.
- A entrada 0x358 do cd8f (recorte) **não** é a mesma conta do 0x20C0: precisa ser transcrita do microcódigo.

## Etapa 3: como entrar no jogo (desenho, 05/12)
- **Caminho escolhido (código lido):** o frontend do GS já sabe entregar o fluxo GIF cru a um backend
  (`GSRasterBackend::WantsRawGif/RawGif/VSync`, usado pelo backend do PCSX2). O renderizador próprio entra como mais um
  backend desse tipo (`PS2X_GS_RENDERER=proprio`), rodando na thread do GS com o contexto GL dela, com o mesmo código
  do `renderiza` (leitor do GIF, estado do GS, alvos por FBP, texturas decodificadas uma vez e guardadas). Isso troca
  o raster atual (o "44% esperando o GS") sem mexer no VU1.
- **Depois:** os lotes conhecidos (cd8f, 4dfe/2cfd) chegam como malha nativa (o pacote do `GSNativeMesh`, já usado no
  passo 3a) e o VU1 deixa de fazer a conta (passo 3d); conta no vertex shader com a malha guardada.
- **Falta ver no código:** como o backend do GPU apresenta o quadro no aparelho (DRM) sem ler os pixels de volta, e
  as leituras da VRAM pela CPU (local → host) com o GS sem desenhar na VRAM.

### Etapa 3a: o backend no jogo (05/12, commit 6258f84; código, ainda sem rodada)
- `runtime/nativo/gs_proprio.h` (no patch `R2-proprio-extras.patch`): o GS espelho do `renderiza` virou cabeçalho comum,
  usado pelo `renderiza` e pelo jogo. Mudanças em relação ao v5 (código):
  - funções de GL por ponteiro (`Fn::carrega`), sem ligar com a libGLESv2;
  - texturas guardadas entre quadros, invalidadas só quando um upload (ou o primeiro desenho num alvo) cai nas
    páginas delas (antes: todas refeitas a cada upload);
  - upload que cai num alvo do mesmo formato atualiza o FBO; de outro formato, o alvo vai para a VRAM e é desfeito;
  - cópia local→local e leitura local→host (alvos desenhados voltam para a VRAM espelho antes).
- `gs_proprio_backend.cpp`: `PS2X_GS_RENDERER=proprio` (só Linux), backend de GIF cru dentro do `GSThreadedBackend`,
  contexto EGL próprio (`GSGL::Context`), quadro pela leitura do FBO do DISPFB (`Present`), relatório `[proprio]` a
  cada 5 s (GIF ms/vsync, present ms, desenhos, decodificações, alvos). Alvos 640x512 (`PS2X_PROPRIO_ALVO=LxA`).
- Ainda roda o VU1 (as malhas conhecidas chegam pela conta de CPU do frontend). Falta medir no PC e no aparelho.

### Onde parou (05/12, 01:05 de Brasília, pausa pedida pelo usuário)
- Medido no aparelho: pacote combinado 0ba06943 (próprio = 3d65643) deu 1,73 fields/s contra 1,17–1,21 do atual (+45%).
- Último commit: e5c02d2 (= ec91e2d + texturas 5). Ainda não medido no PC: o passo 3h (quem desfaz alvos, onde a thread
  do jogo espera pelo gráfico, PS2X_PROF=2 + PS2X_GS_WAIT_STATS=1) estava rodando no PC quando parou.
- Próximos: cortar leituras de alvo (14–22 por 5 s no aparelho) e a espera da thread do jogo (48%); a frente de funções
  leva o cd8f:0x358 para o jogo (PS2X_VU1_NATIVE_358=1); a frente de texturas cuida do custo do IMAGE.

### Retomada (05/12, manhã)
- Escrita de outro formato num alvo (a PSMT4 na página 0x16d que desfazia 0x140/0x160 a cada vsync): `Gs::alvoParcial` lê
  do FBO só as páginas tocadas em parte (as cobertas inteiras não), mantém o alvo e devolve essas páginas da VRAM para o
  FBO antes do próximo desenho. As páginas ficam "da VRAM" (`Alvo::paginasVram`) até um desenho cuja tesoura passe por
  elas, para a ida do FBO para a VRAM não estragar o alfa acima de 0x80 da textura. `PS2X_PROPRIO_PARCIAL=0` volta ao
  caminho antigo. Teste sem dados do jogo: `tools/nativo/teste_alvos.cpp` (VRAM final igual ao caminho antigo, 0 bytes).
- Present sem esperar: `GSRasterBackend::PresentsAsync()`; no próprio o `GSThreadedBackend` põe o present na fila e
  devolve a última imagem pronta (um present a mais de atraso), e o `Sync(Presentation)` deixa de esvaziar a fila.
  `PS2X_PROPRIO_PRESENT_ASYNC=0` volta ao síncrono.
