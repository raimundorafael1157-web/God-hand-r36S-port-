# HANDOFF — estado do projeto em 30/11/2026 (atualizado no fim do dia)

Leia primeiro o `CLAUDE.md` (regras). Este arquivo diz onde estamos e o que fazer a seguir. O histórico até 28/11
(Fase 0, R0, R1-A, decisões antigas) está em `LEIAME-CONTEXTO.md`. Os detalhes de cada rodada do GS estão em
`docs/r2/gs-tradicional-plano.md`; os da fase 2 (VU1, faixa, cauda, malha, esperas) em
`docs/renderizador-nativo/fase1-mapa.md`; a reescrita das funções quentes em `docs/reescrita/plano.md`.

## Decisão de 03/12/2026 (vale acima do resto deste arquivo)
O usuário decidiu seguir **a receita do port do SotC no R36S**, sem trocar de método: renderizador nativo, funções
quentes reescritas à mão, áudio no host, compilação para o Cortex-A35 e lógica travada em 30. Meta: 30 FPS de jogo.
Ordem e detalhes em `docs/receita-sotc.md`.

## 0. Para quem assume agora (outra sessão do Claude)
- **Ambiente:** os dados do jogo não estão no git. Num ambiente novo, a ISO, `source/godhand-recomp`, o state e o
  scratchpad **não existem**. Peça ao usuário a ISO (é o disco dele) e refaça a base pelos passos da seção 5.
  - A sessão que escreve isto trabalhou num **WSL (Debian 13)** com o repositório em `/root/gh/repo` e esta cópia no
    Windows. Os caminhos de `tools/r1/run_pc.sh` vêm de variáveis (`R1_OUT`, `R1_ISO`).
  - Sem a ISO, dá para ler código, revisar patches e escrever docs, mas não dá para compilar o jogo nem validar
    imagem.
- **Onde parei:** a **reescrita das funções quentes do jogo** começou (decisão do usuário em 30/11, seção 4). As três
  ferramentas estão prontas e a 1ª função nativa passou no teste diferencial no PC.
- **Pacote no cartão, ainda sem rodar:** `GodHand-R2-raster-68896935.zip` (~4 min):
  - **G:** perfil das funções do jogo no aparelho (`PS2X_GUEST_PROFILE`, seções com `PS2X_PROF=2`) e tempo real de
    trabalho do IOP (`PS2X_IOP_THREAD_STATS=1`). O perfil volta em `r1-G-guestprof.log`.
  - **D:** onde a thread do GS gasta o tempo por comando (`[gs-ops]`, `PS2X_GS_WAIT_STATS=1`) e onde a GPU gasta
    por passe (`[gs-gpu-profile]`, `PS2X_GS_GPU_PROFILE=1`).
- **Última instrução do usuário:** "reescrever uma a uma as funções quentes do jogo" e "não se esqueça do foco
  principal que é reescrever as funções quentes". Ele vai rodar o 68896935.
- **Pendências com o usuário:**
  - rodar o 68896935 e trazer o ENVIAR (o cartão costuma ficar no PC como EASYROMS: leia direto, CLAUDE.md);
  - a Fase 2 (Skills) da arquitetura de execução (`docs/ia/`) **espera autorização**;
  - o renderizador nativo (trocar GS/VU1/VIF, como o Celosia) é a etapa seguinte à reescrita e **precisa de decisão**.

## 1. Resumo em 8 linhas
- God Hand (PS2, SLUS-21503) recompilado estaticamente (PS2Recomp, base LasVola godhand-recomp @14e956a) para ARM64
  e rodando no R36H: RK3326 com 4× Cortex-A35, Mali-G31 MP2 e libMali r13p0, ArkOS "R35S/R36S fix by lxc", kernel
  4.4.189.
- **Velocidade de hoje (medido):** 2,22–2,36 fields/s na luta (~1,1 fps de jogo; o jogo desenha 1 quadro a cada 2
  fields; o tempo real é 59,94 fields/s). Imagem certa (4945: 0,079% > 16).
- **Melhor ganho medido em 30/11:** faixa nativa, +3,7% (2,204 → 2,286 na mesma sessão). Virou padrão.
- **O que não acelerou (medido):** conta rápida do VU1 (cauda), malha na GPU (−4%), apresentação assíncrona. Ficam no
  código, desligados.
