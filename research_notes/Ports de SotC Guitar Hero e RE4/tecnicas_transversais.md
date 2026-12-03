# Técnicas transversais de recompilação/port de PS2 para ARM fraco (R36S/RK3326)

Pesquisa feita em 03/12/2026. Contexto: port de God Hand com PS2Recomp a ~2,3 fields/s no aparelho; VU1 em CPU ~109 ms/field, thread do GS ~213 ms/field, EE + dispatch ~33 ms/field (números do projeto, não desta pesquisa).

Rótulos: tudo em "Cited Findings" tem fonte (URL). Tudo em "Inferences" é **hipótese/inferência** minha. Números só aparecem quando a fonte os traz. Cuidado: vários READMEs citados são de projetos de terceiros que mudam rápido. As datas indicadas são as que o próprio README traz.

## 1. VU1: como os projetos evitam interpretar VU1 na CPU

### Takeaway
Os ports de 2026 seguem três caminhos, quase sempre juntos: (a) **captura** dos microprogramas VU1 em tempo de execução + **compilação AOT para C++** (com o interpretador como fallback e verificador em lockstep); (b) **substituir o programa de malha do jogo por C++ nativo** (HLE: transformação, iluminação, clip); (c) **pular o GS emulado** e desenhar com um renderizador nativo que lê os dados de modelo do jogo, ou fazer a transformação no vertex shader. Nenhuma fonte traz um ganho medido isolado de "VU1 recompilado vs interpretado" em ms.

