// Renderizador proprio, etapa 2a: desenha um quadro fora do jogo, em GLES 3 (EGL sem janela), a partir da captura.
//
// Entrada (gravada pelo jogo no PC, nunca vai para o git; uso no fim do arquivo):
//   - snap: PS2X_VU1_SNAP + PS2X_VU1_SNAP_FIELDS=<de>,<ate> + PS2X_VU1_SNAP_REGS=1. Registros de 16 KB + 24 bytes:
//       'V' marca de field (startPC = field), 'D' pacote DIRECT (top = bytes), 'M'/'C' memoria do VU1 antes de uma
//       execucao, 'R' registradores do VU1 no comeco de uma execucao (startPC = pc de entrada; corpo = VU1State).
//   - VRAM: PS2X_GS_VRAM_DUMP do field anterior (4 MB), para as texturas que nao sobem no quadro.
//   - RAM: PS2X_RAMDUMP do mesmo quadro. Os DIRECT saem dela inteiros (o snap corta cada pacote em 16 KB, e os
//     uploads passam disso); a lista e percorrida com o mesmo leitor do jogo, e cada execucao do VU1 pega o seu M/C + R.
// Saida: PPM do alvo principal (o FRAME_1 com mais desenhos).
//
// O que faz (etapa 2a, para provar o caminho; a conta ainda na CPU, como o GSNativeMesh):
//   - DIRECT: registradores do GS e uploads (IMAGE) na VRAM espelho; primitivas 2D desenhadas direto.
//   - MSCNT dos programas conhecidos (4dfe/2cfd:0x520 e cd8f:0x20C0/0x2338/0x2378): monta o mesmo pacote do
//     ps2_vu1_core.cpp (registradores do MSCAL + memoria), faz a conta com GSNativeMesh::compute e manda a saida pelo
//     mesmo decodificador PACKED dos DIRECT. Nada do VU1 roda.
//   - Os outros programas (390a, 5dce, cd8f:358...) ficam de fora nesta etapa: contados no relatorio.
//   - Texturas decodificadas na CPU (swizzle do runtime, CLUT CSM1 da VRAM) para texturas GL.
//
// Compilar (arvore = runtime com patches/R2-nativo-leitor.patch):
//   R=<arvore>/runtime/ps2xRuntime
//   g++ -O2 -std=c++20 -I $R/include tools/nativo/renderiza.cpp $R/src/lib/gs/gs_swizzle.cpp
//       $R/src/lib/gs/ps2_gs_memory.cpp -lEGL -lGLESv2 -o renderiza            (numa linha so)
// Usar:
//   ./renderiza <snap.bin> <field> <gsvram.bin> <ramdump.bin> <buf> <saida.ppm> [larg alt]
//   (EGL_PLATFORM=surfaceless se nao houver tela; 512x448 por padrao, o tamanho do quadro de referencia)
#include "runtime/nativo/vif1_leitor.h"
#include "runtime/gs/gs_backend.h"
#include "runtime/gs/gs_swizzle.h"
#include "runtime/nativo/gs_proprio.h"

#include <EGL/egl.h>
#include <EGL/eglext.h>

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <string>
#include <unordered_map>
#include <vector>

namespace
{
    constexpr uint32_t kCorpo = 16384u;
    constexpr uint64_t kHash4dfe = 0x4DFEF01657B65F6Aull, kHash2cfd = 0x2CFD7F04D22A4C7Full, kHashCd8f = 0xCD8F1FC2068BD71Dull;

    struct Registro
    {
        char tipo;
        uint32_t startPC, top, itop;
        uint64_t hash;
        const uint8_t *corpo;
    };

    // O VU1State do runtime (include/runtime/ps2_vu1.h): so o que a montagem do pacote le.
    struct EstadoVu
    {
        float vf[32][4];
        int32_t vi[16];
        float acc[4];
        float q, p, i;
    };
    static_assert(sizeof(EstadoVu) == 32 * 16 + 64 + 16 + 12, "layout do VU1State");

