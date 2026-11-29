# HANDOFF — estado do projeto em 29/11/2026

Leia primeiro o `CLAUDE.md` (regras). Este arquivo diz onde estamos e o que fazer a seguir. O histórico até 28/11
(Fase 0, R0, R1-A, decisões antigas) está em `LEIAME-CONTEXTO.md`.

## 1. Resumo em 5 linhas
- God Hand (PS2, SLUS-21503) recompilado estaticamente (PS2Recomp, base LasVola godhand-recomp @14e956a) para
  ARM64 e rodando no R36H: RK3326 com 4× Cortex-A35, Mali-G31 e libMali r13p0, ArkOS "R35S/R36S fix by lxc",
  kernel 4.4.189.
- O gargalo é o **GS**, a parte gráfica. EE, IOP e VU1 passam boa parte do tempo esperando por ele.
- Caminho atual: **GS tradicional** em GLES 3.2 (`PS2X_GS_RENDERER=raster`), com vertex/fragment, blending e Z da
  GPU, mais o GS de compute como reserva para o que o raster não cobre.
- **Melhor resultado medido com imagem certa: 1,603 fields/s** (build b7fad78e). O tempo real é 59,94 fields/s.
  Nenhuma melhoria conhecida chega lá sozinha.
- **Pendente:** o teste no aparelho da **build 58e8b41b**. O zip já foi enviado ao usuário e ele devolve a pasta
  ENVIAR.

## 2. Resultados no aparelho (medido, quadro 4945 comparado com o PC)
| build | modo | fields/s | ms/field | imagem |
|---|---|---|---|---|
| 85f280a0 | GS compute (referência R1-A) | 0,509 | 1964 | certa |
| 3d52490b | raster, carga por imageStore | 1,354 | 739 | errada (cena preta) |
| d84d9034 | raster, carga por PBO | travou no boot (driver copiando na CPU) | — | T certa |
| c68f7302 | raster, carga por desenho (fragment lendo SSBO) | 1,438 | 695,5 | certa |
| **b7fad78e** | + chave da CLUT por conteúdo, transferências repetidas | **1,603** | **623,8** | **certa** |
| b7fad78e L | + flush adiado (`PS2X_GS_RASTER_FLUSHMODE=lazy`) | 1,913 | 522,9 | não verificada no aparelho; no PC, 20 pixels diferentes |
| **58e8b41b** | novo padrão: fila do compute adiada, desenho nos pontos antigos, sem barreira no desenho | **aguardando** | | no PC igual (máx. 1) |

Detalhes, tempos por etapa e cada decisão estão em `docs/r2/gs-tradicional-plano.md`. O que pode acelerar, com
evidência e risco de cada item, está em `docs/r2/relatorio-melhorias-velocidade.md`.

## 3. O que fazer quando a rodada 58e8b41b chegar
Arquivos esperados (11):
- `r1-R.log`, `r1-R-present.csv`, `r1-R-monitor.txt`
- `r1-B.log`, `r1-B-present.csv`, `r1-B-monitor.txt`
- `r1-ambiente-*.txt`, `r1-execucao-*.txt`, `r1-atalho.log`, `r1-atalho-saida.txt`
- `r1-dumps.tar.gz.part-*`

Passos:
1. Copie os arquivos para `analises/historico/2026-11-29-58e8b41b/ENVIAR/`, sem o prefixo `xxxxxxxx-` do upload.
   Registre o SHA-256 dos originais.
2. Rode `analisar_rodada.py` com `--ref analises/referencias/pc-compute-gsfield-4945.ppm`.
   - Imagem certa = o mesmo perfil do raster: ~91% dos pixels diferentes por 1–2 níveis e ~0,08% acima de 16.
   - Imagem errada = dezenas de % acima de 16.
3. Compare R com B: a diferença mostra o custo da barreira (`glMemoryBarrier(ALL)`) no Mali. Compare os dois com
   b7fad78e R (1,603) e L (1,913).
4. Registre tudo em `docs/r2/gs-tradicional-plano.md`.

## 4. Próximos passos (ordem do relatório de melhorias)
1. Se a 58e8b41b confirmar o ganho com imagem certa, ela vira a base.
2. **Decodificar texturas direto num fragment shader**, sem compute, stage e barreiras. Hoje cada decodificação
   custa ~0,8 ms no aparelho (medido) e são ~10 mil por 120 s.
3. **Reaproveitar texturas e FBO** no cache, em vez de criar com `TexStorage` e reanexar a cada textura nova.
4. **Menos quebras da passada de desenho no Mali.** Medido: chamadas de `rasterDraw` de 37,7 mil para 10,8 mil
   tiraram 17 s de desenho.
5. **Cobrir no raster o que ainda cai no compute:** ~5 mil primitivas e 1,2 mil cargas de alvo.
6. **Ordem exata dos runs de duas passadas** (AFAIL=FB_ONLY com Z) sem explodir o número de runs. A versão exata
   (`PS2X_GS_RASTER_SPLITORDER=1`) multiplica os runs por ~10.
