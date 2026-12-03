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
