# Texturas do renderizador próprio (`patches/R2-proprio-tex.patch`, 05/12)

Aplica por cima do `R2-proprio-extras.patch` (be883de). Cria `runtime/nativo/gs_proprio_tex.h` e troca a parte de
texturas do `gs_proprio.h`. Divisão combinada com a thread do renderizador: texturas, paletas e amostragem ficam aqui.

## O que muda (código)
- **Buffer de CLUT emulado** (512 x 16 bits), carregado na escrita do TEX0 **e do TEX2** pelas regras do CLD
  (0 não carrega; 1 carrega; 2/3 carregam e guardam CBP0/CBP1; 4/5 só se o CBP mudou), transcrito do
  `gs_cpu_backend.cpp` (`LoadClut`/`LookupCLUT`/`applyTexa`), inclusive o caso CT32 CSM1 de 8 bits com CSA e o CSM2.
  Antes, a CLUT era lida da VRAM na hora do desenho, sem CLD.
- **Erro corrigido no código antigo:** a CLUT de 4 bits (CSM1) era lida da VRAM com deslocamento pela CSA. No GS a CSA
  é o destino dentro do buffer; a leitura é sempre o bloco 8x2 no CBP. No teste, o antigo erra 100% dos texels com
  CSA≠0, CSM2, CLD=0 e CLD=4.
- **Índices uma vez:** PSMT8/T4/8H/4HL/4HH viram textura R8 sem a paleta. A paleta é uma linha de um atlas RGBA8
  256x512, achada pelo conteúdo (hash das cores já com TEXA). Trocar só a paleta (CSA/CBP/CLUT) não decodifica a textura.
- **Validação pelas páginas:** a textura é guardada pelo lugar (TBP, TBW, PSM, tamanho, mips) e confere a geração das
  páginas que lê. Página invalidada = decodifica de novo, mas só sobe para a GL se o conteúdo mudou.
- Invalidação: upload e cópia local→local (`destinoMuda`), primeiro desenho num alvo e, novo, alvo gravado de volta na
  VRAM espelho (`alvoParaVram`).
- **Amostragem no shader** (`kGlslAmostra`, `amostraGs(uv, q)`): REPEAT, CLAMP, REGION_CLAMP, REGION_REPEAT; bilinear
  manual para índices; mipmaps (MXL, MIPTBP1/2); modo RTT igual ao de antes (uEscala, alfa a/128).
  `PS2X_PROPRIO_LODGS=1`: LOD do GS (TEX1 LCM/L/K e Q) em vez do da GPU (derivadas). Desligado por padrão.
- Texel convertido para 0..255 com arredondamento: com `texture()*255` e o `floor` do main, o llvmpipe tirava 1 de
  ~90% dos texels (medido no teste; o antigo tem o mesmo ±1).

## Teste (medido, na nuvem, Mesa llvmpipe, sem dados do jogo)
`tools/nativo/teste_tex.cpp`: VRAM aleatória, um sprite por caso, FBO lido e comparado com a regra do GS do runtime.
21 casos ok: T8/T4/8H/4HL/4HH com CT32/CT16, CSA, CSM2, CLD 0 e 4, CT32/24/16 diretas, REGION_REPEAT, bilinear 2x
(índices e direto, diferença ≤ 2), mip nível 1 com LCM=1, troca de CSA sem decodificar e conteúdo igual sem subir.
Compilar: `g++ -std=c++20 -I $R/include tools/nativo/teste_tex.cpp $R/src/lib/gs/gs_swizzle.cpp $R/src/lib/gs/ps2_gs_memory.cpp -lEGL -o teste_tex`.

## Falta
- Rodar o `renderiza` no field 4945 com o patch e comparar com o gsfield-4946 (imagem e contagem de decodificações).
- Hipóteses para o "claro/granulado" que este patch pode mexer: paletas de 4 bits com CSA erradas (corrigido) e LOD
  dos mipmaps pela GPU em vez do GS (testar `PS2X_PROPRIO_LODGS=1`).

