#!/usr/bin/env python3
# PS2X_GS_RASTER_RTTEX=1: textura lida direto do alvo na GPU. Quando um sprite lê a própria imagem (mesmo endereço e
# largura do alvo; PSMCT32 ou PSMT8H com paleta), em vez de gravar o alvo na VRAM do PS2 e decodificar no compute:
#   1. desenha o pendente; 2. (PSMT8H) gera a paleta inteira (256 cores) com o mesmo rClut da decodificação;
#   3. um passe de fragmento lê o alvo (cor, ou paleta[alfa]) e grava numa textura auxiliar;
#   4. o sprite segue pelo raster normal, com REGION_CLAMP no shader (mesmo caminho do REGIONTEX).
# Esses sprites (efeito de remapear o alfa pela paleta, tela inteira) eram ~70% das primitivas que ainda iam para o
# compute e causavam o motivo 1 (14,9 s em 60 s no R36H, d823217fd).
import sys
p = sys.argv[1] + "/runtime/ps2xRuntime/src/lib/gs/gpu/gs_gpu_raster.inc"
s = open(p, encoding="utf-8").read()
def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        sys.exit(f"esperava 1 ocorrência, achou {n}: {old[:80]!r}")
    s = s.replace(old, new)

# membros
rep("    GLuint rStageProgram = 0u, rStageFbo = 0u;",
    "    GLuint rRtConvProgram = 0u, rRtCopyTex = 0u, rPalTex = 0u; // R2 (PS2X_GS_RASTER_RTTEX)\n"
    "    uint32_t rRtCopyW = 0u, rRtCopyH = 0u;\n"
    "    GLint rRtConvLoc[3] = {-1, -1, -1};\n"
    "    uint64_t rtTexUses = 0u, rtTexNs = 0u;\n"
    "    GLuint rStageProgram = 0u, rStageFbo = 0u;")
rep("    Program rLoadColor, rStoreColor, rLoadZ, rStoreZ, rDecode;",
    "    Program rLoadColor, rStoreColor, rLoadZ, rStoreZ, rDecode;\n    Program rPalette; // R2 (PS2X_GS_RASTER_RTTEX): paleta inteira no stage")

# chave
rep("    static bool regionTex()\n",
    "    static bool rtTexOn()\n"
    "    {\n"
    "        static const bool v = [] { const char *e = std::getenv(\"PS2X_GS_RASTER_RTTEX\"); return e && *e == '1'; }();\n"
    "        return v;\n"
    "    }\n\n"
    "    static bool regionTex()\n")

# programa da paleta (compute, mesmo prefixo e funções da decodificação)
rep("        okAll &= compile(rDecode, prefix, decode, {\"uTex\", \"uClut\", \"uTexa\"});\n",
    "        okAll &= compile(rDecode, prefix, decode, {\"uTex\", \"uClut\", \"uTexa\"});\n"
    "        {   // R2 (PS2X_GS_RASTER_RTTEX): as 256 cores da paleta no stage, com o mesmo rClut da decodificacao\n"
    "            std::string pal(decode);\n"
    "            pal = pal.substr(0, pal.rfind(\"void main()\")) +\n"
    "                  \"void main()\\n{\\n    uint i = gl_GlobalInvocationID.y * 16u + gl_GlobalInvocationID.x;\\n\"\n"
    "                  \"    if (i < 256u) stage[i] = rClut(uTex.z, i);\\n}\\n\";\n"
    "            if (!compile(rPalette, prefix, pal.c_str(), {\"uTex\", \"uClut\", \"uTexa\"}))\n"
    "                rPalette.id = 0u;\n"
    "        }\n")

