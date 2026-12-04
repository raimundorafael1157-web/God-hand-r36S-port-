# Receita do SotC para o God Hand (decisão do usuário em 03/12/2026)

Decisão: seguir o método do port do Shadow of the Colossus no R36S (Celosia, fork amarqs182, GPL-3.0). Sem trocar de
método no meio. Meta: 30 FPS de jogo (60 fields/s, 16,7 ms por field) no R36H.

Fonte: `research_notes/Shadow of the Colossus no R36S/`, `research_notes/Ports de SotC Guitar Hero e RE4/` e
`reports/Ports de SotC Guitar Hero e RE4.md` (terceiros, números autodeclarados).

## A conta (medido no R36H)
| parte | hoje | para 30 FPS |
|---|---|---|
| gráfico (thread do GS ~213 + VU1 ~109 + GIF/VIF ~38 ms) | ~360 ms/field | fora da emulação, em thread própria |
| CPU do jogo sem gráfico (Fase 0) | 82,6 ms/field | ≤ ~16 ms/field |

## Os passos da receita, em ordem de peso
1. **Renderizador nativo** (o que mais pesa: ~360 ms).
   - O jogo manda o quadro inteiro por `func_0031A538` (código).
   - O gancho percorre a lista (OT) e desenha os modelos direto em GLES, sem VU1/VIF/GIF/GS.
   - Thread de render própria, desenhos agrupados (custo do driver ~30–42 µs por desenho, terceiros), texturas em
     cache por conteúdo.
   - Ordem: personagens (`cd8f`/`4dfe`) → cenário (`2cfd`) → 2D/HUD → efeitos.
   - O que não for coberto segue pelo GS atual, na ordem certa.
2. **Funções quentes do jogo reescritas à mão em C++** (SotC: ~350 funções; 66% da thread do jogo em código feito à mão).
   - Escolha pelo perfil do aparelho (rodada G).
   - Árvores inteiras (pai e filhas juntos), para as chamadas não passarem pelo despacho.
   - Cada uma com teste diferencial: 0 diferenças é a condição para ficar ligada.
3. **Áudio e IOP no host.** Tirar o RPC do som do caminho, como o SotC fez com o driver de som.
4. **Compilação para o Cortex-A35.**
   - Sem logs nem instrumentação no binário do aparelho.
   - `-mtune=cortex-a35`, PGO gravado no aparelho, funções quentes ordenadas.
   - SotC: 31→33 fps só com a remoção da instrumentação; +2 fps por rodada de PGO (terceiros).
5. **Ritmo:** lógica travada em 30 (1 quadro a cada 2 vblanks) e espera ociosa que dorme em vez de girar.

## Regras que continuam valendo
- Imagem primeiro (field 4945).
- Cada mudança atrás de variável, desligada por padrão, até passar no aparelho.
- Pacotes com várias mudanças.

## Fase 1 do plano do Celosia: a main não gira no laço de espera (03/12)
- **O que eles fizeram (terceiros, `docs/native_port_plan.md` do Celosia):** "no core spun by SotC's idle loop", e
  depois medir a thread do jogo sozinha. O `EeScheduler::idleWait` deles dorme até o próximo evento.
- **No God Hand (código):** quem gira é a própria `main` (`func_0030AC40`), em dois laços que chamam `func_002B4BC0`
  (serviço do middleware) e conferem o contador de vblank em `0x753D80`:
  - 0x30AD98: alvo na palavra em `s0+0x570`;
  - 0x30ADD8: alvo no byte em `s0+0x569`. É o que gira na luta.
- **Adaptação (`PS2X_ESPERA_OCIOSA=1`, `patches/R2-espera-ociosa.patch`, desligada por padrão):** o serviço roda
  igual. Se o contador ainda não chegou ao alvo, a thread do jogo dorme até o próximo vblank (`eeWaitVSyncTicks`) e
  volta no `jal` do laço.
