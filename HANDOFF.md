# HANDOFF — estado do projeto em 29/11/2026 (atualizado no fim do dia)

Leia primeiro o `CLAUDE.md` (regras). Este arquivo diz onde estamos e o que fazer a seguir. O histórico até 28/11
(Fase 0, R0, R1-A, decisões antigas) está em `LEIAME-CONTEXTO.md`. Os detalhes de cada rodada estão em
`docs/r2/gs-tradicional-plano.md`.

## 0. Para quem assume agora (outra sessão do Claude)
- **Ambiente:** os dados do jogo não estão no git. Num contêiner novo, a ISO, `source/godhand-recomp`, o state e o
  scratchpad **não existem**. Peça ao usuário a ISO (é o disco dele) e refaça a base pelos passos da seção 5.
  - Sem a ISO, dá para ler código, revisar patches e escrever docs, mas não dá para compilar o jogo nem validar
    imagem.
- **Onde parei:** trabalho em andamento só no PC, descrito na seção 4.1. O código está em
  `patches/R2-cow-pendencia-WIP.patch`. Nenhum pacote novo foi enviado ao aparelho depois da 32a6cab7.
- **Pendências com o usuário:**
  - perguntar se a tela parecia normal nas rodadas N e S da 32a6cab7;
  - o pulo de quadros (`FIELDSKIP`) só vira padrão se ele aprovar visualmente;
  - a Fase 2 (Skills) espera autorização.
- **Última instrução do usuário:** "faça o que não precisa de mim", sobre esta lista:
  1. descobrir por que S/N saíram com imagem errada;
  2. tirar o SSBO de candidato (feito, ver 32a6cab7);
  3. pulo de quadros (decisão dele);
  4. atacar a espera da CLUT (em andamento);
  5. AFAIL de uma passada com framebuffer fetch.

## 1. Resumo em 5 linhas
- God Hand (PS2, SLUS-21503) recompilado estaticamente (PS2Recomp, base LasVola godhand-recomp @14e956a) para
  ARM64 e rodando no R36H: RK3326 com 4× Cortex-A35, Mali-G31 e libMali r13p0, ArkOS "R35S/R36S fix by lxc",
  kernel 4.4.189.
- O gargalo é o **GS**, a parte gráfica. EE, IOP e VU1 passam boa parte do tempo esperando por ele.
- Caminho atual: **GS tradicional** em GLES 3.2 (`PS2X_GS_RENDERER=raster`), com vertex/fragment, blending e Z da
  GPU, mais o GS de compute como reserva para o que o raster não cobre.
- **Melhor resultado com imagem certa, sem pulo: 1,830 fields/s, 546 ms/field** (build d3378bc5, padrão "break",
  média de N e N2 com 100 s cada; ruído A/A 0,7%; medido em 29/11 à noite). Antes: 1,674 (58e8b41b). Com pulo de
  quadros, 3,048 fields/s (K3, 32a6cab7). O tempo real é 59,94 fields/s.
- **Imagem errada da S/N resolvida (29/11 à noite, medido):** era o bloco SSBO `TexPool` (binding 15) sem buffer ligado
  no shader de desenho quando o SSBO de texturas está desligado. Correção e verificador de GL (`PS2X_GS_GLCHECK=1`)
  já estão no `patches/R2-arvore-completa.patch` (o anterior ficou em `R2-arvore-completa-32a6cab7.patch`). Detalhes
  no fim do `docs/r2/gs-tradicional-plano.md`.
- **Última build testada no aparelho:** d3378bc5 (cumulativo + WIP neutro). O cumulativo novo sem o WIP gera
  65840c31 (quadro 4945 idêntico no PC; ainda não rodou no aparelho).
- **State:** refeito em 29/11 (sha256 `480a15f2…`, carrega no field 4920); a referência
  `analises/referencias/pc-compute-gsfield-4945.ppm` foi gerada com ele.
  - **Versão segura guardada:** a27e2f56 (`patches/R2-arvore-segura-a27e2f56.patch`).
  - O jogo desenha 1 quadro a cada 2 fields: 1,674 fields/s ≈ 0,84 quadro de jogo/s.

