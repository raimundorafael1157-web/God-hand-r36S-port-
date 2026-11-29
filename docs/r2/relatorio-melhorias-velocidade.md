# Relatório: o que pode aumentar a velocidade do God Hand no R36S (2026-11-29)

Rótulos: **medido** (número de uma rodada real), **código** (lido no código), **hipótese** (ainda não medida).
Resultados do PC não valem como resultado do R36S.

## 1. Onde estamos (medido no R36H)
| build | modo | fields/s | ms/field | imagem |
|---|---|---|---|---|
| 85f280a0 | GS compute (referência) | 0,509 | 1964 | certa |
| 3d52490b | GS tradicional, carga por imageStore | 1,354 | 739 | errada (cena preta) |
| c68f7302 | GS tradicional, carga por desenho | **1,438** | **695,5** | **certa** |

O NTSC entrelaçado tem 59,94 fields/s. Hoje o jogo roda a ~2,4% disso, ou seja, precisa ficar ~42× mais rápido para tempo real. Nada abaixo promete isso: cada item vale de dezenas de por cento até ~2×.

## 2. Para onde vai o tempo (medido, c68f7302 R, 120 s, contadores do log)
- **CPU por thread:** GSThread 49% de um núcleo, GameThread 38%, IOPThread 19%. A GPU fica em média com 66% de carga.
  - O EE e o IOP não estão no limite: eles esperam o GS.
- **Tempo dentro das chamadas GL da GSThread** (inclui a espera pelo driver):

| item | vezes | tempo |
|---|---|---|
| flush do compute (uploads/CLUT pendentes) | — | 26,0 s |
| desenho (`rasterDraw`) | — | 22,8 s |
| stage→textura (decodificação) | 26.435 | 21,1 s (0,8 ms cada) |
| cargas do alvo (VRAM→textura) | 1.174 | 5,5 s |
| descargas do alvo | 1.686 | 0,3 s |

  - A linha "conversão (só CPU)" do log (24,4 s) é quase toda o mesmo desenho, contado duas vezes (**código**: o `rasterStore` chama o `rasterDraw` dentro do submit).
- **Outros custos:** VU1 nativo em 69 µs por chamada; XGKICK+GIF em 42 µs; leitura dos registradores do GIF em 213 µs por pacote.

## 3. Feito hoje (build b7fad78e, ainda não medido no aparelho)
1. **Chave da CLUT por conteúdo.**
   - **Problema (código):** a chave usava um contador que subia a cada carga de paleta, e toda textura com paleta era decodificada de novo.
   - **No PC (medido):** as decodificações caíram de 2,58% para 1,04% das primitivas, com imagem idêntica.
2. **Transferências repetidas.** Uma transferência que manda os mesmos bytes para o mesmo lugar não invalida mais as texturas. No PC foram 10.081 de 47.954 transferências.
3. **Lista de páginas por textura.** A lista de páginas lidas por cada textura agora é calculada uma vez só.
4. **Flush adiado.** Opcional, com `PS2X_GS_RASTER_LAZYFLUSH=1`; o padrão continua o flush antigo.
   - **Ideia:** só esperar o compute antes de uma leitura real da VRAM.
   - **No PC (medido):** +52% de primitivas na mesma janela de 50 s e metade das chamadas de `rasterDraw`.
   - **Problema:** muda 20 pixels do field 4945 (até 32 níveis). A causa ainda não foi achada. Pela regra, não é o padrão.
- **Teste no aparelho:** o pacote `GodHand-R2-raster-b7fad78e.zip` roda R (padrão) e L (flush adiado).

## 4. Próximas melhorias, por ordem de impacto esperado
| # | o quê | evidência | ganho esperado | risco |
|---|---|---|---|---|
| 1 | **Achar a causa dos 20 pixels do flush adiado** e torná-lo o padrão | medido no PC: metade dos `rasterDraw` e +52% de primitivas | alto: no aparelho, o flush (26 s) mais as quebras de passada de desenho | baixo, depois de achar a causa |
| 2 | **Decodificar textura direto num fragment shader**, sem compute, stage e as duas barreiras `kAllBarriers` | medido: 0,8 ms por decodificação, 21 s em 120 s | alto (hipótese: o custo fixo por decodificação domina) | médio |
| 3 | **Reaproveitar texturas e FBO** em vez de criar (`TexStorage`) e reanexar para cada textura nova | código: cada "nova" cria uma textura; há 10 mil novas por 50 s no PC | médio | baixo |
| 4 | **Menos quebras da passada de desenho no Mali.** Cada troca de FBO ou flush grava e relê o alvo de 512×448 (cor + Z) | medido no PC: 42.507 `rasterDraw` em 50 s; hipótese: no Mali, que desenha por tiles, cada quebra custa caro | alto | médio |
| 5 | **Cobrir no raster o que ainda cai no compute**, já que cada primitiva no compute força gravar e recarregar o alvo | medido: 5.360 primitivas no compute, 1.174 cargas (5,5 s) | médio | médio |
| 6 | **Pular o desenho dos fields que não aparecem na tela.** A apresentação já mostra 1 de cada 2 | medido: divisor de apresentação = 2 | até ~2× no GS (hipótese) | alto: o jogo pode ler a VRAM desses fields |
| 7 | **GS em paralelo:** separar a montagem dos vértices e o envio GL em duas threads | medido: EE e IOP esperando o GS; há 4 núcleos e só ~1,2 ocupado | médio | alto |
| 8 | **GIF: leitura dos registradores**, 213 µs por pacote (o maior custo de CPU por pacote) | medido | médio, se o GS deixar de ser o gargalo | baixo |
| 9 | **Driver:** o Mali r13p0 é antigo; vale testar o Panfrost (Mesa) no mesmo aparelho | — | desconhecido (hipótese) | alto: troca o firmware |

## 5. O que não ajuda agora
- **Otimizar o EE, o IOP e o VU1:** não ajuda enquanto o GS for o gargalo. Hoje essas threads esperam o GS.
- **Qualquer ganho com imagem errada:** não conta.
