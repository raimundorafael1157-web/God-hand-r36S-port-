#!/usr/bin/env python3
# Adiciona o modo verificador de GL (PS2X_GS_GLCHECK=1) na r1tree: antes de cada desenho do raster confere se todo
# bloco SSBO ativo do programa tem buffer ligado e se o framebuffer está completo. Só lê estado; desligado por padrão.
import sys
root = sys.argv[1] + "/runtime/ps2xRuntime/src/lib/gs/gpu/"

def edit(name, old, new, count=1):
    p = root + name
    s = open(p, encoding="utf-8").read()
    n = s.count(old)
    if n != count:
        sys.exit(f"{name}: esperava {count} ocorrência(s), achou {n}: {old[:60]!r}")
    s = s.replace(old, new)
    open(p, "w", encoding="utf-8").write(s)
    print(f"ok {name}")

edit("gs_gl.h",
     "        void (*Uniform4f)(GLint, float, float, float, float) = nullptr;\n",
     "        void (*Uniform4f)(GLint, float, float, float, float) = nullptr;\n"
     "        // R2 (diagnostico, PS2X_GS_GLCHECK=1): consulta de estado do GLES 3.1; opcionais\n"
     "        void (*GetProgramInterfaceiv)(GLuint, GLenum, GLenum, GLint *) = nullptr;\n"
     "        void (*GetProgramResourceiv)(GLuint, GLenum, GLuint, GLsizei, const GLenum *, GLsizei, GLsizei *, GLint *) = nullptr;\n"
     "        void (*GetIntegeri_v)(GLenum, GLuint, GLint *) = nullptr;\n")

edit("gs_gl.cpp",
     '                load(a.Uniform4f, "glUniform4f", rasterMissing);\n',
     '                load(a.Uniform4f, "glUniform4f", rasterMissing);\n'
     '                std::string checkMissing; // diagnostico (PS2X_GS_GLCHECK): nao desliga nada se faltar\n'
     '                load(a.GetProgramInterfaceiv, "glGetProgramInterfaceiv", checkMissing);\n'
     '                load(a.GetProgramResourceiv, "glGetProgramResourceiv", checkMissing);\n'
     '                load(a.GetIntegeri_v, "glGetIntegeri_v", checkMissing);\n')

checker = r'''
    // R2 (diagnostico): PS2X_GS_GLCHECK=1 confere, antes de cada desenho do raster, o estado que o shader usa. Um bloco
    // SSBO ativo sem buffer ligado ou um framebuffer incompleto sao indefinidos no GLES: o llvmpipe tolera, o Mali nao
    // (imagem errada da S/N na 32a6cab7). So le estado (custa consultas GL por desenho); desligado por padrao.
    uint64_t glCheckDraws = 0u, glCheckProblems = 0u;
    void rasterGlCheck(GLuint prog, const char *where)
    {
        static const bool on = [] { const char *v = std::getenv("PS2X_GS_GLCHECK"); return v && *v == '1'; }();
        if (!on)
            return;
        ++glCheckDraws;
        static int logLeft = 40;
        const auto report = [&](const char *what, long a, long b) {
            ++glCheckProblems;
            if (logLeft > 0)
            {
                --logLeft;
                std::fprintf(stderr, "[gs-glcheck] %s: %s (%ld, %ld), programa %u\n", where, what, a, b, prog);
            }
        };
        if (gl().GetProgramInterfaceiv && gl().GetProgramResourceiv && gl().GetIntegeri_v)
        {
            GLint blocks = 0;
            gl().GetProgramInterfaceiv(prog, 0x92E6u /* GL_SHADER_STORAGE_BLOCK */, 0x92F5u /* GL_ACTIVE_RESOURCES */, &blocks);
            for (GLint i = 0; i < blocks; ++i)
            {
                const GLenum prop = 0x9302u; // GL_BUFFER_BINDING
                GLint binding = -1, buffer = 0;
                gl().GetProgramResourceiv(prog, 0x92E6u, static_cast<GLuint>(i), 1, &prop, 1, nullptr, &binding);
                gl().GetIntegeri_v(0x90D3u /* GL_SHADER_STORAGE_BUFFER_BINDING */, static_cast<GLuint>(binding), &buffer);
                if (buffer == 0)
                    report("bloco SSBO ativo sem buffer ligado (bloco, binding)", i, binding);
            }
        }
        const GLenum fb = gl().CheckFramebufferStatus(0x8D40u /* GL_FRAMEBUFFER */);
        if (fb != 0x8CD5u /* GL_FRAMEBUFFER_COMPLETE */)
            report("framebuffer incompleto (status, 0)", static_cast<long>(fb), 0);
        if ((glCheckDraws % 20000u) == 0u)
            std::fprintf(stderr, "[gs-glcheck] %llu desenhos conferidos, %llu problemas\n", (unsigned long long)glCheckDraws,
                         (unsigned long long)glCheckProblems);
    }

    void rasterApplyRun(const RasterRun &r, int pass)
'''
edit("gs_gpu_raster.inc", "\n    void rasterApplyRun(const RasterRun &r, int pass)\n", checker)
edit("gs_gpu_raster.inc",
     "        gl().DrawArrays(kTriangles, static_cast<GLint>(r.first), static_cast<GLsizei>(r.count));\n",
     "        rasterGlCheck(rDrawProgram, \"desenho\");\n"
     "        gl().DrawArrays(kTriangles, static_cast<GLint>(r.first), static_cast<GLsizei>(r.count));\n")
