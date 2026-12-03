#!/usr/bin/env python3
# Diagnóstico do verificador: registra, uma vez por programa, quantos blocos SSBO ele tem e se as funções carregaram.
import sys
p = sys.argv[1] + "/runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_raster.inc"
s = open(p, encoding="utf-8").read()
old = "        if (gl().GetProgramInterfaceiv && gl().GetProgramResourceiv && gl().GetIntegeri_v)\n        {\n            GLint blocks = 0;\n            gl().GetProgramInterfaceiv(prog, 0x92E6u /* GL_SHADER_STORAGE_BLOCK */, 0x92F5u /* GL_ACTIVE_RESOURCES */, &blocks);\n"
new = old + """            static GLuint lastLogged = 0u;
            if (prog != lastLogged)
            {
                lastLogged = prog;
                std::fprintf(stderr, "[gs-glcheck] %s: programa %u tem %d blocos SSBO ativos\\n", where, prog, blocks);
            }
"""
assert s.count(old) == 1, "trecho não encontrado"
s = s.replace(old, new)
s = s.replace("        if (!on)\n            return;\n        ++glCheckDraws;\n",
              "        if (!on)\n            return;\n        ++glCheckDraws;\n"
              "        if (glCheckDraws == 1u)\n"
              "            std::fprintf(stderr, \"[gs-glcheck] ligado: consultas %s\\n\", (gl().GetProgramInterfaceiv && gl().GetProgramResourceiv && gl().GetIntegeri_v) ? \"carregadas\" : \"AUSENTES\");\n", 1)
open(p, "w", encoding="utf-8").write(s)
print("ok")
