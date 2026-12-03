#!/usr/bin/env python3
# PS2X_PROF=2: contadores por seção da GameThread SEM o modo bench (o bench roda sem janela e sem GPU, e o GS cai para
# a CPU). O relatório periódico do raster imprime a divisão do intervalo: "[gs-prof] GameThread ...". dispatch e sched
# são amostrados e aparecem dentro de ee nesta linha (o bench é que separa).
import sys
root = sys.argv[1] + "/runtime/ps2xRuntime/"
def edit(nome, pares):
    p = root + nome
    s = open(p, encoding="utf-8").read()
    for old, new in pares:
        if s.count(old) != 1:
            sys.exit(f"{nome}: trecho não encontrado: {old[:70]!r}")
        s = s.replace(old, new)
    open(p, "w", encoding="utf-8").write(s)
    print("ok", nome)
edit("include/ps2_prof.h", [(
    '        return bench && std::strcmp(bench, "1") == 0 && prof && std::strcmp(prof, "1") == 0;',
    '        // PS2X_PROF=2: sem o modo bench (R2: medir com o GS raster na GPU; o relatório sai no [gs-prof] do raster)\n'
    '        if (prof && std::strcmp(prof, "2") == 0)\n'
    '            return true;\n'
    '        return bench && std::strcmp(bench, "1") == 0 && prof && std::strcmp(prof, "1") == 0;')])
edit("src/lib/gs/gpu/gs_gpu_raster.inc", [(
    '        std::fprintf(stderr, "[gs-raster] flush por motivo (vezes/vazios/ms):");\n',
    '        {   // R2: PS2X_PROF=2 -> divisao da GameThread neste intervalo (contadores do ps2_prof.h, sem o modo bench)\n'
    '            static uint64_t prev[ps2x_prof::Count] = {};\n'
    '            uint64_t cur[ps2x_prof::Count] = {}, sw = 0u;\n'
    '            ps2x_prof::snapshot(cur, sw);\n'
    '            uint64_t tot = 0u;\n'
    '            for (int i = 0; i < ps2x_prof::Count; ++i)\n'
    '                tot += cur[i] - prev[i];\n'
    '            if (tot > 0u)\n'
    '            {\n'
    '                std::fprintf(stderr, "[gs-prof] GameThread:");\n'
    '                for (int i = 0; i < ps2x_prof::Count; ++i)\n'
    '                    std::fprintf(stderr, " %s=%.1f%%", ps2x_prof::kNames[i], 100.0 * double(cur[i] - prev[i]) / double(tot));\n'
    '                std::fprintf(stderr, "\\n");\n'
    '            }\n'
    '            for (int i = 0; i < ps2x_prof::Count; ++i)\n'
    '                prev[i] = cur[i];\n'
    '        }\n'
    '        std::fprintf(stderr, "[gs-raster] flush por motivo (vezes/vazios/ms):");\n')])
p = root + "src/lib/gs/gpu/gs_gpu_backend.cpp"
s = open(p, encoding="utf-8").read()
if '#include "ps2_prof.h"' not in s:
    i = s.find("\n", s.find("#include")) + 1
    s = s[:i] + '#include "ps2_prof.h" // R2: PS2X_PROF=2 no relatorio do raster\n' + s[i:]
    open(p, "w", encoding="utf-8").write(s)
    print("ok include")
