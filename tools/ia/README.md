# tools/ia — análise das rodadas do R36H

Só leem as entradas; não tocam no emulador, nos renderizadores nem na compilação.

| script | entrada | saída |
|---|---|---|
| `analisar_rodada.py ENVIAR/ ou .zip [--ref quadro.ppm] [--desde 4945] [--saida PASTA]` | pasta ENVIAR ou zip | `analises/rodadas/<data>-<nome>/` (nunca sobrescreve: cria `-2`, `-3`…): `relatorio.md`, `resultado.json`, `manifesto.txt` (SHA-256 da entrada), `bruto/` (cópia), `dumps/` (extraídos) |
| `comparar_quadros.py REF TESTE [--limiar 16] [--json]` | PPM/PNG/VRAM .bin, arquivos ou pastas | linha por par; código 2 se faltar arquivo |

Métodos (os mesmos dos relatórios anteriores):
- fields/s = (último field − primeiro field ≥ 4945) / tempo entre esses dois registros do `present.csv`; ms/field = inverso; quadros/s = registros apresentados na mesma janela / tempo.
- quadro: d = maior |ΔR,ΔG,ΔB| por pixel; diferentes = d>0; acima do limiar = d>16; média = soma de d / pixels diferentes.
- CPU por thread = Δ(utime+stime) entre a primeira e a última amostra do monitor, supondo USER_HZ=100.

`analises/` está no `.gitignore` (contém quadros do jogo).