- **PC (medido, 100 s, rodadas em paralelo):**
  - quadro 4945 **idêntico** ao padrão (0 pixels diferentes);
  - `func_0030AC40` + `func_002B4BC0` saíram do perfil (eram 25% do tempo próprio do jogo);
  - ~3,5 esperas de vblank por segundo.
  - O PC é limitado pelo GS (90% da GameThread esperando o GS), então fields/s no PC não mostram o ganho. Quem mede é o aparelho.
- **Pacote GodHand-R2-raster-d7bbcc71.zip** (~6,5 min): N, E, EC (E + cache de texturas), N2, E2, G (perfil com a espera ligada).

## Fases 2–4: a lista de desenho é quase toda estática (03/12; medido no PC; `tools/fase1/unpack_origem.py`)
O renderizador nativo do Celosia no R36S (código, `native_renderer.h`) sobe cada malha e cada textura para a GPU
**uma vez**, guardada por id, e a cada quadro só manda "desenhe a malha X com a matriz Y". O GS emulado não desenha
nada (`PS2X_GS_NODRAW`). Para isso funcionar no God Hand, os dados precisam ficar parados na RAM entre quadros.

| | +40 → +80 fields | +80 → +160 fields |
|---|---|---|
| bytes da lista por quadro | 3.777 KB | 3.632 KB |
| vindos de REF (dados fora da cadeia: malha, textura) | **3.599 KB (95%)** | **3.449 KB (95%)** |
| montados no quadro (CNT/NEXT/CALL: matrizes, registradores) | 178 KB | 181 KB |
| blocos REF no mesmo endereço | 7.192 de 7.196 | 7.232 de 7.280 |
| ... e com os mesmos bytes | **7.001 (97%)** | **7.041 (97%)** |

- **Leitura (medido):** 95% do que o jogo manda por quadro são blocos fixos na RAM (malhas e texturas dos modelos),
  97% deles iguais byte a byte entre quadros. Só ~180 KB por quadro mudam: matrizes e estado.
- É o mesmo caso do SotC: dá para converter cada bloco **uma vez** (vértices para um VBO, textura para uma textura
  GL), guardar pelo endereço + conteúdo e, a cada quadro, só desenhar com as matrizes novas.
- **Próximo:** ligar cada `MSCAL` da lista ao bloco REF de vértices que ele lê e às matrizes que vieram no quadro.
  Depois, o desenho nativo dos personagens (`4dfe`/`cd8f`) em GLES, atrás de uma variável, com o quadro 4945.

### Texturas: de onde vêm (03/12; medido no PC; `tools/fase1/tex_origem.py`, dump +40)
- 405 `TEX0` no quadro. Só **176 (43%)** apontam para o início de um upload do mesmo quadro. Os outros usam texturas que
  ficaram na VRAM de quadros anteriores (ex.: TBP 0x2800, 0x3800) ou partes de uploads maiores.
- Paletas: 389 de 398 têm upload no próprio quadro.
- **Adaptação:** no SotC a textura sai direto do upload. Aqui ela sai da VRAM, decodificada **só quando o conteúdo
  muda** (o cache por conteúdo de 03/12, `PS2X_GS_RASTER_CONTENTGEN`). O que ainda o invalidava era o GS emulado
  desenhando nas páginas. Com o desenho nativo (GS sem desenhar), sobram só os uploads, e 90–100% deles repetem bytes.

### Como fica o renderizador nativo do God Hand (adaptado do `native_renderer` do Celosia)
1. **Leitor da lista** em `func_0031A538`, no lugar do envio da cadeia ao VIF1. Percorre a OT no lugar, sem copiar,
   como o `Vif1Walker` deles.
   - UNPACK de malha (REF): id = endereço + conteúdo. Convertido para VBO **uma vez**.
   - UNPACK do quadro (matrizes, ossos, cabeçalho): lido a cada quadro.
   - DIRECT: registradores do GS e uploads seguem para o GS (VRAM e estado).
