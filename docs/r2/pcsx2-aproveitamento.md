# PCSX2: o que podemos aproveitar (pesquisa de 29/11/2026)

Fonte: repositório oficial github.com/PCSX2/pcsx2 (lido por WebFetch; partes longas vieram resumidas e estão
marcadas como **não verificado**). Rótulos: terceiros (o que está no PCSX2), hipótese (o que achamos que serve).

## 1. Licença (terceiros, verificado)
- Os arquivos do GS de hardware trazem `SPDX-License-Identifier: GPL-3.0+` (GSTextureCache.cpp, GSRendererHW.cpp);
  o repositório tem `COPYING.GPLv3`.
- **É compatível com o nosso GPL-3.0:** dá para reaproveitar código do PCSX2 no runtime, com crédito e mantendo a
  licença. Isso não muda nada sobre os direitos do jogo (ver `reports/Distribuição de código recompilado.md`).

## 2. God Hand no GameIndex.yaml (terceiros, **não verificado**: trecho veio resumido)
- `SLUS-21503`, compat 5, `gsHWFixes`: `halfPixelOffset: 2` ("Depth of field effect aligned properly") e
  `nativeScaling: 2` ("Fixes post effects"). Sem gameFixes, speedHacks, clamp/round modes ou patches.
- Leitura: os problemas conhecidos do God Hand no GS de hardware são de alinhamento da profundidade de campo e dos
  pós-efeitos ao **aumentar a resolução**. Nós renderizamos em 1x, então isso pesa pouco hoje (hipótese).
- Outras versões (SLES/SLPM) não foram lidas.

## 3. Técnicas do GS de hardware que atacam os nossos dois maiores custos
| Nosso custo (medido no R36H) | O que o PCSX2 faz (terceiros) | Uso para nós (hipótese) |
|---|---|---|
| **Textura de paleta decodificada de novo a cada paleta diferente** (8.675 decodificações em 100 s na N) | Paleta separada na GPU: `LookupPaletteSource`, `m_palette_map`, `paltex`/`GPUPaletteConversion` (texturas indexadas convertidas pela paleta na GPU) | Guardar a textura como índices (R8) e a paleta como textura 256×1; o shader faz a consulta. Troca de paleta deixa de redecodificar |
| **Sprites de pós-processamento que leem o próprio alvo** (motivo 1: 26 s em 100 s; o REGIONTEX ficou 20% mais lento porque passava pela VRAM) | Alvo usado direto como fonte de textura: `m_from_target`, `m_target_direct`, `CopyRect` entre alvos na GPU (trechos parcialmente **não verificados**) | Ler o retângulo do alvo por uma cópia na GPU (ou framebuffer fetch do ARM quando a leitura é 1:1), sem descarga para a VRAM nem nova decodificação |

- REGION_CLAMP/REPEAT: o PCSX2 trata `CLAMP_REGION_CLAMP`/`CLAMP_REGION_REPEAT` no renderer (`ConvertSpriteTextureShuffleImpl`); a conta
  no shader não foi lida (está nos arquivos de shader, não buscados).

## 4. Limites
- O GS de hardware do PCSX2 roda em OpenGL de desktop, Vulkan, D3D e Metal, não em GLES 3.2. Copiar o renderer
  inteiro para a Mali não é direto (hipótese); o que serve são as **técnicas** e trechos do cache de texturas.
- Para o **renderizador nativo** (fase 1 em andamento), o PCSX2 ajuda pouco: ele emula o hardware, não entende as
  estruturas do jogo.
- O nosso runtime já tem um backend que fala com o GS do PCSX2 (`gs_pcsx2_backend.h`, caminho do GIF cru; código):
  verificar o que ele cobre antes de reaproveitar mais.

## 5. Próximos passos sugeridos
1. Ler os shaders do PCSX2 (conversão de paleta e REGION_CLAMP) e o corpo do `LookupSource`.
2. Prova no PC: paleta na GPU para as texturas PSMT8/PSMT4 no raster, atrás de uma variável, e contar as
   decodificações por "paleta diferente".
3. Prova no PC: ler o alvo direto (cópia na GPU) para os sprites de REGION_CLAMP.