- **O limite (medido):** sem nenhum gráfico, a GameThread já gasta 82,6 ms por field (Fase 0: teto ~6 fps). Hoje a
  GameThread espera ~1 s a cada 2 s com a fila do GS cheia; a GPU fica 63–82% ocupada.
- **Caminho escolhido (30/11):** reescrever à mão as funções quentes do jogo, cada uma provada igual à original por
  teste diferencial, como o Celosia fez no SotC (seção 4 e `docs/reescrita/plano.md`).
- **Celosia (terceiros, `amarqs182/celosia`, GPL-3.0):** SotC a ~32 fps no R36S com 91,7% das chamadas em funções
  reescritas e GS/VU1/VIF trocados por renderizador próprio. O recompilador "enxuto" deles rendeu menos de 1%.
- **State:** sha256 `480a15f2…`, carrega no field 4920; referência `analises/referencias/pc-compute-gsfield-4945.ppm`.

## 2. Resultados no aparelho em 30/11 (medido; sessões diferentes não se comparam entre si)
| pacote | o que testou | controle | mudança | imagem | decisão |
|---|---|---|---|---|---|
| a5c26cff | faixa nativa (pacote do VU1 inteiro para o raster) | 2,204 | **2,286** | idêntica | **+3,7%, padrão** |
| f638c28e | conta rápida do `4dfe/2cfd:520` (`PS2X_VU1_CAUDA=1`) | 2,361 | 2,279 | idêntica | sem ganho, desligada |
| e98dba04 | malha na GPU (`PS2X_GS_NATIVE_MESH=1`) | 2,239 | 2,152 | certa (0,001% do N) | −4,0%, desligada |
| e98dba04* | apresentação assíncrona (`ASYNC_PRESENT=2`, só o script) | 2,249 | 2,222 | desenho igual | sem efeito |
| c6b2deda | diagnóstico da thread do GS e da GPU | — | — | — | substituído pelo 68896935 D |
| **68896935** | perfil das funções (G) + diagnóstico (D) | — | — | — | **no cartão, falta rodar** |

Anteriores relevantes: RTTEX +10,1% (a5f3d8e7, 1,920 → 2,114), padrão desde 29/11. Detalhes, perfis e tempos por
thread: `docs/renderizador-nativo/fase1-mapa.md`.

**Achados de 30/11 (medido):**
- GameThread ~50% de um núcleo, GSThread ~57%, IOPThread ~18%; GPU 63–82% ocupada, frequência caindo de 520 para
  400–480 MHz com o calor (~80 °C).
- `[gs-wait]`: a GameThread espera ~1 s a cada 2 s com a **fila do GS cheia**: quem segura é a thread do GS.
- Os "11–14 s por minuto do flush do compute" são CPU da thread do GS no driver (~1,7 ms por flush, ~48 flushes e
  ~57 `rasterDraw` por field), não espera da GPU ("espera do anel" 0,1 ms).
- **Rodadas intercaladas:** o primeiro N roda frio e favorece o controle. Use N, X, N2, X2.

## 3. Como analisar uma rodada nova
1. Copie os arquivos para `analises/historico/<data>-<hash>/ENVIAR/` (sem o prefixo do upload; com o cartão no PC,
   leia direto de `ports/godhand-r1/ENVIAR/` e guarde uma cópia antes de sobrescrever).
2. Rode `python3 -I tools/ia/analisar_rodada.py <pasta> --ref analises/referencias/pc-compute-gsfield-4945.ppm`.
   - Imagem certa = 91,32% dos pixels diferentes, 0,079% acima de 16, média 2,27.
3. **Perfil das funções (rodada G):**
   `python3 -I tools/reescrita/perfil_funcoes.py <pasta>/r1-G-guestprof.log source/godhand-recomp/generated source/godhand-recomp/generated_modules --top 60 --csv perfil.csv`
   - "tempo próprio" = ee/dispatch/sched (é o que a reescrita reduz);
   - "disparado" = vu1/gif/vif/gs-wait (não sai com a reescrita; é do gráfico).
4. CPU por thread e GPU: `r1-<TAG>-monitor.txt` (carga do devfreq na última coluna).
5. Registre em `docs/renderizador-nativo/fase1-mapa.md` (GS/VU1) ou `docs/reescrita/plano.md` (funções).