2. **MSCAL dos 4 programas conhecidos** (`2cfd`, `4dfe`, `cd8f`, `390a`): vira um desenho nativo. Malha guardada,
   matrizes do quadro, conta no vertex shader (pele de 3 ossos, projeção), textura do cache por conteúdo.
3. **2D e efeitos** (GIF direto): desenhados pelo mesmo renderizador, com o estado do GS.
4. **GS sem desenhar** (como o `PS2X_GS_NODRAW` deles): registradores, uploads e sinais continuam; o raster não.
5. Variável `PS2X_NATIVO=1`, desligada por padrão. Prova: quadro 4945 contra a referência.

### Pacote de desenho de um modelo (03/12; medido no PC; `tools/fase1/pacote.py <ramdump> <n-ésima execução> <tags>`)
Equivale ao "Draw packet" do `native_renderer_map.md` do Celosia (CALL registradores, REF bloco de vértices, MSCAL).
No God Hand, cada lote de um objeto `cd8f` é:

| tag | dados | o que é |
|---|---|---|
| CNT 2 qw (na cadeia do quadro) | UNPACK V4-32 ×2 → qword 0 (+TOPS) | cabeçalho do lote (tag GIF) |
| REF 20 qw → `0x128c0b0` (fixo) | UNPACK V4-16 ×40 → qword 2 | posições (inteiro × 0,01) |
| REF 10 qw → `0x128c9e0` (fixo) | UNPACK V4-8 ×40 (sem sinal) → qword 3 | cores |
| REF 10 qw → `0x128c610` (fixo) | UNPACK V2-16 ×40 → qword 4 | UV 4.12 |
| REF 0 qw | MSCNT | roda o programa já carregado |

- Os lotes de um objeto vêm em sequência. As matrizes (qwords 0–12 de `cd8f`; 192+ de `2cfd`/`4dfe`) chegam antes,
  num UNPACK do quadro seguido de MSCAL. Os registradores de textura (TEX0, ALPHA...) chegam num DIRECT antes do
  objeto.
- **Para o desenho nativo:** o id da malha é o trio de endereços REF (+ o conteúdo). Ela é convertida uma vez para um
  VBO. A cada quadro só entram as matrizes e o estado do GS.

### Passo 1 do renderizador nativo: o leitor da lista (03/12; `patches/R2-nativo-lista.patch`)
- Adaptado do `Vif1Walker` do Celosia: percorre a cadeia de DMA do VIF1 onde ela está, sem copiar, no momento do
  envio do canal 1 (`ps2_memory.cpp`). `PS2X_NATIVO_LISTA=<arquivo>` grava cada execução do VU1 e cada UNPACK no
  formato do rastreio do interpretador. Desligado por padrão.
- **Teste diferencial (medido, PC, luta):** `tools/fase1/compara_lista.py` contra `PS2X_VU1_TRACE` na mesma rodada:
  **10 de 10 quadros iguais**, 10.913 linhas cada (programa, endereço do código, opcode, quantidade, destino e origem
  dos dados de cada UNPACK).
- **Próximo:** a partir dessas linhas, montar por lote a malha (REF de posição, cor, UV; ossos), guardar uma vez e
  desenhar em GLES com as matrizes do quadro.

### Passo 2a: cache das malhas (03/12; medido no PC, luta, 40 s; linha `S` do `PS2X_NATIVO_LISTA`)
| por quadro | valor |
|---|---|
| blocos de malha (UNPACK de REF) | 7.351 (1.504 KB) |
| iguais ao quadro anterior | **6.798 (92,5%)** |
| reaproveitados no mesmo quadro (mesmo bloco desenhado de novo) | 375 (5,1%) |
| mudam todo quadro | 178 (2,4%) |
| blocos no cache | 7.352 (não cresce) |
| tempo do leitor + conferência por conteúdo (PC, com o arquivo de texto) | 2,6–3,2 ms |

