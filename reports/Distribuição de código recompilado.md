# Binário pronto de God Hand esbarra na lei

> **Aviso:** este relatório é uma pesquisa técnica e jurídica feita em 29/11/2026. **Não é parecer nem aconselhamento jurídico.** Os pontos jurídicos não foram testados em tribunais brasileiros. Antes de qualquer distribuição pública, consulte um advogado de propriedade intelectual.
>
> **Como ler os rótulos.** Fatos: **[fato comprovado]** (verificado na fonte citada), **[medido nesta sessão]** (medido diretamente nos arquivos do usuário), **[declaração dos desenvolvedores]** (o projeto afirma, sem verificação independente), **[declaração do projeto]** (vem da documentação do nosso próprio port) e **[interpretação (hipótese)]** (inferência minha ou dos pesquisadores). Pontos jurídicos: **permitido / controverso / incerto / vedado**. Itens que os pesquisadores não conseguiram confirmar aparecem como **[não verificado]**.

## 1. Resumo executivo

A resposta curta é **não, como regra pública**. O port de God Hand não deve publicar um executável pronto com o código recompilado do jogo (modelo B), mesmo sem assets e mesmo exigindo o ISO do usuário. O motivo não é técnico. O problema é jurídico, em duas camadas que se somam. A primeira é o direito autoral da Capcom. Pela leitura do texto da Lei 9.610/1998 (art. 29, I, III, IV e VI) e da Lei 9.609/1998 (arts. 1º, 5º e 13), a tradução mecânica MIPS → C++ → ARM64 é reprodução ou transformação do programa original. Distribuí-la depende de autorização prévia e expressa do titular, e nenhuma das exceções do art. 6º da Lei 9.609 cobre distribuição a terceiros. Classificação: **vedado sem autorização**, pela leitura do texto legal, sem nenhum precedente judicial brasileiro que confirme ou afaste essa leitura ([Lei 9.610](https://www.planalto.gov.br/ccivil_03/leis/l9610.htm); [Lei 9.609](https://www.planalto.gov.br/ccivil_03/leis/l9609.htm)). A segunda camada é a GPL-3.0 do PS2Recomp e do godhand-recomp. Distribuir o binário obriga a entregar o "Corresponding Source" completo, que incluiria o código gerado a partir do jogo. Como esse código não pode ser licenciado por nós, o §12 da GPL diz que, nesse caso, não se pode distribuir o binário. Isso é **[interpretação (hipótese)]** bem fundamentada ([GPL-3.0](https://choosealicense.com/licenses/gpl-3.0/)).

Ao mesmo tempo, o modelo B é comum no exterior. Zelda64Recomp, GHClassic, ico-pc, o pacote NextOS de Shadow of the Colossus e, provavelmente, o UnleashedRecomp distribuem binários prontos que contêm código derivado do jogo. Todos se apoiam só em "não incluímos assets" e "traga sua cópia". **Nenhum** desses projetos trata, por escrito, do código embutido. Não achamos remoção (takedown) contra recompilações de PS2, mas ausência de takedown não prova que seja lícito.

O caminho recomendado tem três partes. Publicamente, distribuir só o nosso código, o runtime GPL e um instalador que gera e compila o jogo no PC do próprio usuário (modelo A′, como faz o GenissonEmilio/ShadowOfTheColossusPC). Manter os pacotes de teste privados, montados a partir do disco do usuário e entregues só a ele, que é um caso distinto e de risco muito menor. Deixar o modelo B "trancado", para ser reconsiderado só sob condições escritas e verificáveis. O modelo C (pacote com ISO ou dados do jogo) é **vedado** e não deve ser reconsiderado.

## 2. Tabela comparativa dos projetos pesquisados

Primeiro, uma distinção necessária. Um **decomp que compila de fonte** (sm64, zeldaret, SoH, Perfect Dark, ico-pc, sotn-decomp) tem C escrito ou reconstruído por pessoas, que se comporta como o original. Uma **recompilação de código de máquina** (N64Recomp, PS2Recomp, XenonRecomp) gera C/C++ automaticamente a partir do executável do jogo, instrução por instrução. Nos dois casos, o binário pronto contém código derivado do jogo. Na recompilação, porém, a derivação é mecânica e total, e por isso não há argumento de "obra nova" **[interpretação (hipótese)]**.

As oito perguntas são: (1) distribui binário pronto?; (2) o código é derivado do jogo?; (3) que arquivos o usuário fornece?; (4) distribui assets?; (5) como se instala?; (6) licença; (7) restrições explícitas; (8) justificativa legal declarada.

### 2.1 Era N64 (decomps e N64Recomp)

| Projeto (tipo) | (1) Binário | (2) Código derivado | (3) Usuário fornece | (4) Assets | (5) Instalação | (6) Licença | (7) Restrições | (8) Justificativa | Fonte |
|---|---|---|---|---|---|---|---|---|---|
| Ship of Harkinian (port de decomp) | Sim, em Releases; nightlies "for playtesting only" | Sim, C decompilado de OoT | ROM "legally acquired", checada por SHA-1 em `supportedHashes.json` | Não; extrai para `.o2r` na 1ª execução | Rodar `soh.exe`/AppImage e escolher a ROM | Não capturada; ASSETS-LICENSE para assets próprios | Nenhuma de redistribuição no README | "does not include any of the original game's copyright assets"; "do not condone piracy" | [README](https://github.com/HarbourMasters/Shipwright) [fato comprovado] |
| 2 Ship 2 Harkinian (port de decomp) | Sim | Sim (decomp MM) | Cópia suportada, SHA-1 | Não | Igual ao SoH | CC0-1.0 | Nenhuma explícita | "does not include any copyrighted assets" | [README](https://github.com/HarbourMasters/2ship2harkinian) [fato comprovado] |
| Starship / SpaghettiKart (port de decomp) | Sim | Sim | ROM US por SHA-1 | Não; gera `sf64.o2r`/`mk64.o2r` | Abrir e escolher a ROM; no Switch, gera o O2R no PC | Starship CC0-1.0; SpaghettiKart não capturada | Nenhuma explícita | Mesmas fórmulas | [Starship](https://github.com/HarbourMasters/Starship), [SpaghettiKart](https://github.com/HarbourMasters/SpaghettiKart) [fato comprovado] |
| Lighthouse (Banjo, HarbourMasters) | Sim (Linux/macOS/Windows) | Provável | Cópia própria | Não | n/d | n/d | n/d | "does not distribute copyrighted game assets" | [GamingOnLinux](https://gamingonlinux.com/2026/08/lighthouse-the-harbour-masters-pc-port-of-banjo-kazooie-is-out-now) [declaração/imprensa] |
| n64decomp/sm64 (decomp que reconstrói a ROM) | **Não**; gera a ROM | Sim (C "matching") | `baserom.<ver>.z64` com SHA-1 | Não | Compilar localmente | CC0-1.0 | — | Só a nota sobre assets | [README](https://github.com/n64decomp/sm64) [fato comprovado] |
| sm64ex (port PC) | **Não** (Releases vazias) | Sim | ROM própria | Não | Usuário compila pelo wiki | Não exibida | "no upload of any copyrighted asset" | — | [README](https://github.com/sm64pc/sm64ex) [fato comprovado] |
| Perfect Dark port | Sim (builds automáticos) | Sim (decomp) | ROM em `data/`, por MD5 | Não; lê a ROM ao rodar | Copiar a ROM ao lado do exe | MIT | Nenhuma | Nenhuma | [README](https://github.com/fgsfdsfgs/perfect_dark) [fato comprovado] |
| N64Recomp (ferramenta) | Ferramenta | Não (só a ferramenta) | ELF/ROM para gerar | — | — | MIT | Silêncio sobre a saída | Nenhuma | [README](https://github.com/N64Recomp/N64Recomp) [fato comprovado] |
| Zelda64Recomp (recompilação) | **Sim**, "do not contain game assets" | **Sim**: o C é gerado da ROM no build e compilado no exe [interpretação (hipótese)] | ROM US de MM, no menu | Não | Baixar, abrir, dar a ROM | GPL-3.0 | Nenhuma | "releases do not contain game assets. The original game is required" | [README](https://github.com/Zelda64Recomp/Zelda64Recomp), [BUILDING](https://github.com/Zelda64Recomp/Zelda64Recomp/blob/dev/BUILDING.md) [fato comprovado + hipótese] |
| Banjo: Recompiled / Dinosaur Planet Recompiled | Sim | Sim (N64Recomp) | ROM (DP: ROM de protótipo vazado) | Não | Baixar e dar a ROM | n/d | n/d | "doesn't contain any game files" | [VGC](https://www.videogameschronicle.com/news/banjo-kazooie-now-has-a-pc-port-with-4k-120fps-and-ultrawide-support), [Read Only Memo](https://www.readonlymemo.com/dinosaur-planet-recompiled-pc-port) [declaração/imprensa] |

### 2.2 PS1, PS2, Xbox 360 e portáteis ARM

| Projeto (tipo) | (1) Binário | (2) Código derivado | (3) Usuário fornece | (4) Assets | (5) Instalação | (6) Licença | (7) Restrições | (8) Justificativa | Fonte |
|---|---|---|---|---|---|---|---|---|---|
| PS2Recomp (ferramenta) | Não; compila de fonte | Não (a saída sim) | ELF do usuário | — | CMake/C++20 | GPL-3.0 **sem exceção de runtime** | "Never put a game file, or a link to one, in the file" | Silêncio sobre a saída | [repo](https://github.com/ran-j/PS2Recomp), [LICENSE](https://raw.githubusercontent.com/ran-j/PS2Recomp/main/LICENSE) [fato comprovado] |
| LasVola/godhand-recomp (nossa base) | **Não** | Gerado localmente, não distribuído | ISO USA SLUS-21503, por hash (DISC_HASHES.md) | Não; extrai na preparação | Clonar, `build.py generate` … `build` (>10 min) | GPL-3.0 | Recusa outros discos | "No game data is included"; marca da Capcom | [repo](https://github.com/LasVola/godhand-recomp) [fato comprovado] |
| owaissseeee/godhand-android-port | Não listado; "build the APK, or obtain one from elsewhere" | Sim (10.553 funções + 81 overlays) | ISO SLUS-21503 | Não; extrai na 1ª execução | Gradle + `adb install` | GPL-3.0 | — | "NO copyrighted game assets, ROMs, ISOs, BIOS"; "educational and preservation" | [repo](https://github.com/owaissseeee/GodHandAndroidPort) [declaração]; ~240 MB de C++ gerado commitado **[não verificado]** |
| HenryKun55/celosia (SotC) | Não | Gerado em `build/`, "None of it is committed" | ISO SCUS-97472 (só serial) | Não | `celosia setup --iso` (~10 GB) | GPL-3.0 | — | "No game data is included" | [repo](https://github.com/HenryKun55/celosia) [fato comprovado] |
| amarqs182/celosia (fork R36S) | Não visível | Gerado localmente | ISO, sem hash | Não | Igual ao upstream; ~32 FPS no R36S | GPL-3.0 | — | Igual | [repo](https://github.com/amarqs182/celosia) [fato comprovado] |
| GenissonEmilio/ShadowOfTheColossusPC | Launcher + kit de compilador, **sem código do jogo** | Gerado e compilado **no PC do usuário** na 1ª execução (modelo A′) | Disco SCUS-97472/SCES-53326 (serial) | Não; patch PT-BR xdelta "included with permission" | Importar o disco; a 1ª execução compila | GPL-3.0 (fonte em `compiler/source`) + MIT (launcher) | — | "No ROM, BIOS, or generated game code is distributed" | [README](https://github.com/GenissonEmilio/ShadowOfTheColossusPC), [Releases](https://github.com/GenissonEmilio/ShadowOfTheColossusPC/releases) [fato comprovado] |
| NextOS celosia (SotC para R36/K36) | **Sim**: `runtime/celosia` aarch64 de 87.364.808 bytes [medido nesta sessão] | Sim, código recompilado embutido [interpretação (hipótese) forte] | ISO em `celosia/gamedata/` | Oficialmente não; o "prepare" só extrai o disco | 1ª execução extrai (8 min 44 s no teste oficial) | Página não nomeia licença; no zip há `FRAMEWORK-GPL-3.0.txt` e `Celosia-LICENSE.txt` [medido nesta sessão] | Titulares podem abrir issue | "Os dados originais do jogo vêm da cópia do jogador" | [catálogo](https://github.com/NextOs-Ports/nextos-universal-ports), [v1.0.7](https://github.com/NextOs-Ports/nextos-universal-ports/releases/tag/celosia-v1.0.7) |
| noahbaxter/ghpc | Não; arquivado em 10/10/2026 | "No game data or recompiled output is committed" | ELF de debug | Não | Build local | GPL-3.0 | — | — | [repo](https://github.com/noahbaxter/ghpc) [fato comprovado] |
| noahbaxter/GHClassic (GH2) | **Sim** (zip/dmg) | "mostly unchanged original game code" → provável código recompilado no binário [interpretação (hipótese)] | Disco GH2 por hash Redump | Não; converte em runtime | `PUT_DISC_HERE` | GPL-3.0 | — | "does not include any game assets" | [repo](https://github.com/noahbaxter/GHClassic), [Releases](https://github.com/noahbaxter/GHClassic/releases) |
| GustavoARodri/Guitar-Hero-PC | `.exe` commitado | Diz ser "reimplementation" [declaração] | ISO sem verificação | Não | Escolher o ISO | PolyForm Noncommercial | Proíbe venda | "contains no game image…" | [repo](https://github.com/GustavoARodri/Guitar-Hero-PC) |
| nathanialf/ico-pc (decomp PS2) | **Sim**, incluindo AppImage linux-aarch64 | Sim (decomp de ICO) | Uma de 7 edições, por serial | Não; copia ~1 GB do disco na 1ª execução | Baixar e apontar o disco | MIT; "grants no rights in the game" | — | "The game itself is not included" | [repo](https://github.com/nathanialf/ico-pc) [fato comprovado] |
| sotn-decomp (PS1) | Não | Sim | Cópia prévia do jogo | Não | Build local | AGPL-3.0 | — | Nota sobre assets | [repo](https://github.com/Xeeynamo/sotn-decomp) [fato comprovado] |
| XenonRecomp (ferramenta X360) | Ferramenta | Não | XEX | — | — | MIT | Silêncio sobre a saída | — | [repo](https://github.com/hedge-dev/XenonRecomp) [fato comprovado] |
| UnleashedRecomp (X360) | **Sim**, exe com assistente | Provavelmente o exe **já contém** o código PPC recompilado (modelo B), não gera código na instalação [interpretação (hipótese)] | Dump original e não modificado, com checagens de integridade | Não | Rodar o exe; o assistente pede os arquivos | GPL-3.0 | Só US/EU | "does not include any game assets" | [README](https://github.com/hedge-dev/UnleashedRecomp), [BUILDING](https://cdn.jsdelivr.net/gh/hedge-dev/unleashedrecomp@main/docs/BUILDING.md) |
| PortMaster (distribuidor ARM) | Hospeda ports | Decomps e títulos Nintendo/Capcom vão para o repo PortMaster-MV | Arquivos do jogo, para títulos comerciais | "We don't distribute copyrighted game files" | `install` na 1ª execução, xdelta | MIT (repo) | Pasta `licenses` obrigatória | "don't support piracy" | [packaging](https://portmaster.games/contribute/porting/packaging/), [FAQ](https://portmaster.games/faq/) [fato comprovado]; regras do MV **[não verificado]** (repo deu 404) |

O padrão é claro. **Ninguém distribui assets, e todos exigem a cópia do usuário. Os projetos que distribuem binário pronto justificam a prática só pelo lado dos assets.** Os poucos que evitam código do jogo no que publicam (godhand-recomp, Celosia, ghpc, GenissonEmilio) fazem isso deixando a geração na máquina de quem tem o disco **[interpretação (hipótese)]**.

## 3. Análise técnica dos modelos de distribuição

**Modelo A (recompilar no aparelho).** O R36S/R36H tem RK3326, 4× Cortex-A35 a 1,5 GHz, ~895 MiB de RAM, Mali-G31 e ArkOS/dArkOS **[declaração do projeto]**. O build completo do nosso port tem cerca de **13.210 alvos ninja** e gera um binário ARM de ~90 MB depois do strip **[declaração do projeto]**. Compilar isso num A35 sem swap é inviável na prática. Em ARM com pouca RAM, um único `cc1plus` já chegou a ~735 MB e foi morto pelo OOM. O próprio mantenedor do Bitcoin Core recomendou compilar cruzado em vez disso ([bitcoin #7471](https://mirror.b10c.me/bitcoin-bitcoin/7471/)) **[fato comprovado]**. A estimativa para o nosso caso é de **1 a 5 dias** em `-j1/-j2`, com o link como ponto de falha mais provável **[interpretação (hipótese)]**, porque não há benchmark de A35. Há ainda três bloqueios independentes do desempenho. O recompilador foi testado sobretudo em x86/MSVC e usa SSE4/AVX ([PS2Recomp](https://github.com/ran-j/PS2Recomp)). A captura do microcódigo VU1 exige rodar o jogo (~4 min no PC) **[declaração do projeto]**. E seriam necessárias centenas de MB de toolchain no cartão.

**Modelo A′ (recompilar no PC do usuário).** Neste modelo, o usuário roda um script num PC x86_64 com Linux/WSL. O script lê o ISO, gera o código, compila cruzado para aarch64 com zig, captura o VU1 e monta o pacote para o SD. A geração de código a partir do ISO levou **cerca de 2 min 15 s** num PC x86_64 (WSL Debian, 28 threads) **[medido nesta sessão]**. A compilação completa leva mais de 10 min segundo a base ([godhand-recomp](https://github.com/LasVola/godhand-recomp)), e numa máquina comum de 4 a 8 núcleos deve ficar entre dezenas de minutos e ~2 h **[interpretação (hipótese)]**. O GenissonEmilio/ShadowOfTheColossusPC prova que isso pode ser empacotado para o usuário final: "the first launch triggers a build" com um kit de compilador incluído, e "No ROM, BIOS, or generated game code is distributed" ([README](https://github.com/GenissonEmilio/ShadowOfTheColossusPC)) **[fato comprovado]**.

**Modelo B (binário pronto + ISO do usuário).** É o modelo do NextOS SotC oficial. O pacote traz `runtime/celosia` (87.364.808 bytes, aarch64), e o "prepare" no aparelho só extrai os arquivos do disco para `data/disc`: 19 saídas, 2.672.332.589 bytes em 404,6 s, segundo o `supervisor.json`. O launcher foi gerado por "nxgenerator v7_launcher 0.7.41" **[medido nesta sessão]**. Isso dá ~6,6 MB/s de extração no cartão. Para o God Hand, o ISO tem **1.567.686.656 bytes**, com SHA-256 `268b8e284619bb9e07d5c522d7e7cfa14cb0498623d7fba04a97d18b63bc0a7c`, igual ao hash esperado pela base **[medido nesta sessão]**. Por proporção, a extração levaria cerca de **4 min** **[interpretação (hipótese)]**. O ISO medido também corrige o tamanho de ~1,17 GB que os pesquisadores tinham tirado de um site de ROMs de baixa qualidade. Do lado técnico, o B é o melhor modelo: é um único binário por versão do jogo (só SLUS-21503) com alvo glibc 2.30, e não compila nada no aparelho.

**Modelo C (pacote completo).** O repack PT-BR "Shadow Of The Colossus (PT-BR) NextOS V1.0.1" que o usuário baixou traz, além do binário, uma imagem de disco completa (`gamedata/…DUBLADO.iso`, 2.693.922.816 bytes) e os dados já extraídos **[medido nesta sessão]**. **Na prática, é um pacote modelo C**, diferente das notas oficiais do NextOS, que dizem para o usuário copiar "uma ISO completa do seu disco" ([Releases NextOS](https://github.com/NextOs-Ports/nextos-universal-ports/releases)). Instalar fica trivial, mas o pacote passa a carregar o jogo inteiro.

## 4. Análise jurídica brasileira

### O código recompilado continua sendo o programa da Capcom

A Lei 9.609 define programa como "a expressão de um conjunto organizado de instruções em linguagem natural ou codificada", sem se prender a uma linguagem ou arquitetura ([Lei 9.609, art. 1º](https://www.planalto.gov.br/ccivil_03/leis/l9609.htm)) **[fato comprovado]**. A Lei 9.610 protege programas (art. 7º, XII) e reserva ao autor a reprodução "parcial ou integral", "quaisquer outras transformações", a "tradução para qualquer idioma" e a distribuição, todas dependentes de "autorização prévia e expressa" (art. 29) ([Lei 9.610](https://www.planalto.gov.br/ccivil_03/leis/l9610.htm)) **[fato comprovado]**. Traduzir MIPS para ARM preserva por construção a estrutura e a sequência do código original, como traduzir um livro para outro idioma. Por isso, a leitura mais direta é que o binário ARM é reprodução ou transformação do programa da Capcom **[interpretação (hipótese)]**.

Se o resultado é "obra derivada" (que exige "criação intelectual nova", art. 5º, VIII, g) ou mera reprodução é **incerto**, porque não há jurisprudência. A distinção, porém, não muda o resultado prático: as duas leituras dependem de autorização. O art. 13 da Lei 9.609 ainda prevê apreensão das cópias "e de suas versões e derivações". As partes que escrevemos à mão (runtime, renderizador, HLE, patches) são contribuições nossas, mas não sanam o núcleo traduzido **[interpretação (hipótese)]**.

### Não existe exceção brasileira de interoperabilidade

A Lei 9.609 **não tem** dispositivo sobre descompilação, engenharia reversa ou interoperabilidade **[fato comprovado]** ([Planalto](https://www.planalto.gov.br/ccivil_03/leis/l9609.htm)). O art. 6º só admite quatro hipóteses. A do inciso I é uma cópia de salvaguarda de exemplar legítimo. A do inciso II é citação didática. A do inciso III é semelhança funcional. A do inciso IV é integração a outro sistema, quando tecnicamente indispensável, "desde que para o uso exclusivo de quem a promoveu". O inciso IV é o mais próximo de "portar para outro aparelho", e o seu limite final tira dele qualquer distribuição pública. A doutrina diverge. Motta Junior defende que a engenharia reversa voltada a elementos não protegidos é lícita e que os róis do art. 6º não são taxativos, mas reconhece que a visão majoritária os lê de forma restritiva ([Jus Navigandi](https://jus.com.br/artigos/4500/limitacoes-ao-direito-do-autor-na-lei-brasileira-copia-privada-e-engenharia-reversa-de-software)). Schirru estudou a descompilação na lei brasileira ([UFRJ, 2015](https://www.ie.ufrj.br/images/IE/PPED/Dissertacao/2015/Luca%20Schirru.pdf)); o texto não foi lido na íntegra. **Engenharia reversa para estudo: controverso/incerto. Distribuição do resultado: vedado sem autorização (texto legal).**

O direito estrangeiro também não ajuda. Nos casos favoráveis (Sega v. Accolade, Sony v. Connectix, CJEU Top System), o produto distribuído **não continha** código do titular, ou a descompilação se limitava a corrigir o próprio exemplar ([Cuatrecasas sobre C-13/20](https://www.cuatrecasas.com/en/global/art/decompilation-of-software-for-error-correction-cjeu-judgment-in-top-system); [Justia, Sega v. Accolade](https://law.justia.com/cases/federal/appellate-courts/F2/977/1510/45467/); [Justia, Sony v. Connectix](https://law.justia.com/cases/federal/appellate-courts/F3/203/596/485219/)). Sega e Connectix foram citados de memória e não reverificados **[não verificado]**.

### Separar assets e exigir o ISO reduz o risco, mas não resolve o código

Tirar os assets elimina a distribuição de obras audiovisuais, musicais e artísticas, que é a parte mais visível. Mas o art. 29 cobre também a reprodução "parcial", e o código é ele próprio obra protegida. Exigir o ISO do usuário, verificado por hash, é **mitigação prática** (reduz a substituição de mercado e aproxima o uso final das hipóteses do art. 6º). **Não é uma exceção legal**, e nenhuma fonte brasileira trata do modelo "traga sua cópia". Classificação: **incerto** quanto ao efeito mitigador; **vedado sem autorização** quanto a distribuir o código traduzido.

### Uso privado, distribuição gratuita e comercial

| Conduta | Classificação | Base |
|---|---|---|
| Escrever e publicar recompilador/runtime próprio, sem código do jogo | **permitido** (tendência) | Proteção da expressão, não da ideia (art. 8º LDA; art. 6º, III, Lei 9.609) |
| Dono do disco gera e compila para uso próprio (A/A′) | **incerto/controverso** | Art. 6º, I e IV, Lei 9.609 ("uso exclusivo de quem a promoveu"); não testado em juízo |
| Pacote de teste montado do disco do usuário e entregue só a ele, para o aparelho dele | **incerto**, mas o caso de menor risco depois do A′ | Mesmo art. 6º, IV; não há distribuição ao público. Ver a seção 6 |
| Distribuição pública gratuita do binário recompilado (B), sem assets, com ISO do usuário | **vedado sem autorização** (texto legal); risco penal no art. 12, caput, Lei 9.609 | Art. 29 LDA; arts. 5º e 13 Lei 9.609 |
| Igual, com doações, anúncios, Patreon ou venda | **vedado**; se isso caracteriza "fins de comércio" é **controverso** | Art. 12, §§1º–2º, Lei 9.609; art. 104 LDA |
| Distribuir ISO ou dados do jogo (C) | **vedado** | Art. 29 LDA; CP art. 184 |
| Contornar proteção anticópia do disco/console | **vedado** na esfera civil; sem tipo penal específico | Art. 107, I–II, LDA |

No penal, a Lei 9.609, art. 12, é o tipo específico para programas. O caput prevê detenção de 6 meses a 2 anos ou multa. O §1º prevê reclusão de 1 a 4 anos e multa quando a reprodução tem fins de comércio. Em regra, a ação só se procede "mediante queixa" do titular (§3º) ([Lei 9.609](https://www.planalto.gov.br/ccivil_03/leis/l9609.htm)) **[fato comprovado]**. Pela especialidade, o CP art. 184 tenderia a reger os assets **[interpretação (hipótese)]**. A exceção de cópia privada do art. 184, §4º, foi citada de memória **[não verificado]** ([CP compilado](https://www.planalto.gov.br/ccivil_03/decreto-lei/del2848compilado.htm)).

No cível, o titular pode pedir cessação com liminar (art. 14, Lei 9.609), apreensão (art. 102, LDA) e indenização. O STJ, no REsp 1.403.865, exigiu caráter "punitivo e pedagógico", fixado em 10 vezes o valor de mercado de cada programa ([Migalhas](https://www.migalhas.com.br/quentes/191450/indenizacao-por-pirataria-de-software-deve-ter-carater-punitivo-e-pedagogico)) **[fato comprovado]**. O REsp 1.193.196 sobre o art. 184, §2º, não foi conferido no site do STJ **[não verificado]**. A Capcom é protegida no Brasil por Berna e TRIPS **[interpretação (hipótese)]**. **Não encontramos nenhuma decisão brasileira sobre descompilação, emuladores, ROMs ou ports**, e a busca direta no STJ e no TJSP não foi feita.

### Licenças, camada por camada

| Camada | Licença | O que exige ou permite | Status |
|---|---|---|---|
| Nosso código (fork do godhand-recomp) | GPL-3.0 | Publicar o fonte junto de qualquer binário distribuído (§6) e não impor restrições extras (§10) | [fato comprovado] ([godhand-recomp](https://github.com/LasVola/godhand-recomp)) |
| Recompilador e runtime (PS2Recomp, ps2xRuntime) | GPL-3.0 pura, sem exceção de linking/runtime | O binário que linka o runtime é obra combinada e exige Corresponding Source completo, incluindo os "scripts" de geração (§1) | [fato comprovado] ([LICENSE](https://raw.githubusercontent.com/ran-j/PS2Recomp/main/LICENSE)) |
| Bibliotecas (raylib zlib, sse2neon MIT, zig MIT) | Permissivas, compatíveis com GPL | Manter os avisos; conferir o que o zig linka estaticamente (compiler-rt/libc++) | [declaração do projeto]; LICENSEs não reabertos |
| Código gerado (C++ e objeto ARM) | **Nenhuma licença nossa se aplica** | A licença do recompilador não cobre a saída ([FSF FAQ #GPLOutput](https://www.gnu.org/licenses/gpl-faq.html#GPLOutput); [#CanIUseGPLToolsForNF](https://www.gnu.org/licenses/gpl-faq.html#CanIUseGPLToolsForNF)). O conteúdo deriva do código da Capcom | [interpretação (hipótese)] |
| Assets e dados do disco (texturas, áudio, VU1 capturado, save states) | Copyright da Capcom (e, nas bibliotecas, da Sony) | Nenhuma redistribuição | [interpretação (hipótese)]; o EULA de disco PS2 não foi encontrado |
| Restrições de redistribuição | GPL §12; README do PS2Recomp; PortMaster | §12: se não dá para cumprir a GPL e outra obrigação ao mesmo tempo, "you may not convey it at all". O PS2Recomp manda não colocar arquivos do jogo nem links. O PortMaster recusa arquivos protegidos | [fato comprovado] ([GPL-3.0](https://choosealicense.com/licenses/gpl-3.0/); [PortMaster FAQ](https://portmaster.games/faq/)) |

Daí vem o **conflito GPL no modelo B** **[interpretação (hipótese)]**. Para cumprir a GPL do runtime, teríamos que publicar o código gerado do jogo. Para respeitar a Capcom, não podemos. Uma exceção pelo §7 só pode ser concedida pelos detentores do copyright do PS2Recomp e da base (ran-j e contribuidores, LasVola), e mesmo assim resolveria só a camada GPL, não a da Capcom. Modificações privadas não precisam ser publicadas ([FAQ #GPLRequireSourcePostedPublic](https://www.gnu.org/licenses/gpl-faq.html#GPLRequireSourcePostedPublic)), e por isso o A′ e o uso privado não enfrentam esse conflito.

## 5. Comparação dos três modelos para o God Hand

| Critério | A (no aparelho) | A′ (no PC do usuário) | B (binário pronto + ISO) | C (pacote completo) |
|---|---|---|---|---|
| Risco jurídico (distribuidor) | Baixo: só fonte e runtime (**permitido**, tendência) | Baixo: igual ao A (**permitido**, tendência); o ato do usuário é **incerto** | **Alto**: **vedado sem autorização** + conflito GPL §12 | **Muito alto**: **vedado** (código + dados) |
| Facilidade de instalação | Ruim: dias de build, OOM | Média: precisa de PC x86 com Linux/WSL, um script e copiar para o SD | Ótima: copiar o pacote e o ISO; ~4 min de preparo | Máxima |
| Desempenho em jogo | Igual ao B, se o build terminasse | Igual ao B (o mesmo binário) | Referência | Igual ao B |
| Armazenamento no SD | ~2–3,5 GB temporários + toolchain [hipótese] | ~90 MB + dados extraídos (até ~1,6 GB) [hipótese] | ISO 1,57 GB + extraídos + 90 MB: pico ~3,2 GB; ~1,7 GB apagando o ISO [hipótese a partir do medido] | ~1,7 GB ou mais (no SotC, ISO + extraídos somavam ~5,4 GB) [medido no SotC] |
| RAM no aparelho | Excede ~895 MiB no compilador e no link [hipótese] | Só execução | Só execução | Só execução |
| Tempo de preparo | ~1–5 dias [hipótese] | ~2 min 15 s de geração [medido] + compilação de dezenas de min a ~2 h [hipótese] + ~4 min de captura de VU1 [declaração do projeto] | ~4 min de extração [hipótese] | ~0 |
| Compatibilidade R36S/R36H | Bloqueada (recompilador x86, VU1) | Boa (binário zig glibc 2.30 + GLES) | Boa | Boa |
| Manutenção | Inviável | Média: manter o script/instalador e o kit de compilador para Linux/WSL | Baixa tecnicamente: um build por correção | Igual ao B, com mais peso |

Na tabela, a compatibilidade com o R36H foi assumida igual à do R36S (mesmo RK3326). Diferenças de firmware e de driver Mali entre os dois **não foram verificadas**.

O resultado é um trade-off honesto. **O B só ganha em conveniência, e o A′ entrega o mesmo binário e o mesmo desempenho com risco jurídico muito menor.** O custo do A′ é exigir um PC uma única vez.

## 6. Riscos e incertezas

Os maiores riscos jurídicos não estão resolvidos. Não há jurisprudência brasileira sobre recompilação, ports ou "traga sua cópia". A classificação do output como reprodução ou derivada é **incerta**. Se o art. 6º, IV cobre o dono do disco que recompila para si é **controverso**. Se monetização indireta conta como "fins de comércio" é **controverso**. O risco prático dominante tende a ser uma notificação DMCA ao GitHub ou à hospedagem, e não um processo no Brasil **[interpretação (hipótese)]**. O precedente mais citado mostra o padrão: em 2020, os escritórios da Nintendo miraram **executáveis prontos** do port de SM64 no Google Drive, chamando-os de "unauthorized derivative work", e não os repositórios de fonte ([TorrentFreak](https://torrentfreak.com/nintendo-lawyers-file-copyright-complaints-against-super-mario-64-pc-port-200508/)). Se aquele executável continha assets **não foi esclarecido**. A notícia de que recomps de Star Fox 64 e Mario Kart 64 migraram para o GitLab depois de remoções vem de fonte secundária **[não verificado]** ([heldgames](https://heldgames.com/guides/gitlab-recomp-takedowns)). Não achamos ações da Capcom contra recompilações, o que não significa que não existam.

O pacote de teste privado é um caso à parte. Hoje o zip com binário + state é montado a partir do disco do próprio usuário e enviado só a ele, para o aparelho dele. Isso **não é distribuição ao público**: não há disponibilização a terceiros (art. 29, VI–VII, LDA), não há obrigação de publicar fonte pela GPL ([FAQ](https://www.gnu.org/licenses/gpl-faq.html#GPLRequireSourcePostedPublic)), e o uso se aproxima do "uso exclusivo de quem a promoveu" do art. 6º, IV. Mesmo assim, a licitude continua **incerta**, por falta de exceção expressa e de precedente. O risco aumenta se o zip vazar ou for reenviado, e por isso ele precisa continuar privado e fora do git.

Sobre o NextOS, há duas observações. Primeiro, o zip analisado traz os textos `FRAMEWORK-GPL-3.0.txt` e `Celosia-LICENSE.txt`, mas **nenhum fonte das ferramentas nx\*** e nenhum código gerado **[medido nesta sessão]**. Se o binário é obra combinada GPL, o Corresponding Source parece incompleto **[interpretação (hipótese)]**. Segundo, o repack PT-BR com ISO pode não refletir o lançamento oficial, que diz vir sem a imagem. **Copiar o modelo NextOS significaria herdar esses dois problemas.**

Ficam ainda incertezas técnicas e de fonte. O C++ gerado commitado no godhand-android-port (~240 MB) **[não verificado]**. Se o UnleashedRecomp embute o código no exe é inferência dos pesquisadores **[interpretação (hipótese)]**. As regras do PortMaster-MV não foram lidas (404). O "celosia-nx" não foi identificado. O Ghostship, o sm64-port e o Render96 não foram checados. Os números de compilação no A35 são extrapolados, não medidos. O tempo real do A′ num PC comum não foi medido.

## 7. Recomendação fundamentada

**Distribuição pública: adotar o A′ e não o B.** Publicar só o nosso código e o runtime GPL, com fonte, mais um instalador para Linux/WSL que faz tudo a partir do ISO do usuário: verifica o SHA-256 `268b8e28…0a7c`, gera o código (~2 min), compila cruzado, captura o VU1, monta o pacote e orienta a cópia para o SD. É o modelo que o GenissonEmilio/ShadowOfTheColossusPC já demonstrou, com a mesma frase de garantia ("no generated game code is distributed"). Entrega o mesmo binário e o mesmo desempenho do B no R36S/R36H, sem colocar o código da Capcom nas nossas mãos de distribuidor e sem o conflito do §12 da GPL **[interpretação (hipótese)]**.

**Uso privado: manter.** Pacotes de teste montados a partir do disco do usuário e entregues só a ele, para o próprio aparelho, continuam permitidos pela regra do projeto. Juridicamente são **incertos**, mas de baixo risco. Devem ficar fora do git e de qualquer link público.

**Modelo B: não proibir para sempre, e sim condicionar.** Ele só deveria ser reconsiderado com autorização escrita da Capcom ou um parecer jurídico documentado, com a GPL resolvida (exceção §7 dos detentores ou publicação de Corresponding Source legítima), sem assets e com ISO verificado. É improvável que essas condições se cumpram, e é exatamente por isso que elas protegem o projeto.

**Modelo C: nunca.** O pacote PT-BR do SotC com ISO é o exemplo do que não fazer.

## 8. Nova redação sugerida para o CLAUDE.md

> Sugestão apenas. O CLAUDE.md atual **não foi alterado**. A regra vigente é: "Dados do jogo nunca vão para o git: ISO, código gerado, .state, dumps, quadros PPM/PNG, VRAM, binários e zips do pacote."

```markdown
## Dados do jogo e distribuição

1. **Git:** dados do jogo nunca vão para o git. Isso inclui ISO, ELF, código
   gerado a partir do jogo (generated*), .state, dumps, quadros PPM/PNG, VRAM,
   microcódigo VU1 capturado, gravações do GS, binários compilados do jogo e
   zips do pacote. No git só entram nosso código, o runtime/ferramentas GPL e
   scripts que geram tudo a partir do ISO do usuário.

2. **Pacote de teste privado (permitido):** o zip com binário + state pode ser
   montado a partir do disco do usuário e entregue só a ele, dono do disco,
   para o aparelho dele, por canal privado. Não publicar link, não reenviar a
   terceiros, não anexar em issue, release ou fórum.

3. **Distribuição pública padrão:** só código-fonte, runtime GPL-3.0 com
   fonte e um instalador que gera e compila o jogo no PC do próprio usuário a
   partir do ISO dele (modelo A′). O instalador verifica o SHA-256 do ISO
   SLUS-21503 (268b8e28…0a7c) e recusa outros discos.

4. **Executável pré-compilado com código recompilado do jogo (modelo B):**
   não é distribuído publicamente por padrão. Só pode ser reconsiderado se
   TODAS as condições abaixo estiverem cumpridas e registradas em docs/:
   a) autorização escrita do titular dos direitos (Capcom), ou parecer
      jurídico documentado, assinado por advogado, que admita esse modelo;
   b) decisão explícita e escrita do usuário (dono do projeto) para aquela
      versão específica;
   c) o pacote não contém assets, dados do disco, .state, VU1 nem ISO;
   d) exige o ISO do próprio usuário, verificado por SHA-256;
   e) conformidade GPL-3.0 resolvida: Corresponding Source completo
      publicável ou exceção §7 dada pelos detentores do runtime;
   f) sem monetização, direta ou indireta.
   Claude pode preparar o build, mas não publica, não envia e não cria
   release; a publicação é feita pelo usuário.

5. **Pacote com ISO ou dados do jogo (modelo C):** nunca, em nenhum canal.

Isto não é parecer jurídico. Em dúvida, vale a regra mais restritiva.
```

A redação evita os dois extremos pedidos. Não é uma proibição absoluta, porque o B fica condicionado e não banido para sempre, e o uso privado continua permitido. Também não é uma permissão indiscriminada, porque cada condição é verificável e registrada, e a publicação final fica com o usuário.