    inline uint32_t ld32(const uint8_t *m, uint32_t qw, uint32_t w) { uint32_t v; std::memcpy(&v, m + ((qw & 0x3FFu) * 16u) + w * 4u, 4); return v; }
    using nativo::proprio::bits;
    using nativo::proprio::Gs;
    using nativo::proprio::Vert;
    using nativo::proprio::lePacote;

    // ---------------------------------------------------------------------------------------------------------------
    // GL: contexto EGL sem janela; o desenho e o GS espelho vem de runtime/nativo/gs_proprio.h (o mesmo do jogo)
    struct Gl
    {
        EGLDisplay dpy = EGL_NO_DISPLAY;
        EGLContext ctx = EGL_NO_CONTEXT;
        nativo::proprio::Fn fn;
        nativo::proprio::Programa prog;

        bool inicia(uint32_t w, uint32_t h)
        {
            dpy = eglGetDisplay(EGL_DEFAULT_DISPLAY);
            if (dpy == EGL_NO_DISPLAY || !eglInitialize(dpy, nullptr, nullptr))
            {
                std::fprintf(stderr, "EGL: sem display (tente EGL_PLATFORM=surfaceless)\n");
                return false;
            }
            eglBindAPI(EGL_OPENGL_ES_API);
            const EGLint atrib[] = {EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT, EGL_SURFACE_TYPE, EGL_PBUFFER_BIT, EGL_NONE};
            EGLConfig cfg;
            EGLint n = 0;
            if (!eglChooseConfig(dpy, atrib, &cfg, 1, &n) || n == 0)
            {
                const EGLint atrib2[] = {EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT, EGL_NONE};
                if (!eglChooseConfig(dpy, atrib2, &cfg, 1, &n) || n == 0)
                    return false;
            }
            const EGLint ca[] = {EGL_CONTEXT_MAJOR_VERSION, 3, EGL_NONE};
            ctx = eglCreateContext(dpy, cfg, EGL_NO_CONTEXT, ca);
            if (ctx == EGL_NO_CONTEXT || !eglMakeCurrent(dpy, EGL_NO_SURFACE, EGL_NO_SURFACE, ctx))
            {
                std::fprintf(stderr, "EGL: sem contexto GLES 3 sem superficie\n");
                return false;
            }
            std::string faltando;
            if (!fn.carrega([](const char *nome) { return reinterpret_cast<void *>(eglGetProcAddress(nome)); }, faltando))
            {
                std::fprintf(stderr, "GL: faltam %s\n", faltando.c_str());
                return false;
            }
            return prog.cria(fn, w, h);
        }

        void grava(const char *caminho, uint32_t w, uint32_t h, nativo::proprio::GLuint qual)
        {
            const uint32_t larg = prog.larg, alt = prog.alt;
            std::vector<uint8_t> px(static_cast<size_t>(larg) * alt * 4u);
            fn.BindFramebuffer(nativo::proprio::k::FRAMEBUFFER, qual);
            fn.PixelStorei(nativo::proprio::k::PACK_ALIGNMENT, 4);
            fn.ReadPixels(0, 0, larg, alt, nativo::proprio::k::RGBA, nativo::proprio::k::UNSIGNED_BYTE, px.data());
            FILE *f = std::fopen(caminho, "wb");
            if (!f)
                return;
            std::fprintf(f, "P6\n%u %u\n255\n", w, h);
            for (uint32_t y = 0; y < h; ++y)
                for (uint32_t x = 0; x < w; ++x)
                    std::fwrite(&px[(static_cast<size_t>(y) * larg + x) * 4u], 1, 3, f);
            std::fclose(f);
        }
    };

