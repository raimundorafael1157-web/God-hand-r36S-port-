# Shadow of the Colossus (PS2): ports nativos/recompilados e o que serve para o God Hand (novidades até 2026-12-03)

Escopo: só o que é **novo** em relação a `research_notes/Shadow of the Colossus no R36S/` e
`research_notes/Celosia aplicado ao God Hand/`. Essas notas já cobrem o renderer nativo, PGO/LTO/ordenação de funções,
a apresentação SDL2/KMSDRM e a cronologia até ~2026-11-19. Aqui entram: o trabalho do fork R36S de 2026-11-20 a 2026-11-27
(backend Mali próprio, Hi-Z, trava de 30 fps), o upstream de 2026-11-19 a 2026-12-03 (som 100% host, "Zero PS2", VU0,
relógio e VBlank), e o terceiro port, o GenissonEmilio (PC/Android).

Método: li os repositórios por `git clone --filter=blob:none` em 2026-12-03, ou seja, mensagens de commit e arquivos de
`origin/main`. A API do GitHub foi negada nesta sessão, então não consegui ver releases e issues. Os números são todos
**autodeclarados** pelos autores em commits e docs, sem verificação independente. Rótulos: "fonte" é algo lido na URL citada;
"inferência" é conclusão minha.

## 1. Quais projetos existem, de que tipo são e em que estado estão (fim de 2026)

### Takeaway
Os ports nativos do SotC PS2 são todos da mesma família: **recompilação estática com PS2Recomp + decompilação funcional
progressiva** no Celosia. São três ramos ativos: o upstream HenryKun55 (Mac/Vita, 1.170 commits, ativo em 2026-12-03, com a meta
"Zero PS2" para 2026-12-24), o fork R36S amarqs182 (762 commits, último em 2026-11-27) e o GenissonEmilio/ShadowOfTheColossusPC
(Linux/Windows/Android ARM64, 558 commits, ativo em 2026-12-02). As notícias de "port nativo de SotC para PC" de outubro de 2026
falam de **outro** projeto: o remake de **PS4** via shadPS4 (AjncSystem). Não confundir.