## 2ª versão (`patches/R2-proprio-tex-2.patch`, sobre 2e9d25f)
- Medido no PC pela thread do renderizador com 2e9d25f: ~5.000–5.700 decodificações por 5 s no jogo, ~10 mil
  uploads (56–62 MB) por 5 s, e ~11–14 fields/s contra ~14–16 antes.
- Hipótese: o jogo sobe de novo, a cada quadro, texturas iguais às que já estão na VRAM, e cada upload derrubava as
  páginas inteiras. Agora o upload (IMAGE) e a cópia local→local só derrubam as páginas em que algum valor mudou
  (`escreveTransfer`); o alvo continua tratado pelo `destinoMuda` como antes. Contadores novos no Gs: `uploadsIguais`
  (uploads em que nada mudou) e `paginasMudadas`.
- Teste sintético: 23 casos ok, inclusive upload igual (sem decodificar) e upload com 1 byte mudado (decodifica e a
  imagem bate).

## 3ª versão (`patches/R2-proprio-tex-3.patch`, sobre a32ba09; só gs_proprio_tex.h)
- Pacote do aparelho com 974c257 (sem este cache), segundo o coordenador: ~820 decodificações e 1.650 envios (9,3 MB)
  por 5 s, 2 texturas guardadas, thread do GS em 100%.
- Antes de decodificar uma textura cujas páginas foram tocadas, compara o hash dos bytes crus dessas páginas com o da
  última decodificação; igual = nem decodifica nem envia (contador `brutoIgual`). Pega também páginas tocadas por
  desenho/cópia que voltaram ao mesmo conteúdo.
- Decodificação por linha (RowPart/ColumnPart do swizzle) em vez de Locate por texel.
- Teste sintético: 23 casos ok.

## 4ª versão (`patches/R2-proprio-tex-4.patch`, sobre ca1fea1)
- Medido no PC com a32ba09 (luta, cache quente): decodificações 5.000–5.800 → 3.900–4.600 por 5 s; só ~25% dos
  uploads são iguais (no menu, 99%). A luta sobe dados novos de verdade (hipótese: a mesma textura em outro endereço,
  ou animação).
- **Identidade pelo conteúdo:** a textura GL agora é guardada pela chave de conteúdo (hash dos blocos de 256 bytes que a
  textura lê, na ordem dos texels de 8 em 8, mais formato, tamanho e TEXA), não pelo endereço. O mesmo conteúdo em
  outro TBP usa a mesma textura GL, sem decodificar nem enviar (contador `deOutroEndereco`); de volta ao mesmo conteúdo
  no mesmo lugar conta em `brutoIgual`. `texturas.size()` passa a contar texturas GL (por conteúdo).
- `paginasMudadas` contava a mesma página várias vezes numa transferência (o swizzle alterna páginas); agora conta (e
  invalida) cada página uma vez por transferência.
- Teste sintético: 25 casos ok (novo: conteúdo igual em outro endereço).

## 5ª versão (`patches/R2-proprio-tex-5.patch`, sobre ec91e2d)
- Aparelho, pacote 0ba06943 (3d65643), medido: próprio 1,73 fields/s contra 1,21/1,17 do atual (+45%), thread do GS
  de 100% para 68%, 6–15 decodificações e 161–167 texturas por 5 s.
- Os 13–20 MB por 5 s da linha de relatório são `bytesUpload`: os dados de IMAGE que o jogo manda e que vão para a VRAM
  espelho (CPU), não para a GPU. Contador novo `texturas.bytesGpu`: bytes que as texturas mandam à GL (níveis
  decodificados + linhas de paleta).
- O IMAGE agora é escrito por um laço por formato (linha do swizzle uma vez por linha, compara e grava sem chamadas por
  texel). Medido no x86 (4 bits, 16 MB): 48 → 164 MB/s.
- Corrigido: em 24 bits, um texel que ficava entre dois pedaços do IMAGE era perdido (o código antigo também perdia).
- `tools/nativo/teste_upload.cpp`: 200 uploads aleatórios em 13 formatos, em dois pedaços, contra a escrita texel a
  texel: 0 diferenças. `teste_tex`: 25 casos ok.