    // ---------------------------------------------------------------------------------------------------------------
    // RENDERIZA_CLIP=1: o lote do cd8f desenhado em espaco de recorte, a conta do GSNativeMesh::computeCd8f sem a divisao:
    // a GPU recorta e divide (como no renderizador do jogo vai ser, no vertex shader). Os triangulos que o VU1 pula por
    // recorte (CLIP) passam a ser desenhados (recortados pela GPU); o pulo por marca (vi6) e por costas continua.
    // Serve tambem para a entrada 0x358 (a com recorte, que nao tem versao nativa): RENDERIZA_358=1.
    uint32_t desenhaCd8fRecorte(Gs &gs, const uint8_t *pl, const uint64_t tag[2])
    {
        constexpr uint32_t H = kGsNativeMeshHeaderQw;
        int32_t h0[4], h1[4];
        std::memcpy(h0, pl, 16);
        std::memcpy(h1, pl + 16, 16);
        const uint32_t count = static_cast<uint32_t>(h0[0]);
        const int32_t vi6 = h0[1], vi8 = h0[2];
        float I;
        std::memcpy(&I, &h1[0], 4);
        float V[4][4], c21[4], c23[4], c26[4], c27[4], c28[4];
        auto ld = [&](uint32_t q, float o[4]) { std::memcpy(o, pl + q * 16u, 16); };
        for (uint32_t i = 0; i < 4u; ++i) ld(2u + i, V[i]);
        ld(10u, c21); ld(11u, c23); ld(12u, c26); ld(13u, c27); ld(14u, c28);
        gs.reg(nativo::PRIM, (tag[0] >> 47) & 0x7FFu);
        const int c = gs.ctx();
        const float ofx = float(bits(gs.xyoff[c], 0, 16)) / 16.0f, ofy = float(bits(gs.xyoff[c], 32, 16)) / 16.0f;
        const uint32_t zpsm = bits(gs.zbuf[c], 24, 4);
        const double zmax = zpsm == 0 ? 4294967295.0 : zpsm == 1 ? 16777215.0 : 65535.0;
        std::vector<Vert> vs(count);
        std::vector<float> hom(count * 3u);
        uint32_t tris = 0;
        for (uint32_t k = 0; k < count; ++k)
        {
            const uint32_t rb = H + 3u * k;
            int32_t P[4], col[4], uv[4];
            std::memcpy(P, pl + rb * 16u, 16);
            std::memcpy(col, pl + (rb + 1u) * 16u, 16);
            std::memcpy(uv, pl + (rb + 2u) * 16u, 16);
            const float pos[3] = {float(P[0]) * c23[0], float(P[1]) * c23[1], float(P[2]) * c23[2]};
            float pr[4];
            for (uint32_t l = 0; l < 4u; ++l)
                pr[l] = ((V[0][l] * pos[0] + V[1][l] * pos[1]) + V[2][l] * pos[2]) + V[3][l];
            Vert &v = vs[k];
            v.w = pr[3];
            v.x = pr[0] - ofx * pr[3];
            v.y = pr[1] - ofy * pr[3];
            v.z = static_cast<float>(double(pr[2]) * 16.0 / 16.0 / zmax); // a conta do GS: Z = proj.z / w (x16 >> 4)
            float cc[4];
            for (uint32_t l = 0; l < 4u; ++l) { const float x = float(col[l]) * c21[l]; cc[l] = std::floor(std::max(0.0f, x < I ? x : I)); }
            v.r = cc[0]; v.g = cc[1]; v.b = cc[2]; v.a = cc[3];
            v.s = float(uv[0]) / 4096.0f + c26[0];
            v.t = float(uv[1]) / 4096.0f + c26[1];
            v.q = 1.0f + c26[2];
            float fg = c27[3] + c28[3] * pr[3];
            fg = std::max(0.0f, std::min(fg, I));
            v.fog = std::min(255.0f, std::floor(fg));
            hom[k * 3u] = v.x; hom[k * 3u + 1u] = v.y; hom[k * 3u + 2u] = v.w;
            if (k >= 2u)
            {
                const int32_t marcas = P[3] & 0xFFFF;
                if ((marcas & vi6) != 0)
                    continue;
                const float *a = &hom[(k - 2u) * 3u], *b = &hom[(k - 1u) * 3u], *s3 = &hom[k * 3u];
                const float det = a[0] * (b[1] * s3[2] - b[2] * s3[1]) - a[1] * (b[0] * s3[2] - b[2] * s3[0]) + a[2] * (b[0] * s3[1] - b[1] * s3[0]);
                const float ws = a[2] * b[2] * s3[2];
                float z = -det * (ws < 0.0f ? -1.0f : 1.0f); // o mesmo sinal do produto vetorial na tela (com w > 0)
                if ((marcas & vi8) != 0)
                    z = -z;
                if (z < 0.0f)
                    continue;
                gs.triangulo(vs[k - 2u], vs[k - 1u], vs[k], !bits(gs.primEf(), 3, 1));
                ++tris;
            }
        }
        return tris;
    }

