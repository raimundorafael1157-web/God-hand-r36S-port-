# Fase 1 — protótipo de análise local das rodadas (2026-11-29)

## Arquivos
- `tools/ia/analisar_rodada.py` (novo), `tools/ia/comparar_quadros.py` (novo), `tools/ia/README.md`
- `docs/ia/fase1-hashes-antes.txt`: SHA-256 de 200 arquivos de referência registrados antes de qualquer trabalho
- `.gitignore`: + `analises/`
- Locais, não versionados: `analises/historico/<rodada>/ENVIAR` (cópias dos anexos), `analises/referencias/pc-compute-gsfield-4945.ppm`, `analises/validacao-fase1/`

Nada do emulador, renderizadores, build, runtime ou configurações do Claude Code foi alterado.

## Validação (medido, rodadas históricas reais)
| rodada | valor conhecido | analisar_rodada.py |
|---|---|---|
| 3d52490b R | 1,354 fields/s, 739 ms/field | 1,3538 fields/s, 738,6 ms/field |
| 85f280a0 C | 0,51 fields/s | 0,5093 fields/s, 1963,7 ms/field |
| 85f280a0 R | ≈1,368 fields/s | 1,3677 fields/s, 731,1 ms/field |

Quadros (comparar_quadros.py vs cmpppm.py antigo, mesma referência do PC):
| teste | cmpppm antigo | novo |
|---|---|---|
| 85f280a0 C | 0,00% / media 1,0 | 0,00% / 0,000% / 1,00 |
| 85f280a0 R | 98,31% 91,30% 100,7 | 98,31% / 91,300% / 100,74 |
| 3d52490b T | 97,20% 91,58% 102,3 | 97,20% / 91,575% / 102,34 |

As 5 rodadas (f4b95eba, 54c3a833, daa0fc19, 85f280a0, 3d52490b) foram processadas com código de saída 0 e "entrada intacta: sim". Depois: 200/200 hashes de referência iguais aos registrados antes.

## Limitações
- CPU por thread supõe USER_HZ=100 (não lido do aparelho).
- Extração de linhas do log por expressões fixas; formato novo de log exige ajustar `CHAVES`.
- "Erros" agrupa por padrão de texto (`failed`, `ERROR`…): inclui avisos benignos do raylib/DRM.
- Rodada sem field ≥ 4945 (f4b95eba F) é marcada com erro em vez de número.
- A referência de quadro é uma só (PC compute, field 4945); quadros de outros fields são comparados com ela só se `--ref` apontar para uma pasta com o mesmo nome.
