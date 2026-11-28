# God Hand no R36H — Relatório da Fase R0 (Tela)

Data: 28/11/2026. Execução no aparelho: 06/11/2021 10:38–10:56 (relógio do R36H).
Trabalho feito em cópia descartável (`r0tree/`), **sem commits**. O binário de produção (`godhand-B`) não foi alterado.

Rótulos: **[código]** comprovado por código · **[medição]** comprovado por medição · **[terceiros]** documentado por terceiros · **[hipótese]**.

## 1. Resultado em uma frase

O God Hand atual (build B, rasterizador de CPU) **apresentou imagem na tela física do R36H por 15 minutos**, com page flip no vblank do painel de 78 Hz, sem travar o kernel e sem regressão funcional observada. Mas a imagem só é atualizada **a cada ~11 s (0,08 quadro/s; 0,34 field/s)**, porque o rasterizador de software do GS ocupa um núcleo inteiro. A R0 provou o caminho de apresentação. Ela **não** é um renderizador nativo e não deixa o jogo jogável.

## 2. Critérios de aprovação

| Critério | Resultado | Evidência |
|---|---|---|
| Imagem estável por 15 min | **Sim** | 915 s de execução; 105 apresentações, nenhuma falha de flip; foto da tela; 6 capturas e os quadros `frame-*.ppm` com mais de 99% dos pixels com imagem [medição] |
| Não travar o kernel | **Sim** | saída normal com código 124 (limite de tempo); o atalho voltou ao menu ("Pronto") [medição] |
| Sem regressão funcional | **Sim, no que foi possível verificar** | o mesmo evento do SPU2 no mesmo tempo do jogo na REF e na T15 (`spu2-silence t=82.204` × `82.203`; o mesmo bloco atrasado em `t=82.211`); ritmo do jogo idêntico ao da REF no primeiro minuto. Não houve comparação byte a byte da RAM [medição] |
| Apresentação na tela física | **Sim** | foto do console com a luta na tela; log `R0 swap mode: drmModePageFlip + vblank wait` [medição]; observação do usuário: **sem piscar e sem tearing durante os 15 min** |
| fps, frametime, CPU, temperatura e falhas registrados | **Sim** | `r0-T15-present.csv`, `r0-*-monitor.txt` e os logs (seção 5) |

## 3. Arquitetura de apresentação utilizada

```
GameThread (EE recompilado) ──GIF──► GSThread (GSCpuBackend, rasteriza na CPU)
                                         │ latch do framebuffer exibido (PMODE/DISPFB)
                                         ▼
laço com janela (thread principal, raylib 5.5 DRM)
  UploadFrame → UpdateTexture (512x448 RGBA) → DrawTexturePro escalado para 640x480
  ritmo por relógio: próximo quadro = último + k·(1/78 Hz), divisor 2 (alvo 39 Hz)
  SwapScreenBuffer: eglSwapBuffers → gbm_surface_lock_front_buffer → drmModeAddFB
                    → drmModePageFlip(DRM_MODE_PAGE_FLIP_EVENT) → poll + drmHandleEvent (espera o vblank)
                    (1º quadro, ou um flip que falhe: drmModeSetCrtc; flip desligado após 20 falhas)
  ▼
card0 → painel DSI-1, modo único 640x480p78
```

- Pilha gráfica [medição]: Mali-G31, OpenGL ES 3.2, driver r13p0 (libMali GBM); `card0`; modo `640x480p@78`.
- Configuração exigida para haver imagem no Linux [código]: `PS2X_GS_GPU=0` (o backend de GPU do GS só existe no Windows e é o padrão) e `--window` (o `godhand.ini` padrão traz `GODHAND_HEADLESS=1`).

## 4. Arquivos modificados (somente na cópia descartável `r0tree/`)