    // ---------------------------------------------------------------------------------------------------------------
    // Os pacotes do GSNativeMesh, montados como no ps2_vu1_core.cpp (registradores do VU1 + memoria)
    bool montaPacote(uint64_t hash, uint32_t pc, const EstadoVu &r, const uint8_t *mem, uint32_t top, std::vector<uint8_t> &pl,
                     uint64_t tag[2])
    {
        constexpr uint32_t H = kGsNativeMeshHeaderQw;
        const bool e4dfe = (hash == kHash4dfe || hash == kHash2cfd) && pc == 0x520u;
        // RENDERIZA_358=1 (experimento): trata a entrada 0x358 do cd8f (a com recorte, ~394 execucoes por quadro, sem versao
        // nativa ainda) com a mesma conta do 0x20C0. Hipotese: mesma entrada de dados; os triangulos recortados somem.
        static const bool e358 = [] { const char *v = std::getenv("RENDERIZA_358"); return v && *v == '1'; }();
        const bool eCd8f = hash == kHashCd8f && (pc == 0x20C0u || pc == 0x2338u || pc == 0x2378u || (e358 && pc == 0x358u));
        if (!e4dfe && !eCd8f)
            return false;
        const uint32_t count = static_cast<uint32_t>(static_cast<int16_t>(ld32(mem, top, 0) & 0xFFFFu) & r.vi[8]) & 0xFFFFu;
        if (count < 3u || count > 2048u)
            return false;
        std::memcpy(tag, mem + (top & 0x3FFu) * 16u, 16);
        const uint64_t tl = tag[0], th = tag[1];
        const bool forma = (tl & 0x7FFFu) == count && ((tl >> 46) & 1u) && ((tl >> 58) & 3u) == 0u && ((tl >> 60) & 0xFu) == 3u &&
                           (th & 0xFFFu) == 0x412u;
        if (!forma)
            return false;
        auto qw = [&](uint32_t q) { return mem + (q & 0x3FFu) * 16u; };
        if (eCd8f)
        {
            pl.assign(static_cast<size_t>(H + 3u * count) * 16u, 0u);
            const int32_t h0[4] = {int32_t(count), int32_t(uint16_t(r.vi[6])), int32_t(uint16_t(r.vi[8])), GSNativeMesh::kCd8fMagic};
            uint32_t h1[4] = {0, 0, 0, 0};
            std::memcpy(&h1[0], &r.i, 4);
            std::memcpy(pl.data(), h0, 16);
            std::memcpy(pl.data() + 16, h1, 16);
            static const int regs[11] = {1, 2, 3, 4, 9, 10, 11, 12, 21, 23, 26};
            for (int i = 0; i < 11; ++i)
                std::memcpy(pl.data() + (2 + i) * 16, r.vf[regs[i]], 16);
            std::memcpy(pl.data() + 13 * 16, qw(8), 16);
            std::memcpy(pl.data() + 14 * 16, qw(9), 16);
            for (uint32_t q = 0; q < 3u * count; ++q)
                std::memcpy(pl.data() + static_cast<size_t>(H + q) * 16u, qw(top + 2u + q), 16);
            return true;
        }
        int32_t lo = 0x7FFFFFFF, hi = -1;
        for (uint32_t k = 0; k < count; ++k)
            for (uint32_t l = 1; l < 4u; ++l)
            {
                const int32_t a = static_cast<int32_t>(ld32(mem, top + 2u + 6u * k + 3u, l) & 0x3FFu);
                lo = std::min(lo, a);
                hi = std::max(hi, a);
            }
        const uint32_t ossos = std::min<uint32_t>(static_cast<uint32_t>(hi - lo + 4), 1024u);
        pl.assign(static_cast<size_t>(H + 6u * count + ossos) * 16u, 0u);
        const uint32_t h0[4] = {count, uint32_t(r.vi[3]), uint32_t(r.vi[8]), 0x4D455348u};
        const uint32_t h1[4] = {uint32_t(lo), ossos, 0u, 0u};
        std::memcpy(pl.data(), h0, 16);
        std::memcpy(pl.data() + 16, h1, 16);
        static const int regs[9] = {1, 2, 3, 4, 9, 10, 11, 12, 25};
        for (int i = 0; i < 9; ++i)
            std::memcpy(pl.data() + (2 + i) * 16, r.vf[regs[i]], 16);
        for (int i = 0; i < 7; ++i)
            std::memcpy(pl.data() + (11 + i) * 16, qw(200 + i), 16);
        std::memcpy(pl.data() + 18 * 16, qw(211), 16);
        for (uint32_t q = 0; q < 6u * count; ++q)
            std::memcpy(pl.data() + static_cast<size_t>(H + q) * 16u, qw(top + 2u + q), 16);
        for (uint32_t i = 0; i < ossos; ++i)
            std::memcpy(pl.data() + static_cast<size_t>(H + 6u * count + i) * 16u, qw(lo + i), 16);
        return true;
    }
}