## 2. Resultados no aparelho (medido, quadro 4945 comparado com o PC)
| build | modo | fields/s | ms/field | imagem |
|---|---|---|---|---|
| 85f280a0 | GS compute (referência R1-A) | 0,509 | 1964 | certa |
| 3d52490b | raster, carga por imageStore | 1,354 | 739 | errada (cena preta) |
| d84d9034 | raster, carga por PBO | travou no boot (driver copiando na CPU) | — | T certa |
| c68f7302 | raster, carga por desenho (fragment lendo SSBO) | 1,438 | 695,5 | certa |
| **b7fad78e** | + chave da CLUT por conteúdo, transferências repetidas | **1,603** | **623,8** | **certa** |
| b7fad78e L | + flush adiado (`PS2X_GS_RASTER_FLUSHMODE=lazy`) | 1,913 | 522,9 | não verificada no aparelho; no PC, 20 pixels diferentes |
| **58e8b41b** | novo padrão: fila do compute adiada, desenho nos pontos antigos, sem barreira no desenho | **1,674** | **597,2** | **certa** (idêntica à b7fad78e) |
| 58e8b41b B | + barreira no desenho | 1,646 | 607,7 | certa |
| 32a6cab7 R | SSBO de texturas + flush "break" | 1,567 | 638 | certa |
| 32a6cab7 K | R + pulo 1/2 (`FIELDSKIP=2`) | 2,587 | 387 | quadros válidos |
| 32a6cab7 K3 | R + pulo 1/3 | 3,048 | 328 | quadros válidos |
| 32a6cab7 N | break sem SSBO + `WHY` | 2,041 | 490 | **errada** (= quadro errado antigo da 54c3a833) |
| 32a6cab7 S | modo da 58e8b41b (`FLUSHMODE=draw`) | 2,044 | 489 | **errada** (idem) |
| 32a6cab7 L | SSBO + lazy | 1,558 | 642 | certa |

Na 32a6cab7 (medido):
- RAM do EE: 0 bytes diferentes em S×R, R×K, R×K3 e S×K;
- flush dominado pela CLUT (R: 21,9 s de 23,6 s em 75 s);
- extensões ARM de framebuffer fetch presentes;
- 2 falhas Mali 0x04 no dmesg;
- até 81,5 °C.

**Atenção:** S usa o mesmo modo da 58e8b41b, que tinha dado imagem certa e 1,674. Logo, algo mudado depois da
58e8b41b quebrou o caminho sem SSBO no aparelho. No PC ele segue certo.

Detalhes, tempos por etapa e cada decisão estão em `docs/r2/gs-tradicional-plano.md`. O que pode acelerar, com
evidência e risco de cada item, está em `docs/r2/relatorio-melhorias-velocidade.md`.

## 3. Como analisar uma rodada nova
1. Copie os arquivos para `analises/historico/<data>-<hash>/ENVIAR/`, sem o prefixo `xxxxxxxx-` do upload.
   Registre o SHA-256 dos originais.
2. Rode `analisar_rodada.py` com `--ref analises/referencias/pc-compute-gsfield-4945.ppm`.
   - Imagem certa = o mesmo perfil do raster: 91,32% dos pixels diferentes, 0,079% acima de 16, média 2,27.
   - Imagem errada = dezenas de % acima de 16.
3. Compare com a 58e8b41b R (1,674 fields/s) e registre em `docs/r2/gs-tradicional-plano.md`.

## 4. Próximos passos (em ordem)
### 4.1 Em andamento: cópia na escrita (COW) e pendência sem desenho (só PC)
- **Código:** `patches/R2-cow-pendencia-WIP.patch`. É um diff de `gs_gpu_raster.inc` sobre a árvore montada com o
  `R2-arvore-completa.patch` atual.
  - Aplicar: depois de `r2.sh montar`, `cd builds/r2work/r1tree && patch -p1 < ../../../patches/R2-cow-pendencia-WIP.patch`.
  - Ainda **não** está no patch cumulativo.
- **Ideia:** o `rasterApplyPending` desenhava tudo antes de cada flush da fila do compute (CLUT/uploads). No PC isso
  dá ~27 mil `rasterDraw` em 120 s; no Mali, cada desenho pode encerrar a passada (hipótese).
- **Resultado no PC:**
  - sem desenhar em nenhum ponto: 3,9 mil `rasterDraw` e +10% de primitivas, mas imagem errada;
  - padrão atual do WIP (`PENDMASK=3`, desenha só antes de redecodificar textura existente e em textura do cache
    com página pendente): 4,7 mil `rasterDraw`. A imagem do 4945 é idêntica com dump de 1 field, mas varia entre
    rodadas com dump de 21 fields (até 73 níveis). **Não está pronto.**
- **Próximo:** achar a corrida de quando uma **textura nova** é decodificada sem desenhar o pendente.
  - Verificar o stage (`rtStage`, SSBO 14) e o `rasterStageDraw`.
  - Verificar a fila do compute (`flushFor(6)`), que pode mexer em estado GL usado pelos runs.
  - Validar com duas rodadas iguais de dump 4940–4960. A referência varia no máximo 2 níveis.
- Se não achar a causa: deixe `PENDMASK=7` (equivale ao antigo) e mantenha só o COW, que é seguro e de ganho
  pequeno.