| Arquivo | Mudança |
|---|---|
| `runtime/ps2xRuntime/src/lib/ps2_runtime.cpp` | ritmo por relógio (`PS2X_PRESENT_DIVISOR`, padrão 2, com base em `GetMonitorRefreshRate`); CSV de telemetria (`PS2X_PRESENT_LOG`); gravação de quadros (`PS2X_FRAME_DUMP_EVERY`) |
| `runtime/ps2xRuntime/src/lib/gs/gs_frontend.cpp` | print de depuração no latch (`PS2X_R0_PRESENT_DEBUG`), desligado por padrão |
| `build-rk3326-R0/_deps/raylib-src/src/platforms/rcore_drm.c` | `SwapScreenBuffer` com page flip no vblank (`PS2X_DRM_FLIP`, padrão 1) e queda automática para `drmModeSetCrtc`; o original está em `.orig` |

Nenhuma mudança na lógica do jogo, no runtime do EE, no VIF, no VU1, no GS ou no IOP.

Binário: `godhand-T`, sha256 `d424a6d4…932c`, conferido no aparelho. Foi ligado com o mesmo comando de produção, trocando só `libps2_runtime.a` e `libraylib.a` (`r0/link-T.cmd`).

## 5. Resultados medidos

### 5.1 Ritmo (T15, após carregar o save, de 25,8 s a 917 s) [medição]

| Métrica | Valor |
|---|---|
| Fields do jogo avançados | 305 (de 4932 a 5237) em 891,6 s → **0,34 field/s** (o PS2 faz 59,94) |
| Apresentações | 74 → **0,082 quadro/s** |
| Intervalo entre apresentações p1 / p50 / p99 / máx. | 51 ms / **11,0 s** / 19,5 s / 19,5 s |
| Tempo de espera do ritmo (`pace_wait`) | ~0 ms em todos os quadros: o jogo nunca chega perto do alvo de 39 Hz |
| Tempo do swap (eglSwap + flip + vblank) | mín. 1,8 / mediana 8,8 / máx. 14,8 ms |

O tempo do swap fica entre 0 e ~1 período do painel (12,8 ms), como se espera de uma espera real pelo vblank [medição]. O usuário confirmou na tela física que a imagem **não piscou e não rasgou em nenhum momento** [medição: observação visual]. Antes do save, durante o boot, a apresentação andou a 13–20 quadros/s (50–64 ms), o que mostra que o caminho de apresentação em si não é o gargalo [medição].

O intervalo variou com a cena. Ficou em ~10 s nos primeiros 3 min, subiu para 15–19 s entre 4 e 8 min e voltou a ~9,5 s depois dos 11 min. O clock ficou travado em 1512 MHz e a GPU em 520 MHz durante todo o teste, então **não houve throttling térmico** [medição]. A variação é do conteúdo da cena [hipótese].

### 5.2 CPU por thread [medição]

| Thread | REF (B, 90 s) | T15 (15 min) |
|---|---|---|
| GSThread (rasterizador de CPU) | 96–103% | **100% durante os 15 min** |
| GameThread (EE) | 9–10% depois do save | 6–14% |
| IOPThread | 2–3% depois do save | 2–7% |
| Thread principal (apresentação) | ~2% | ~2% |

Leitura: o EE e o IOP passam quase todo o tempo esperando o GS. Um único núcleo (o do rasterizador) limita tudo; os outros três ficam quase ociosos.

### 5.3 Memória e temperatura [medição]

| | REF | T15 |
|---|---|---|
| RSS mín. / máx. / final | 110 / 192 / 157 MB | 127 / 185 / 158 MB (**sem crescimento ao longo dos 15 min**) |
| Temperatura mín. / máx. / final | 57,7 / 68,1 / 62,1 °C | 62,1 / **71,3** / 66,9 °C |
| Clock da CPU / GPU | 1512 MHz / 520 MHz | 1512 MHz / 520 MHz |

### 5.4 Falhas [medição]

- Flips: 0 avisos de "page flip failed" ou "event did not arrive". O contador periódico (a cada 600 swaps) não chegou a ser impresso, porque houve só ~105 swaps.
- Nenhum `[crash]`, `Fatal`, `Segmentation fault` ou `ERROR` nos logs.
- Os dois avisos de áudio (`spu2-silence`, `spu2-adma`) aparecem iguais na REF, ou seja, já existiam antes da R0.

## 6. Comparação com a referência original (godhand-B, sem mudanças)

