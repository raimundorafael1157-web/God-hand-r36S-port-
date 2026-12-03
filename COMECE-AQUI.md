# Passagem do projeto para outra sessão do Claude (30/11/2026)

Esta pasta é uma cópia de trabalho do repositório (branch `claude/artifact-session-5x53uj`; a sessão de 29–30/11
trabalhou sem git, então **nada foi commitado**: esta cópia é a versão mais nova).
**Não tem dados do jogo:** nada de ISO, código gerado, state, dumps, quadros nem binários.

## Ordem de leitura
1. `CLAUDE.md`: as regras do dono do projeto. São obrigatórias.
   - Responda em pt-BR simples.
   - Rotule tudo como medido / código / terceiros / hipótese.
   - Imagem certa primeiro.
   - Nada de dados do jogo no git.
2. `HANDOFF.md`: o estado atual. Depois, `PROXIMOS-PASSOS.md`: o que fazer, passo a passo. A seção 0 do HANDOFF é
   para quem assume agora; o passo 1 do PROXIMOS-PASSOS é ler o pacote que o usuário está rodando.
3. `docs/reescrita/plano.md`: **o foco atual**, a reescrita das funções quentes do jogo (ferramentas, 1ª função,
   critérios).
4. `docs/renderizador-nativo/fase1-mapa.md`: a fase 2 inteira (VU1 nativo, faixa nativa, conta rápida, malha na GPU,
   esperas, apresentação assíncrona), com cada resultado do aparelho.
5. `docs/fase0/relatorio-fase0.md`: o teto sem gráfico (~6 fps) e por que o caminho é reescrever o jogo.
6. `docs/r2/gs-tradicional-plano.md`: o histórico do GS tradicional até 29/11.
7. `LEIAME-CONTEXTO.md`: o histórico até 28/11.

## Arquivos-chave
- `patches/R2-arvore-completa.patch`: o runtime inteiro de 30/11 (verificado byte a byte). Padrão: raster + VU1
  nativo + RTTEX + faixa nativa. Desligado por padrão: conta rápida do VU1, malha na GPU, diagnósticos, perfil das
  funções e as funções nativas.
- `patches/R2-reescrita.patch`: só a reescrita (perfil, registro, teste diferencial, `sceVu0MulMatrix`).
- `patches/R2-arvore-completa-a5c26cff.patch`: o cumulativo anterior; `R2-arvore-segura-a27e2f56.patch`: a versão
  segura.
- `scripts/r2/r2.sh`: montar / build-pc / build-arm / pacote. `scripts/r2/run_r2.sh`: as rodadas do aparelho (hoje: G
  e D do pacote 68896935).
- `tools/reescrita/perfil_funcoes.py`: dá nome ao perfil das funções do jogo.
- `tools/ia/analisar_rodada.py` e `tools/ia/comparar_quadros.py`: analisam o que volta do aparelho.

## Para compilar
Siga `README.md` e a seção 5 do `HANDOFF.md`.
- Precisa da ISO do usuário: `scripts/setup_base.sh`, depois `scripts/build_rk3326.sh`, depois
  `scripts/make_sysroot.sh` e por fim `scripts/r2/r2.sh`.
- `tools/r1/run_pc.sh` lê os caminhos de `R1_OUT` e `R1_ISO`.