- **Leitura (medido):** 97,6% dos blocos de malha de um quadro já estão no cache, prontos. Só ~178 blocos mudam e
  precisariam ser convertidos de novo a cada quadro. Falta ver quais são: malha animada pela CPU (cabelo, roupa) ou
  efeitos (hipótese).
- O custo no R36H ainda não foi medido. A conferência por conteúdo lê os 1,5 MB todo quadro; se pesar, dá para trocar
  por marcação de escrita na RAM.

### Passo 2b: a memória do VU1 montada pelo leitor (03/12; medido no PC)
- O leitor aplica os UNPACKs com as mesmas regras do VIF do runtime (STCYCL, OFFSET/BASE/TOPS com buffer duplo,
  STMOD/STROW), sem copiar a cadeia. `PS2X_NATIVO_SNAP=<arquivo> PS2X_NATIVO_SNAP_FIELDS=<de>,<até>` grava a memória
  antes de cada execução (formato do `PS2X_VU1_SNAP` + máscara dos qwords escritos desde a execução anterior).
- **Teste diferencial (medido, field 4945, `tools/fase1/compara_vumem.py`):** **1.836 de 1.836 execuções iguais** ao
  VIF do runtime (programa, TOP e os 250.088 qwords escritos no quadro). Nenhum UNPACK fora do caminho comum
  (`sem_suporte 0`).
- Com isso o leitor tem, para cada lote, exatamente o que o microprograma lê: matrizes, ossos, cabeçalho e vértices.
  **Próximo:** desenhar em GLES a partir disso, com a malha guardada uma vez.

### Passo 3 (desenho): como o leitor entra no lugar do VIF (03/12; código, desenho a fazer)
**Hoje (código):** no envio do canal 1, `ps2_memory.cpp` copia a cadeia inteira (~3,7 MB) para um buffer. O worker
assíncrono passa por `processVIF1Data`. Cada MSCAL/MSCNT chama `m_vu1.execute/resume`, que usa o nativo
(`native4dfeReplace`) nos programas conhecidos, e o XGKICK leva os vértices ao GS.

**Modo nativo (`PS2X_NATIVO=1`; adaptado do `Vif1Walker` + `SOTC_NATIVE` do Celosia):**
1. **Sem a cópia:** o leitor monta um fluxo compacto, igual ao `Vif1Compactor` deles: os VIFcodes, os DIRECT e os
   UNPACK do quadro (matrizes, cabeçalhos, ~180 KB). Os UNPACK de malha em REF já guardada viram uma referência
   (id da malha).
2. **Programas conhecidos** (`cd8f`, `2cfd`, `4dfe`, `390a`): no MSCAL/MSCNT, nada roda no VU1. Vai ao GS, na ordem,
   uma operação "desenhe a malha id com estas constantes": matrizes, ossos e cabeçalho, tirados da memória que o
   leitor montou (já conferida: 1.836 de 1.836). As constantes do MSCAL valem para os MSCNT seguintes, como os
   registradores do VU1.
3. **GS na GPU:** a malha sobe para um VBO **uma vez**, pelo id. A conta (pele de 3 ossos, projeção, UV, cor) vai no
   vertex shader, a mesma do compute da "malha na GPU" de 30/11. Lotes seguidos com o mesmo estado viram um desenho
   só, como no Celosia (eles foram de ~3.700 para ~720 desenhos por quadro).
4. **Programas desconhecidos:** a memória do leitor é copiada para o VU1, e o programa roda como hoje.
5. **Prova:** quadro 4945 contra a referência e `PS2X_GS_GLCHECK=1`. Depois, o pacote do aparelho com N × nativo.

