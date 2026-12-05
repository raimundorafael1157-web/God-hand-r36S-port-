// Teste das texturas do renderizador proprio (gs_proprio_tex.h) sem dados do jogo: VRAM aleatoria, um sprite 64x64
// por caso (1:1, NEAREST, DECAL, TCC=1), leitura do FBO e comparacao com a cor esperada pela regra do GS do runtime
// (gs_cpu_backend.cpp LoadClut/LookupCLUT/applyTexa, transcrita aqui de novo). Sai tambem o FBO cru (para comparar com
// o gs_proprio.h antigo). Uso: teste_tex saida.rgba
#include <EGL/egl.h>
#include <EGL/eglext.h>

#include "runtime/nativo/gs_proprio.h"

#include <cstdio>
#include <random>

using namespace nativo::proprio;

namespace ref
{
    std::vector<uint8_t> *vram;
    uint16_t clut[512];
    uint32_t cbp[2];
    uint32_t le(uint32_t psm, uint32_t base, uint32_t bw, uint32_t x, uint32_t y)
    {
        const auto &f = GSSwizzle::GetFormat(psm);
        const auto loc = GSSwizzle::Locate(f, base, bw, x & 2047u, y & 2047u);
        return GSSwizzle::LoadAt(f, &(*vram)[loc.byte], loc.shift);
    }
    bool p4(uint32_t psm) { return psm == 0x14 || psm == 0x24 || psm == 0x2C; }
    bool p8(uint32_t psm) { return psm == 0x13 || psm == 0x1B; }
    uint32_t texa(uint64_t ta, uint32_t psm, uint32_t c)
    {
        if (psm == 0)
            return c;
        uint32_t r = c & 0xFF, g = (c >> 8) & 0xFF, b = (c >> 16) & 0xFF, a = c >> 24;
        bool z = !r && !g && !b, aem = (ta >> 15) & 1;
        if (psm == 1)
            a = (aem && z) ? 0 : (ta & 0xFF);
        else if (psm == 2 || psm == 0xA)
            a = (a & 0x80) ? ((ta >> 32) & 0xFF) : ((aem && z) ? 0 : (ta & 0xFF));
        return (c & 0xFFFFFF) | (a << 24);
    }
    uint32_t c5551(uint16_t c) { return ((c & 31) << 3) | (((c >> 5) & 31) << 11) | (((c >> 10) & 31) << 19) | ((c >> 15) << 31); }
    void tex0(uint64_t t, uint64_t texclut)
    {
        uint32_t psm = (t >> 20) & 63, cbpv = (t >> 37) & 0x3FFF, cpsm = (t >> 51) & 15, csm = (t >> 55) & 1, csa = (t >> 56) & 31,
                 cld = (t >> 61) & 7;
        if (!p4(psm) && !p8(psm))
            return;
        switch (cld)
        {
        case 1: break;
        case 2: cbp[0] = cbpv; break;
        case 3: cbp[1] = cbpv; break;
        case 4: if (cbp[0] == cbpv) return; cbp[0] = cbpv; break;
        case 5: if (cbp[1] == cbpv) return; cbp[1] = cbpv; break;
        default: return;
        }
        bool s16 = cpsm == 2 || cpsm == 0xA, s32 = cpsm == 0 || cpsm == 1;
        if (!s16 && !s32)
            return;
        uint32_t n = p4(psm) ? 16 : 256, base = (csa & (s16 ? 31 : 15)) << 4;
        bool suf = csm == 0 && s32 && !p4(psm);
        for (uint32_t e = suf ? base : 0; e < n; ++e)
        {
            uint32_t sx, sy, sw = 1;
            if (csm == 0)
            {
                uint32_t si = (e & ~0x18u) | ((e & 8) << 1) | ((e & 0x10) >> 1);
                sx = si & 15;
                sy = si >> 4;
            }
            else
            {
                sw = (texclut & 63) ? (texclut & 63) : 1;
                sx = (((texclut >> 6) & 63) << 4) + e;
                sy = (texclut >> 12) & 0x3FF;
            }
            uint32_t raw = le(cpsm, cbpv, sw, sx, sy);
            uint32_t d = (suf ? e : base + e) & (s16 ? 0x1FF : 0xFF);
            if (s16)
                clut[d] = raw;
            else
            {
                clut[d] = raw & 0xFFFF;
                clut[d + 256] = raw >> 16;
            }
        }
    }
    uint32_t cor(uint64_t t, uint64_t ta, uint32_t u, uint32_t v)
    {
        uint32_t tbp = t & 0x3FFF, tbw = (t >> 14) & 63, psm = (t >> 20) & 63, cpsm = (t >> 51) & 15, csm = (t >> 55) & 1,
                 csa = (t >> 56) & 31;
        uint32_t raw = le(psm, tbp, tbw, u, v);
        if (!p4(psm) && !p8(psm))
            return psm == 0 ? raw : psm == 1 ? texa(ta, 1, raw & 0xFFFFFF) : texa(ta, psm, c5551(raw));
        bool s16 = cpsm == 2 || cpsm == 0xA;
        uint32_t base = (csa & (s16 ? 31 : 15)) << 4, si = p4(psm) ? (raw & 15) : (raw & 255);
        uint32_t ci = (base + si) & (s16 ? 0x1FF : 0xFF);
        if (!s16 && csm == 0 && p8(psm))
            ci = std::min<uint32_t>((si & 0xF0) + base, 240) + (si & 15);
        if (s16)
            return texa(ta, cpsm, c5551(clut[ci]));
        uint32_t c = clut[ci] | (uint32_t(clut[ci + 256]) << 16);
        return cpsm == 1 ? texa(ta, 1, c & 0xFFFFFF) : c;
    }
}