### Cited Findings
- Upstream HenryKun55/celosia: último commit em 2026-12-03 ("Merge PS1 (particles, wind, sound on host code) onto m1"), 1.170
  commits em todas as branches, branches `main` e `wip/r49-fastnative` — [HenryKun55/celosia](https://github.com/HenryKun55/celosia) (git log lido em 2026-12-03)
- Plano "Zero PS2" (round Z0, 2026-12-01): "Goal (user, 2026-12-01): the whole game decompiled, **nothing works the PS2 way**";
  nativo significa sem rdram nem aritmética de endereço guest, sem `R5900Context`, sem READ*/WRITE*, sem FPU_*/PS2_V*/vu::, sem
  callGuest e sem cadeia de DMA. "Release: 2026-12-24" — [docs/zero_ps2_plan.md](https://github.com/HenryKun55/celosia/blob/main/docs/zero_ps2_plan.md)
- Tamanho do problema em 2026-12-01: 9.024 funções guest (2,63 MB de MIPS; 2.205 sem nome, 45% dos bytes); "grand total" de
  marcadores PS2 de 3.588.363 depois do round X1. O round PS1 (2026-12-02) levou o total de 2.727.458 para 2.612.687 — [zero_ps2_plan.md](https://github.com/HenryKun55/celosia/blob/main/docs/zero_ps2_plan.md); [decomp_ps1.md](https://github.com/HenryKun55/celosia/blob/main/docs/decomp_ps1.md)
- Fork R36S amarqs182/celosia: último commit em 2026-11-27 ("fix(mali): set default maliBgRate to 1 to eliminate horizon lag"),
  762 commits. A sequência de PRs vai do #57 (2026-11-20) ao #120 (2026-11-27) — [amarqs182/celosia](https://github.com/amarqs182/celosia)
- GenissonEmilio/ShadowOfTheColossusPC: "An independent PC port of the North American SCUS-97472 and European PAL SCES-53326 PS2
  editions with a Linux and Windows launcher and a local recompiler", "Built on Celosia and PS2Recomp". Primeiro commit em
  2026-10-02. Autores no log: GenissonEmilio (207+31), HenryKun55 (221, herdados), x5med (71), felipmz (2) — [README](https://github.com/GenissonEmilio/ShadowOfTheColossusPC)
- Esse port tem versão **Android ARM64** (Android 9+, OpenGL ES 3.0, controles de toque, "Adaptive fullscreen"). Validação de
  campanha: "25% validated on Linux · 4 of 16 colossi" — [README](https://github.com/GenissonEmilio/ShadowOfTheColossusPC)
- O "port nativo" de SotC noticiado em outubro de 2026 é do **remake de PS4** (fork do AjncSystem, v0.60.6-plus9, código PS4
  executado direto, GPU traduzida para Vulkan). Medições: 59–61 fps em 4K na Shrine com RTX 5060 Ti; 45–55 fps no mundo aberto.
  Matéria de 2026-10-26 — [GameGPU](https://en.gamegpu.com/news/igry/nativnyj-port-shadow-of-the-colossus-dlya-pk-vydaet-do-60-fps-v-4k-na-rtx-5060-ti); [DSOGaming](https://www.dsogaming.com/news/shadow-of-the-colossus-ps4-remake-gets-unofficial-pc-port/)
- "Free PC remaster" do SotC PS2 (abril de 2026, Team Tribute to The Shadow of the Colossus) é um remaster de conteúdo, não
  recompilação. A matéria não cita técnica de port — [GamingBible](https://www.gamingbible.com/news/platform/pc/ps2-shadow-of-the-colossus-free-pc-remaster-992203-20260410)
- Uma busca web por "Celosia" não trouxe nenhuma matéria de imprensa sobre o projeto (2026-12-03) — busca WebSearch (ausência de evidência)

### Inferências
- Para o God Hand, o modelo de referência continua sendo um só: PS2Recomp + runtime próprio + substituição progressiva por
  código nativo. Não surgiu nenhuma rota alternativa (HLE de VU1, emulador embutido) que tenha dado resultado melhor no SotC.
- A meta "Zero PS2" do upstream mostra a direção final: o runtime PS2 vira só uma camada de compatibilidade a ser apagada. Para
  nós isso é horizonte, não próximo passo, porque o God Hand não tem símbolos nem decomp.

### Gaps
- Não vi releases, issues nem estrelas (API do GitHub negada). Não sei se o GenissonEmilio publica APK com código do jogo dentro.
  O README diz que não: o usuário prepara um "bundle" no PC a partir do ISO.
- Não achei nenhum port de SotC PS2 via AetherSX2/NetherSX2 empacotado para PortMaster, nem medição de SotC emulado em RK3326.

## 2. VU0 e VU1: como foram tratados

### Takeaway
**VU1:** primeiro foi compilado AOT para C++ a partir de microprogramas capturados durante a execução. Depois ficou
**desnecessário para desenhar**, porque o renderer nativo lê as estruturas de modelo do jogo direto da RAM. No R36S o caminho VU1
existe, mas fica fora do caminho quente (o `sotc.sh` só cita `PS2X_VU1_DUMP_MISSING` comentado). **VU0 (macro, COP2):** é o
grande resto do problema. 1.305 funções usam COP2 e somam 44% dos marcadores de corpo. O upstream vai trocando, round a round,
blocos VU0 por float comum, com verificação bit a bit.

### Cited Findings
- "The VU1 microcode was compiled ahead of time before the native renderer made it unnecessary for drawing" — [docs/STATUS.md (upstream)](https://github.com/HenryKun55/celosia/blob/main/docs/STATUS.md)
- Métrica de VU0 em 2026-12-01: "Functions that use VU0 macro ops (COP2): 1 305, holding 1 295 806 body markers (44 %)" — [zero_ps2_plan.md](https://github.com/HenryKun55/celosia/blob/main/docs/zero_ps2_plan.md)
- Técnica de troca de VU0 (round T3fix p3, 2026-11-30): orientação de billboard e objetos ligados "as plain float (t3::billboardAxes /
  quatMul / transform: the VU0 blocks' operations in their order, no VU0 register written; the VU0 blocks kept only for
  SOTC_T3_CHECK's bit compare)". Testes de cull feitos "in the game's float order on the host (t3::flt / fle / feq)" — commit do round T3fix p3 em [HenryKun55/celosia](https://github.com/HenryKun55/celosia) (git log)
- Round T3fix p4: "the orientation cores' fp-contract off as a pragma block". O FMA/contract foi desligado para manter a mesma
  ordem e o mesmo arredondamento do PS2 — mesmo git log
- Partículas: o original tirava números aleatórios do registrador de VU0 (R), compartilhado com outro código; a versão nativa "have
  their own random numbers" — [decomp_ps1.md §4](https://github.com/HenryKun55/celosia/blob/main/docs/decomp_ps1.md)
- Tolerância aceita na troca: o acos aproximado do original gera diferenças de até 0,053 rad; posições de partícula diferem em no
  máximo 1,8e-4; o round Z2 aceita "1-ULP mismatches" — [decomp_ps1.md §5](https://github.com/HenryKun55/celosia/blob/main/docs/decomp_ps1.md); commit "Round Z2 docs" (2026-12-01)
- No caminho emulado do Vita (outubro de 2026), uma cena 3D rodava a ~0,6 fps, com a thread VU1 em ~90% — [STATUS/docs upstream, citado nos docs do GenissonEmilio](https://github.com/GenissonEmilio/ShadowOfTheColossusPC) (trecho "3D scene (eagle cliff at real Vita speed in Vita3K: ~0.6 fps, VU1 thread ~90%")
- Linha do tempo de 2026-10-14 (tabela de rounds): "PS2X_VU1_DIRECT=1", "uncapped standing 22-25 fps", depois "31.4 fps" com a
  mudança de blend no GS. Medido em Mac/Vita3K, não em ARM fraco — docs herdados do upstream no repositório [GenissonEmilio](https://github.com/GenissonEmilio/ShadowOfTheColossusPC)

### Inferências
- **Para o God Hand:** a lição de VU0 vale direto. O God Hand recompilado também deve ter muitas funções com COP2 macro. A
  técnica do SotC, "reescrever o bloco VU0 como float host na mesma ordem, `#pragma STDC FP_CONTRACT OFF`, manter o bloco
  antigo só para comparação bit a bit sob uma variável", é barata e encaixa no nosso fluxo de variáveis desligadas por padrão.
- Para VU1, o SotC confirma que só sair do VU1 (renderer que lê a malha do jogo) resolve no ARM fraco. A nossa tarefa atual de
  substituir nativamente 3 programas de malha de VU1 é a versão "por programa" disso. O SotC foi mais longe: "por função de
  desenho do jogo".

### Gaps
- Não achei, nos docs novos, números de custo de VU1 AOT no R36S. O fork nasceu com o renderer nativo ligado.

## 3. GS e renderer no R36S: o que mudou de 2026-11-20 a 2026-11-27 (backend "mali")

### Takeaway
Em uma semana o fork R36S criou um **backend dedicado ao Mali-G31** (`SOTC_RENDERER=mali`, PRs #70 a #120), separado do backend
GL genérico. Ele tem render thread assíncrona, texture arrays, merge estático persistente, cache de shader, ASTC e malha em
disco, **oclusão Hi-Z por software numa thread própria**, DRS (resolução dinâmica) e efeitos refeitos para GPU tile-based.
Também travou o jogo em **30 fps reais** (`SOTC_FRAME_INTERVAL=2`). Resultado medido no aparelho: renderMs travado em 33,1–33,7 ms
(30,0 fps) e frames perdidos caindo de 2.789 para 20.

### Cited Findings
- PR #70 (2026-11-21): "Dedicated Mali-G31 GLES 3.2 backend (SOTC_RENDERER=mali) + R36S pre-boot selector" — [amarqs182/celosia](https://github.com/amarqs182/celosia) (git log)
- PR #71: "compact vertices, ASTC cache, and shader binary cache". PR #74: "GPU skinning UBO, hardware instancing UBO, optional
  Z-prepass". PR #75: "Single-pass post-process, ASTC texture dump/packer tool, hysteresis DRS, and frame pacer". PR #76:
  "Async Mali-G31 render thread, ring UBOs, and uniform shadow cache" — git log do fork
- PR #77: "draw-call elimination (bgTarget skip, smart AT Pass-2, safe uint32 static merge)". PR #80: "Direct-to-FBO-0 scanout,
  ping-pong main targets". PR #81: "Lean Mali-G31 fragment shaders (fastFog + discard-free Soft) and GPU-aware DRS" — git log do fork
- PRs #82–#84: "GL_TEXTURE_2D_ARRAY cross-texture static merging", tiers de array "re-tuned to 16/32/64" — git log do fork
- PR #98 (2026-11-24): efeitos refeitos "TBDR-optimized": shadow volumes por stencil (modo tile-local e modo "Soft" com máscara
  R8 + blur Kawase 160×120), glow com Dual-Kawase 128×96/64×48, reflexo da água em 3 modos (o real é um espelho de 256×256),
  refração sob demanda com `glBlitFramebuffer` 256×256, heat haze e motion trail. Shader cache `_v15.bin`. Perfis "Max Performance /
  Medium / Original (PS2/PS3)" — git log do fork (PR #98)
- PR #106: alvo do fog do céu em 64×64, atualizado a cada 16 frames, pulado quando estático — git log do fork
- PR #107: "persistent drawMulti composite static mesh caching" (LRU de 16 MiB), que junta centenas ou milhares de draws por
  pacote num só, entre frames — commit 8fb0e93 em [amarqs182/celosia](https://github.com/amarqs182/celosia)
- PR #109/#112: "dedicated CPU Hi-Z occlusion culling thread": núcleos livres (cpu1/cpu2) rasterizam os opacos sólidos do frame
  anterior num buffer invW de **80×64** com pirâmide de 4 níveis enquanto o cpu0 roda a lógica do jogo. Folhagem com alpha-cutout
  não entra como oclusor; corte brusco de câmera invalida a reprojeção; teste por AABB de cada malha estática com reprojeção
  `VP_prev * inv(VP_cur)` — commits d8c68cd e ba755f9 em [amarqs182/celosia](https://github.com/amarqs182/celosia)
- PR #116/#119: `sac_lod_low` (trava modelos persistentes no LOD mais baixo) e "seamless LOD fallback": enquanto o LOD novo é
  montado em background, desenha o LOD já pronto, para não haver buracos nem travadas — commit 9015bd7
- PR #118 (2026-11-26): `SOTC_FRAME_INTERVAL=2` "so the EE game thread runs at 30 FPS matching SOTC_FPS_CAP=30 instead of 60 FPS
  (which caused 40+ FPS standing-still bursts and ~45% dropped frames saturating all 4 Cortex-A35 cores)". VBO/IBO de stream-merge
  pré-alocados em triplo buffer com `glBufferSubData` em vez de `glBufferData` por frame, orçamento de CPU de 2.000 µs, no máximo 2
  builds de multi-mesh por frame. Medido no aparelho: "dropped frames fell from 2789 to 20 (zero after boot), qMs peak fell from
  27.52ms to 2.52ms, drawMs stayed at 5.3-8.5ms, and renderMs stayed locked at 33.1-33.7ms (30.0 FPS) at drs=0.75 with
  10.7-22.3ms capMs headroom" — commit 9e98579 em [amarqs182/celosia](https://github.com/amarqs182/celosia)
- Lançador atual (`ports/r36s/sotc.sh`): `SOTC_RES_W=640`, `SOTC_RES_H=480`, `SOTC_FPS_CAP=30`, `PS2X_SWAP_INTERVAL=0`,
  `SOTC_AUDIO_MONO=1`, `PS2X_AUDIO_FRAMES=4096`, `SOTC_MESH_CACHE_MB=96`, caches de shader/textura/malha em disco,
  `SOTC_THREADS=1` (afinidade fixa de 4 núcleos), `SOTC_PF141=0`. O comentário diz que maximiza CPU 1,5 GHz, GPU 520 MHz e DRAM
  666 MHz e ativa ZRAM — [ports/r36s/sotc.sh](https://github.com/amarqs182/celosia/blob/main/ports/r36s/sotc.sh)
- Número de referência anterior a essa fase (ainda no README): "32.34 avg / 33.00 med FPS on matched Phase A Shrine walk" — [README do fork](https://github.com/amarqs182/celosia)

### Inferências
- O ganho real dessa fase não foi "mais fps". Foi **estabilidade a 30 fps com DRS 0,75**: o jogo passou a gerar quadros no ritmo
  em que o aparelho consegue mostrar. Para o God Hand, que mede fields/s e quadros apresentados/s separados, isso confirma que
  vale casar o ritmo da lógica com o cap de apresentação, em vez de deixar a lógica correr a 60 e descartar quadros.
- Copiáveis para um backend no nível do GS como o nosso: render thread assíncrona com ring de UBO/VBO pré-alocado
  (`glBufferSubData`), cache binário de shader, ASTC pré-empacotado, DRS com histerese, alvo FBO 0 direto, efeitos de tela em
  resolução reduzida e com taxa de atualização reduzida. Exigem renderer nativo (malha persistente por endereço): Hi-Z por AABB
  de malha, merge composto persistente, troca de LOD.
- "DRS 0,75" quer dizer que o quadro é renderizado a 75% de 640×480. Isso mexe na imagem, e pela nossa regra "imagem primeiro"
  teria de passar pela comparação com a referência.

### Gaps
- Não há medição publicada de fps **médio** no R36S depois do PR #118 além de "30,0 FPS travado" na rota determinística. Também
  não há comparação de imagem publicada do DRS 0,75 contra o original.

## 4. IOP, áudio, relógio, VBlank, loops ociosos e contagem de ciclos

### Takeaway
O IOP do runtime é um **interpretador R3000A** que roda os IRX originais, com kernel IOP virtual e HLE genérico (MCSERV, LIBSD,
DBCMAN). No SotC, porém, o som foi movido em etapas para o host: driver SG2 nativo atendendo direto, sem SIF RPC (N2,
2026-11-19), mixer com NEON e cache de ADPCM decodificado, e por fim (PS1, 2026-12-02) a biblioteca de som inteira reescrita em
C++ host. Tempo: o relógio EE é **puxado pelo relógio real** (`syncCyclesToHostClock`, com lag máximo configurável em VBlanks), a
espera ociosa dorme até 1 ms num condvar, e o ritmo de quadro é imposto segurando a liberação do frame no hook da thread GP
(`gpReleaseFrameHook` 0x1C8078) por N VBlanks.

### Cited Findings
- ps2xIOP: "runs original IRX modules on an R3000A interpreter, with a virtual IOP kernel providing imports without a PS2 BIOS".
  HLE genérico só para MCSERV (0x80000400/0x80000480), LIBSD (0x80000701) e DBCMAN (0x80001300). "Games previously using TSNDDRV,
  CRI DTX, CLFILE, SOUND or SDRDRV profiles now require their IRX modules". `runEeCycles(...)` avança o IOP pela contagem de ciclos do EE — [PS2Recomp/ps2xIOP/README.md (no Celosia)](https://github.com/HenryKun55/celosia/blob/main/PS2Recomp/ps2xIOP/README.md)
- Antes do N2: a engine de som do jogo (SG2, 237 funções `Sg2*`, ~42 KB de MIPS) falava com um substituto host do driver IOP por
  um ring de comandos guest e um SIF RPC (servidor 0x11223344) a cada tick. O mixer host na thread de áudio levava "10-25 ms of
  every 60 ms console frame" no Vita antes do round 90 — [docs/sound_n2.md](https://github.com/HenryKun55/celosia/blob/main/docs/sound_n2.md)
- N2: `Sg2RemoteSend` passa a pôr os comandos numa fila host, e o tick entrega a fila direto a `Sg2Driver::serve` ("no guest ring,
  no SIF RPC"). A resposta de 400 bytes é escrita direto no bloco de status do jogo. Checagem: "0 differ over 512 slot ticks, 12 288
  mixer pieces, 36 000 remote ticks". Mixer: 1,61 vs 1,94 ms (attract) e 2,94 vs 3,19 ms (ride7) — [sound_n2.md](https://github.com/HenryKun55/celosia/blob/main/docs/sound_n2.md); commit "Round N2 docs" (2026-11-19)
- Mixer N2: cada bloco ADPCM é decodificado uma vez por histórico, numa tabela direct-mapped de 2.048 blocos invalidada por escrita
  na RAM de som. Os passos de reverb a 24 kHz rodam num laço só. A peça da thread de áudio tem 64 frames. A interpolação usa NEON
  ("one vector load per output, a 4 x 4 transpose"), com gather e mix fundidos, a ~60% do tempo do round 90 — commits "Round N2
  (n2snd)" de 2026-11-19 em [HenryKun55/celosia](https://github.com/HenryKun55/celosia)
- PS1 (2026-12-02): partículas, vento, efeitos sonoros, som em streaming e a biblioteca SG2 viram C++ host. "601 functions, 515
  gone". A SG2 era uma "MIDI machine", mas o jogo usa só três mensagens, então o resto foi eliminado. O stream usa "a ring of 352
  KB in the sound processor's memory", com recargas a cada 360 ticks. Validação por harness que interpreta o MIPS original sobre
  dumps de RAM de 32 MB: sound_notes "183 416 commands ... 0 wrong"; sound_streams "729 317 commands ... 0 wrong" — [docs/decomp_ps1.md](https://github.com/HenryKun55/celosia/blob/main/docs/decomp_ps1.md)
- Relógio: "Recompiled code charges far fewer EE cycles than the host time it takes ... Let real time pull the cycle counter forward"
  (`EeScheduler::syncCyclesToHostClock`). O lag máximo padrão subiu de 2 para 8 VBlanks no round 10 porque, com frames lentos, "the
  guest's clock fell to 0.4-0.7x real time, while the streamed audio plays in real time and ran ahead of the picture". O SotC
  avança o mundo pelo tempo do timer EE (GAMECORE 0x1465650 +0x180). O fork R36S usa `PS2X_HOST_CLOCK_MAX_LAG=2` e
  `SOTC_MAX_DT=0.0333334` — [EeScheduler.cpp (fork)](https://github.com/amarqs182/celosia/blob/main/PS2Recomp/ps2xRuntime/src/lib/Kernel/EeScheduler.cpp); [sotc.sh](https://github.com/amarqs182/celosia/blob/main/ports/r36s/sotc.sh)
- Loop ocioso: `EeScheduler::idleWait()` volta na hora se houver invocação pendente, interrupção de timer ou thread pronta. Senão,
  dorme num `condition_variable::wait_until` por no máximo 1 ms ou até o próximo deadline host, e depois ressincroniza o relógio — [EeScheduler.cpp](https://github.com/amarqs182/celosia/blob/main/PS2Recomp/ps2xRuntime/src/lib/Kernel/EeScheduler.cpp)
- Ritmo do frame: "SotC's frame loop: the main thread blocks sending to queue 0x26d9a8; its GP thread, at each VBlank once the GS
  has finished the previous frame, calls 0x1c8078 ... Nothing caps the rate". `SOTC_FRAME_INTERVAL=<n>` libera o frame só n
  VBlanks depois do anterior (2 = 30 fps fixos). `SOTC_CAP20` faz o mesmo com 3 VBlanks; um frame longo é realinhado à grade de
  VBlank (passo de 4 VBlanks = 66,7 ms) — [game/overrides/sotc_overrides.cpp](https://github.com/amarqs182/celosia/blob/main/game/overrides/sotc_overrides.cpp)
- Bug de agendamento achado em 2026-12-01/02 (round H1): quando o frame passa de 1 VBlank, o hook libera a game thread na hora e a
  thread de memory card (prioridade 47) nunca roda. Resultado: "Loading data" infinito. Correção: segurar a liberação até 1 VBlank
  enquanto houver uma thread pronta com prioridade entre a do jogo e a da idle (125). Sem a correção, 3 de 6 boots nunca carregavam;
  com ela, 10 de 10 — [docs/decomp_h1.md](https://github.com/HenryKun55/celosia/blob/main/docs/decomp_h1.md)
- Round HW1 (2026-12-02): travamento no Vita por espera ativa. `std::this_thread::yield()` "is empty in the Vita's libstdc++, so
  they were busy loops at priority 150 / 140". Correção: dormir 50 µs, mais um watchdog que despeja todas as threads e locks após
  6/12/30 s sem frame — commits "Round HW1" em [HenryKun55/celosia](https://github.com/HenryKun55/celosia)
- Streaming de disco no console: "433 EE reads waited for a read-ahead piece not yet in" nos primeiros 90 s; fps de 17–19 nesse
  trecho contra 19,8–20 depois — [decomp_h1.md](https://github.com/HenryKun55/celosia/blob/main/docs/decomp_h1.md)

### Inferências
- Para o God Hand (o state carrega no field 4920): o risco do H1 é geral. Num jogo multi-thread com um hook de liberação de frame,
  "nunca ficar ocioso" deixa threads de prioridade mais baixa sem rodar (memory card, loader). Se mexermos no ritmo
  (fields por quadro), precisamos testar também carregamentos, não só a luta.
- O idleWait com condvar e teto de 1 ms, mais o relógio puxado pelo tempo real com lag máximo em VBlanks, é o padrão que podemos
  comparar com o nosso runtime (mesmo ancestral PS2Recomp). Atenção: com `MAX_LAG` baixo (2, como no fork R36S), frames lentos
  deixam o tempo do jogo mais lento que o real. Isso só fica bom se a lógica estiver travada num ritmo que o aparelho sustenta.
- Áudio: o custo do mixer SPU2-like no ARM foi relevante (10–25 ms por frame de 60 ms no Vita antes da otimização). Cache de ADPCM
  decodificado e interpolação NEON são técnicas genéricas, independentes do jogo, aplicáveis ao nosso mixer. A troca do RPC de som
  por chamada direta depende de conhecer o driver de som do God Hand.

### Gaps
- Não achei o custo de áudio medido no R36S (o fork só fixa mono e `PS2X_AUDIO_FRAMES=4096`).

## 5. Desempenho medido e cortes (Vita e Android; R36S na seção 3)

### Takeaway
No PS Vita real (Cortex-A9 a 444 MHz), o upstream mede ~20 fps com teto de 20 e game thread de 41–43 ms. No Android ARM64
(GenissonEmilio) não achei número de fps por aparelho. Sob emulação no Android (NetherSX2/AetherSX2), sites de review citam SotC a
25–30 fps em cenas pesadas no Retroid Pocket 5, mas é impressão de review, não medição controlada.

### Cited Findings
- Vita real, 2026-12-02: "fps after settling 19.8-20 (CAP20)", "game thread mean 43.4 ms", "worst frame 781 ms (load)"; build de
  11-27: 41,5 ms — [decomp_h1.md](https://github.com/HenryKun55/celosia/blob/main/docs/decomp_h1.md)
- Perfil do console (2026-11-20): CPU a 444 MHz; game thread de 34,7–44,3 ms de CPU por frame cavalgando. As outras threads somam
  ~62 ms de CPU por frame nos núcleos 1–2 (render 20,6, worker 11,5, offload 9,0, áudio 5,9, loader 5,8). Amostrador de pc a cada
  1 ms nomeando funções guest — [docs/console_profile_2026-11-20.md](https://github.com/HenryKun55/celosia/blob/main/docs/console_profile_2026-11-20.md)
- Cache: o Vita tem "~106 k L1 D refills a frame, ~46 stall cycles each, no hardware prefetcher". O round R1 relayout os dados de
  personagem para isso — [docs/decomp_r1.md](https://github.com/HenryKun55/celosia/blob/main/docs/decomp_r1.md). No R36S, o prefetch
  por thread auxiliar (pf141) **piorou** o resultado (L2 compartilhada de 256 KB) e foi desligado: +1,15 fps de média ao desligar — [README do fork](https://github.com/amarqs182/celosia)
- Round K4 (Vita): threads leves (áudio, loader, log) no núcleo 3 via plugin CapUnlocker. Estimativa (não medido): 10–12 ms de CPU
  por frame a menos nos núcleos 1–2 — [docs/decomp_k4.md](https://github.com/HenryKun55/celosia/blob/main/docs/decomp_k4.md)
- GenissonEmilio: o overlay de fps separa `realFps`, `generatedFps`, `gameFps` e `hostFps`. A tabela de bugs cita PCs fracos com
  "below 10 FPS" (i5-13420H/RTX 3050) e cutscenes abaixo de 30 fps (Ryzen 7 5700G iGPU), ainda em investigação — docs de
  [GenissonEmilio/ShadowOfTheColossusPC](https://github.com/GenissonEmilio/ShadowOfTheColossusPC)
- Emulação no Android: SotC "drop to 25 to 30 fps" em cenas exigentes no Retroid Pocket 5; Odin 2 "closer to 50 to 55" — [Spawning Point](https://spawningpoint.com/retroid-pocket-5-review-2026-the-200-retro-handheld-that-earns-its-place/). ARMSX2: SotC "up to 11% faster" no Retroid Pocket Duo com uma opção nova — [Android Authority](https://androidauthority.com/armsx2-ps2-emulator-android-1-year-update-3728027)

### Inferências
- A separação de métricas do GenissonEmilio (quadro novo do jogo vs quadro mostrado vs quadro interpolado) é a mesma da nossa regra
  (fields/s, ms/field, quadros apresentados/s). Bom modelo de overlay.
- Lição do pf141: técnica que ajuda no Vita (sem prefetcher de hardware) pode piorar no Cortex-A35 com L2 pequena. Sempre medir no
  aparelho.

### Gaps
- Nenhum fps por aparelho do port Android nativo (GenissonEmilio).
- Não há medição independente de nenhum desses ports em RK3326.

## 6. Distribuição e licença

### Takeaway
Os três ramos usam o mesmo modelo: **código-fonte GPL-3.0 + o usuário gera o jogo a partir do próprio ISO**. O GenissonEmilio vai
além, com binários do **launcher/runtime** (incluindo APK Android) que recebem um "bundle" gerado no PC do usuário. Isso equivale
ao nosso modelo A′.

### Cited Findings
- "No ROM, BIOS, or generated game code is distributed." O jogo é traduzido para C++ e "compiled on your computer". No Android: usar
  o próprio SCUS-97472 para preparar um bundle `.sotcplay` no computador (`tools/android/prepare_play_bundle.py`) e importar bundle +
  ISO no app — [README](https://github.com/GenissonEmilio/ShadowOfTheColossusPC); [PS2Recomp/android/README.md](https://github.com/GenissonEmilio/ShadowOfTheColossusPC/blob/main/PS2Recomp/android/README.md)
- "Celosia and PS2Recomp are under GPL-3.0" — mesmo README, seção "Credits and licenses"
- O README do GenissonEmilio tem link de doação (Mercado Pago) — [README](https://github.com/GenissonEmilio/ShadowOfTheColossusPC)
- O fork R36S monta a pasta do port em `sotc_data/sotc.sh` com `gamelist.xml` (PR #105, 2026-11-25), sem dados do jogo no repo — git log do fork

### Inferências
- O fluxo "bundle gerado no PC + APK/runtime genérico" é a variante mais próxima do que seria um instalador do God Hand para o
  R36S: binário do runtime público, código do jogo gerado e compilado só a partir do ISO do usuário. Ainda assim, o executável final
  contém código derivado do jogo, e pelas nossas regras (modelo B) isso não é distribuído pronto.
- A doação num projeto que recompila código de terceiros contraria a nossa condição (f) do modelo B (sem monetização). Não seguir.

### Gaps
- Não verifiquei se o APK publicado contém só o runtime (API do GitHub negada, sem acesso à lista de assets da release).
