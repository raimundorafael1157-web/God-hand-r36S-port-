// Teste da escrita de outro formato num alvo (Gs::alvoParcial) sem dados do jogo: desenha num alvo CT32, escreve uma
// textura PSMT4 por cima de parte dele (uma pagina inteira e uma em parte), desenha de novo em outra parte e manda tudo
// para a VRAM espelho. Compara a VRAM final com o caminho antigo (ler o alvo inteiro e desfazer: PS2X_PROPRIO_PARCIAL=0
// dentro do mesmo programa) e confere o FBO na pagina escrita (leitura no formato do alvo, como o GS faria).
// Uso: EGL_PLATFORM=surfaceless teste_alvos   (g++ -std=c++20 -I<runtime>/include teste_alvos.cpp gs_swizzle.cpp -lEGL)
#include <EGL/egl.h>
#include <EGL/eglext.h>

#include "runtime/nativo/gs_proprio.h"

#include <cstdio>
#include <random>

using namespace nativo::proprio;

static uint64_t fq(float f) { uint32_t b; std::memcpy(&b, &f, 4); return uint64_t(b) << 32; }

struct Resultado
{
    std::vector<uint8_t> vram;
    std::vector<uint32_t> fboPagina; // FBO da pagina inteira escrita (64x32), antes de mandar para a VRAM
    size_t alvos = 0;
    uint64_t parciais = 0, desfeitos = 0;
};

static void sprite(Gs &gs, uint32_t cor, uint32_t x0, uint32_t y0, uint32_t x1, uint32_t y1)
{
    using namespace nativo;
    gs.reg(RGBAQ, cor | fq(1.0f));
    gs.reg(PRIM, 6ull);
    gs.reg(XYZ2, uint64_t(x0 * 16) | (uint64_t(y0 * 16) << 16));
    gs.reg(XYZ2, uint64_t(x1 * 16) | (uint64_t(y1 * 16) << 16));
    gs.descarrega();
}

struct Escrita
{
    uint32_t bp, bw, x, y, w, h;
};

static Resultado roda(Fn &fn, Programa &gl, bool parcial, const Escrita &e)
{
    using namespace nativo;
    Gs gs(fn, gl);
    gs.parcialLigado = parcial;
    std::mt19937 rng(77);
    for (auto &b : gs.vram)
        b = uint8_t(rng());
    // alvo 0x160, 256 de largura (FBW 4), CT32; a pagina 0x16d e a 14a: coluna 1, linha de paginas 3 (y 96..127)
    gs.reg(FRAME_1, 0x160ull | (4ull << 16));
    gs.reg(SCISSOR_1, 0ull | (255ull << 16) | (0ull << 32) | (223ull << 48));
    gs.reg(TEST_1, 0);
    gs.reg(ZBUF_1, (1ull << 32) | 0x100ull);
    gs.reg(XYOFFSET_1, 0);
    gs.reg(PRMODECONT, 1);
    sprite(gs, 0x40336699u, 0, 0, 256, 224);
    sprite(gs, 0x7F102030u, 10, 90, 200, 140);
    // escrita PSMT4 em 0x16d*32, BW 2 (128 px = 1 pagina T4 por linha). Retangulo 0,0 128x160: a 1a pagina inteira
    // (0x16d), a 2a (0x16e) so as linhas 128..159
    const uint32_t w = e.w, h = e.h;
    gs.reg(BITBLTBUF, (uint64_t(e.bp) << 32) | (uint64_t(e.bw) << 48) | (0x14ull << 56));
    gs.reg(TRXPOS, (uint64_t(e.x) << 32) | (uint64_t(e.y) << 48));
    gs.reg(TRXREG, uint64_t(w) | (uint64_t(h) << 32));
    gs.reg(TRXDIR, 0);
    std::vector<uint8_t> dados(w * h / 2);
    for (auto &b : dados)
        b = uint8_t(rng());
    gs.imagem(dados.data(), static_cast<uint32_t>(dados.size()));
    Resultado r;
    // um desenho que nao passa pelas paginas escritas (tesoura so nas linhas 0..63) puxa os pendentes para o FBO
    gs.reg(SCISSOR_1, 0ull | (255ull << 16) | (0ull << 32) | (63ull << 48));
    sprite(gs, 0x20AA5500u, 0, 0, 40, 40);
    if (auto it = gs.alvos.find(0x160); it != gs.alvos.end())
    {
        r.fboPagina.resize(64 * 32);
        fn.BindFramebuffer(k::FRAMEBUFFER, it->second.fbo);
        fn.ReadPixels(64, 96, 64, 32, k::RGBA, k::UNSIGNED_BYTE, r.fboPagina.data());
    }
    r.alvos = gs.alvos.size();
    r.parciais = gs.alvosParciais;
    r.desfeitos = gs.alvosDesfeitos;
    gs.alvosParaVram(0, 0x800);
    r.vram = gs.vram;
    return r;
}