### Passo 3a: o lote do cd8f (cenário) vai ao GS como malha nativa (03/12; `patches/R2-nativo-cd8f.patch`)
- **Código:** `PS2X_NATIVO_CD8F=1` (desligado por padrão). No MSCNT do cd8f, o lote vai ao GS como "malha nativa", com
  cabeçalho `CD8F`: projeção vf1–4, clip vf9–12, vf21, vf23, vf26, I, qwords 8–9 (neblina) e os registros de 3 qwords.
  O GS faz a conta (`GSNativeMesh::computeCd8f`) e desenha como faixa, sem o XGKICK nem a leitura do GIF. O VU1 ainda
  roda a conta exata, para o estado dele seguir igual. Por enquanto a conta fica na CPU da thread do GS; o shader da
  GPU recusa o `CD8F`.
- `PS2X_NATIVO_CD8F_CHECK=1` confere a conta do GS contra a saída exata do VU1, vértice por vértice.
- **Medido no PC (luta, 70 s):** 754.193 vértices, **99,976% idênticos**. ST, RGBA, XY, Z e neblina batem em todos.
  Só a marca ADC difere em 183 vértices: o sinal do produto vetorial em triângulos quase sem área, porque o VU1
  arredonda para zero.
- **Imagem (medido no PC):**
  - quadro 4945 com o modo ligado contra a referência: 0,097% dos pixels acima de 16, igual ao padrão;
  - ligado contra o padrão: 0,01% dos pixels diferem, no máximo 8;
  - `PS2X_GS_GLCHECK=1`: 0 problemas em 100.000 desenhos.
- **Falta, para a receita valer:**
  - a conta na GPU com a malha guardada uma vez;
  - lotes juntos;
  - o VU1 parar de rodar a conta;
  - o leitor no lugar do VIF.
  O ganho só vem com essas peças. A malha na GPU sozinha, no 4dfe, deu −4% no aparelho (30/11).

### Passo 3b: a conta do cd8f na GPU, malha guardada uma vez (03/12; mesmo patch)
- **Código:** com `PS2X_NATIVO_CD8F=1`, o lote do cd8f vai ao compute shader da malha.
  - Os registros dos vértices ficam numa guarda na GPU (16 MB), achados pelo conteúdo. Sobem **uma vez**, como o
    `uploadMesh` do Celosia.
  - Cada lote manda só o cabeçalho (22 qwords: matrizes e constantes).
  - Quando a guarda enche, ela recomeça.
- **Medido no PC (luta, 60 s):**
  - lotes: 58.582 acharam a malha guardada e só 441 eram novos (**99,25%** reaproveitados);
  - envio de malhas: 0,7 MB no total;
  - média de 32,7 vértices por lote, 0,17 ms por dispatch;
  - `GLCHECK`: 0 problemas em 120.000 desenhos.
- **Imagem (medido no PC):**
  - quadro 4945 contra a referência: 0,097% acima de 16, igual ao padrão;
  - ligado contra o padrão: 0,06% dos pixels diferem, no máximo 9.
- **Ainda falta:**
  - lotes juntos num desenho só;
  - o VU1 parar de fazer a conta (hoje ele ainda roda a exata);
  - o leitor no lugar da cópia e do VIF.

### Passo 3c: lotes de malha juntos no mesmo desenho (03/12; `PS2X_NATIVO_JUNTA=1`; mesmo patch)
- **Medido no PC** (`PS2X_GS_RASTER_RUNWHY=1`):
  - **Antes:** 74,4% dos lotes do cd8f já entravam no run anterior (mesmo estado, mesmo desenho). Dos que abriam run
    novo, 11.333 eram por "pendência" (upload de CLUT ou textura no meio) e 2.635 por serem o primeiro depois de um
    flush.
  - **Mudança:** o lote de malha não fecha o run na pendência. O próximo pedido comum ainda fecha.
  - **Depois:** runs novos por lote caíram de 25,6% para **20,2%**. O resto é textura que muda de verdade (8.331)
    ou o primeiro run do flush.
- **Imagem:** quadro 4945 **idêntico** ao do modo sem junção (0 pixels). `GLCHECK`: 0 problemas.