### Cited Findings
- **PS2Recomp (upstream, ran-j):** o README diz que a tradução é literal, "each MIPS instruction mapping to a C++ operation", que o runtime tem só "Basic GS/VU/file/system stubs", e lista como limitação "Performance is very bad for VU and GS". Plataforma testada principalmente com MSVC; usa "SSE4/AVX host support for some vector paths". — [PS2Recomp README](https://raw.githubusercontent.com/ran-j/PS2Recomp/main/README.md)
- Matéria da Gigazine (30/01/2026): suporte a microcódigo VU1 limitado no PS2Recomp. — [Gigazine](https://www.gigazine.net/gsc_news/en/20260130-ps2recomp)
- Existe um PR rascunho no upstream corrigindo flags do interpretador VU1 (o pipeline FMAC superior não escrevia o registrador MAC). Status pode ter mudado. — [PS2Recomp PR #189](https://github.com/ran-j/PS2Recomp/pull/189)
- **Celosia (Shadow of the Colossus, Mac + PS Vita):** uma execução roteirizada grava toda imagem de microcódigo VU1 que o jogo envia; cada imagem é compilada para C++ (`./celosia vu1`); imagens novas vistas durante o jogo são salvas automaticamente e compiladas na próxima rodada. `PS2X_VU1_NOREC=1` volta ao interpretador; `PS2X_VU1_REC_VERIFY=1` compara recompilado x interpretador. VIF1, VU1 e GIF rodam na própria thread por padrão (`PS2X_MTVU=0` move para a thread do jogo; `PS2X_GIF_THREAD=0` move o GIF para a thread do VU1). — [celosia README](https://raw.githubusercontent.com/henrykun55/celosia/main/README.md)
- **Celosia, ponto principal:** o jogo é desenhado por um **renderizador nativo que lê diretamente os dados de modelo do jogo, não emulando o GS** (Metal no Mac, OpenGL ES no Vita). O GS emulado continua como referência (`SOTC_NATIVE=0`; `SOTC_NATIVE=2` desenha os dois por quadro; F9 alterna). — [celosia README](https://raw.githubusercontent.com/henrykun55/celosia/main/README.md)
- **Celosia, quanto de código virou nativo:** rodada 35 (30/10/2026): 5,4% das funções MIPS (450 de 9.024) e 48% das chamadas; perfil da thread do jogo no Vita: 43% nativo, 39% MIPS recompilado, 18% runtime. Medição D11 (16/11/2026): 83,5% nativo, 4,0% MIPS recompilado, 12,5% runtime; 59,36% do código nativo e 97,2% das chamadas nativas. — [celosia README](https://raw.githubusercontent.com/henrykun55/celosia/main/README.md)
- **Celosia, velocidade:** Mac M4 Pro 60 fps a 1536×1344; Vita (medido no emulador Vita3K, intro) 18–25 fps. — [celosia README](https://raw.githubusercontent.com/henrykun55/celosia/main/README.md)
- **gitaroo-man-native:** o renderizador de malha do VU1 (entrada 0x1B68: "transform, lighting, clip test") é **C++ nativo**; o resto do microprograma é compilado para C++ por `tools/vu1lift`, que segue a abordagem `vurecomp` do recompilador de Ace Combat 5, adaptada com um "census" em tempo de execução e capturas do PCSX2. Ambos "verified bit-for-bit against the interpreter over 10M+ runs"; nas fases 2–10 com verificadores ligados, VU1 "bit-exact" (70–110M execuções cada). — [gitaroo-man-native README](https://raw.githubusercontent.com/erinxocon/gitaroo-man-native/HEAD/README.md)
- **gitaroo-man-native, VU1 na GPU:** `PS2X_VU1_GPU=1` (opcional) transforma e ilumina os lotes do VU1 **no vertex shader OpenGL** em vez de desenhar os pacotes; `PS2X_VU1_GPU_VERIFY=1` confere cada vértice transformado na GPU contra o pacote produzido pelo código VU. `PS2X_VU1_NATIVE=0` volta a rodar 0x1B68 como microcódigo recompilado; `PS2X_VU1_VERIFY=1` roda interpretador e recompilado/nativo em lockstep. `PS2X_VU1_CENSUS=<dir>` grava programas, entradas e alvos de salto num `manifest.json` no formato do AC5. Desempenho: tutorial e fase 1 a "locked 60 fps" (PC Linux; único sistema testado). — [gitaroo-man-native README](https://raw.githubusercontent.com/erinxocon/gitaroo-man-native/HEAD/README.md)
- O recompilador de Ace Combat 5 citado como origem do `vurecomp` está em github.com/sal063/Ace-Combat-5-Static-recompilation (não consegui ler o conteúdo; não verificado). — citado no [gitaroo-man-native README](https://raw.githubusercontent.com/erinxocon/gitaroo-man-native/HEAD/README.md)
- **berserk-recomp:** alguns microprogramas VU1 são **montados em tempo de execução a partir de dados**, então só aparecem observando o jogo; sem captura rodam no interpretador ("correct, but slower"). Captura com `GAME_VU1_CAPTURE=port/vu1.cap`, acumulando entre sessões; VU0 igual (`GAME_VU0_CAPTURE`). Há um backend opcional que emite x86-64 direto. Testado só em Linux. — [berserk-recomp README](https://raw.githubusercontent.com/plaught-armor/berserk-recomp/HEAD/README.md)
- **ps2-native-recomp (público em 28/10/2026):** grava todo programa VU1 em execuções de teste e traduz para C++ com SIMD do host, mantendo arredondamento e flags do console; **as esperas entre instruções dependentes são calculadas na tradução**, não durante o jogo; em execução, o programa é identificado por uma impressão digital do código: conhecido → versão compilada; desconhecido → interpretador enquanto compila em segundo plano, depois troca. — [ps2-native-recomp README](https://raw.githubusercontent.com/exoteric33/ps2-native-recomp/main/README.md)
- **ico-recomp (ICO PAL):** "The five VU1 microprograms are statically recompiled as well." Sem números de desempenho. — [ico-recomp README](https://raw.githubusercontent.com/nathanialf/ico-recomp/HEAD/README.md)
- **PCSX2 MTVU** (blog/wiki antigos, ~2011–2013): roda VU1 numa thread própria; leituras da memória do VU1 pelo EE/VU0 são raras e, quando ocorrem, inserem espera na thread do VU1. Usuários relatam que MTVU ajuda quando o EE é o gargalo e piora quando o GS é o gargalo. — [PCSX2 forum: blog Threading VU1](https://forums.pcsx2.net/Thread-blog-Threading-VU1?pid=195851); [PCSX2 wiki diff](https://wiki.pcsx2.net/Special:MobileDiff/34718...38302)

### Inferences
- **Hipótese:** com o GS em 213 ms e o VU1 em 109 ms, MTVU sozinho não resolve: o mesmo relato do PCSX2 diz que MTVU piora jogos limitados pelo GS, e o R36S só tem 4 núcleos A35.
- **Hipótese:** o caminho com mais alavanca, pelos exemplos, é o do gitaroo/celosia: identificar os poucos programas de malha do God Hand (census), substituir por C++ nativo com NEON (ou transformar no vertex shader GLES), mantendo o interpretador/recompilado como verificador em lockstep, e não gerar pacotes GIF quando o renderizador consome direto os vértices. O celosia vai além e ignora o GS emulado no caminho de desenho.
- **Hipótese:** o truque do ps2-native-recomp de resolver as esperas do pipeline na tradução elimina o custo de modelar stalls por instrução, que costuma pesar em interpretadores VU.

### Gaps
- Nenhuma fonte dá ms/field de VU1 antes/depois da recompilação ou do HLE em hardware ARM.
- Não li o código do `vurecomp` (AC5) nem do `vu1lift`; detalhes de geração NEON não verificados.
- Não encontrei projeto que traduza VU1 para **compute shader** em GLES (só vertex shader no gitaroo).

## 2. GS: desenhos de renderizador que funcionam em GPU móvel; armadilhas do Mali

### Takeaway
Os ports usam três modelos: renderizador **nativo de alto nível** (celosia: GLES no Vita, sem GS), GS **por compute** com VRAM de 4 MiB na GPU (ps2-native-recomp, paraLLEl-GS, ambos em APIs desktop/Vulkan) e GS **hardware tradicional** (gitaroo em OpenGL). No Mali, as fontes mostram problemas recorrentes de compatibilidade (blending, Vulkan não suportado no AetherSX2) e as regras gerais de GPU tile-based. Os ganhos medidos no Vita (celosia) vieram de reduzir resolução de passes, desligar blending em opacos e limitar quadros em voo.

### Cited Findings
- **ps2-native-recomp:** os 4 MiB do GS são um buffer na GPU no layout do console; todo desenho é feito por compute; formas em lotes; tela em tiles 8×8 com lista de formas por tile, uma thread por pixel; quando o lote lê memória que também escreve, lê uma cópia feita antes. Usa wgpu (D3D12/Vulkan/Metal). Caminho experimental de triângulos por hardware (`PS2_GPU_HW=1`) fica desligado porque "slower today" e falta memória em algumas cenas. Resultado (laptop Intel Core 5 120U, gráficos integrados, nov/2026): "PCSX2 was faster in every scene". — [ps2-native-recomp README](https://raw.githubusercontent.com/exoteric33/ps2-native-recomp/main/README.md)
- **paraLLEl-GS (Themaister, 2024):** renderizador do GS em compute Vulkan, derivado da abordagem do paraLLEl-RDP; meta de precisão perto do GSdx software; usado no core LRPS2 do libretro (exige Vulkan); sem correções por jogo; blending sempre na precisão máxima. — [Themaister blog 03/07/2024](https://themaister.net/blog/2024/07/03/playstation-2-gs-emulation-the-final-frontier-of-vulkan-compute-emulation); [libretro LRPS2](https://www.libretro.com/index.php/lrps2-the-new-playstation2-core-with-a-brand-new-lle-renderer/)
- **ico-recomp** usa paraLLEl-GS como renderizador padrão; o renderizador próprio (Vulkan/D3D12) ainda não desenhou um quadro do jogo. — [ico-recomp README](https://raw.githubusercontent.com/nathanialf/ico-recomp/HEAD/README.md)
- **gitaroo-man-native:** GS desenhado com OpenGL a 2x por padrão (`PS2X_GS_SCALE=1..8`); `PS2X_GS_BACKEND=cpu` com 6 threads; `PS2X_GS_GPU_VERIFY=1` compara cada quadro com o rasterizador CPU; bate "except a few effects". — [gitaroo-man-native README](https://raw.githubusercontent.com/erinxocon/gitaroo-man-native/HEAD/README.md)
- **celosia no Vita (GLES, medido no console, A/B):** fundo a 256×256 (`SOTC_GL_BGSMALL87`): −5,2 ms/quadro (−8,3 ms nos quadros 3D), GPU do fundo de ~20 ms para ~1 ms; stencil de shadow volume sem fragment program: −2,0 ms; draws opacos com blending desligado: ocupação da GPU −12 ms; passe de espelho a 256×256: −15 ms; 3 varyings em vez de 4 (sem tempo medido); máximo de 2 quadros na GPU (`SOTC_GL_INFLIGHT100`; a GPU estava ~3 quadros atrás). Rejeitados por medição: `SOTC_GL_INFLIGHT87` (+3,7 ms), `SOTC_GL_SHMASK87` (0 ms), ordenação de draws `SOTC_GL_SORT87` (0,55–0,90 ms mais lento). Texturas enviadas no layout swizzled do GXM (`SOTC_GL_SWIZZLE`, padrão desde a rodada 73). — [celosia README](https://raw.githubusercontent.com/henrykun55/celosia/main/README.md)
- **AetherSX2:** o README recomenda Vulkan em Adreno e diz que **Mali não é suportado pelo renderizador Vulkan**; um post do fórum RetroPie diz que o emulador exige GLES 3.2. — [AetherSX2 GitHub](https://www.Github.com/AetherSX2/AetherSX2) (via resultado de busca); [RetroPie forum](https://retropie.org.uk/forum/post/272518)
- **GPD XP + AetherSX2 (Droix):** em OpenGL falta "dual source blending", o emulador perde muito desempenho sem isso e muitos jogos ficam ~50% de velocidade. — [Droix, 08/03/2022](https://droix.net/blogs/how-well-does-the-ps2-emulator-aethersx2-run-on-the-gpd-xp/)
- **ARMSX2 1.0.8 (Android Authority, 04/05/2026):** suporte a Mali "significantly improved"; para evitar tela preta pode ser preciso Blending = Maximum e desligar "Show GPU on Stats"; novas resoluções internas 0,25x/0,5x/0,75x; ainda usa tradução x86→ARM. — [Android Authority](https://www.androidauthority.com/armsx2-emulator-update-mali-gpu-3663106/)
- **Mali tile-based (Arm):** tiles de 16×16 (32×32 a partir do G710); framebuffer fetch lê da memória do tile; trocar leitura de textura por leitura de tile não dá ganho direto, salvo se houver limite de banda; mesclar subpasses atrasa o início do fragment shading. — [Arm: tile-based rendering](https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/the-mali-gpu-an-abstract-machine-part-2---tile-based-rendering); [Arm: framebuffer fetch in Vulkan](https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/framebuffer-fetch-in-vulkan); [Arm: barriers no Mali](https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/vulkan-synchronization-how-pipeline-barriers-map-to-mali-gpu-hardware)

### Inferences
- **Hipótese:** um GS por compute (modelo ps2-native-recomp/paraLLEl-GS) provavelmente é pesado demais para o Mali-G31 (2 núcleos de shader, Bifrost pequeno): mesmo num laptop Intel o ps2-native-recomp perdeu do PCSX2. O modelo tradicional vertex/fragment (tarefa #19 do projeto, R2) é mais compatível com o que funcionou no Vita.
- **Hipótese:** no Mali-G31 o custo de "readback"/`glReadPixels` ou de trocar de render target no meio do quadro força flush do tile; evitar alternar FBO por draw e evitar cópias GPU→CPU é a regra geral de GPU tile-based (ver posts da Arm), mas não achei medição do PCSX2/AetherSX2 específica.
- **Hipótese:** as vitórias medidas do celosia (passes secundários em resolução baixa, blending desligado em opacos, limite de quadros em voo, menos varyings) são transferíveis para GLES 3.2 no Mali e são baratas de testar no esquema de pacotes do projeto.

### Gaps
- Não achei documentação do PCSX2 sobre CLUT na GPU, texture cache ou comportamento específico em Mali.
- Não achei nenhum renderizador de PS2 medido em Mali-G31/RK3326.
- A página de speedhacks do PCSX2 (pcsx2.net/docs/advanced/speedhacks) retornou 404.

## 3. AetherSX2/NetherSX2/ARMSX2 em ARM fraco: técnicas e fps em RK3326/A35

### Takeaway
AetherSX2 = PCSX2 portado com JIT ARM64 (EE/VU) e renderizador Vulkan/GLES; o desenvolvedor recomendava Snapdragon 845 ou melhor. **Não achei nenhum número de fps de PS2 em RK3326/Cortex-A35**; as fontes indicam que essa classe fica bem abaixo do mínimo. Os números mais próximos (Switch, RK3566) são relatos de fórum.

### Cited Findings
- AetherSX2 é essencialmente um port fechado do PCSX2 para Android, com JIT ARM e renderizador Vulkan; desenvolvimento suspenso em 04/01/2023. — [Emulation General Wiki](https://emulation.gametechwiki.com/index.php/AetherSX2)
- Desenvolvedor recomendava pelo menos Snapdragon 845; RG351P usa Cortex-A35 1,3 GHz (overclock ~1,5 GHz), derivado do Odroid-Go Advance. Nenhum resultado confirma PS2 jogável em A35. — resultado de busca agregando [Notebookcheck](https://www.notebookcheck.net/A-new-free-and-open-source-PlayStation-2-emulator-for-Android-may-be-the-best-option-for-playing-PS2-games-on-the-go.580407.0.html) e [Android Authority](https://www.androidauthority.com/aethersx2-ps2-emulator-3088419/) (afirmações do agregador; não li as páginas inteiras)
- Um review do RG353P (RK3566) diz que dá para rodar PS2 no AetherSX2, mas o autor "wouldn't especially want to"; sem benchmark. — [Gaming Bible, 12/07/2022](https://gamingbible.com/reviews/anbernic-rg353p-review-plays-playstation-dreamcast-nintendo-ds-20220712)
- NetherSX2 no Switch (Tegra X1, A57): Ratchet & Clank ~15–20 fps com cycle hacks e CPU a 1800 MHz; Tekken 5 ~35–38 fps com overclock máximo (relatos de usuário). — [GBAtemp: NetherSX2 Switch Port](https://gbatemp.net/threads/nethersx2-switch-port.683038/)
- Speedhacks do PCSX2 (relatos de fórum, não doc oficial): **INTC spin detection** pula o laço ocioso que o jogo roda esperando interrupção, indo direto ao fim; **wait loop detection** é parecido, "moderate speed up with no known compatibility hit". Efeito colateral relatado: no Gitaroo Man a detecção de wait loop mudou o tempo dos comandos na tela. — [PCSX2 forum: INTC](https://forums.pcsx2.net/Thread-intc-speed-detection-speedhack-information); [PCSX2 forum: Wait Loop side effect](https://forums.pcsx2.net/Thread-Wait-Loop-Detection-Side-Effect)
- MTVU: ganho em CPUs com 3+ núcleos, pode ser lentidão em jogos limitados pelo GS. — [PCSX2 forum: blog Threading VU1](https://forums.pcsx2.net/Thread-blog-Threading-VU1?pid=195851)
- Existe dynarec ARM64 ativo para EE/IOP/microVU no fork isztldav/pcsx2, usado pelo core libretro pcee2 (-isztl). — [pcee2-libretro releases](https://github.com/WizzardSK/pcee2-libretro/releases)
- ARMSX2 ainda usa tradução x86→ARM64 (pode ser mais lento que NetherSX2); versão Linux inicial em 07/2026. — [Android Authority](https://www.androidauthority.com/armsx2-emulator-update-mali-gpu-3663106/); [GamingOnLinux](https://gamingonlinux.com/2026/07/playstation-2-emulator-for-arm-devices-armsx2-gets-an-initial-linux-release)

### Inferences
- **Hipótese:** o port recompilado já está à frente de um emulador nesse aparelho no lado do EE (33 ms/field); o gargalo é VU1+GS, exatamente onde os emuladores ARM dependem de JIT microVU + GPU forte (Adreno). Não há referência de emulador para "bater" no RK3326.

### Gaps
- Nenhum fps medido de AetherSX2/NetherSX2/ARMSX2 em RK3326 ou Cortex-A35 encontrado.
- Detalhes internos do JIT do AetherSX2 não são públicos (código fechado).
- O tooltip oficial e o código de EE cycle rate/skip e INTC/wait-loop não foram lidos.

## 4. Laço ocioso, espera ativa e tempo (vblank) em recompiladores

### Takeaway
Os ports recompilados tratam espera de duas formas: substituir polling por primitivas de SO (semáforo) e organizar o tempo por uma lista de eventos (vblank etc.) com o jogo rodando até o próximo evento. Também usam o áudio ou o vblank para ritmo, e permitem rodar 2 quadros à frente.

### Cited Findings
- **ps2-native-recomp:** um relógio só, o do EE (294,912 MHz), com lista de eventos futuros (ex.: próxima imagem de TV); o jogo roda até o próximo evento e o runtime o trata; entrada lida 1x por quadro; o jogo pode ficar até 2 imagens à frente do desenho; o **áudio dita o ritmo** (o jogo espera quando há mais de ~80 ms de som na fila). — [ps2-native-recomp README](https://raw.githubusercontent.com/exoteric33/ps2-native-recomp/main/README.md)
- **celosia (Vita, medido no console):** `SOTC_BUILD105` troca um laço de polling de 2 ms por semáforo do kernel, removendo "~25 timed waits a frame" nos núcleos 1–2; `SOTC_RENDER105` aplica o mesmo à thread de render; worker de modelos passou de condvar com reverificação a cada 1 ms para semáforo (rodada 33); `SOTC_SBLUR100` evita a thread do jogo travar 5–25 ms em ~11% dos quadros 3D; log em ring buffer de 512 KB com thread escritora (o log custava ~5 ms/quadro; rodada 76: ~0,9 ms/quadro economizado). Modo "Steady 20": cada imagem fica 3 refreshes (vsync interval 3) e o passo do jogo é 50 ms. — [celosia README](https://raw.githubusercontent.com/henrykun55/celosia/main/README.md)
- **gitaroo-man-native:** `PS2X_INPUT_CLOCK=reads` sincroniza entrada roteirizada pelas leituras do pad em vez de vblanks (mantém o ritmo quando o jogo roda mais lento que o tempo real); `PS2X_NO_TIMESLICE=1` e `PS2X_IRQ_CHAIN_STOP=1` são chaves A/B do agendamento do kernel do EE que "break movies today". — [gitaroo-man-native README](https://raw.githubusercontent.com/erinxocon/gitaroo-man-native/HEAD/README.md)
- **PS2Recomp:** permite `handler@0xADDRESS`, `stubs`, `skip` e overrides por jogo que trocam funções do EE por endereço (mecanismo usável para substituir laços de espera); o README não fala de detecção de laço ocioso. — [PS2Recomp README](https://raw.githubusercontent.com/ran-j/PS2Recomp/main/README.md)
- PCSX2: INTC spin / wait loop detection (ver seção 3).

### Inferences
- **Hipótese:** num recompilador estático, o equivalente da "INTC spin detection" é um override por endereço (handler do PS2Recomp) que troca o laço `while(!flag)` do jogo por esperar o próximo evento de vblank/interrupção, como o celosia faz com semáforos. Vale checar se as threads auxiliares do runtime fazem polling com sleep curto em vez de bloquear.

### Gaps
- Nenhuma fonte com detecção automática de laço ocioso em recompilador estático de PS2.

## 5. Ports recompilados de PS2 mostrados em R36S/RK3326

### Takeaway
**Não encontrei nenhum port recompilado de PS2 rodando em R36S/RK3326**, com ou sem número de velocidade. O alvo ARM mais fraco com dados é o PS Vita (Cortex-A9, celosia: 18–25 fps no emulador Vita3K na intro). No RK3326 existem ports nativos de N64 e GameCube (via decomp/recomp), não de PS2.

### Cited Findings
- Busca em PortMaster/R36S: nada de PS2 recompilado; há GoldenEye ARM64 nativo no R36S (exige dArkOS/dArkOSRE) e build nativa de Melee para PortMaster; o FAQ do PortMaster diz que alguns ports exigem CPU acima do RK3326. — [retrohandhelds.gg: GoldenEye no R36S](https://retrohandhelds.gg/how-to-play-goldeneye-007-natively-on-your-r36s/); [PortMaster FAQ](https://portmaster.games/faq)
- ps2-native-recomp: alvos Windows/Linux; Linux já funciona em Steam Deck e outros portáteis x86 ("needs testing there"); README não cita build ARM. — [ps2-native-recomp README](https://raw.githubusercontent.com/exoteric33/ps2-native-recomp/main/README.md)
- celosia: Vita, núcleos 0–2, números do Vita3K 18–25 fps (intro) e ganhos A/B medidos no console (seção 2). — [celosia README](https://raw.githubusercontent.com/henrykun55/celosia/main/README.md)
- berserk-recomp, ico-recomp, gitaroo-man-native: só Linux/Windows/macOS. — READMEs citados acima.

### Inferences
- **Hipótese:** este port de God Hand pode ser o primeiro PS2 recompilado em RK3326; não há base externa de comparação de velocidade.

### Gaps
- Não verifiquei vídeos do YouTube nem threads de r/R36S ou r/SBCGaming diretamente (só via busca).
- Não achei números do celosia em ms por subsistema (VU1/GS) comparáveis aos 109/213 ms do projeto.
