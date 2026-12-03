# Ports de Guitar Hero (PS2): recompilação estática, reimplementação e handhelds ARM

Pesquisa feita em 03/12/2026. Fontes são principalmente READMEs/CHANGELOGs no GitHub (lidos via raw.githubusercontent.com) e guias agregadores (heldgames.com, recompendium.com). A API do GitHub (`gh api`) foi recusada nesta sessão para esses repositórios, então **não li o código-fonte** (`src/`, fork do PS2Recomp); o que segue vem de README, CHANGELOG e listagem de pastas. Rótulos: "fonte" = dito na página citada; "inferência" = minha conclusão.

## 1. Quais projetos existem (nomes, autores, repos, datas, status)?

### Takeaway
Existe **um** port nativo funcional de Guitar Hero de PS2: **GH Classic** (noahbaxter), recompilação estática do ELF de **Guitar Hero II (PS2)** com um **fork do PS2Recomp** e renderer Vulkan próprio, que também carrega o conteúdo de GH1 e Encore: Rocks the 80s. Há ainda um protótipo arquivado (ghpc), um port do GH Classic para PS4 e uma recompilação PS2Recomp de um mod brasileiro de GH3 (GH3 Brazucas). Não achei decompilação (matching decomp) de nenhum GH de PS2, nem port para R36S/RK3326.