# programa de conversão (fragmento), junto do programa do stage
rep("                rStageProgram = link(zvs, sfs);\n",
    "                rStageProgram = link(zvs, sfs);\n"
    "                {   // R2 (PS2X_GS_RASTER_RTTEX): textura a partir do alvo (cor, ou paleta[alfa] no PSMT8H)\n"
    "                    const std::string rtconv = R\"GLSL(#version 320 es\n"
    "precision highp float;\n"
    "precision highp int;\n"
    "uniform highp sampler2D uRt;\n"
    "uniform highp sampler2D uPal;\n"
    "uniform ivec4 uInfo; // modo (0 PSMCT32, 1 PSMT8H), largura e altura do alvo\n"
    "out vec4 oColor;\n"
    "void main()\n"
    "{\n"
    "    ivec2 p = min(ivec2(gl_FragCoord.xy), uInfo.yz - 1);\n"
    "    vec4 c = texelFetch(uRt, p, 0);\n"
    "    if (uInfo.x == 1)\n"
    "        c = texelFetch(uPal, ivec2(int(floor(c.a * 255.0 + 0.5)), 0), 0);\n"
    "    oColor = c;\n"
    "}\n"
    ")GLSL\";\n"
    "                    rRtConvProgram = link(zvs, rtconv);\n"
    "                    if (rRtConvProgram)\n"
    "                    {\n"
    "                        rRtConvLoc[0] = gl().GetUniformLocation(rRtConvProgram, \"uRt\");\n"
    "                        rRtConvLoc[1] = gl().GetUniformLocation(rRtConvProgram, \"uPal\");\n"
    "                        rRtConvLoc[2] = gl().GetUniformLocation(rRtConvProgram, \"uInfo\");\n"
    "                    }\n"
    "                }\n")

# classificador: sprite que lê o próprio alvo pode ficar no raster
rep("            if (!texSsbo() && !regionTex() && ((c.clamp & 3u) > 1u || ((c.clamp >> 2) & 3u) > 1u))\n",
    "            const bool selfRead = rtTexOn() && (c.tex0.psm == 0x00u || c.tex0.psm == 0x1Bu) && c.tex0.tbp0 == (c.frame.fbp << 5u) &&\n"
    "                                  std::max<uint32_t>(c.tex0.tbw, 1u) == std::max<uint32_t>(c.frame.fbw, 1u);\n"
    "            if (!texSsbo() && !regionTex() && !selfRead && ((c.clamp & 3u) > 1u || ((c.clamp >> 2) & 3u) > 1u))\n")