namespace
{
    std::vector<uint8_t> leArquivo(const char *caminho)
    {
        std::vector<uint8_t> d;
        FILE *f = std::fopen(caminho, "rb");
        if (!f)
        {
            std::perror(caminho);
            return d;
        }
        std::fseek(f, 0, SEEK_END);
        d.resize(static_cast<size_t>(std::ftell(f)));
        std::fseek(f, 0, SEEK_SET);
        if (std::fread(d.data(), 1, d.size(), f) != d.size())
            d.clear();
        std::fclose(f);
        return d;
    }

    // A caminhada pela lista do dump da RAM: os DIRECT saem inteiros da RAM (o snap corta cada pacote em 16 KB, e um
    // upload passa disso); cada execucao do VU1 pega, na ordem, o par M/C + R do snap.
    struct Caminhada
    {
        nativo::Fluxo &fl;
        Gs &gs;
        const std::vector<Registro> &execs; // M/C, R e os K (XGKICK) de cada execucao, na ordem
        size_t proxima = 0;
        nativo::EstadoGif eDirect;
        std::vector<uint8_t> buf, pl, saida, pacote;
        std::map<std::string, uint64_t> programas;
        uint64_t lotesNativos = 0, verticesNativos = 0, execsFora = 0, foraDeOrdem = 0, kicksUsados = 0;
        bool contar = false;

