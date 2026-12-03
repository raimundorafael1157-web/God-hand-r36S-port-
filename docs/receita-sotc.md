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