### Passo 3d: o VU1 para de fazer a conta do lote (03/12; `PS2X_NATIVO_SEMVU=1`; mesmo patch)
- **Código:** com o lote na GPU, o VU1 roda a conta exata só nos **4 últimos** vértices, e os outros são pulados. O
  estado final depende só deles: telas nos qwords 20 e 21, clip dos últimos 4 e registradores.
- **Conferência** (`PS2X_NATIVO_SEMVU_CHECK=1`; medido no PC, 40.960 lotes): vf, vi, ACC, Q/P/I, clip, MAC e a
  memória fora da saída do lote são **idênticos em todos**. Difere só o status acumulado (sticky) dos vértices pulados,
  e nenhum dos 4 programas do VU1 da luta lê ou escreve esse status: 0 FSAND/FSEQ/FSOR/FSSET (código, varrido com
  `PS2X_VU1_FSCAN=1`). Que o EE também não lê é **hipótese**.
- **Medido no PC, tudo junto** (`CD8F` + `JUNTA` + `SEMVU`):
  - quadro 4945 contra o padrão: 0,06% dos pixels diferem, no máximo 9; contra a referência, 0,097% acima de 16,
    igual ao padrão;
  - `GLCHECK`: 0 problemas;
  - conta do VU1 (todos os programas nativos): 6,92 → **5,30 µs por chamada**.
  O PC é limitado pelo GS (a entrega ao GS espera a fila), então o tempo total só vale medido no aparelho.

### Revisão do código (03/12; pedido do usuário)
Revisei espera ociosa, leitor da lista e cd8f nativo (passos 3a–3d).
- **Espera ociosa:** confere com o código do jogo (código). Os dois laços comparam o contador de vblank de 32 bits sem
  sinal (`sltu`) com o alvo, e o do segundo é um byte (`lbu`), igual ao que o gancho faz. Nada a corrigir.
- **Corrigidos:**
  1. cd8f: o lote só vai ao GS como malha se o tag GIF tiver EOP. Sem EOP, o pacote continuaria depois do lote e o
     resto seria perdido. Medido: a quantidade de lotes ficou igual.
  2. Guarda das malhas na GPU: confere o conteúdo além do hash de 64 bits. Uma colisão vira malha nova, não malha
     errada.
  3. `PS2X_NATIVO_CD8F_CHECK` não confere lotes da conta curta (`SEMVU`), que não têm a saída dos vértices pulados.
  4. Leitor da lista (só diagnóstico): o hash do bloco não lê além dos 32 MB da RAM.
- **Limite conhecido, não corrigido:** o leitor da lista não trata UNPACK com máscara nem com cl < wl (conta em
  `sem_suporte`; medido 0 na luta). Com cl < wl, ele também avançaria errado no fluxo. Precisa ser tratado antes de
  o leitor substituir o VIF.
- **Depois das correções (medido no PC):**
  - conferência: 1.507.686 vértices, 99,94% idênticos; só a marca ADC difere;
  - lotes na malha: 441 novos e 58.574 achados, iguais a antes;
  - quadro 4945 **idêntico** ao de antes da revisão (0 pixels diferentes);
  - `GLCHECK`: 0 problemas;
  - o binário ARM compila.

## Resultado no aparelho: pacote b2a429e0 (04/12)

Rodadas de 55 s, janela a partir do field 4945. Tudo **medido**.

| rodada | mudança | fields/s | ms/field | quadros/s | conta da VU (µs/chamada) | 4dfe por chamada (µs) |
|---|---|---|---|---|---|---|
| N | controle | 2.260 | 442.5 | 1.13 | 70.3 | 87–94 |
| E | espera ociosa | 2.197 | 455.1 | 1.01 | 72.9 | 104 |
| C | cd8f na GPU | 2.194 | 455.8 | 1.01 | 72.7 | 233 |
| CJ | cd8f + junta | 2.168 | 461.3 | 0.97 | 71.1 | 234 |
| CS | cd8f + sem VU | 2.176 | 459.6 | 0.83 | 58.7 | 220 |
| T | tudo junto | 2.259 | 442.7 | 0.95 | 59.7 | 244 |
| N2 | controle (A/A) | 2.217 | 451.1 | 1.02 | 70.7 | 94 |
| T2 | tudo junto (A/A) | 2.173 | 460.3 | 0.88 | 60.4 | 235 |

