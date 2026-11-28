# R1-A final — GS em compute shaders no GLES 3.2 (Mali-G31): referência funcional

**Status:** encerrado como **referência funcional e comparativa**. **Não é a solução definitiva**: o desempenho na
Mali-G31 é insuficiente (ver seção 3). O desenvolvimento segue no GS tradicional (vertex/fragment) e no VU1.

**Componente experimental.** O código está em `patches/R1A-gs-gles.patch`, um diff de `r0tree` para `r1tree` sobre a
base godhand-recomp @14e956a com a R0 aplicada. Ele só toca o runtime do GS: EGL/GLES, backend em GPU, shaders e
ganchos de captura. Não inclui dados do jogo, código gerado, ISO nem saves.

Rótulos: **[medido]** no aparelho, **[código]** no código-fonte, **[hipótese]** não verificado.

## 1. Build e teste final

- Build `daa0fc19…` (aarch64, R36H, ArkOS, libMali r13p0).
- O teste carrega o state da luta (field 4931). A rodada E dura 60 s com checagem de erros GL e cópia da VRAM no
  field 4945. A rodada P dura 150 s em modo normal.
- Chaves: `PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0`, mais `PS2X_GS_GL_CHECK=1` na rodada E.

## 2. Resultado

| Item | Resultado |
|---|---|
| Erros GL (`glGetError` após as chamadas-chave, rodada E inteira) | **0** [medido] |
| Erros GL (rodada P) | **0** [medido] |
| VRAM no field 4945 contra a CPU de referência (PC) | 8 páginas, **43 bytes** diferentes acima do arredondamento (≤2), em 4 MB [medido] |
| Repetibilidade (E × P) | as mesmas 43 diferenças nas duas rodadas, ou seja, determinístico [medido] |
| Memória do processo (P) | estável em ~206 MB durante 150 s (antes do conserto: 141 → 376+ MB e subindo) [medido] |
| Carga da GPU (devfreq) | 90–100% [medido] |
| Velocidade depois do state (P) | **0,567 fields/s**, **1.764 ms por field**, **0,225 fps de apresentação** (31 quadros em 137,6 s) [medido] |

Comparação:

| Caminho | fields/s | Observação |
|---|---|---|
| GS na CPU (R0) | 0,34–0,43 | imagem certa |
| GS compute com o anel persistente que falhava | 1,5–3,8 | **imagem errada**: a GPU recebia dados incompletos; não vale como ganho |
| **GS compute final (este)** | **0,567** | imagem certa, salvo 43 bytes |
| Jogo sem desenho (Fase 0) | ~4 (teto) | limite do VU1, do EE e do IOP |

### As 43 diferenças restantes
- São ~8 pixels de cor em bordas de triângulos: a página 131 tem 22 bytes, com diferença de até 94. Há mais 21 bytes
  de 5 a 12 em outras páginas [medido].
- Causa [código + hipótese forte]: o GLES não tem `double`. No GLES o Z é calculado como base inteira mais offset em
  float (`p[33..35]`), e no PC é em `double`. Em poucos pixels o teste de profundidade decide diferente.
- Para zerar a diferença seria preciso interpolar o Z com inteiros exatos no shader (emular 64 bits). **Não foi feito**,
  por decisão de não prolongar este backend. Fica registrado como limitação conhecida.

## 3. Limitações na Mali-G31 (o que se aprendeu)

1. **O driver r13p0 recusa o mapeamento persistente e coerente** (`EXT_buffer_storage` +
   `MAP_PERSISTENT|COHERENT`). Falha com 64, 8, 4, 2 e 1 MB, sempre com `GL_OUT_OF_MEMORY`, embora a extensão seja
   anunciada [medido].
2. **Depois dessa falha, cada upload cai em `glBufferData`** e esgota a memória da GPU: imagem errada e memória do
   processo crescendo [medido]. Na mesma situação, a carga da GPU ficava perto de 0%: o trabalho não era executado.
3. **Conserto:** no GLES, o anel de upload é de 16 MB (4 × 4 MB), escrito com `glBufferSubData`, sem tentar o mapa
   persistente. Variáveis:
   - `PS2X_GS_RING_MB` (padrão 16) muda o tamanho;
   - `PS2X_GS_RING_PERSISTENT=1` força a tentativa de mapa persistente.
   Uploads maiores que um pedaço (~4,3 MB, raros) vão para um buffer separado [código].
4. **O rasterizador em compute satura a GPU** (90–100%) e chega a ~0,57 field/s. O Mali-G31 não tem memória
   compartilhada dedicada: cada leitura e escrita de pixel da VRAM do PS2 (no SSBO) passa pelo cache até a DRAM. Os
   emuladores de PS2 que funcionam em Mali (AetherSX2, NetherSX2) usam o pipeline tradicional, sem compute [terceiros;
   ver `reports/God of War no R36S.md` local].
5. Outras restrições que já tinham sido contornadas [medido]:
   - máximo de 128 invocações por work group (virtualizado);
   - `readonly` em função rejeitado;
   - o compilador estoura a memória com shader grande (shader reorganizado de 54.768 para 8.734 instruções);
   - sem `double`;
   - sem framebuffer fetch.

## 4. Como reproduzir
- `scripts/r1/run_r1.sh` e `scripts/r1/GodHand - 9 GS GPU R1.sh`: teste de ~5 min no aparelho, com a pasta
  `ENVIAR` de resultados.
- `tools/r1/cmp3.py` e `tools/r1/cmp2.py`: comparação de fields e da VRAM com a referência gerada no PC
  (`PS2X_GS_VRAM_DUMP` e `PS2X_GS_FIELD_DUMP`).
- Diagnóstico:
  - `PS2X_GS_GL_CHECK=1` (erros GL);
  - `PS2X_GS_SHADOW=1` (CPU sombra com ressincronização);
  - `PS2X_GS_SELFTEST`, `PS2X_GS_FINISH_EACH`, `PS2X_GS_FLUSH_ON_STATE`, `PS2X_GS_BUFFER_STORAGE=0`.

## 5. Próximos passos (fora deste backend)
- GS tradicional em GLES 3.2: vertex e fragment shaders, cache de texturas e CLUT, blending fixo.
- Substituição nativa dos programas de malha do VU1 (`4dfe`, `2cfd`, `cd8f`), verificada com
  `PS2X_VU1_VERIFY=obs`.