## 4. Próximos passos (em ordem)
### 4.1 Reescrita das funções quentes (foco principal, decidido pelo usuário)
- **Ferramentas (código, `patches/R2-reescrita.patch`, também no cumulativo):**
  1. **Perfil:** `include/ps2_guest_profile.h`; o `EeScheduler` publica o contexto que roda; uma thread amostra
     `pc`/`ra` e a seção 1.000 vezes por segundo.
  2. **Registro:** `include/runtime/godhand_nativas.h` e `src/lib/Kernel/godhand_nativas/` (`nativas.cpp` tem a
     tabela; `godhand_nativas_lista.h` as declarações; `nativas_vu0.cpp` a 1ª nativa). Instalado em
     `PS2Runtime::run()`, com a tabela do jogo completa. Troca pela tabela de despacho, que todas as chamadas usam.
  3. **Teste diferencial:** roda a nativa no estado vivo, guarda o resultado, volta o estado e roda a recompilada (o
     jogo segue com ela); compara v0/v1/f0, s0–s7/gp/sp/fp/ra, pc, VU0 inteiro e os 32 MB de RAM + scratchpad.
- **1ª nativa:** `sceVu0MulMatrix` @0x30A2E0 (para provar o caminho). PC, 60 s, `PS2X_DIFFTEST=all
  PS2X_DIFFTEST_ALLREGS=1` (medido): 97.000 chamadas, **297 checagens, 297 iguais, 0 diferentes**.
- **Próximo:** com o perfil da rodada G, escolher as funções de maior tempo próprio e reescrever uma a uma (passo a
  passo em `PROXIMOS-PASSOS.md`).
- **Sinal do PC (hipótese):** `func_002B4BC0` (10 instruções: lê um byte e chama `func_3466A8`), chamada pela `main`
  (`func_0030AC40`), com 18,7% do tempo próprio do jogo no PC: pode ser o laço de espera da `main`. Confirmar no
  perfil do aparelho antes de mexer.
- **Cuidado (código):** o teste roda as duas versões da mesma chamada. Uma nativa que chama funções do jogo com efeito
  fora da RAM (DMA, GS, IOP, temporizadores) faria o efeito duas vezes. Comece pelas folhas.

### 4.2 Acabamento barato (pede decisão do usuário; ganho medido no Celosia, terceiros)
- Build ARM com `PS2X_ENABLE_RUNTIME_LOGS=OFF` (hoje **ON** no ARM; código) e `PS2X_ENABLE_IOP_RPC_TRACE=OFF`;
  `-mtune=cortex-a35 +crc+crypto`; PGO gravado no aparelho; LTO seletivo; fastmem. No Celosia: +6% (logs e mtune) e
  +5,5–7,7% (PGO). Hipótese para nós: +10–20% no total.

### 4.3 Depois da reescrita (precisa de decisão)
- **Renderizador nativo:** trocar GS/VU1/VIF por desenho direto a partir das estruturas do jogo, como o Celosia. É
  o único jeito de tirar o tempo "disparado" (vu1/gif/vif/gs-wait). Os formatos de modelo e animação do God Hand não
  foram identificados (Fase 0, seção 8).
- **IOP:** no Linux a thread do IOP gira até 2 ms esperando cada lote (`PS2X_IOP_SPIN_US`, código). Na Fase 0 isso
  pode ter parecido um teto de ~13 fields/s sem ser trabalho real (hipótese). A rodada G mede.

## 5. Como o código está organizado
- **Base:** `source/godhand-recomp`, fora do git. Criada por `scripts/setup_base.sh` (base mais `patches/0001`–`0010`)
  e por `scripts/build_rk3326.sh` (código gerado do disco do usuário, builds `build-x64` e `build-rk3326`,
  `builds/rk3326/stage1.state`).
- **Árvore de trabalho do runtime (`r1tree`)** = base + `patches/R0-tela.patch` + **`patches/R2-arvore-completa.patch`**.
  - Cumulativo do runtime inteiro, regenerado em 30/11 e verificado byte a byte. Contém: RTTEX e faixa nativa
    (padrão); cauda, malha na GPU, diagnósticos (`[gs-ops]`, perfil de GPU do raster), perfil das funções e as
    nativas (desligados por padrão). O anterior ficou em `R2-arvore-completa-a5c26cff.patch`.
  - Patches por tema (registro, também no cumulativo): `R2-faixa-nativa`, `R2-cauda-vu1`, `R2-malha-gpu`,
    `R2-reescrita`.