int main()
{
    EGLDisplay dpy = eglGetDisplay(EGL_DEFAULT_DISPLAY);
    if (!eglInitialize(dpy, nullptr, nullptr))
        return std::fprintf(stderr, "sem EGL\n"), 1;
    eglBindAPI(EGL_OPENGL_ES_API);
    const EGLint atrib[] = {EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT, EGL_SURFACE_TYPE, EGL_PBUFFER_BIT, EGL_NONE};
    EGLConfig cfg;
    EGLint n = 0;
    if (!eglChooseConfig(dpy, atrib, &cfg, 1, &n) || n == 0)
    {
        const EGLint atrib2[] = {EGL_RENDERABLE_TYPE, EGL_OPENGL_ES3_BIT, EGL_NONE};
        if (!eglChooseConfig(dpy, atrib2, &cfg, 1, &n) || n == 0)
            return std::fprintf(stderr, "sem config EGL\n"), 1;
    }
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
    // a pagina 0x16d inteira + parte da 0x16e; base fora do comeco da pagina; BW 1 (meia pagina de T4 por linha)
    const Escrita casos[] = {{0x16du * 32u, 2, 0, 0, 128, 160}, {0x16du * 32u + 4u, 2, 16, 8, 64, 40}, {0x16du * 32u, 1, 0, 0, 64, 64}};
    int falhas = 0;
    for (size_t i = 0; i < 3; ++i)
    {
        const Resultado velho = roda(fn, gl, false, casos[i]), novo = roda(fn, gl, true, casos[i]);
        std::printf("caso %zu: ", i);
        std::printf("antigo: alvos %zu, desfeitos %llu | parcial: alvos %zu, desfeitos %llu, escritas parciais %llu\n", velho.alvos,
                    (unsigned long long)velho.desfeitos, novo.alvos, (unsigned long long)novo.desfeitos, (unsigned long long)novo.parciais);
        if (novo.desfeitos != 0 || novo.parciais != 1)
            ++falhas, std::printf("FALHA: o caminho parcial desfez o alvo ou nao passou por alvoParcial\n");
        size_t dif = 0, primeiro = SIZE_MAX;
        for (size_t i = 0; i < velho.vram.size(); ++i)
            if (velho.vram[i] != novo.vram[i])
            {
                ++dif;
                if (primeiro == SIZE_MAX)
                    primeiro = i;
            }
        std::printf("VRAM final: %zu bytes diferentes do caminho antigo", dif);
        if (dif)
            std::printf(" (primeiro em 0x%zx, pagina 0x%zx)", primeiro, primeiro / 8192);
        std::printf("\n");
        falhas += dif != 0;
        // FBO na pagina 0x16d = os bytes da VRAM lidos como CT32 (alfa como o FBO guarda)
        if (i == 0 && novo.fboPagina.size() == 64 * 32)
        {
            int ruins = 0;
            for (uint32_t y = 0; y < 32; ++y)
                for (uint32_t x = 0; x < 64; ++x)
                {
                    const auto &f = GSSwizzle::GetFormat(0);
                    const auto loc = GSSwizzle::Locate(f, 0x160u * 32u, 4, 64 + x, 96 + y);
                    const uint32_t v = GSSwizzle::LoadAt(f, &novo.vram[loc.byte], loc.shift);
                    ruins += Gs::paraFbo(v) != novo.fboPagina[y * 64 + x];
                }
            std::printf("FBO da pagina escrita: %d de 2048 pixels diferentes da VRAM lida em CT32\n", ruins);
            falhas += ruins != 0;
        }
    }
    std::printf(falhas ? "FALHOU\n" : "ok\n");
    return falhas ? 1 : 0;
}