        void unpack(const nativo::InfoUnpack &) {}
        void direct(uint32_t inicio, uint32_t qw)
        {   // copia o pacote para um buffer continuo (os IMAGE podem cruzar trechos da cadeia)
            buf.resize(static_cast<size_t>(qw) * 16u);
            for (uint32_t k = 0; k < qw * 4u; ++k)
            {
                const uint32_t w = fl.palavra(inicio + k);
                std::memcpy(buf.data() + k * 4u, &w, 4);
            }
            lePacote(gs, eDirect, buf.data(), static_cast<uint32_t>(buf.size()));
        }
        void exec(char tipo, uint32_t startPC, uint32_t, uint32_t)
        {
            if (proxima + 1 >= execs.size())
            {
                ++foraDeOrdem;
                return;
            }
            const Registro &m = execs[proxima], &r = execs[proxima + 1];
            proxima += 2;
            const size_t k0 = proxima; // os XGKICK desta execucao (gravados com PS2X_VU1_SNAP_REGS e sem a troca nativa)
            while (proxima < execs.size() && execs[proxima].tipo == 'K')
                ++proxima;
            const size_t k1 = proxima;
            if (m.tipo != tipo || r.tipo != 'R' || (tipo == 'M' && m.startPC != startPC))
            {
                ++foraDeOrdem;
                return;
            }
            // RENDERIZA_SAIDA: "fora" (padrao) = a saida exata do VU1 (K) so onde a conta propria nao cobre; "tudo" = a
            // saida exata em todas as execucoes (isola o desenho da conta); "nada" = sem saida exata.
            static const int modoSaida = [] { const char *v = std::getenv("RENDERIZA_SAIDA");
                return v && std::strcmp(v, "tudo") == 0 ? 2 : (v && std::strcmp(v, "nada") == 0 ? 0 : 1); }();
            auto usaKicks = [&] {
                for (size_t k = k0; k < k1; ++k)
                {
                    nativo::EstadoGif ek;
                    lePacote(gs, ek, execs[k].corpo, std::min<uint32_t>(execs[k].top, kCorpo));
                    kicksUsados += contar;
                }
            };
            if (modoSaida == 2)
            {
                usaKicks();
                return;
            }
            EstadoVu vu;
            std::memcpy(&vu, r.corpo, sizeof(vu));
            char nome[48];
            std::snprintf(nome, sizeof(nome), "%04llx:%x", (unsigned long long)(r.hash >> 48), r.startPC);
            if (contar)
                ++programas[nome];
            uint64_t tag[2];
            if (!montaPacote(r.hash, r.startPC, vu, m.corpo, m.top, pl, tag))
            {
                execsFora += contar;
                if (modoSaida == 1)
                    usaKicks();
                return;
            }
            static const bool recorte = [] { const char *v = std::getenv("RENDERIZA_CLIP"); return v && *v == '1'; }();
            if (recorte && GSNativeMesh::isCd8f(pl.data(), static_cast<uint32_t>(pl.size())))
            {
                int32_t n0;
                std::memcpy(&n0, pl.data(), 4);
                desenhaCd8fRecorte(gs, pl.data(), tag);
                if (contar)
                {
                    ++lotesNativos;
                    verticesNativos += static_cast<uint32_t>(n0);
                }
                return;
            }
            const uint32_t n = GSNativeMesh::compute(pl.data(), static_cast<uint32_t>(pl.size()), saida);
            if (n == 0)
                return;
            if (contar)
            {
                ++lotesNativos;
                verticesNativos += n;
            }
            // a saida vai pelo mesmo decodificador PACKED (tag do VU1 + 3 qwords por vertice)
            pacote.resize(16u + saida.size());
            std::memcpy(pacote.data(), tag, 16);
            std::memcpy(pacote.data() + 16, saida.data(), saida.size());
            nativo::EstadoGif ev;
            lePacote(gs, ev, pacote.data(), static_cast<uint32_t>(pacote.size()));
        }
    };
}