# função que monta a textura a partir do alvo
fn = r'''    // R2 (PS2X_GS_RASTER_RTTEX): textura lida do proprio alvo, na GPU (sem gravar na VRAM do PS2 e sem decodificar)
    GLuint rasterTextureFromTarget(const GSDrawState &s, uint32_t w, uint32_t h)
    {
        const auto &t = s.context.tex0;
        rasterApplyPending(); // CLUT e uploads pendentes antes de ler a paleta
        rasterDraw();         // o pendente precisa estar no alvo (e os runs que usam a copia anterior)
        const uint64_t t0 = rnow();
        if (!rRtCopyTex || rRtCopyW != w || rRtCopyH != h)
        {
            if (rRtCopyTex)
                gl().DeleteTextures(1, &rRtCopyTex);
            gl().GenTextures(1, &rRtCopyTex);
            gl().BindTexture(kTexture2D, rRtCopyTex);
            gl().TexStorage2D(kTexture2D, 1, kRgba8, static_cast<GLsizei>(w), static_cast<GLsizei>(h));
            rRtCopyW = w;
            rRtCopyH = h;
        }
        const bool pal = t.psm == 0x1Bu;
        if (pal)
        {
            if (!rPalTex)
            {
                gl().GenTextures(1, &rPalTex);
                gl().BindTexture(kTexture2D, rPalTex);
                gl().TexStorage2D(kTexture2D, 1, kRgba8, 256, 1);
            }
            gl().MemBarrier(kAllBarriers);
            rasterStageReserve(256u * 4u);
            gl().UseProgram(rPalette.id);
            gl().Uniform4ui(rPalette.loc[0], t.tbp0, std::max<uint32_t>(t.tbw, 1u), t.psm, 256u | (1u << 16));
            gl().Uniform4ui(rPalette.loc[1], t.cpsm, t.csm, t.csa, clutSlot);
            gl().Uniform4ui(rPalette.loc[2], s.texa.ta0, s.texa.aem ? 1u : 0u, s.texa.ta1, 0u);
            rasterBindBuffers();
            gl().DispatchCompute(2u, 2u, 1u);
            rasterStageToTexture(rPalTex, 256u, 1u, false);
        }
        gl().MemBarrier(kAllBarriers);
        gl().BindFramebuffer(kFramebuffer, rStageFbo);
        gl().FramebufferTexture2D(kFramebuffer, kColorAttachment0, kTexture2D, rRtCopyTex, 0);
        gl().Viewport(0, 0, static_cast<GLsizei>(w), static_cast<GLsizei>(h));
        gl().Disable(kBlend);
        gl().Disable(kScissorTest);
        gl().Disable(kCullFace);
        gl().Disable(kDepthTest);
        gl().ColorMask(1, 1, 1, 1);
        gl().UseProgram(rRtConvProgram);
        gl().ActiveTexture(kTexture0);
        gl().BindTexture(kTexture2D, rtColor);
        gl().ActiveTexture(kTexture0 + 1u);
        gl().BindTexture(kTexture2D, pal ? rPalTex : rtColor);
        gl().Uniform1i(rRtConvLoc[0], 0);
        gl().Uniform1i(rRtConvLoc[1], 1);
        gl().Uniform4i(rRtConvLoc[2], pal ? 1 : 0, static_cast<GLint>(rtW), static_cast<GLint>(rtH), 0);
        gl().BindVertexArray(rtVao);
        gl().DrawArrays(kTriangles, 0, 3);
        gl().BindVertexArray(0);
        gl().BindTexture(kTexture2D, 0u);
        gl().ActiveTexture(kTexture0);
        gl().BindTexture(kTexture2D, 0u);
        gl().FramebufferTexture2D(kFramebuffer, kColorAttachment0, kTexture2D, 0u, 0);
        gl().BindFramebuffer(kFramebuffer, 0u);
        gl().MemBarrier(kAllBarriers);
        texOrig[0] = 0u; texOrig[1] = 0u; texOrig[2] = w; texOrig[3] = h;
        lastTexKey = ~0ull;
        lastTex = 0u;
        ++rtTexUses;
        rtTexNs += rnow() - t0;
        return rRtCopyTex;
    }

    GLuint rasterTextureImpl(const GSDrawState &s, uint32_t &w, uint32_t &h)
'''
rep("    GLuint rasterTextureImpl(const GSDrawState &s, uint32_t &w, uint32_t &h)\n", fn)
rep("""        const auto &t = s.context.tex0;
        w = 1u << t.tw;
        h = 1u << t.th;
""", """        const auto &t = s.context.tex0;
        w = 1u << t.tw;
        h = 1u << t.th;
        if (rtTexOn() && rtResident && rRtConvProgram && (t.psm == 0x00u || (t.psm == 0x1Bu && rPalette.id)) &&
            t.tbp0 == (rtFbp << 5u) && std::max<uint32_t>(t.tbw, 1u) == rtFbw)
            return rasterTextureFromTarget(s, w, h);
""")
# REGION_CLAMP no shader também para os runs do RTTEX
rep("            const bool region = regionTex() && (r.wrapS > 1u || r.wrapT > 1u);\n",
    "            const bool region = (regionTex() || rtTexOn()) && (r.wrapS > 1u || r.wrapT > 1u);\n")
# relatório
rep('        std::fprintf(stderr, "[gs-raster] flush por motivo (vezes/vazios/ms):");\n',
    '        if (rtTexOn())\n'
    '            std::fprintf(stderr, "[gs-raster] textura lida do alvo (RTTEX): %llu vezes, %.1f ms\\n", (unsigned long long)rtTexUses, rtTexNs / 1e6);\n'
    '        std::fprintf(stderr, "[gs-raster] flush por motivo (vezes/vazios/ms):");\n')
open(p, "w", encoding="utf-8").write(s)
print("ok rttex")