- Ruído A/A: N×N2 = 2%; T×T2 = 4%. Nenhuma mudança saiu do ruído.
- Imagem: o quadro 4945 é idêntico em C/CJ/CS/T/T2. Contra N, a diferença é de 0,04% dos pixels (máximo 8), igual ao PC. Contra a referência, todas as rodadas dão 0,079% acima de 16.
- Com o cd8f ligado, o custo de cada chamada 4dfe passa de cerca de 94 para cerca de 235 µs (+140 µs). A parte "XGKICK+GIF" vai de 14–20 para 130–180 µs por chamada.
  - **Hipótese:** o custo vem de montar o pacote cd8f na CPU (cópia dos registros, hash e comparação da guarda das malhas). Confirmar com cronômetro antes de mexer.
- SEMVU corta a conta da VU de cerca de 72 para cerca de 60 µs por chamada (−17%), mas o ganho some no custo acima.
- Temperatura: N e E rodaram com a CPU a 1512 MHz o tempo todo. Do CJ em diante, a temperatura passou de 80 °C e a CPU caiu às vezes para 1008–1296 MHz. As rodadas finais estão penalizadas; o par A/A ajuda a medir isso.
- Falta o `r1-C-monitor.txt` desta rodada. O que estava no upload era de 29/11 e foi descartado.

## Pacote com tudo: a6b0d3bc (04/12)
Pedido do usuário: juntar num pacote só tudo o que dá para testar. São 10 rodadas de 55 s (~10 min), na ordem N, T, G, V, P, M, N2, T2, D, F.

| rodada | variável | PC: quadro 4945 contra N (medido) | GLCHECK |
|---|---|---|---|
| G | `PS2X_GS_RASTER_CONTENTGEN=1` (cache de texturas por conteúdo) | idêntico | 0 problemas |
| V | `PS2X_NATIVAS=1` (`sceVu0MulMatrix`, `func_002A3930`) | 0,01% dos pixels, máx 8, 0% > 16 | 0 |
| P | `PS2X_PIN=auto` (novo fora do modo bench; `patches/R2-pin-janela.patch`) | máx 1 (ruído) | 0 |
| M | `PS2X_MTVU=1` (VU1 em thread própria) | idêntico | 0 |
| T | receita SotC + G + V + P + M | 0,05–0,06% dos pixels, máx 9–20, 0% > 16; contra a referência 0,097% > 16 (igual ao N) | 0 |

- **D (diagnóstico):** `PS2X_PROF=2` + `PS2X_GS_WAIT_STATS=1`. Mostra a GameThread por seção e a thread do GS por comando e espera.
- **F (diagnóstico):** `PS2X_GUEST_PROFILE` a partir de 25 s. É o perfil das funções do jogo, medido no próprio aparelho, e vai para o arquivo `r1-F-perfil.txt`.
- **P:** fixa a GameThread e a GSThread. A IOPThread não é fixada, porque a biblioteca do IOP não é recompilada pelo `build-arm` (código). O patch fica registrado.
- **M no PC (medido; o PC não é o R36S):** a conta do 4dfe vai a 6,4 µs por chamada, contra ~150 µs no N, onde ela inclui a espera da fila do GS. Na mesma duração, o M fez 3,7x mais chamadas.
- **Hipótese:** o VU1 em thread própria tira a espera do GS de dentro da GameThread. No PC isso piorou em 28/11, mas na época ainda não havia o VU1 nativo.