int main(int argc, char **argv)
{
    if (argc < 7)
    {
        std::fprintf(stderr, "uso: %s <snap.bin> <field> <gsvram.bin> <ramdump.bin> <buf 0|1> <saida.ppm> [largura altura]\n", argv[0]);
        return 1;
    }
    const uint32_t field = static_cast<uint32_t>(std::atoi(argv[2]));
    const uint32_t larg = argc > 8 ? std::atoi(argv[7]) : 512, alt = argc > 8 ? std::atoi(argv[8]) : 448;

    const std::vector<uint8_t> snap = leArquivo(argv[1]);
    const std::vector<uint8_t> vram0 = leArquivo(argv[3]);
    std::vector<uint8_t> ram = leArquivo(argv[4]);
    if (snap.empty() || vram0.size() < GSSwizzle::kMemorySize || ram.size() < 0x01000000u)
        return 1;
    ram.resize(0x02000000u, 0u);
    constexpr size_t kReg = 24u + kCorpo; // cabecalho: VS, tipo, 0, startPC, top, itop, hash
    std::vector<Registro> execs;
    const uint8_t *regsGs = nullptr; // registro 'G' (PS2X_VU1_SNAP_REGS): o estado do GS no comeco da captura
    uint32_t tick = 0;
    std::map<char, uint64_t> porTipo;
    for (size_t o = 0; o + kReg <= snap.size(); o += kReg)
    {
        const uint8_t *p = snap.data() + o;
        if (p[0] != 'V' || p[1] != 'S')
        {
            std::fprintf(stderr, "registro invalido em %zu\n", o);
            return 1;
        }
        Registro r{static_cast<char>(p[2]), 0, 0, 0, 0, p + 24};
        std::memcpy(&r.startPC, p + 4, 4);
        std::memcpy(&r.top, p + 8, 4);
        std::memcpy(&r.itop, p + 12, 4);
        std::memcpy(&r.hash, p + 16, 8);
        if (r.tipo == 'V')
        {
            tick = r.startPC;
            continue;
        }
        if (r.tipo == 'G' && tick <= field)
            regsGs = r.corpo;
        if (tick != field)
            continue;
        ++porTipo[r.tipo];
        if (r.tipo == 'M' || r.tipo == 'C' || r.tipo == 'R' || r.tipo == 'K')
            execs.push_back(r);
    }
    std::printf("estado inicial do GS: %s\n", regsGs ? "gravado (registro G)" : "suposto (XYOFFSET/SCISSOR da tela, resto zero)");
    std::printf("field %u no snap:", field);
    for (auto &[t, n] : porTipo)
        std::printf(" %c %llu", t, (unsigned long long)n);
    std::printf("\n");

    Gl gl;
    if (!gl.inicia(1024, 1024))
        return 1;
    nativo::Fluxo fl;
    const uint32_t tadr = nativo::palavraRam(ram.data(), 0x754C80u + static_cast<uint32_t>(std::atoi(argv[5])) * 0x80u);
    fl.monta(ram.data(), tadr);
    std::printf("cadeia: tadr 0x%x, %u tags, %u palavras\n", tadr, fl.tags, fl.total);

    // Estado do GS que o quadro nao escreve (fica do boot). Hipotese, ate gravarmos o estado do GS junto da captura:
    // XYOFFSET_1 = 2048 - meia tela (512x448), SCISSOR_1 = a tela inteira. Os valores escritos no quadro valem por cima.
    auto estadoInicial = [&](Gs &gs) {
        gs.xyoff[0] = gs.xyoff[1] = (uint64_t((2048u - larg / 2u) * 16u)) | (uint64_t((2048u - alt / 2u) * 16u) << 32);
        gs.scissor[0] = gs.scissor[1] = uint64_t(larg - 1u) << 16 | (uint64_t(alt - 1u) << 48);
        gs.zbuf[0] = gs.zbuf[1] = 0;
        if (regsGs)
        {   // o estado gravado vale por cima (so registradores de estado: nada de vertice, transferencia ou sinal)
            for (uint32_t r = 0; r < 0x60u; ++r)
            {
                if (r == nativo::XYZF2 || r == nativo::XYZ2 || r == nativo::XYZF3 || r == nativo::XYZ3 || r == nativo::TEXFLUSH ||
                    (r >= nativo::BITBLTBUF && r <= nativo::TRXDIR) || r == 0x54)
                    continue;
                uint64_t v;
                std::memcpy(&v, regsGs + r * 8u, 8);
                gs.reg(static_cast<uint8_t>(r), v);
            }
        }
        std::memcpy(gs.vram.data(), vram0.data(), GSSwizzle::kMemorySize);
        gs.limpaTexturas();
    };

    // 1a passada: so conta os triangulos por alvo; o FRAME mais usado vira a imagem
    Gs conta(gl.fn, gl.prog);
    estadoInicial(conta);
    conta.fbpAlvo = 0xFFFFFFFFu;
    {
        nativo::EstadoVif vif;
        Caminhada c{fl, conta, execs};
        nativo::percorre(fl, vif, c);
    }
    uint32_t melhor = 0;
    uint64_t maisTris = 0;
    std::printf("triangulos por alvo (FBP):");
    for (auto &[fbp, n] : conta.trisPorFbp)
    {
        std::printf(" 0x%x:%llu", fbp, (unsigned long long)n);
        if (n > maisTris) { maisTris = n; melhor = fbp; }
    }
    std::printf("\nalvo escolhido: FBP 0x%x\n", melhor);

    // passada de verdade
    Gs gs(gl.fn, gl.prog);
    estadoInicial(gs);
    gs.fbpAlvo = melhor;
    if (const char *r = std::getenv("RENDERIZA_RASTRO"); r && *r)
    {   // RENDERIZA_RASTRO=<fbp hex>: os lotes desenhados nesse FBP, com o estado (o mesmo rastro do jogo)
        gs.rastro = true;
        gs.rastroFbp = static_cast<uint32_t>(std::strtoul(r, nullptr, 16));
    }
    nativo::EstadoVif vif;
    Caminhada c{fl, gs, execs};
    c.contar = true;
    nativo::percorre(fl, vif, c);
    gs.descarrega();
    gl.grava(argv[6], larg, alt, gs.alvo(melhor, 8, 0).fbo);
    std::printf("alvos desenhados:");
    for (auto &[fbp, a] : gs.alvos)
    {
        char nome[512];
        std::snprintf(nome, sizeof(nome), "%s-fbp%x.ppm", argv[6], fbp);
        gl.grava(nome, larg, alt, a.fbo);
        std::printf(" 0x%x (FBW %u, PSM 0x%x) -> %s;", fbp, a.fbw, a.psm, nome);
    }
    std::printf("\ntexturas lidas de um alvo do quadro (render to texture): %llu desenhos\n", (unsigned long long)gs.texturasDeAlvo);

    std::printf("execucoes do VU1 (programa:pc de entrada):");
    for (auto &[n, k] : c.programas)
        std::printf(" %s:%llu", n.c_str(), (unsigned long long)k);
    std::printf("\nregistros do snap consumidos: %zu de %zu; fora de ordem: %llu\n", c.proxima, execs.size(),
                (unsigned long long)c.foraDeOrdem);
    std::printf("lotes nativos (sem VU1): %llu, %llu vertices; execucoes fora (programa nao coberto): %llu; pacotes exatos do VU1 usados: %llu (K no snap: %llu)\n",
                (unsigned long long)c.lotesNativos, (unsigned long long)c.verticesNativos, (unsigned long long)c.execsFora,
                (unsigned long long)c.kicksUsados, (unsigned long long)porTipo['K']);
    std::printf("triangulos desenhados: %llu; em outro alvo (fora): %llu; desenhos GL: %llu; uploads: %llu (%llu KB); texturas: %zu\n",
                (unsigned long long)gs.trisDesenhados, (unsigned long long)gs.trisOutroAlvo, (unsigned long long)gs.desenhos,
                (unsigned long long)gs.uploads, (unsigned long long)(gs.bytesUpload / 1024), gs.texturas.size());
    std::printf("imagem: %s (%ux%u)\n", argv[6], larg, alt);
    return 0;
}
