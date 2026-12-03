# Reescrita das funções quentes do God Hand (decidido pelo usuário em 30/11)

Rótulos: **medido**, **código**, **terceiros** (fonte externa), **hipótese**.

## Por que este caminho
- **Fase 0 (medido):** sem nenhum gráfico, a GameThread gasta 82,6 ms por field e para em ~6 fps. Melhorar só o
  gráfico não passa disso.
- **Celosia (terceiros, `amarqs182/celosia`, GPL-3.0):** o SotC chega a ~32 fps no R36S porque reescreveu à mão as
  funções quentes do jogo (2.666 de 9.024 funções; 91,7% das chamadas; 79,6% do tempo da thread do jogo em código
  nativo), cada uma provada igual à original por teste diferencial, e trocou GS/VU1/VIF por um renderizador próprio.
  O recompilador "enxuto" (cache de registradores) deu menos de 1% para eles.
- O God Hand tem nomes em 4.452 das 10.603 funções geradas (código): `cModel_Trans`, `ObjTrans`, `MoveObj`,
  `IK_InverseKinematics`, `sceVu0*`...

## As três ferramentas
1. **Perfil das funções do jogo** (`PS2X_GUEST_PROFILE=<arquivo>`, `include/ps2_guest_profile.h`; feito 30/11): uma
   thread lê 1.000 vezes por segundo o `pc` e o `ra` do contexto do EE que está rodando e, com `PS2X_PROF=2`, a seção
   da GameThread (ee, vu1, gif, vif, gs-wait...). `tools/reescrita/perfil_funcoes.py` dá os nomes: tempo próprio de
   cada função, quem a chama e quanto VU1/GIF/espera ela dispara.
2. **Registro das funções nativas:** cada função reescrita entra no lugar da recompilada pelo endereço, pela tabela de
   despacho (`FunctionHooks::replace`, que já existe em `src/godhand/function_hooks.h`). Variável para desligar todas
   e para deixar algumas de fora.
3. **Teste diferencial:** na chamada testada, guarda registradores, os 32 MB da RAM e a scratchpad; roda a nativa;
   guarda o resultado; restaura; roda a recompilada (que segue valendo) e compara retorno (v0, v1, f0), os
   registradores que a função tem de preservar (s0–s7, fp, gp, sp, ra) e cada byte de memória. Todas as chamadas no
   começo, depois uma a cada N. **0 diferenças** é a condição para uma função ficar ligada.

## Como cada função é feita
1. Escolher pelo perfil do aparelho (tempo próprio, não as que só disparam VU1/espera).
2. Ler o código gerado (comentários com cada instrução MIPS) e a desmontagem; escrever a versão em C++ que faz o mesmo
   trabalho, lendo e escrevendo a RAM do jogo do mesmo jeito.
3. Teste diferencial no PC até 0 diferenças; RAM do EE igual byte a byte em +300/+900 fields (método da Fase 0).
4. Pacote no aparelho com a função ligada e desligada (rodadas intercaladas).

## Critérios
- Uma função só fica se: 0 diferenças no teste diferencial, quadro 4945 certo, e ganho medido (ou neutra e
  necessária para outra).
- Revisão a cada lote: se o tempo próprio do jogo não cair como o perfil previa, parar e reavaliar.
- O tempo que as funções **disparam** (VU1, GIF, VIF, espera do GS) não sai com esta reescrita: precisa do
  renderizador nativo (fase seguinte, a decidir).

## Estado
- 30/11: perfil feito e validado no PC (no PC a GameThread passa 96% esperando o GS: a lista certa vem do aparelho).
  Sinal no PC (hipótese): `func_002B4BC0` (10 instruções: lê um byte e chama outra), chamada pela `main`, com 18,7% do
  tempo próprio do jogo: pode ser o laço de espera da `main`.
- Pacote **GodHand-R2-raster-68896935.zip** (~4 min): G (perfil das funções + IOP real) e D (thread do GS e GPU).
- 30/11: **registro e teste diferencial feitos** (`include/runtime/godhand_nativas.h`,
  `src/lib/Kernel/godhand_nativas/`; instalados em `PS2Runtime::run`, com a tabela do jogo completa). Desligados por
  padrão: `PS2X_NATIVAS=1` liga, `PS2X_DIFFTEST=all` testa. Todo o código está em `patches/R2-reescrita.patch`.
- **1ª nativa: `sceVu0MulMatrix` @0x30A2E0** (escolhida para provar o caminho, não pelo ganho). PC, 60 s de luta,
  `PS2X_DIFFTEST=all PS2X_DIFFTEST_ALLREGS=1` (medido): 97.000 chamadas, **297 checagens completas, 297 iguais, 0
  diferentes** (todos os registradores, VU0 e os 32 MB de RAM).
- **Cuidado para as próximas:** o teste roda a nativa e depois a recompilada. Uma nativa que chama outras funções do
  jogo com efeito fora da RAM (DMA, GS, IOP, temporizadores) faria esse efeito duas vezes. Começar pelas funções que
  não chamam outras (folhas) e, nas outras, só quando as chamadas forem a funções sem esse efeito.
