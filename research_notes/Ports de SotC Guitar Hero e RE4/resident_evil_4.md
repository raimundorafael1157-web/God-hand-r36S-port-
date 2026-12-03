# Resident Evil 4 (2005): ports nativos, recompilados e decompilados, e o que serve para o God Hand no R36S

Pesquisa feita em 03/12/2026. Rótulos: **terceiros** = afirmação com fonte (URL); **hipótese** = inferência minha, sem verificação.
Achado lateral importante: já existem, em 2026, **três projetos públicos do próprio God Hand** (decomp, recomp e um port "Rearmed") que reaproveitam a mesma pilha que este projeto usa (PS2Recomp + VU1 recompilado + ponte PCSX2). Estão listados na pergunta 4.

## 1. Quais projetos de RE4 existem e de que tipo são?

### Takeaway
Não achei recompilação estática dedicada ao RE4 de PS2. O RE4 de PS2 só aparece como jogo testado num recompilador genérico (ps2-native-recomp, out/2026). Existe uma **decompilação byte-idêntica completa do RE4 de GameCube** (build de debug de nov/2004). No PC o trabalho da comunidade é o re4_tweaks (DLL que corrige o port UHD da Steam). Não achei port de RE4 para R36S, RK3326 ou PortMaster.

### Cited Findings
- **ps2-native-recomp** (exoteric33): ferramenta genérica que transforma o disco PS2 do usuário em programa nativo Windows/Linux por recompilação estática. Lista o **Resident Evil 4 como "plays well, not played through yet"**. O autor testou menus, abertura e Leon na floresta. Repositório público desde **28/10/2026**, medidas de desempenho de nov/2026. Licença MIT. O README diz que boa parte do código foi escrita com assistente de IA. — [README ps2-native-recomp](https://raw.githubusercontent.com/exoteric33/ps2-native-recomp/main/README.md)
- O mesmo README é inconsistente na contagem de jogos (fala em 55 testados num ponto e lista 61 em outro). — [README ps2-native-recomp](https://raw.githubusercontent.com/exoteric33/ps2-native-recomp/main/README.md)
- **PS2Recomp** (ran-j) é o recompilador estático experimental que transforma ELF de PS2 em C++. A imprensa de jan/2026 o descreve como imaturo e "não um jeito prático de jogar" naquele estágio. — [GIGAZINE](https://www.gigazine.net/gsc_news/en/20260130-ps2recomp); [Time Extension](https://www.timeextension.com/news/2026/01/native-pc-ports-of-ps2-games-could-be-on-the-way-thanks-to-new-recompilation-experiment); [Android Authority](https://www.androidauthority.com/ps2recomp-3635482/)
- **adonis-singh/re4**: decompilação **byte-idêntica** do RE4 de GameCube, build de debug **G4BE08** ("Nov 25 2004", protótipo em 2 discos). Gera `main.dol` mais **114 overlays REL**, conferidos contra `build.sha1`. Reporta 100% casado e linkado, cerca de 570 mil linhas de C/C++ em `src/` e 44 mil de headers. Ainda restam 526 marcadores `// COMPILER-DIFF:` e 231 instruções de assembly no código do jogo. — [README re4](https://raw.githubusercontent.com/adonis-singh/re4/HEAD/README.md)
- Compiladores usados na decomp do GC: código do jogo em **SN Systems ProDG 3.9.3 / GCC 2.95.3 "SN BUILD v1.79"** (recompilado do fonte GPL da SN). Middleware CRI em Metrowerks CodeWarrior 2.4.7. SDK Nintendo em CodeWarrior GC/1.2.5n. Ferramentas: decomp-toolkit (dtk), objdiff, wibo, ninja. Scripts próprios: `bytecmp.py`, `fdiff.py`, `asmcheck.py`, `ps2sym.py`, `motion_export.py`. — [README re4](https://raw.githubusercontent.com/adonis-singh/re4/HEAD/README.md)
- Nomes de funções vêm do `Bio4.sym` do build de debug. Nomes de structs e campos vêm sobretudo da **informação de debug do build de debug de PS2**, casada com o layout do GC pelo `ps2sym.py`. — [README re4](https://raw.githubusercontent.com/adonis-singh/re4/HEAD/README.md)
- Resumos na imprensa citam cerca de 550 mil linhas e **15.641 funções**. As datas variam entre essas matérias. — [zeli.app](https://zeli.app/story/49778022)
- O README da decomp do GC não menciona nenhum plano de port para PC ou outra plataforma. — [README re4](https://raw.githubusercontent.com/adonis-singh/re4/HEAD/README.md)
- **re4_tweaks** (nipkownix, com contribuições de emoose e pas-de-2): DLL wrapper de correções e ajustes para o RE4 UHD da Steam. — [re4_tweaks](https://github.com/emoose/re4_tweaks); [site](https://nipkownix.github.io/re4_tweaks)
- **re4-research** (emoose): banco IDA do RE4 UHD (Steam) 1.1.0 e headers C++ com muitas structs e classes do UHD. — [re4-research](https://github.com/emoose/re4-research)
- Mod de emoose no Nexus que libera 120, 144 ou mais FPS no UHD, com correções "reescritas em 2026". Não achei o repositório de código desse mod. — [Nexus mods/709](https://www.nexusmods.com/residentevil4/mods/709)
- Busca por RE4 em PortMaster, R36S ou RK3326 não retornou nenhum port. Os ports 3D comparáveis no R36S rodam por outras vias, por exemplo Dead Cells a cerca de 25 fps. — [Gardiner Bryant](https://gardinerbryant.com/the-anatomy-of-an-impossible-port/); [PortMaster guide](https://retrogamecorps.com/2024/07/12/portmaster-starter-guide/)
- Projeto irmão da mesma editora: **reo**, recompilação estática do **Resident Evil Outbreak** (SLUS-20765) sobre o PS2Recomp. Gera nativo para Windows x64 e está em estágio alfa (build de 19/10/2026). Detalhes técnicos na pergunta 2. — [README reo](https://raw.githubusercontent.com/sp00nznet/reo/HEAD/README.md)

### Inferences
- (hipótese) Para o RE4 de PS2 não há um "port RE4" específico a estudar. O que interessa é o ps2-native-recomp como recompilador genérico, e o reo como caso Capcom/PS2 com a mesma toolchain SN/ProDG.
- (hipótese) A decomp do GC mostra que jogos Capcom dessa época foram compilados com SN ProDG GCC 2.95/2.96. É a mesma família de compilador que a god-hand-decomp usa (ee-gcc 2.96 + SN ee-ld). Isso favorece padrões de código previsíveis para recompilação: prólogos, jump tables, overlays SNR2.

### Gaps
- Não achei fonte primária que acessei sobre a história do port PC do RE4 (2007, e o UHD de 2014). Não registrei estúdio nem detalhes técnicos dele.
- Não sei se existe repositório público de recompilação do RE4 de PS2 fora do ps2-native-recomp.
- Não verifiquei a contagem de funções do RE4 PS2.

## 2. Como trataram VU0/VU1, GS (GLES/Vulkan), IOP/áudio, timing/vblank e laços ociosos?

### Takeaway
O ps2-native-recomp, que roda o RE4 de PS2, é a fonte mais detalhada:
- VU1 é capturado e traduzido para C++ SIMD, achado por impressão digital do código, com interpretador e troca em segundo plano;
- o GS é um rasterizador inteiro em compute shader, por tiles de 8×8, sobre wgpu;
- o IOP roda num interpretador a 1/8 do clock;
- o tempo segue um relógio único com fila de eventos, 1 ciclo por instrução, e até 2 quadros de antecipação.

O reo (RE Outbreak) usa o interpretador de IOP do PS2Recomp, que roda os drivers da própria Capcom e a CRI ADX, mas ainda está sem SPU2.

### Cited Findings
**ps2-native-recomp (genérico, roda RE4 e God Hand)** — todas as afirmações abaixo vêm de [README ps2-native-recomp](https://raw.githubusercontent.com/exoteric33/ps2-native-recomp/main/README.md):
- **VU1:** o jogo envia programas de VU1 durante a execução. Nas rodadas de teste cada programa enviado é gravado e traduzido para C++ com SIMD do PC. Ao jogar, o programa é reconhecido por uma **impressão digital (fingerprint) do código**. Se é conhecido, roda compilado. Se é desconhecido, roda no interpretador enquanto uma versão compilada é gerada **em segundo plano** e trocada depois.
- **VU0:** traduzido antecipadamente quando conhecido, senão interpretado.
- **GS:** os 4 MiB de memória do GS são um único buffer na GPU, no layout do console. Formas são agrupadas em lote. A tela é dividida em **tiles de 8×8**, cada um com uma lista ordenada das formas que o tocam. **Uma thread por pixel** executa textura, testes de alfa e profundidade, blend e escrita.
- **Saída do GS:** um compute shader imita o circuito de vídeo (CRTC) e depois a imagem é escalada para a janela. A API é wgpu-native (D3D12, Vulkan ou Metal).
- **GS por triângulos de hardware:** há um caminho experimental (`PS2_GPU_HW=1`), **desligado por padrão porque é mais lento e pode esgotar memória**.
- **IOP:** roda a **1/8 do clock principal**. Os drivers de IOP do próprio jogo rodam num interpretador, falando com hardware reconstruído. Leitura de disco e carga de módulos são respondidas diretamente.
- **SPU2:** 2 cores × 24 vozes, saída a 48 kHz, com esticamento de tempo sem mudar o tom quando o jogo fica lento (até 1/5 da velocidade). O decodificador MPEG-2 (IPU) foi reconstruído.
- **Timing:** um relógio único de **294,912 MHz** com fila de eventos. Cada instrução conta 1 ciclo, sem cache nem latência de memória. DMA, programas VU e desenho **não consomem tempo de jogo**.
- **Threads e ritmo:** 3 threads (emulação, VU1, janela/entrada). O jogo pode ficar até **2 quadros à frente** do desenho. O ritmo do áudio segura o jogo quando há mais de cerca de 80 ms na fila.

**reo (Resident Evil Outbreak, PS2Recomp)** — [README reo](https://raw.githubusercontent.com/sp00nznet/reo/HEAD/README.md):
- Recompila cerca de 3.700 funções do ELF e os 9 overlays, despachados conforme o overlay residente.
- Os módulos de IOP do jogo (CRI ADX/DTX, driver de som da Capcom, USB, pad, memcard) rodam no **interpretador de IOP do PS2Recomp**. Threads do kernel, semáforos, interrupções, SIF RPC, heap do IOP e LOADFILE funcionam. O servidor de arquivos CRI (ADXF) também funciona.
- O 3D do jogo é desenhado por VU1+GS. O fundo da tela título está ausente. As FMV usam o decodificador do Play!, com blocos verdes nos quadros com compensação de movimento.
- **SPU2 não implementado, então não há som.**
- Desempenho: o gameplay roda cerca de **35× mais lento que o tempo real** (27 s de jogo levaram cerca de 16 min). Chegar ao primeiro cenário leva cerca de 2,5 min de tempo do host.

**God Hand Recompiled e God Hand: Rearmed (o mesmo jogo do nosso projeto):**
- O ELF principal é recompilado com PS2Recomp. Os **81 overlays** são realocados e recompilados por `tools/snr2`, e `src/godhand` instala o overlay certo quando o jogo o carrega. — [README godhand-recomp](https://raw.githubusercontent.com/LasVola/godhand-recomp/HEAD/README.md)
- **VU1 capturado com `PS2X_VU1_CAPTURE=<pasta>`.** Os programas faltantes vão para `logs\vu1_missing\`, a ferramenta `vu1_recomp` gera `generated\vu1` e depois se recompila. O compilador de VU1 vem do port de **Urban Reign (thiagordsfx)**. — [README godhand-recomp](https://raw.githubusercontent.com/LasVola/godhand-recomp/HEAD/README.md)
- **GS:** o código gráfico do PCSX2 fica em `thirdparty/`, ligado pela camada gráfica do port de Urban Reign. Os shaders são preparados no primeiro início, com tela preta de alguns minutos, e efeitos novos causam uma pausa só na primeira vez. — [README godhand-recomp](https://raw.githubusercontent.com/LasVola/godhand-recomp/HEAD/README.md)
- O God Hand Recompiled não descreve como trata timing nem laços ociosos. — [README godhand-recomp](https://raw.githubusercontent.com/LasVola/godhand-recomp/HEAD/README.md)
- **Rearmed:**
  - renderer do PCSX2 em Vulkan (padrão) ou D3D11 (reserva), com resolução interna de 1× (512×448) a 8×;
  - usa a aritmética float exata do EE do projeto **GT3 Revisited** (somador, multiplicador, divisor);
  - o decodificador de vídeo vem da recompilação do Ace Combat 5 (Apache-2.0);
  - o código de registradores como variáveis locais e as "lean guest calls" vêm do **gow-native-pc** (GPL-3.0), com origem no port de Killzone;
  - o runtime é um fork do **sotc-port (LightVelox)**.
  
  — [README God-Hand-Rearmed](https://raw.githubusercontent.com/God-Hand-Rearmed/God-Hand-Rearmed/HEAD/README.md)

### Inferences
- (hipótese) A técnica do ps2-native-recomp (fingerprint de microprograma VU1, interpretador de reserva e compilação em segundo plano) é a mesma ideia do nosso `PS2X_VU1_CAPTURE`/`vu1_recomp`. No R36S não há folga para compilar em segundo plano, então captura prévia mais AOT continua sendo o caminho.
- (hipótese) O GS em compute shader por tiles depende de compute e storage buffers. O Mali-G31 tem GLES 3.2, mas um rasterizador de 1 thread por pixel em compute tende a ser caro nessa GPU. Isso bate com a decisão do nosso R2 de ir para o GS tradicional (vertex/fragment).
- (hipótese) "DMA, VU e desenho não consomem tempo de jogo" e "1 ciclo por instrução" são simplificações que os projetos aceitam. Elas mudam o ritmo relativo ao PS2 real. Vale medir se o God Hand depende disso, por exemplo em laços de espera de vblank.

### Gaps
- Nenhuma fonte descreve como os projetos de God Hand detectam e cortam laços ociosos (idle loops / WaitVSync).
- Não há detalhe público sobre a SPU2 usada pelo God Hand Recompiled ("reimplementado em `runtime/`", sem mais).

## 3. Desempenho medido em hardware fraco (fps, aparelho, resolução) e cortes feitos

### Takeaway
Não há nenhum número de RE4, nem de God Hand recompilado, em ARM fraco (R36S, RK3326, Mali-G31). Os números disponíveis são de PC x86, e num notebook com GPU integrada o PCSX2 foi **mais rápido** que a recompilação genérica. Não achei dados de RE4 via NetherSX2 ou Dolphin em RK3326 ou RK3566.

### Cited Findings
- ps2-native-recomp: num **Intel Core 5 120U com GPU integrada, o PCSX2 foi mais rápido em todas as cenas medidas**. Outros números do mesmo README:
  - Tekken 4 a 60 fps numa RX 6800 XT;
  - Digimon World Data Squad a cerca de 80% da velocidade num **Intel N100**;
  - Red Faction a cerca de 30 fps;
  - Steambot Chronicles a cerca de 60 fps em 2× e 20–30 fps em 3×;
  - intro do Torrente 3 a 2–5 fps;
  - 54 de 55 ps2autotests batem com o console.
  
  Steam Deck e outros portáteis são citados como não testados. Fora o Apple Silicon, não há menção a ARM. — [README ps2-native-recomp](https://raw.githubusercontent.com/exoteric33/ps2-native-recomp/main/README.md)
- God Hand Recompiled: **60 FPS em 3× (1536×1344, 4:3) numa GPU moderna**. Somente Windows 10/11. — [README godhand-recomp](https://raw.githubusercontent.com/LasVola/godhand-recomp/HEAD/README.md)
- God Hand: Rearmed: segundo a matéria, **60 FPS o tempo todo no Steam Deck, consumindo menos de 12 W** (matéria de 26/11/2026). O README não traz benchmark. — [SteamDeckHQ](https://steamdeckhq.com/?p=60681); [README Rearmed](https://raw.githubusercontent.com/God-Hand-Rearmed/God-Hand-Rearmed/HEAD/README.md)
- reo (RE Outbreak): cerca de 35× mais lento que o tempo real no gameplay (PC). — [README reo](https://raw.githubusercontent.com/sp00nznet/reo/HEAD/README.md)
- Dolphin no Android com RE4 (GC): só relatos antigos (2017–2018), como "4 a 30 fps" numa build antiga e regressões de tela cinza a partir da build 5.0-1653. — [Dolphin bug #10049](https://bugs.dolphin-emu.org/issues/10049); [fórum Dolphin](https://forums.dolphin-emu.org/Thread-resident-evil-4-edition-and-gc-re4-picture-problem?page=1)
- NetherSX2/AetherSX2: só dados genéricos para Snapdragon, por exemplo MGS3 a 30 fps num Snapdragon 860. Não há dados de RE4. — [Notebookcheck](https://www.notebookcheck.net/The-AetherSX2-PlayStation-2-emulator-for-Android-has-no-trouble-running-Metal-Gear-Solid-3-at-30-FPS-on-the-Snapdragon-860-equipped-POCO-X3-Pro.596358.0.html)
- Restrições conhecidas de ports no R36S: alguns exigem OpenGL (CFW mainline), outros não rodam no ArkOS por glibc antiga. — [RHH-Ports](https://1clonegithubbyxjn.1934672944.workers.dev/JeodC/RHH-Ports); [GoldenEye no R36S](https://retrohandhelds.gg/how-to-play-goldeneye-007-natively-on-your-r36s/)
- O Rearmed exige glibc 2.31+ e driver Vulkan no Linux. Android e Mac aparecem como "Coming Soon", e ARM não é citado. — [README Rearmed](https://raw.githubusercontent.com/God-Hand-Rearmed/God-Hand-Rearmed/HEAD/README.md)

### Inferences
- (hipótese) Nenhum projeto público tem o God Hand ou o RE4 recompilado rodando em Cortex-A35/Mali-G31. Nosso projeto parece ser o único a mirar essa classe de hardware. Não há números externos para comparar com os nossos.
- (hipótese) O renderer PCSX2 dos ports de God Hand exige Vulkan ou D3D11, que o Mali-G31 no R36S não oferece de forma útil (no ArkOS o padrão é GLES). Reusar a ponte PCSX2 deles no R36S exigiria o backend GL/GLES do PCSX2 ou o nosso.

### Gaps
- Nenhum número de fps ou ms/quadro de RE4 nem de God Hand em RK3326, RK3566 ou Android de baixo custo.
- Os 60 fps do Steam Deck são da matéria, sem método nem cena.

## 4. Relação de engine entre RE4 (PS2) e God Hand, e o que a comunidade sabe do God Hand

### Takeaway
Não há confirmação pública de que o God Hand use o engine do RE4. A ligação documentada é de equipe (Mikami e ex-equipe do RE4/Clover) e de controles parecidos. Há porém uma pista técnica forte: o mesmo formato de overlay **SNR2 (ProDG)** aparece no RE4 PS2 e no God Hand. Para o God Hand já existem:
- uma **decompilação** (LucasPicoli/god-hand-decomp, com mapa de símbolos via Ghidra);
- uma **recompilação PS2Recomp** (LasVola/godhand-recomp), jogada até o estágio 3;
- um port **"God Hand: Rearmed"** (beta, 60 FPS, widescreen, Linux e Steam Deck).

### Cited Findings
- God Hand foi desenvolvido "pela equipe responsável pelo Resident Evil 4", supervisionado por Mikami na Clover Studio. — [Wikipedia God Hand](https://en.wikipedia.org/wiki/God_Hand)
- Um reviewer do Giant Bomb diz que a câmera e os controles básicos são idênticos aos do RE4. É observação de jogo, não prova de código compartilhado. — [Giant Bomb blog](https://www.giantbomb.com/profile/icemael/blog/god-hand-review/78538/)
- **Símbolos do RE4 PS2** — [re4-research issue #14](https://github.com/emoose/re4-research/issues/14) (emoose, aberta em 15/07/2022):
  - o retail traz símbolos numa seção ELF `.sndata`, muito incompletos (imports e exports, alguns protótipos);
  - os overlays usam o formato **ProDG "SNR2"**;
  - o build de debug PS2 de **27/08/2005**, liberado publicamente em out/2023, tem stabs `.mdebug` com muitas funções e structs, convertíveis com `stab_debuginfo_utils` (uyjulian) e depois objdump;
  - há indício de outro protótipo PS2 de junho/2005.
- A mesma issue liga o engine do RE4 ao **P.N.03** (GC, 2003, "o jogo mais antigo conhecido com este engine") e a uma versão antiga do engine no protótipo PS2 de **Viewtiful Joe 2** (também com `.mdebug`). Diz que pedaços pequenos do engine do RE4 teriam ido para o MT Framework. **God Hand não é citado.** — [re4-research issue #14](https://github.com/emoose/re4-research/issues/14)
- **god-hand-decomp** (LucasPicoli) — [README god-hand-decomp](https://raw.githubusercontent.com/LucasPicoli/god-hand-decomp/HEAD/README.md):
  - alvo: NTSC-U SLUS-21503, ELF `SLUS_215.03`, com meta byte-a-byte;
  - toolchain: splat, **ee-gcc 2.96 + SN ee-ld + dvp-as**, objdiff, asm-differ, decomp-permuter, m2c;
  - `config/symbol_addrs.txt` foi "semeado a partir do Ghidra", e há também `reloc_addrs.txt`;
  - `.text` do ELF com 2,84 MB; **81 overlays `.rel`**, dos quais só o `r207.rel` está reconstruído;
  - cita a **recvx-decomp** (RE Code Veronica X, PS2) como modelo da mesma época e editora;
  - licença MIT para o código próprio.
- **godhand-recomp** (LasVola), "God Hand Recompiled" — [README godhand-recomp](https://raw.githubusercontent.com/LasVola/godhand-recomp/HEAD/README.md):
  - PS2Recomp, com nomes e limites de funções vindos da god-hand-decomp;
  - jogado do início ao estágio 3, com os chefes Gorilla Mask e Mad Midget Five;
  - funcionam combate, God Reel, salvar, cassino e canhão;
  - travamentos de leitura de disco e de efeitos de cutscene corrigidos;
  - status de **20/10/2026**.
- **God Hand: Rearmed** — [README Rearmed](https://raw.githubusercontent.com/God-Hand-Rearmed/God-Hand-Rearmed/HEAD/README.md); [SteamDeckHQ](https://steamdeckhq.com/?p=60681):
  - derivado do godhand-recomp;
  - presets Classic, Remastered, Rearmed e Sleazy;
  - "True 60FPS" na lógica do jogo, com origem nos patches PCSX2 da comunidade para SLUS-21503;
  - aspectos 4:3 a 32:9, com comportamento dos inimigos ajustado para telas largas;
  - FOV e câmera configuráveis;
  - conhecimento de formatos e motion vindo de **anasrar/chihuahua** e **God-Hand-Tools**;
  - autor "K", com assistência do Claude.
- ps2-native-recomp: o **God Hand** aparece como "plays well, not played through yet". Um testador do Reddit (theraineydaze) chegou ao hub do cassino sem problemas. — [README ps2-native-recomp](https://raw.githubusercontent.com/exoteric33/ps2-native-recomp/main/README.md)
- **PCSX2** — [PCSX2 wiki (via busca)](https://wiki.pcsx2.net/God_Hand); [libretro](https://libretro.com/?p=49740):
  - CRC NTSC-U do God Hand: **6FB69282**;
  - a wiki diz que a varredura progressiva exige patch e recomenda "Merge Sprite" (HW hacks) contra imagem borrada;
  - o core PCSX2 do libretro traz patch de 60 fps embutido para o God Hand.
  
  A página da wiki deu 403 na leitura direta. Esses dados vêm do trecho exibido pela busca.
- Uma lista de códigos (abr/2025) traz uma linha de 60 FPS para o SLUS-21503 (`patch=1,EE,00747A09,extended,00000001`, CRC 6FB69282). **Não verifiquei essa linha** contra fonte oficial do PCSX2. — [supercheats / busca](https://www.supercheats.com/playstation2/godhandcodes.htm); [fórum PCSX2 60 fps codes](https://forums.pcsx2.net/Thread-60-fps-codes?page=170)

### Inferences
- (hipótese) O God Hand usa overlays `.rel` relocados pelo `tools/snr2` do godhand-recomp, e o RE4 PS2 usa overlays SNR2 do ProDG. Isso indica a **mesma toolchain SN ProDG**. **Não prova engine compartilhado.** Os stabs `.mdebug` do build de debug do RE4 PS2 podem ajudar a reconhecer bibliotecas comuns (libs da SN, CRI, possíveis utilitários Capcom), mas só depois de comparar assinaturas de funções.
- (hipótese, útil para nós) O `symbol_addrs.txt` da god-hand-decomp e o `tools/snr2` do godhand-recomp fazem exatamente o que nosso pipeline precisa: limites de funções e relocação dos 81 overlays. Antes de copiar qualquer coisa, conferir licenças: MIT na decomp e GPL-3.0 na recomp.

### Gaps
- Nenhuma entrevista ou análise técnica que diga qual engine o God Hand usa.
- Não confirmei se o retail do God Hand tem `.sndata` ou `.mdebug` (a god-hand-decomp semeou nomes pelo Ghidra, o que sugere que não, mas isso é hipótese).
- Não tenho os valores de progresso (% casado) da god-hand-decomp: os badges não vieram no texto.

## 5. Modelo de distribuição e licenças

### Takeaway
Todos os projetos sérios seguem "**traga seu próprio disco**": o repositório não tem dados nem código gerado, e o ISO do usuário é verificado por hash. O código é GPL-3.0 quando liga ao runtime do PS2Recomp, e MIT ou CC0 nas ferramentas e decomps. A exceção é que o Rearmed e o godhand-recomp publicam executáveis prontos (AppImage, zip, Flatpak) que leem o ISO do usuário.

### Cited Findings
- **reo:** o gerado vai para pastas no `.gitignore`, "Generated source is not distributed", e o build é local. GPL-3.0 porque liga o runtime GPL-3.0 do PS2Recomp. — [README reo](https://raw.githubusercontent.com/sp00nznet/reo/HEAD/README.md)
- **godhand-recomp:** GPL-3.0, sem dados do jogo. Exige o ISO SLUS-21503 do usuário, conferido contra `DISC_HASHES.md`, e recusa outras versões. Só Windows, com build local (VS2022 + Python). — [README godhand-recomp](https://raw.githubusercontent.com/LasVola/godhand-recomp/HEAD/README.md)
- **Rearmed:** GPL-3.0. As releases no GitHub trazem zip para Windows e AppImage, tar.gz e Flatpak para Linux. O launcher confere o disco (.iso ou .chd) por hash (`DISC_HASHES.md`). O exe de Windows não é assinado. — [README Rearmed](https://raw.githubusercontent.com/God-Hand-Rearmed/God-Hand-Rearmed/HEAD/README.md); [SteamDeckHQ](https://steamdeckhq.com/?p=60681)
- **ps2-native-recomp:** MIT. Não traz código nem dados do jogo. O app baixa as ferramentas de build (cerca de 312 MB), wgpu-native e SDL2, e baixa patches do PCSX2 sob demanda. — [README ps2-native-recomp](https://raw.githubusercontent.com/exoteric33/ps2-native-recomp/main/README.md)
- **re4 (decomp GC):** o fonte reconstruído pertence a Capcom, Nintendo e CRI e é publicado "só para pesquisa e preservação". Scripts e ferramentas são CC0. Não há assets. — [README re4](https://raw.githubusercontent.com/adonis-singh/re4/HEAD/README.md)
- **god-hand-decomp:** MIT para o código próprio. Algumas unidades transcritas de bibliotecas mantêm a licença original (newlib, fdlibm, libio do gcc 2.95 com exceção de linkagem). — [README god-hand-decomp](https://raw.githubusercontent.com/LucasPicoli/god-hand-decomp/HEAD/README.md)

### Inferences
- (hipótese) O modelo A′ do nosso CLAUDE.md (só fonte, instalador que gera e compila a partir do ISO com checagem SHA-256) é o mais conservador do grupo. Equivale ao do reo e do godhand-recomp. O Rearmed se aproxima do nosso "modelo B" (executável pronto com código recompilado), que as nossas regras **não** permitem sem as condições (a)–(f).
- (hipótese) O `DISC_HASHES.md` dos ports de God Hand pode servir de conferência cruzada do nosso SHA-256 (`268b8e28…0a7c`). Não verifiquei se o valor é o mesmo.
