# Novidades desde a passagem acde4cd (29/11/2026, noite)

Copie estes arquivos por cima do repositório (branch `claude/artifact-session-5x53uj`), mantendo os caminhos, e faça
o commit. Nenhum dado do jogo vai junto.

## Resultado principal (medido no R36H)
- **Imagem errada da S/N resolvida.** Causa: desde a 75fc4990 o fragment shader de desenho declarava o bloco SSBO
  `TexPool` (binding 15) mesmo sem `PS2X_GS_RASTER_TEXSSBO=1`, sem buffer ligado. O Mali r13p0 desenha errado; o
  llvmpipe tolera. Prova no aparelho (build 5c04ba7a): com o bloco de volta (`POOLBLOCK=1`) a imagem sai errada
  (95,9% > 16); sem ele, certa (0,079% > 16).
- **Novo melhor resultado com imagem certa: 1,830 fields/s, 546 ms/field** (build d3378bc5, padrão "break", média de
  N e N2 com 100 s cada; ruído A/A 0,7%). O modo "draw" (S) deu 1,619. Antes: 1,674 (58e8b41b).

## O que mudou no código
- `patches/R2-ssbo-bloco-condicional.patch`: o bloco `TexPool` só entra no shader com TEXSSBO
  (`PS2X_GS_RASTER_POOLBLOCK=1` reproduz o defeito).
- `patches/R2-glcheck.patch`: verificador de GL (`PS2X_GS_GLCHECK=1`). Antes de cada desenho confere se todo bloco
  SSBO ativo tem buffer ligado e se o framebuffer está completo. Pega o defeito acima no PC. Desligado por padrão.
- `patches/R2-arvore-completa.patch`: **cumulativo atualizado** = anterior + os dois patches acima (sem o WIP da cópia
  na escrita). Reconstrói a árvore byte a byte; quadro 4945 no PC idêntico ao do aparelho. O anterior ficou em
  `patches/R2-arvore-completa-32a6cab7.patch`. ARM desta árvore: 65840c31 (ainda não rodou no aparelho).

## Scripts corrigidos
- `scripts/setup_base.sh`: aplicava todos os `patches/*.patch` (incluindo R0/R2) e falhava; agora só 0001–0010.
- `scripts/make_sysroot.sh`: no Debian 13 o `KHR/khrplatform.h` vem no `libgl-dev`; baixa quando falta.
- `scripts/r2/r2.sh`: `montar` aplica patches extras com `R2_EXTRA="a.patch b.patch"`; `pacote` grava o sha256 do
  state no `SHA256SUMS-R1`.
- `scripts/r1/GodHand - 9 GS GPU R1.sh`: lia um sha256 fixo do state antigo e recusava state novo; agora lê do
  `SHA256SUMS-R1`.
- `scripts/r2/run_r2.sh` e `scripts/r2/LEIA-ME-R1.txt`: rodadas da confirmação (N, S, N2, 100 s).
- `tools/r1/run_pc.sh`: caminhos por variável (`R1_OUT`, `R1_ISO`) em vez dos da sessão antiga.

## Regras e documentos
- `CLAUDE.md`: nova regra de distribuição (modelo A′: público só fonte + instalador que gera e compila no PC do
  usuário; pacote de teste privado permitido; modelo B condicionado; modelo C nunca) e acesso direto ao cartão SD
  quando ele estiver no PC (rótulo EASYROMS).
- `reports/Distribuição de código recompilado.md`: pesquisa técnica e jurídica que embasa a regra (não é parecer).
- `HANDOFF.md` e `docs/r2/gs-tradicional-plano.md`: resultados acima, state novo e cumulativo novo.

## Atenção
- **State refeito** a partir do disco do usuário (sha256 `480a15f2…`, carrega no field 4920, não mais 4931). A
  referência `analises/referencias/pc-compute-gsfield-4945.ppm` foi gerada com ele (fora do git).
- Ambiente desta sessão: WSL Debian 13 no PC do usuário (Windows), em `/root/gh/repo`.

## Próximos passos
1. Teste com qemu do binário ARM antes de cada pacote.
2. Custo da CLUT (`dispatchClutOps`, 21,9 s de 23,6 s de flush na 32a6cab7).
3. WIP da cópia na escrita (HANDOFF §4.1).