### 4.2 Imagem errada da S/N no aparelho (32a6cab7)
- Precisa de pacote de bisseção, porque no PC a imagem está certa. Rodadas sugeridas, todas sem SSBO:
  - `PS2X_GS_RASTER_FEEDBACK=0` (gravação do alvo antes de textura que lê o alvo);
  - `FLUSHMODE=draw` e `break`;
  - dumps 4935–4960 para ver se todo quadro sai velho.
- Suspeitos desde a 58e8b41b (código):
  - a gravação de retorno ("feedback store") no `rasterTextureImpl`;
  - os diagnósticos do flush;
  - os retornos antecipados do pulo de quadros, que só valem com a variável.
  O ramdump está descartado, porque N não o usa.
- Alternativa: comparar no aparelho o binário 58e8b41b e a 32a6cab7 S com o mesmo state.

### 4.3 Outros, do relatório `docs/r2/relatorio-melhorias-velocidade.md`
1. **Custo da CLUT:** `dispatchClutOps` (`gs_gpu_backend.cpp`, ~linha 1918) faz 1 dispatch e 1 barreira por flush.
   Ideia: juntar as cargas de CLUT ou aplicá-las sem o flush completo.
2. **AFAIL=FB_ONLY com Z em uma passada**, usando `GL_ARM_shader_framebuffer_fetch_depth_stencil` (existe no
   aparelho). Não dá para validar no PC (llvmpipe não tem a extensão).
3. **Menos trocas de FBO** entre decodificação e desenho; reaproveitar texturas e FBO no cache.
4. Cobrir no raster o que ainda cai no compute (~5 mil primitivas, 1,2 mil cargas de alvo).
5. Pulo de quadros (`FIELDSKIP`): já funciona; precisa do aval visual do usuário.
6. Mais arriscados: GS em duas threads, driver Panfrost.

Fora do GS: a Fase 2 da arquitetura de execução (skills) **espera autorização**. As Fases 0 e 1 estão em `docs/ia/`.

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
| `PS2X_GS_RASTER_FLUSHMODE=eager\|lazy\|draw` | antigo / adiado (ordem errada) / 58e8b41b; sem valor = "break" (fecha o run sem desenhar) |
| `PS2X_GS_RASTER_TEXSSBO=1` | texturas num SSBO lidas no fragment shader, com REGION_CLAMP/REPEAT (`PS2X_GS_RASTER_TEXPOOL_MB`, padrão 24) |
| `PS2X_GS_RASTER_WHY=1` | histograma dos estados que ainda vão para o compute |
| `PS2X_GS_FIELDSKIP=N` | desenha 1 quadro de jogo a cada N (arriscado; lógica validada igual no PC) |
| `PS2X_RAMDUMP=k1,k2` | grava a RAM do EE k fields depois da carga do state (validação da lógica byte a byte) |
| `PS2X_GS_RASTER_DRAWBARRIER=1` | volta a barreira geral no início de cada `rasterDraw` |
| `PS2X_GS_RASTER_SPLITORDER=1` | ordem exata dos runs de duas passadas (caro) |
| `PS2X_GS_RASTER_CLUTKEY=old` | chave antiga da CLUT (contador) |
| `PS2X_GS_RASTER_XFERDEDUP=0` | desliga a detecção de transferências repetidas |
| `PS2X_GS_RASTER_STAGE=pbo` | carga por PBO (lenta no Mali; diagnóstico) |
| `PS2X_GS_RASTER_NOTEX=1` | texturas ficam no compute (controle) |
| `PS2X_GS_RASTER_COW=0` | (WIP) desliga a cópia na escrita das texturas |
| `PS2X_GS_RASTER_FEEDBACK=0` | (WIP) desliga a gravação do alvo antes de textura que lê o próprio alvo |
| `PS2X_GS_RASTER_PENDMASK=n` | (WIP) quem desenha antes da fila do compute: 1 cache, 2 redecodificação, 4 nova; padrão 3 |
| `PS2X_GS_RASTER_PENDDRAW=1` | (WIP) sempre desenha antes da fila do compute (comportamento antigo) |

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
- **Dump de vários fields muda os pontos de flush.** Compare só rodadas com o mesmo intervalo de dump, e rode
  duas vezes.
- **Teste no PC:** `tools/r1/run_pc.sh` usa caminhos do scratchpad e da ISO da sessão antiga
  (`/tmp/claude-0/disc/...`). Ajuste-os numa sessão nova.
  - O link do jogo precisa rodar dentro de `source/godhand-recomp/build-x64`. O `r2.sh build-pc` já faz isso.
- **Código de saída 124** no fim da rodada do PC é normal: é o limite de tempo (`--time-limit`).
- **SSBO de texturas no PC:** ~38,7% de pixels com diferença baixa (máx. 40) contra a referência, sempre igual. No
  aparelho, a imagem da R saiu certa.