int main(int argc, char **argv)
{
    const bool despeja = getenv("DESPEJA");
    if (!getenv("TESTE_LODGPU")) setenv("PS2X_PROPRIO_LODGS", "1", 1);
    EGLDisplay dpy = eglGetDisplay(EGL_DEFAULT_DISPLAY);
    if (!eglInitialize(dpy, nullptr, nullptr))
        return std::fprintf(stderr, "sem EGL\n"), 1;
    eglBindAPI(EGL_OPENGL_ES_API);
    const EGLint atrib[] = {EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT, EGL_NONE};
    EGLConfig cfg;
    EGLint n = 0;
    eglChooseConfig(dpy, atrib, &cfg, 1, &n);
    const EGLint ca[] = {EGL_CONTEXT_MAJOR_VERSION, 3, EGL_NONE};
    EGLContext ctx = eglCreateContext(dpy, cfg, EGL_NO_CONTEXT, ca);
    if (!eglMakeCurrent(dpy, EGL_NO_SURFACE, EGL_NO_SURFACE, ctx))
        return std::fprintf(stderr, "sem contexto\n"), 1;
    Fn fn;
    std::string falta;
    if (!fn.carrega([](const char *nome) { return reinterpret_cast<void *>(eglGetProcAddress(nome)); }, falta))
        return std::fprintf(stderr, "faltam %s\n", falta.c_str()), 1;
    Programa gl;
    if (!gl.cria(fn, 640, 512))
        return 1;
    Gs gs(fn, gl);
    if (getenv("SEM_DITHER")) fn.Disable(0x0BD0);
    std::mt19937 rng(1234);
    for (auto &b : gs.vram)
        b = uint8_t(rng());
    ref::vram = &gs.vram;
    using namespace nativo;

    gs.reg(FRAME_1, 0ull | (10ull << 16) | (0ull << 24));
    gs.reg(SCISSOR_1, 0ull | (639ull << 16) | (0ull << 32) | (511ull << 48));
    gs.reg(TEST_1, 0);
    gs.reg(ZBUF_1, (1ull << 32) | (0x100ull));
    gs.reg(XYOFFSET_1, 0);
    gs.reg(CLAMP_1, 0);
    gs.reg(TEX1_1, 0);
    gs.reg(PRMODECONT, 1);
    const uint64_t texa = 0x40ull | (1ull << 15) | (0x70ull << 32);
    gs.reg(TEXA, texa);
    float q1 = 1.0f;
    uint32_t qb;
    std::memcpy(&qb, &q1, 4);
    gs.reg(RGBAQ, 0x80808080ull | (uint64_t(qb) << 32));

    {   // sem textura: a cor do vertice passa inteira? (0..255 em R)
        int ruins = 0;
        for (uint32_t v = 0; v < 256; ++v)
        {
            gs.reg(RGBAQ, 0x80000000ull | v | (uint64_t(qb) << 32));
            gs.reg(PRIM, 6ull);
            gs.reg(XYZ2, uint64_t((v % 64) * 16) | (uint64_t((v / 64 + 500) * 16) << 16));
            gs.reg(XYZ2, uint64_t((v % 64 + 1) * 16) | (uint64_t((v / 64 + 501) * 16) << 16));
        }
        gs.descarrega();
        std::vector<uint32_t> p(64 * 4);
        fn.BindFramebuffer(k::FRAMEBUFFER, gs.alvos.find(0)->second.fbo);
        fn.ReadPixels(0, 500, 64, 4, k::RGBA, k::UNSIGNED_BYTE, p.data());
        for (uint32_t v = 0; v < 256; ++v)
            ruins += (p[v] & 0xFF) != v;
        std::printf("cor do vertice: %d de 256 valores mudaram na saida\n", ruins);
        gs.reg(RGBAQ, 0x80808080ull | (uint64_t(qb) << 32));
    }
    struct Caso
    {
        const char *nome;
        uint32_t psm, cpsm, csm, csa, cld;
        uint32_t tbp, cbp;
        uint64_t texclut;
        uint32_t wms = 0, umsk = 0, ufix = 0;
    };
    // texturas a partir do bloco 0x2800 (o alvo 640x512 em CT32 ocupa 0..0x27FF)
    std::vector<Caso> casos = {
        {"T8 CT32 CSM1", 0x13, 0x00, 0, 0, 1, 0x2800, 0x3F00, 0},
        {"T4 CT32 csa0", 0x14, 0x00, 0, 0, 1, 0x2900, 0x3F04, 0},
        {"T4 CT32 csa5", 0x14, 0x00, 0, 5, 1, 0x2A00, 0x3F08, 0},
        {"T4 CT16 csa20", 0x14, 0x02, 0, 20, 1, 0x2B00, 0x3F0C, 0},
        {"T8 CT16", 0x13, 0x02, 0, 0, 1, 0x2C00, 0x3F10, 0},
        {"T8H CT32", 0x1B, 0x00, 0, 0, 1, 0x2D00, 0x3F14, 0},
        {"T4HL CT32 csa3", 0x24, 0x00, 0, 3, 1, 0x2E00, 0x3F18, 0},
        {"T4HH CT16 csa9", 0x2C, 0x02, 0, 9, 1, 0x2F00, 0x3F1C, 0},
        {"CT32", 0x00, 0, 0, 0, 0, 0x3000, 0, 0},
        {"CT24", 0x01, 0, 0, 0, 0, 0x3100, 0, 0},
        {"CT16", 0x02, 0, 0, 0, 0, 0x3200, 0, 0},
        {"T8 CT32 csa2 (sufixo)", 0x13, 0x00, 0, 2, 1, 0x3300, 0x3F20, 0},
        {"T8 CT16 CSM2", 0x13, 0x02, 1, 0, 1, 0x3400, 0x3E00, 2ull | (1ull << 6) | (3ull << 12)},
        {"T4 CT32 CLD0 (buffer anterior)", 0x14, 0x00, 0, 5, 0, 0x3500, 0x3F24, 0},
        {"T4 CT32 CLD4 mesmo CBP", 0x14, 0x00, 0, 6, 4, 0x3600, 0x3F28, 0},
        {"CT32 REGION_REPEAT", 0x00, 0, 0, 0, 0, 0x3700, 0, 0, 3, 0x1C, 0x21},
    };
    int falhas = 0;
    for (size_t i = 0; i < casos.size(); ++i)
    {
        const Caso &c = casos[i];
        const uint64_t t0 = c.tbp | (2ull << 14) | (uint64_t(c.psm) << 20) | (6ull << 26) | (6ull << 30) | (1ull << 34) | (1ull << 35) |
                            (uint64_t(c.cbp) << 37) | (uint64_t(c.cpsm) << 51) | (uint64_t(c.csm) << 55) | (uint64_t(c.csa) << 56) |
                            (uint64_t(c.cld) << 61);
        if (i == 13)
        {   // CLD=0: a VRAM da CLUT muda depois de carregada; o buffer continua com a carga de antes (caso 2, csa5 vale
            // 0x3F08); aqui o CBP aponta para outro lugar e nao carrega nada
        }
        if (i == 14)
        {   // CLD=4 com CBP0 = CBP: primeiro carrega (CLD=2), muda a VRAM, depois CLD=4 nao recarrega
            const uint64_t t2 = (t0 & ~(7ull << 61)) | (2ull << 61);
            gs.reg(TEXCLUT, c.texclut);
            ref::tex0(t2, c.texclut);
            gs.reg(TEX0_1, t2);
            for (uint32_t k2 = 0; k2 < 256; ++k2)
                gs.vram[(c.cbp * 256u) + k2] ^= 0x5A; // bloco da CLUT (256 bytes por bloco)
            gs.invalidaTexturas(c.cbp >> 5, (c.cbp >> 5) + 1);
        }
        gs.reg(TEXCLUT, c.texclut);
        ref::tex0(t0, c.texclut);
        gs.reg(TEX0_1, t0);
        gs.reg(CLAMP_1, uint64_t(c.wms) | (uint64_t(c.wms) << 2) | (uint64_t(c.umsk) << 4) | (uint64_t(c.ufix) << 14) |
                            (uint64_t(c.umsk) << 24) | (uint64_t(c.ufix) << 34));
        gs.reg(PRIM, 6ull | (1ull << 4) | (1ull << 8));
        const uint32_t x0 = (i % 8) * 64, y0 = (i / 8) * 64;
        gs.reg(UV, 0);
        gs.reg(XYZ2, uint64_t(x0 * 16) | (uint64_t(y0 * 16) << 16));
        gs.reg(UV, uint64_t(64 * 16) | (uint64_t(64 * 16) << 16));
        gs.reg(XYZ2, uint64_t((x0 + 64) * 16) | (uint64_t((y0 + 64) * 16) << 16));
        gs.descarrega();
        // esperado
        auto it = gs.alvos.find(0);
        std::vector<uint32_t> px(640 * 512);
        fn.BindFramebuffer(k::FRAMEBUFFER, it->second.fbo);
        fn.ReadPixels(0, 0, 640, 512, k::RGBA, k::UNSIGNED_BYTE, px.data());
        int ruins = 0, primeiro = -1;
        uint32_t viu = 0, esp = 0;
        for (uint32_t v = 0; v < 64; ++v)
            for (uint32_t u = 0; u < 64; ++u)
            {
                uint32_t uu = u, vv = v;
                if (c.wms == 3)
                {
                    uu = (u & c.umsk) | c.ufix;
                    vv = (v & c.umsk) | c.ufix;
                    uu = std::min(uu, 63u);
                    vv = std::min(vv, 63u);
                }
                const uint32_t e = Gs::paraFbo(ref::cor(t0, texa, uu, vv));
                const uint32_t g = px[(y0 + v) * 640 + x0 + u];
                if (e != g)
                {
                    ++ruins;
                    if (primeiro < 0)
                    {
                        primeiro = int(v * 64 + u);
                        viu = g;
                        esp = e;
                    }
                }
            }
        if (despeja && i == 8)
            for (uint32_t v = 0; v < 2; ++v)
            {
                for (uint32_t u = 0; u < 8; ++u)
                    std::printf("%08x/%08x ", ref::cor(t0, texa, u, v), ref::le(0, c.tbp, 2, u, v));
                std::printf("\n");
            }
        std::printf("%-32s %s", c.nome, ruins ? "DIFERE" : "ok");
        if (ruins)
        {
            std::printf(" (%d texels; 1o em %d: gpu %08x esperado %08x)", ruins, primeiro, viu, esp);
            ++falhas;
        }
        std::printf("\n");
    }

    // Casos com filtro e mipmap (CPU: regra bilinear da GL, tolerancia 1 por canal)
    auto le = [&](uint32_t x, uint32_t y) {
        std::vector<uint32_t> px(640 * 512);
        fn.BindFramebuffer(k::FRAMEBUFFER, gs.alvos.find(0)->second.fbo);
        fn.ReadPixels(0, 0, 640, 512, k::RGBA, k::UNSIGNED_BYTE, px.data());
        return px[y * 640 + x];
    };
    auto sprite = [&](uint32_t x0, uint32_t y0, uint32_t uvMax) {
        gs.reg(PRIM, 6ull | (1ull << 4) | (1ull << 8));
        gs.reg(UV, 0);
        gs.reg(XYZ2, uint64_t(x0 * 16) | (uint64_t(y0 * 16) << 16));
        gs.reg(UV, uint64_t(uvMax * 16) | (uint64_t(uvMax * 16) << 16));
        gs.reg(XYZ2, uint64_t((x0 + 64) * 16) | (uint64_t((y0 + 64) * 16) << 16));
        gs.descarrega();
    };
    auto confere = [&](const char *nome, uint32_t x0, uint32_t y0, auto esperado) {
        std::vector<uint32_t> px(640 * 512);
        fn.BindFramebuffer(k::FRAMEBUFFER, gs.alvos.find(0)->second.fbo);
        fn.ReadPixels(0, 0, 640, 512, k::RGBA, k::UNSIGNED_BYTE, px.data());
        int ruins = 0, pior = 0;
        uint32_t viu = 0, esp = 0;
        for (uint32_t y = 0; y < 64; ++y)
            for (uint32_t x = 0; x < 64; ++x)
            {
                const uint32_t e = esperado(x, y), g = px[(y0 + y) * 640 + x0 + x];
                int d = 0;
                for (int ch = 0; ch < 32; ch += 8)
                    d = std::max(d, std::abs(int((e >> ch) & 0xFF) - int((g >> ch) & 0xFF)));
                if (d > 2)
                {
                    if (!ruins) { viu = g; esp = e; }
                    ++ruins;
                }
                pior = std::max(pior, d);
            }
        std::printf("%-32s %s (maior diferenca %d)", nome, ruins ? "DIFERE" : "ok", pior);
        if (ruins)
        {
            std::printf(" %d texels; gpu %08x esperado %08x", ruins, viu, esp);
            ++falhas;
        }
        std::printf("\n");
    };
    (void)le;
    {   // T8 CT32, MMAG linear, 2x (manual: indices + paleta)
        const uint64_t t0 = 0x2800 | (2ull << 14) | (0x13ull << 20) | (6ull << 26) | (6ull << 30) | (1ull << 34) | (1ull << 35) |
                            (0x3F00ull << 37) | (1ull << 61);
        ref::tex0(t0, 0);
        gs.reg(TEX0_1, t0);
        gs.reg(CLAMP_1, 0);
        gs.reg(TEX1_1, 1ull << 5);
        sprite(0, 192, 32);
        confere("T8 bilinear 2x", 0, 192, [&](uint32_t x, uint32_t y) {
            const float cx = (x + 0.5f) / 2.0f - 0.5f, cy = (y + 0.5f) / 2.0f - 0.5f;
            const int ix = int(std::floor(cx)), iy = int(std::floor(cy));
            const float fx = cx - ix, fy = cy - iy;
            uint32_t r = 0;
            for (int ch = 0; ch < 32; ch += 8)
            {
                auto t = [&](int u, int v) { return float((ref::cor(t0, texa, u & 63, v & 63) >> ch) & 0xFF); };
                const float a0 = t(ix, iy) + (t(ix + 1, iy) - t(ix, iy)) * fx, a1 = t(ix, iy + 1) + (t(ix + 1, iy + 1) - t(ix, iy + 1)) * fx;
                r |= uint32_t(std::floor(a0 + (a1 - a0) * fy)) << ch;
            }
            return Gs::paraFbo(r);
        });
        // o mesmo com a textura direta (caminho da GL) a partir das mesmas cores: CT32 em 0x3000
        const uint64_t t1 = 0x3000 | (2ull << 14) | (0x00ull << 20) | (6ull << 26) | (6ull << 30) | (1ull << 34) | (1ull << 35);
        gs.reg(TEX0_1, t1);
        sprite(64, 192, 32);
        confere("CT32 bilinear 2x (GL)", 64, 192, [&](uint32_t x, uint32_t y) {
            const float cx = (x + 0.5f) / 2.0f - 0.5f, cy = (y + 0.5f) / 2.0f - 0.5f;
            const int ix = int(std::floor(cx)), iy = int(std::floor(cy));
            const float fx = cx - ix, fy = cy - iy;
            uint32_t r = 0;
            for (int ch = 0; ch < 32; ch += 8)
            {
                auto t = [&](int u, int v) { return float((ref::cor(t1, texa, u & 63, v & 63) >> ch) & 0xFF); };
                const float a0 = t(ix, iy) + (t(ix + 1, iy) - t(ix, iy)) * fx, a1 = t(ix, iy + 1) + (t(ix + 1, iy + 1) - t(ix, iy + 1)) * fx;
                r |= uint32_t(std::floor(a0 + (a1 - a0) * fy)) << ch;
            }
            return Gs::paraFbo(r);
        });
        gs.reg(TEX1_1, 0);
    }
    {   // T4 CT32 com mipmap: MXL=2, MMIN=2 (nearest, nivel mais perto), LCM=1, K=1.0 -> nivel 1 (MIPTBP1 em 0x3800)
        const uint64_t t0 = 0x2900 | (2ull << 14) | (0x14ull << 20) | (6ull << 26) | (6ull << 30) | (1ull << 34) | (1ull << 35) |
                            (0x3F04ull << 37) | (1ull << 61);
        ref::tex0(t0, 0);
        gs.reg(TEX0_1, t0);
        gs.reg(MIPTBP1_1, 0x3800ull | (1ull << 14) | (0x3880ull << 20) | (1ull << 34));
        gs.reg(TEX1_1, 1ull | (2ull << 2) | (2ull << 6) | (16ull << 32));
        sprite(128, 192, 64);
        const uint64_t t1 = (t0 & ~0xFFFFFull) | 0x3800 | (1ull << 14);
        confere("T4 mip nivel 1 (LCM=1, K=1)", 128, 192, [&](uint32_t x, uint32_t y) { return Gs::paraFbo(ref::cor(t1, texa, x / 2, y / 2)); });
        gs.reg(TEX1_1, 0);
    }
    {   // cache: mesma textura com outra paleta nao decodifica de novo; paginas invalidadas sem mudar o conteudo nao sobem
        const uint64_t dec = gs.texturas.decodificacoes, sub = gs.texturas.subidas;
        const uint64_t t0 = 0x2900 | (2ull << 14) | (0x14ull << 20) | (6ull << 26) | (6ull << 30) | (1ull << 34) | (1ull << 35) |
                            (0x3F04ull << 37) | (7ull << 56) | (1ull << 61);
        ref::tex0(t0, 0);
        gs.reg(TEX0_1, t0);
        sprite(192, 192, 64);
        confere("T4 outra CSA, sem decodificar", 192, 192, [&](uint32_t x, uint32_t y) { return Gs::paraFbo(ref::cor(t0, texa, x, y)); });
        const bool semDec = gs.texturas.decodificacoes == dec;
        const uint64_t br = gs.texturas.brutoIgual;
        gs.invalidaTexturas(0x2900 >> 5, (0x2900 >> 5) + 1);
        sprite(256, 192, 64);
        const bool semSubir = gs.texturas.subidas == sub && gs.texturas.decodificacoes == dec && gs.texturas.brutoIgual == br + 1;
        std::printf("%-32s %s\n", "cache (paleta / bytes iguais)", semDec && semSubir ? "ok" : "DIFERE");
        if (!(semDec && semSubir))
            ++falhas;
    }
    {   // upload (IMAGE) com os mesmos bytes nao derruba a textura; com um byte diferente, derruba
        const uint64_t t0 = 0x2800 | (2ull << 14) | (0x13ull << 20) | (6ull << 26) | (6ull << 30) | (1ull << 34) | (1ull << 35) |
                            (0x3F00ull << 37) | (1ull << 61);
        gs.reg(TEX0_1, t0);
        gs.reg(CLAMP_1, 0);
        sprite(320, 192, 64);
        std::vector<uint8_t> d(64 * 64);
        for (uint32_t y = 0; y < 64; ++y)
            for (uint32_t x = 0; x < 64; ++x)
                d[y * 64 + x] = uint8_t(ref::le(0x13, 0x2800, 2, x, y));
        auto sobe = [&]() {
            gs.reg(BITBLTBUF, (0x2800ull << 32) | (2ull << 48) | (0x13ull << 56));
            gs.reg(TRXPOS, 0);
            gs.reg(TRXREG, 64ull | (64ull << 32));
            gs.reg(TRXDIR, 0);
            gs.imagem(d.data(), uint32_t(d.size()));
        };
        const uint64_t dec = gs.texturas.decodificacoes;
        sobe();
        sprite(320, 192, 64);
        const bool igual = gs.texturas.decodificacoes == dec && gs.uploadsIguais == 1;
        d[100] ^= 0x33;
        sobe();
        ref::tex0(t0, 0);
        sprite(320, 192, 64);
        const bool mudou = gs.texturas.decodificacoes == dec + 1;
        confere("T8 depois do upload mudado", 320, 192, [&](uint32_t x, uint32_t y) { return Gs::paraFbo(ref::cor(t0, texa, x, y)); });
        std::printf("%-32s %s\n", "upload igual / mudado", igual && mudou ? "ok" : "DIFERE");
        if (!(igual && mudou))
            ++falhas;
    }
    {   // o mesmo conteudo em outro endereco (paginas copiadas de 0x2800 para 0x3A00): mesma textura GL, sem decodificar
        const uint64_t t0 = 0x3A00 | (2ull << 14) | (0x13ull << 20) | (6ull << 26) | (6ull << 30) | (1ull << 34) | (1ull << 35) |
                            (0x3F00ull << 37);
        std::memcpy(&gs.vram[0x3A00u * 256u], &gs.vram[0x2800u * 256u], 8u * 8192u);
        gs.invalidaTexturas(0x3A00 >> 5, (0x3A00 >> 5) + 8);
        const uint64_t dec = gs.texturas.decodificacoes, outro = gs.texturas.deOutroEndereco;
        gs.reg(TEX0_1, t0);
        sprite(384, 192, 64);
        confere("T8 em outro endereco", 384, 192, [&](uint32_t x, uint32_t y) { return Gs::paraFbo(ref::cor(t0, texa, x, y)); });
        const bool ok = gs.texturas.decodificacoes == dec && gs.texturas.deOutroEndereco == outro + 1;
        std::printf("%-32s %s\n", "conteudo igual em outro endereco", ok ? "ok" : "DIFERE");
        if (!ok)
            ++falhas;
    }
    std::printf("decodificacoes %llu subidas %llu iguais %llu paletas %llu cargas de CLUT %llu\n",
                (unsigned long long)gs.texturas.decodificacoes, (unsigned long long)gs.texturas.subidas,
                (unsigned long long)gs.texturas.iguais, (unsigned long long)gs.texturas.paletasNovas,
                (unsigned long long)gs.texturas.clut.cargas);
    if (argc > 1)
    {
        std::vector<uint32_t> px(640 * 512);
        fn.BindFramebuffer(k::FRAMEBUFFER, gs.alvos.find(0)->second.fbo);
        fn.ReadPixels(0, 0, 640, 512, k::RGBA, k::UNSIGNED_BYTE, px.data());
        FILE *f = std::fopen(argv[1], "wb");
        std::fwrite(px.data(), 4, px.size(), f);
        std::fclose(f);
    }
    return falhas ? 2 : 0;
}