### Cited Findings
- **GH Classic** (noahbaxter/GHClassic): "modded recompilation of Guitar Hero II for the PS2 that runs natively on Windows, macOS and Linux"; recompilado com o fork do autor do PS2Recomp e roda o código original do jogo "(mostly) unchanged" — [README GHClassic](https://raw.githubusercontent.com/noahbaxter/GHClassic/HEAD/README.md)
- O fork é noahbaxter/PS2Recomp, branch `ghrecomp`, derivado de ran-j/PS2Recomp; a branch tinha 192 commits e pastas `ps2xAnalyzer`, `ps2xRecomp`, `ps2xRuntime`, `ps2xIOP`, `ps2xStudio`, `ps2xTest`, além de pastas `android` e `vita` (conteúdo não descrito) — [README GHClassic](https://raw.githubusercontent.com/noahbaxter/GHClassic/HEAD/README.md); [fork ghrecomp](https://github.com/noahbaxter/PS2Recomp/tree/ghrecomp)
- Repo GHClassic: 55 estrelas, 985 commits, licença GPL-3.0, "in active development", tem `CLAUDE.md` na raiz (o README diz que tudo em volta do núcleo recompilado — renderer, áudio, input, saves — foi escrito com Claude Code) — [GitHub GHClassic](https://github.com/noahbaxter/GHClassic/); [README](https://raw.githubusercontent.com/noahbaxter/GHClassic/HEAD/README.md)
- Versões: CHANGELOG vai de "v0.5 and earlier" a v0.9.2, sem datas — [CHANGELOG](https://raw.githubusercontent.com/noahbaxter/GHClassic/HEAD/CHANGELOG.md). Datas de terceiros: v0.8.6 em 29/10/2026 ([recompendium](https://recompendium.com/en/juego/guitar-hero-encore-rocks-the-80s/)); v0.9.2 em 26/11/2026, Windows/Linux/Mac (resultado de busca citando heldgames; não confirmado na página do projeto)
- Discos aceitos: GH II USA (SLUS-21447) ou Europa/Austrália (SLES-54442); conteúdo de GH1, GH80s e do GH2 de 360 é carregado como extra — [GitHub GHClassic](https://github.com/noahbaxter/GHClassic/)
- `src/` do GHClassic tem pastas `content, custom, dev, disc, formats, gameplay, gh1, gh2x, gh80s, guest, highway, host, hub, milo, movie, render, save, settings, streak, synth, ui` e arquivos `addresses.h, frame_step.cpp, guest.h, hook.h, worker.cpp, script.cpp` etc. — [src/](https://github.com/noahbaxter/GHClassic/tree/main/src)
- **ghpc** (noahbaxter/ghpc): protótipo de teste **arquivado**, "Native PC port of Guitar Hero 1, 2 and Rocks the 80s by static recompilation of the PS2 binaries"; sucessor = GH Classic — [README ghpc](https://raw.githubusercontent.com/noahbaxter/ghpc/HEAD/README.md)
- **GHClassic-PS4** (metisnc): GH Classic rodando em PS4 desbloqueado, "not an emulator: the game's code is recompiled for the PS4's CPU"; usa ps4-kit/OpenOrbis; GPL-3.0; "developed with Claude Code" — [README GHClassic-PS4](https://raw.githubusercontent.com/metisnc/GHClassic-PS4/HEAD/README.md)
- **GH3Brazuca-recomp** (DevUnusual): "Recompilação estática do GH3 Brazucas 1 (PS2)" (mod brasileiro de GH3, disco SLUS_216.72) para Windows, sobre o ps2recomp, GPLv3 — [README GH3Brazuca](https://raw.githubusercontent.com/DevUnusual/GH3Brazuca-recomp/HEAD/README.md)
- **mc-chapis/GHClassic**: fork que muda input de teclado; autor diz que foi feito via Codex e pouco testado — (resultado de busca; [repo](https://github.com/mc-chapis/GHClassic))
- **Guitar Dream Engine** (mbracali/prj-gd-engine): **reimplementação** de motor (não recomp), um engine por jogo, sem código original; Encore (PS2) "80% playable"; Windows/Linux/Steam Deck/macOS/Android; licença PolyForm Noncommercial — [recompendium](https://recompendium.com/en/juego/guitar-hero-encore-rocks-the-80s/); [site](https://guitardreamengine.com/)
- Os outros GH recompilados (reGH2, GH Recomp, série de 6 jogos, World Tour, re-wor) são de **Xbox 360** (ReXGlue/XenonRecomp), não PS2 — [heldgames](https://heldgames.com/guides/guitar-hero-recompiled-pc-ports); [README reGH2](https://raw.githubusercontent.com/jillsandwich1998/reGH2/main/README.md)
- Decompilação: só achei GHEX (decompilação de uma *ferramenta* fã, Guitar Hero Explorer) e gh2gym (mod), não do jogo — [GHEX](https://github.com/PikminGuts92/GHEX); [gh2gym](https://github.com/hmxmilohax/gh2gym)
- Relacionado ao God Hand: existe **God Hand: Rearmed** (Project Kamite), port nativo de God Hand por recompilação estática, beta "from the first punch to the credits", baseado em PS2Recomp, LasVola/godhand-recomp e no port de Urban Reign de thiagordsfx (que fornece um "VU1 compiler" e o som); Vulkan (D3D11 fallback no Windows); x64 Windows/Linux, Android/Mac "Coming Soon"; exige SLUS-21503; GPL-3.0 — [README God Hand Rearmed](https://raw.githubusercontent.com/God-Hand-Rearmed/God-Hand-Rearmed/HEAD/README.md)

### Inferences
- O caminho "PS2Recomp fork + runtime próprio + renderer novo escrito em cima" é o mesmo que o projeto God Hand usa; GH Classic é o caso de rhythm game mais maduro (0.9.x) desse padrão.
- God Hand: Rearmed é provavelmente a referência técnica mais direta para o time (mesmo jogo, mesmo disco); vale ler o código dele e do port de Urban Reign (VU1 compiler) com prioridade.

### Gaps
- Não consegui ler o código do GHClassic nem do fork `ghrecomp` (API GitHub bloqueada na sessão); datas exatas por versão só vêm de agregadores.
- Não achei repositório de decompilação de GH1/GH2/80s/GH3 PS2.

## 2. Como trataram VU0/VU1, GS, IOP/áudio, vblank/frame pacing e loops de espera?

### Takeaway
A documentação pública diz pouco sobre VU1 e idle loops. O que está documentado: renderer Vulkan totalmente novo (não emulação de GS pixel a pixel), áudio com SPU2 baseado em referências do PCSX2/psx-spx, sincronia A/V independente, latências de vídeo e áudio separadas, e vários ajustes de frame pacing (VSync, cap 60, correção de drift de tempo quando o quadro atrasa).

### Cited Findings
- **GS/render**: "Custom Vulkan rendering engine lets you play with the PS2's original look" ou aproximar o visual do 360; qualquer resolução, framerate sem trava, MSAA/TAA/mipmaps; "In some cases assets are converted at run time for inter-engine compatibility" — [README GHClassic](https://raw.githubusercontent.com/noahbaxter/GHClassic/HEAD/README.md)
- v0.5: "Native vulkan graphics renderer, audio and movie playback"; v0.7: "no more shader stutter mid-song"; v0.7.5: "Geometry is now clipped at the camera"; v0.8: Vulkan baixado para **1.0** para GPUs antigas e correção de uma regra Vulkan violada a cada quadro "that most drivers ignored" — [CHANGELOG](https://raw.githubusercontent.com/noahbaxter/GHClassic/HEAD/CHANGELOG.md)
- Issue #9 (07/11/2026): pedido de backend **OpenGL** para GPUs pré-Vulkan (ou seja, ainda não existe) — [issues GHClassic](https://github.com/noahbaxter/GHClassic/issues?q=is%3Aissue)
- **VU0/VU1**: nenhuma menção no README/CHANGELOG do GHClassic; o README do fork diz só que há suporte a macros VU0 e que desempenho de VU e GS é "very bad" (texto herdado do upstream) — [fork ghrecomp](https://github.com/noahbaxter/PS2Recomp/tree/ghrecomp)
- No protótipo ghpc: "The GS presents a real 512x448 frame every frame" mas "The drawing path (VIF1 to VU1 to GIF) delivers nothing into it" — o caminho VU1 não funcionava naquele estágio — [README ghpc](https://raw.githubusercontent.com/noahbaxter/ghpc/HEAD/README.md)
- ghpc consumia um **ELF de debug com símbolos**; GH Classic credita "Project Deluge (debug builds that supplied function names)" — [README ghpc](https://raw.githubusercontent.com/noahbaxter/ghpc/HEAD/README.md); [GitHub GHClassic](https://github.com/noahbaxter/GHClassic/)
- **Streaming de disco** (ghpc): ARK header parseado, `BlockMgr` faz streaming em blocos de 64 KB, verificado em offset de 2,94 GB; serviço fileio (M4) completo — [README ghpc](https://raw.githubusercontent.com/noahbaxter/ghpc/HEAD/README.md)
- **Áudio**: SPU2 com código de referência e coeficientes de reverb do PCSX2 e psx-spx; nomes de biblioteca de som e formato de memory card do ps2sdk/mymc; o fork do PS2Recomp tem "custom audio code"; dependências Linux ALSA/PulseAudio/PipeWire — [GitHub GHClassic](https://github.com/noahbaxter/GHClassic/)
- v0.5: "Separate audio and video latency settings"; v0.7: input lag reduzido em ~40 ms (Windows), 13 ms (Linux), 30 ms (Mac); v0.8.7: "Songs would sometimes freeze momentarily as their audio ended" corrigido; v0.9: speedups com time-stretch Signalsmith (muda velocidade sem mudar tom); v0.9.2: stutter em músicas custom/speedups "especially on slower drives" corrigido — [CHANGELOG](https://raw.githubusercontent.com/noahbaxter/GHClassic/HEAD/CHANGELOG.md)
- **Frame pacing**: v0.5 framerate sem trava "(VSYNC is forced on)"; v0.8 opção de 50 fps (PAL); v0.8.6 cap padrão em 60 "as above 60 can stutter on some setups"; v0.8.7 `vsync = false` opcional e correção "Game timings would drift when frames run late"; v0.9.1 log de "frame times, hitches, audio sync, memory"; patches de "steady frame pacing" de luisfelipe1004 — [CHANGELOG](https://raw.githubusercontent.com/noahbaxter/GHClassic/HEAD/CHANGELOG.md); [README](https://raw.githubusercontent.com/noahbaxter/GHClassic/HEAD/README.md)
- **GH3 Brazucas**: patch `ps2recomp-gh3.patch` mexe em "GS Vulkan/D3D11", "VU1", "IOP" e "áudio" do runtime (sem detalhe); vídeo padrão GPU Vulkan 2x (1280x896), opção CPU Software, `--hd` renderer nativo experimental; config `gh3.toml` + mapa de funções `gh3_ghidra.csv`; bug conhecido "Plateia invisível" — [README GH3Brazuca](https://raw.githubusercontent.com/DevUnusual/GH3Brazuca-recomp/HEAD/README.md)
- Para comparação (Xbox 360, não PS2): reGH2 usa SDL3 para áudio com buffers que crescem sozinhos e `--audio_latency balanced|safe`; lógica travada em 60 fps como no console — [README reGH2](https://raw.githubusercontent.com/jillsandwich1998/reGH2/main/README.md)

### Inferences
- A estrutura `src/` (frame_step, hook.h, addresses.h, guest/host, render, synth) sugere que GH Classic substitui funções do jogo por hooks em endereços fixos e separa "guest" (código recompilado) de "host" (renderer/áudio nativos) — inferência pelos nomes, código não lido.
- "Game timings would drift when frames run late" indica que o relógio do jogo estava preso ao ritmo de quadros/vblank; a correção provavelmente desacoplou tempo de jogo do quadro apresentado — relevante para o R36S, onde quadros atrasam. Inferência.
- Ausência de VU1 na documentação + "renderer nativo" + "assets convertidos em tempo de execução" sugere que o GH Classic contorna o caminho VIF1→VU1→GIF desenhando a partir das estruturas do motor Milo (Harmonix) em vez de interpretar microcódigo. Não confirmado.
- No ghpc o fileio/streaming foi marco próprio (M4) antes do áudio: em rhythm game o streaming do ARK é pré-requisito do áudio.

### Gaps
- Como exatamente VU1 é tratado (interpretado, recompilado, ou substituído por renderer de alto nível) — não documentado publicamente.
- Formato do áudio (VAG/ADPCM ou outro) e se o SPU2 é emulado ou substituído por mixer de alto nível — não documentado.
- Tratamento de idle/busy-wait loops — não documentado.

## 3. Números de desempenho em hardware fraco e cortes/otimizações

### Takeaway
Não existe número medido de nenhum GH de PS2 em ARM handheld (R36S/RK3326, Mali-G31, Android). O único hardware "fraco" com números é o PS4 (Jaguar + GCN): 60 fps no visual PS2 (3,5 ms/quadro de GPU) contra ~40 fps no visual HD (20 ms). O piso de PC citado por terceiros é GTX 1650 + i5-8400.

### Cited Findings
- GHClassic-PS4: "60 frames per second" nas músicas, 4x MSAA e profundidade de campo; o visual HD do 360 custa "20 ms a frame against 3.5 ms in SD", ~40 fps em venues de músicas custom; recomenda `venues/characters/guitars = sd` e `lighting = last_gen` em `settings.ini`; renderer Vulkan via Mesa RADV portado para a GPU do PS4 (Crema); cache `pipelines.bin` — [README GHClassic-PS4](https://raw.githubusercontent.com/metisnc/GHClassic-PS4/HEAD/README.md)
- Piso de hardware do GH Classic segundo guia: GPU classe GTX 1650 e CPU classe i5-8400 (afirmação do guia; não achei na página do projeto) — resultado de busca citando [heldgames](https://heldgames.com/guides/recompiled-games-android)
- GH Classic tem build ARM para Macs Apple Silicon, nenhuma para Android; o guia diz que "the missing Android build is a choice, not an architecture wall" (opinião do guia) — [heldgames Android](https://heldgames.com/guides/recompiled-games-android)
- ghpc compilava em macOS arm64 "with no upstream changes" — [README ghpc](https://raw.githubusercontent.com/noahbaxter/ghpc/HEAD/README.md)
- GH3 Brazucas: alvo 60 FPS; primeiro build compila ~9.500 arquivos; sem benchmark — [README GH3Brazuca](https://raw.githubusercontent.com/DevUnusual/GH3Brazuca-recomp/HEAD/README.md)
- Referência x86 (Xbox 360 GH2, não PS2): Ryzen 5600 + RX 6600 XT, 4K, média 59,4 fps, 9,7 ms de GPU por quadro, ~1 núcleo de CPU — [README reGH2](https://raw.githubusercontent.com/jillsandwich1998/reGH2/main/README.md)
- Outros recomps em ARM handheld (não GH): Super Mario Galaxy tem alvos Linux ARM para H700, **RK3326** e RK3566 ("playable", segundo o dev, segundo o guia); Sunshine ~30 fps em RG35XX-H — [heldgames Android](https://heldgames.com/guides/recompiled-games-android)
- Busca por Guitar Hero/Clone Hero em R36S/RK3326/PortMaster não retornou nada — (busca sem resultado relevante, 03/12/2026)

### Inferences
- O dado do PS4 mostra que o custo de GPU do visual "SD/PS2" é ~6x menor que o HD; para um Mali-G31 só o modo de visual original é plausível. A dependência de Vulkan (sem backend GLES; issue #9 pede OpenGL) é barreira direta para o R36S, cujo driver usual é GLES — inferência.
- Os cortes usados (venues/personagens SD, iluminação "last_gen", cap 60, desligar VSync, cache de pipelines para evitar stutter) são do tipo que o God Hand também pode expor como variáveis.

### Gaps
- Nenhum fps medido em Steam Deck, Android, RK3326 ou qualquer ARM Linux para GH Classic.
- Resolução do PS4 não informada.

## 4. Modelo de distribuição e licença

### Takeaway
Todos os ports PS2 encontrados são GPL-3.0 (herdada do PS2Recomp) e exigem o disco do usuário, mas variam: GH Classic distribui **executável pronto** (releases para Windows/Linux/Mac) que lê o ISO do usuário; GH3 Brazucas é só fonte + scripts que geram o executável no PC do usuário. Um curador (portcove) suspendeu o GH Classic por achar recursos derivados dos discos embutidos no executável.

### Cited Findings
- GH Classic: releases no GitHub; Windows/Linux em pastas portáteis, macOS em imagem de disco com pasta `PUT_DISC_HERE`; aceita `.chd`, `.iso`, `.bin`; imagens conferidas contra hashes do Redump; "This repository does not include any game assets"; também pode ser compilado da fonte com `scripts/play.sh "<ISO>"` — [README GHClassic](https://raw.githubusercontent.com/noahbaxter/GHClassic/HEAD/README.md)
- portcove issue #3000 (aberta 25/10/2026): em 01/12/2026 o mantenedor verificou o ZIP oficial v0.9.2 Windows x64 e relatou que uma revisão independente achou recursos compilados no executável que parecem vir dos discos originais (fontes vetoriais, metadados de músicas, um pôster da demo de GH2); a entrada fica suspensa até um sucessor sem recursos derivados do jogo ou com permissão — [portcove #3000](https://github.com/boburning/portcove/issues/3000)
- ghpc: "Requires a user-supplied disc. No game data or recompiled output is committed"; "GPL, inherited from upstream" — [README ghpc](https://raw.githubusercontent.com/noahbaxter/ghpc/HEAD/README.md)
- GH3 Brazucas: repo só com fonte; o script baixa revisão fixa do ps2recomp, aplica patch, recompila o ELF do ISO do usuário e gera o executável localmente; toolchain portátil ~250 MB; GPLv3 "a mesma do ps2recomp"; sem fins lucrativos — [README GH3Brazuca](https://raw.githubusercontent.com/DevUnusual/GH3Brazuca-recomp/HEAD/README.md)
- GHClassic-PS4: `.pkg` nas releases, sem arquivos do jogo; GPL-3.0 — [README GHClassic-PS4](https://raw.githubusercontent.com/metisnc/GHClassic-PS4/HEAD/README.md)
- reGH2 (360): AppImage com compilador embutido que compila o jogo na máquina do usuário; checa SHA-1 do `default.xex` e recusa outras versões sem `--force`; MIT — [README reGH2](https://raw.githubusercontent.com/jillsandwich1998/reGH2/main/README.md)
- God Hand: Rearmed: releases no GitHub, exige SLUS-21503 do usuário, GPL-3.0 — [README God Hand Rearmed](https://raw.githubusercontent.com/God-Hand-Rearmed/God-Hand-Rearmed/HEAD/README.md)

### Inferences
- O modelo GH3 Brazucas/reGH2 (builder local + verificação de hash) corresponde ao "modelo A′" do projeto God Hand; o caso portcove mostra o risco prático do "modelo B" (executável pronto) mesmo sem ISO incluso.

### Gaps
- Não verifiquei se o GH Classic confere SHA-256 ou só Redump (CRC/MD5/SHA-1); o README não detalha.

## 5. O autor do PS2Recomp ou a comunidade usou Guitar Hero como caso de teste?

### Takeaway
Não achei evidência de que ran-j (autor do PS2Recomp) tenha usado Guitar Hero como caso de teste. O uso de GH é da comunidade: noahbaxter (fork `ghrecomp`, GH Classic) e DevUnusual (GH3 Brazucas).

### Cited Findings
- Buscas por "PS2Recomp Guitar Hero" não ligaram o upstream a GH; os projetos GH usam fork/patch próprios — [GitHub GHClassic](https://github.com/noahbaxter/GHClassic/); [README GH3Brazuca](https://raw.githubusercontent.com/DevUnusual/GH3Brazuca-recomp/HEAD/README.md)
- Relato do noahbaxter no ghpc (fase de teste): "Rebuilt from clean source, the game dies earlier at `Debug::Fail msg="Data ("`"; diagnósticos atrás da opção CMake `PS2X_GHPC_DIAG` (desligada por padrão); "Retargeting the retail executable is an open question" (dependia do ELF de debug) — [README ghpc](https://raw.githubusercontent.com/noahbaxter/ghpc/HEAD/README.md)

### Inferences
- A trajetória ghpc → GH Classic (ELF de debug com símbolos → marcos M0–M5 → runtime/renderer próprios) é um roteiro reaproveitável: símbolos primeiro, depois fileio/streaming, depois render.

### Gaps
- Não li issues/discussões do upstream ran-j/PS2Recomp em busca de menções a GH; Reddit/YouTube não foram consultados por limite de chamadas.