- **Build:** `scripts/r2/r2.sh` (`montar`, `build-pc`, `build-arm`, `pacote`). `build-pc`/`build-arm` só recompilam o
  runtime e linkam com o build da base: **código novo tem de morar no runtime** (o `src/godhand` vem da base).
  Arquivos em `runtime/ps2xRuntime/src/lib/Kernel/**` entram sozinhos (glob com `CONFIGURE_DEPENDS`).
- **Arquivos principais:**
  - GS tradicional: `src/lib/gs/gpu/gs_gpu_raster.inc` (dentro de `GSGpuBackend::Impl`), `gs_gpu_backend.cpp`,
    `gs_raster_backend.{h,cpp}`, `gs_threaded_backend.cpp`, `gs_frontend.cpp`;
  - VU1 nativo: `src/lib/vu/vu1_native_4dfe.inl` e `ps2_vu1_core.cpp`;
  - reescrita: `include/ps2_guest_profile.h`, `include/runtime/godhand_nativas.h`, `src/lib/Kernel/godhand_nativas/`;
  - IOP: `runtime/ps2xIOP/src/iop_subsystem.cpp`.

## 6. Variáveis de ambiente úteis
| variável | efeito |
|---|---|
| `PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_GS_RENDERER=raster PS2X_VU1_NATIVE=replace` | o padrão das rodadas |
| `PS2X_GS_FIELD_DUMP=4945,4946,<pasta>` | grava os quadros; **a pasta precisa existir** |
| `PS2X_GUEST_PROFILE=<arquivo>` (+ `PS2X_GUEST_PROFILE_START=<s>`, `PS2X_PROF=2`) | perfil das funções do jogo |
| `PS2X_NATIVAS=1`, `PS2X_NATIVAS_SKIP=nome,...` | liga as funções reescritas |
| `PS2X_DIFFTEST=all\|nome,...` (`_FIRST`, `_EVERY`, `_ALLREGS=1`) | teste diferencial |
| `PS2X_PROF=2` | seções da GameThread (`[gs-prof]`), ~7% de custo |
| `PS2X_IOP_THREAD_STATS=1` | trabalho real da thread do IOP e espera da GameThread por ela |
| `PS2X_GS_WAIT_STATS=1` | esperas da GameThread pelo GS e `[gs-ops]` (tempo da thread do GS por comando) |
| `PS2X_GS_GPU_PROFILE=1` | tempo de GPU por passe (`[gs-gpu-profile]`, a cada 20 apresentações) |
| `PS2X_GS_NATIVE_STRIP=0` | desliga a faixa nativa (padrão ligado) |
| `PS2X_VU1_CAUDA=1`, `PS2X_VU1_FASTCHECK=1`, `PS2X_VU1_TAILCHECK=K` | conta rápida do VU1 e as checagens |
| `PS2X_GS_NATIVE_MESH=1`, `PS2X_GS_MESH_GPU=0` | malha na GPU / a mesma conta na CPU do GS |
| `PS2X_GS_RASTER_RTTEX=0` | desliga o RTTEX (padrão ligado) |
| `PS2X_GS_GLCHECK=1` | verificador do estado GL antes de cada desenho |

## 7. Armadilhas já encontradas
- **Mali r13p0:** mapeamento persistente falha; `imageStore` em textura sai preto; PBO escrito pelo compute trava; 70
  pontos de ligação de SSBO (35 no compute), remapeamento desligado; o próprio código já evitava a barreira geral antes
  do desenho (corta a passada).
- **Calor:** a 76–80 °C a CPU cai para 1,3 GHz e a GPU para 400–480 MHz. **Intercale as rodadas.**
- **PC não mede velocidade:** no PC a GameThread passa ~96% esperando o GS (llvmpipe). Use o PC para imagem, teste
  diferencial e checagens; velocidade e perfil só no aparelho.
- **Dump de vários fields muda os pontos de flush:** compare só rodadas com o mesmo intervalo de dump.
- **WSL a partir do PowerShell:** aspas e `$` quebram comandos `bash -c` longos. Escreva scripts `.sh` e rode-os; os
  arquivos do WSL também abrem direto por `\\wsl.localhost\Debian\...` (ler, escrever, editar).
- **Teste diferencial:** a recompilada pode parar no meio de um laço (o agendador pede) e continuar depois pelo mesmo
  pc; essas chamadas não são comparadas ("abandonadas"). Isso é normal.
- **Código de saída 124** no fim da rodada do PC é o limite de tempo: normal.