7. Opções mais arriscadas: pular o desenho dos fields não exibidos, GS em duas threads, driver Panfrost.

Também pendente, mas fora do GS: a Fase 2 da arquitetura de execução (skills), que **espera autorização**. As
Fases 0 e 1 estão em `docs/ia/`.

## 5. Como o código está organizado
- **Base:** `source/godhand-recomp`, fora do git. Criada por `scripts/setup_base.sh` (base mais
  `patches/0001`–`0010`) e por `scripts/build_rk3326.sh` (código gerado do disco do usuário, builds `build-x64` e
  `build-rk3326`, `builds/rk3326/stage1.state`).
- **Árvore de trabalho do runtime (`r1tree`)** = base + `patches/R0-tela.patch` + **`patches/R2-arvore-completa.patch`**.
  - Esse último é um diff cumulativo do runtime inteiro: R1-A, VU1 nativo, perfil do GIF e GS tradicional.
  - Verificado: reconstrói a árvore de trabalho byte a byte.
  - Os outros `R1A-*`, `R2-*-WIP` são registros parciais; use o cumulativo.
- **raylib:** é o do build da base, com `patches/R0-raylib-rcore_drm.patch` (page flip no vblank).
- **Script:** `scripts/r2/r2.sh` faz `montar`, `build-pc`, `build-arm` e `pacote`. A pasta de trabalho é
  `builds/r2work`, fora do git.
- **Sysroot ARM:** `scripts/make_sysroot.sh`. O toolchain é o zig, com glibc 2.30 (`cmake/aarch64-zig-glibc230.cmake`
  dentro da árvore).
- **Arquivos principais do GS tradicional:**
  - `runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_raster.inc`, incluído dentro de `GSGpuBackend::Impl`;
  - ganchos em `gs_gpu_backend.cpp`;
  - `gs_raster_backend.{h,cpp}` e `gs_threaded_backend.cpp`.
- **VU1 nativo:** `runtime/ps2xRuntime/src/lib/vu/vu1_native_4dfe.inl` e `ps2_vu1_core.cpp`
  (`PS2X_VU1_NATIVE=check|replace`). Estado em `docs/r2/estado-vu1-nativo.md`.

## 6. Variáveis de ambiente úteis (raster)
| variável | efeito |
|---|---|
| `PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_GS_RENDERER=raster` | liga o GS tradicional, como nas rodadas |
| `PS2X_VU1_NATIVE=replace` | VU1 nativo (usado em todas as rodadas atuais) |
| `PS2X_GS_FIELD_DUMP=4945,4945,<pasta>` | grava `gsfield-4945.ppm`; **a pasta precisa existir** |
| `PS2X_GS_RASTER_SELFTEST=1` | ida e volta de carga e descarga nas 3 primeiras cargas (deve dar 0 palavras diferentes) |
| `PS2X_GS_RASTER_FLUSHMODE=eager\|lazy` | modo de flush antigo / adiado (diagnóstico); sem valor = novo padrão |
| `PS2X_GS_RASTER_DRAWBARRIER=1` | volta a barreira geral no início de cada `rasterDraw` |
| `PS2X_GS_RASTER_SPLITORDER=1` | ordem exata dos runs de duas passadas (caro) |
| `PS2X_GS_RASTER_CLUTKEY=old` | chave antiga da CLUT (contador) |
| `PS2X_GS_RASTER_XFERDEDUP=0` | desliga a detecção de transferências repetidas |
| `PS2X_GS_RASTER_STAGE=pbo` | carga por PBO (lenta no Mali; diagnóstico) |
| `PS2X_GS_RASTER_NOTEX=1` | texturas ficam no compute (controle) |

O log imprime contadores a cada 10 s, nas linhas `[gs-raster]`: cargas, descargas, decodificações por motivo,
`rasterDraw`, flush do compute, transferências repetidas e consultas de textura.

## 7. Armadilhas já encontradas
- **Mali r13p0:**
  - o mapeamento persistente de buffer falha em qualquer tamanho; use o anel com `glBufferSubData`;
  - texturas preenchidas por `imageStore` saem pretas;
  - `glTexSubImage2D` a partir de PBO escrito pelo compute trava, porque o driver copia na CPU.
- **Endereços:** FBP e ZBP estão em páginas; para blocos, desloque `<<5`.
- **Runs:** a junção usa `memcmp`, então zere o `RasterRun` com `memset` antes de preencher.
- **Script do pacote:** cada rodada nova precisa da pasta `dump-<TAG>`. O script já cria `dump-R/T/L/C/Z/B` e
  empacota `dump-*`.
- **Não determinismo:** sobra ~0,01% de não determinismo antigo, sem explicação. Rode duas vezes antes de concluir.
- **`perf` não funciona no contêiner.** Use os cronômetros manuais do log.