| | REF (B) | T15 (B + R0) |
|---|---|---|
| Modo de vídeo | 640x480p78 via `drmModeSetCrtc` a cada quadro (raylib original) | o mesmo modo via `drmModePageFlip` + vblank |
| Avanço do jogo após o save | ~26 fields em ~62 s ≈ **0,42 field/s** (pelos ciclos do EE no dump final) [medição, derivada] | **0,43 field/s** no primeiro minuto; 0,34 na média dos 15 min |
| Eventos do jogo | `spu2-silence` em t=82,204 s | `spu2-silence` em t=82,203 s |
| GSThread | ~100% | 100% |

Conclusão [medição]: a R0 **não custou desempenho** e não mudou o comportamento do jogo. Ela só troca a forma de mostrar o quadro.

## 7. Problemas encontrados

1. **O backend de GPU do GS é o padrão, mas só existe no Windows** [código]. Sem `PS2X_GS_GPU=0`, o Linux não rasteriza nada e a tela fica preta.
2. **O `godhand.ini` padrão é headless** [código]. É preciso usar `--window` ou `GODHAND_HEADLESS=0`.
3. **O rasterizador de CPU é proibitivo no A35** [medição]: 0,34 field/s, cerca de 175× mais lento que o PS2. No PC ele dá 3,5 fields/s.
4. **O `GetCurrentMonitor()` não existe na plataforma DRM do raylib** [medição: aviso no log]. O ritmo usa a taxa do monitor 0, que deu 78 Hz corretamente.
5. **O EmulationStation continua aberto** durante o jogo [medição]. Não atrapalhou nesta rodada, mas disputa memória (897 MB no total).
6. O contador de swaps só imprime a cada 600 swaps e por isso não apareceu. É uma melhoria de telemetria, sem impacto no resultado.

## 8. Recomendação para a próxima etapa (R1, **aguardando sua aprovação**)

A tela já funciona, e o gargalo agora é inteiramente o **GS em software**: uma thread a 100% enquanto três núcleos ficam livres. Há duas direções possíveis, que não se excluem:

- **R1-A (recomendada): GS em GLES no Mali-G31.** É a "camada GS" da arquitetura híbrida já relatada: traduzir as primitivas do GIF (triângulos, sprites, texturas do GS) para GLES 3.2 na thread de apresentação, mantendo o VU1 e o VIF como estão. Isso tira o rasterizador da CPU, transfere trabalho para a GPU (que hoje está ociosa, como você sugeriu) e é o pré-requisito de qualquer renderizador nativo. O teto esperado continua limitado pelo VIF e pelo VU1 em CPU, em ~6 fps segundo a Fase 0 [hipótese baseada em medição].
- **R1-B (paliativa, barata, só para diagnóstico): rasterizador de CPU em vários núcleos** (faixas da tela por thread). No máximo daria ~3–4× [hipótese], ou seja, ~1 field/s. Não deixa o jogo jogável e não recomendo como caminho principal.

Antes de começar qualquer uma, eu sugeriria um passo curto de medição: contar, por field, as primitivas e os uploads de textura que chegam ao GS na luta, para dimensionar o R1-A.

**Não avancei para a R1.** Aguardo sua aprovação explícita.

## 9. Comandos reproduzíveis

No R36H, com o pacote `GodHand-R0-tela.zip` copiado para `ports/`:

```sh
# pelo menu: Ports → "GodHand - 8 Tela R0"
# ou manualmente:
cd ~/godhand-r0-run
R0_PKG=/roms/ports/godhand-r0 sh run_r0.sh "/roms/ps2/God Hand (USA).iso"
#   REF_SECS=90 T_SECS=915 são os padrões
```

Execução isolada do binário da R0:

```sh
PS2X_GS_GPU=0 PS2X_GS_SCALE=1 PS2X_DRM_FLIP=1 PS2X_PRESENT_DIVISOR=2 \
PS2X_PRESENT_LOG=present.csv PS2X_BENCH_LOAD_STATE=stage1.state PS2X_BENCH_LOAD_AT=15 \
./godhand-T --iso "/roms/ps2/God Hand (USA).iso" --window --time-limit 915
```

Arquivos da rodada (no scratchpad, sem commit): `r0/r36h/` (logs, monitores, CSV, quadros) e `r0/an.py` (a análise).
