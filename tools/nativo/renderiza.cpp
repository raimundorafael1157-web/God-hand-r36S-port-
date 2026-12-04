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

#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl3.h>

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
    inline uint32_t bits(uint64_t v, int lo, int n) { return static_cast<uint32_t>((v >> lo) & ((1ull << n) - 1ull)); }

    // ---------------------------------------------------------------------------------------------------------------
    // GL
    struct Gl
    {
        EGLDisplay dpy = EGL_NO_DISPLAY;
        EGLContext ctx = EGL_NO_CONTEXT;
        GLuint fbo = 0, cor = 0, prof = 0, prog = 0, vbo = 0, vao = 0;
        GLint uTex = -1, uUsaTex = -1, uTfx = -1, uTcc = -1, uAtst = -1, uAref = -1, uFog = -1, uFogCol = -1, uTam = -1, uFst = -1, uEscala = -1, uAlvoTex = -1;
        uint32_t larg = 640, alt = 512;

        bool inicia(uint32_t w, uint32_t h)
        {
            larg = w;
            alt = h;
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
            glGenTextures(1, &cor);
            glBindTexture(GL_TEXTURE_2D, cor);
            glTexStorage2D(GL_TEXTURE_2D, 1, GL_RGBA8, w, h);
            glGenRenderbuffers(1, &prof);
            glBindRenderbuffer(GL_RENDERBUFFER, prof);
            glRenderbufferStorage(GL_RENDERBUFFER, GL_DEPTH_COMPONENT32F, w, h);
            glGenFramebuffers(1, &fbo);
            glBindFramebuffer(GL_FRAMEBUFFER, fbo);
            glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, cor, 0);
            glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, prof);
            if (glCheckFramebufferStatus(GL_FRAMEBUFFER) != GL_FRAMEBUFFER_COMPLETE)
                return false;
            glViewport(0, 0, w, h);
            glClearColor(0, 0, 0, 0);
            glClearDepthf(0.0f);
            glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT);
            // Vertice: posicao ja em pixels (GS), z em [0,1], cor 0..255, STQ (ou UV em texels com FST), neblina 0..255.
            const char *vs = R"(#version 300 es
layout(location=0) in vec4 aPos; layout(location=1) in vec4 aCor; layout(location=2) in vec3 aStq; layout(location=3) in float aFog;
uniform vec2 uTela;
out vec4 vCor; out vec3 vStq; out float vFog;
void main(){ float w = aPos.w; gl_Position = vec4(aPos.x / uTela.x * 2.0 - w, aPos.y / uTela.y * 2.0 - w, aPos.z * 2.0 - w, w);
  vCor = aCor; vStq = aStq; vFog = aFog; })";
            // Fragmento: TFX (0 modulate, 1 decal, 2/3 highlight), TCC, teste de alfa (ATST), neblina. Alfa do GS: 0x80 = 1.
            const char *fs = R"(#version 300 es
precision highp float;
in vec4 vCor; in vec3 vStq; in float vFog;
uniform sampler2D uTex; uniform int uUsaTex, uTfx, uTcc, uAtst, uFst, uAlvoTex; uniform float uAref; uniform int uFog; uniform vec3 uFogCol; uniform vec2 uTam, uEscala;
out vec4 o;
void main(){
  vec4 c = vCor;
  if (uUsaTex != 0) {
    vec2 uv = (uFst != 0 ? vStq.xy / uTam : vStq.xy / vStq.z) * uEscala;
    vec4 t = texture(uTex, uv) * 255.0;
    if (uAlvoTex != 0) t.a = texture(uTex, uv).a * 128.0; // alvo desenhado neste quadro: alfa guardado como a/128
    if (uTfx == 0) { c.rgb = t.rgb * vCor.rgb / 128.0; c.a = uTcc != 0 ? t.a * vCor.a / 128.0 : vCor.a; }
    else if (uTfx == 1) { c.rgb = t.rgb; c.a = uTcc != 0 ? t.a : vCor.a; }
    else { c.rgb = t.rgb * vCor.rgb / 128.0 + vCor.a; c.a = uTcc != 0 ? (uTfx == 2 ? t.a + vCor.a : t.a) : vCor.a; }
  }
  c = clamp(floor(c), 0.0, 255.0);
  float a = c.a;
  bool passa = true;
  if (uAtst == 0) passa = false; else if (uAtst == 2) passa = a < uAref; else if (uAtst == 3) passa = a <= uAref;
  else if (uAtst == 4) passa = a == uAref; else if (uAtst == 5) passa = a >= uAref; else if (uAtst == 6) passa = a > uAref;
  else if (uAtst == 7) passa = a != uAref;
  if (!passa) discard;
  if (uFog != 0) c.rgb = mix(uFogCol, c.rgb, vFog / 255.0);
  o = vec4(c.rgb / 255.0, c.a / 128.0);
})";
            auto compila = [](GLenum tipo, const char *src) {
                GLuint s = glCreateShader(tipo);
                glShaderSource(s, 1, &src, nullptr);
                glCompileShader(s);
                GLint ok = 0;
                glGetShaderiv(s, GL_COMPILE_STATUS, &ok);
                if (!ok)
                {
                    char log[2048];
                    glGetShaderInfoLog(s, sizeof(log), nullptr, log);
                    std::fprintf(stderr, "shader: %s\n", log);
                }
                return s;
            };
            prog = glCreateProgram();
            glAttachShader(prog, compila(GL_VERTEX_SHADER, vs));
            glAttachShader(prog, compila(GL_FRAGMENT_SHADER, fs));
            glLinkProgram(prog);
            GLint ok = 0;
            glGetProgramiv(prog, GL_LINK_STATUS, &ok);
            if (!ok)
                return false;
            glUseProgram(prog);
            glUniform2f(glGetUniformLocation(prog, "uTela"), float(w), float(h));
            uTex = glGetUniformLocation(prog, "uTex");
            uUsaTex = glGetUniformLocation(prog, "uUsaTex");
            uTfx = glGetUniformLocation(prog, "uTfx");
            uTcc = glGetUniformLocation(prog, "uTcc");
            uAtst = glGetUniformLocation(prog, "uAtst");
            uAref = glGetUniformLocation(prog, "uAref");
            uFog = glGetUniformLocation(prog, "uFog");
            uFogCol = glGetUniformLocation(prog, "uFogCol");
            uTam = glGetUniformLocation(prog, "uTam");
            uFst = glGetUniformLocation(prog, "uFst");
            uEscala = glGetUniformLocation(prog, "uEscala");
            uAlvoTex = glGetUniformLocation(prog, "uAlvoTex");
            glUniform1i(uTex, 0);
            glGenVertexArrays(1, &vao);
            glBindVertexArray(vao);
            glGenBuffers(1, &vbo);
            glBindBuffer(GL_ARRAY_BUFFER, vbo);
            constexpr GLsizei passo = 12 * 4; // x y z w | r g b a | s t q | neblina
            glVertexAttribPointer(0, 4, GL_FLOAT, GL_FALSE, passo, reinterpret_cast<void *>(0));
            glVertexAttribPointer(1, 4, GL_FLOAT, GL_FALSE, passo, reinterpret_cast<void *>(16));
            glVertexAttribPointer(2, 3, GL_FLOAT, GL_FALSE, passo, reinterpret_cast<void *>(32));
            glVertexAttribPointer(3, 1, GL_FLOAT, GL_FALSE, passo, reinterpret_cast<void *>(44));
            for (int i = 0; i < 4; ++i)
                glEnableVertexAttribArray(i);
            return true;
        }

        void grava(const char *caminho, uint32_t w, uint32_t h, GLuint qual)
        {
            std::vector<uint8_t> px(static_cast<size_t>(larg) * alt * 4u);
            glBindFramebuffer(GL_FRAMEBUFFER, qual);
            glReadPixels(0, 0, larg, alt, GL_RGBA, GL_UNSIGNED_BYTE, px.data());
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
    // O GS espelho: registradores, VRAM, montagem das primitivas
    struct Vert
    {
        float x, y, z, r, g, b, a, s, t, q, fog;
        float w = 1.0f; // 1 = ja na tela (GS); senao x, y, z vem multiplicados por w e a GPU recorta e divide
    };

    struct Gs
    {
        Gl &gl;
        std::vector<uint8_t> vram = std::vector<uint8_t>(GSSwizzle::kMemorySize, 0u);
        uint64_t prim = 0, prmode = 0, prmodecont = 1, rgbaq = 0, st = 0, uv = 0, fog = 0, texa = 0, fogcol = 0, texclut = 0;
        uint64_t tex0[2]{}, tex1[2]{}, clamp[2]{}, alpha[2]{}, test[2]{}, frame[2]{}, zbuf[2]{}, xyoff[2]{}, scissor[2]{}, fba[2]{};
        uint64_t bitblt = 0, trxpos = 0, trxreg = 0;
        uint32_t trxX = 0, trxY = 0;
        bool trxAtivo = false;
        uint32_t fbpAlvo = 0;    // so na 1a passada (0xFFFFFFFF = nao desenha nada, so conta)
        // Alvos de desenho: um FBO por FBP (cor + profundidade), comecando com o conteudo da VRAM (o quadro anterior). Uma
        // textura cujo TBP0 cai no comeco de um alvo ja desenhado neste quadro le o FBO (render to texture), nao a VRAM.
        struct Alvo
        {
            GLuint fbo = 0, cor = 0, prof = 0;
            uint32_t fbw = 0, psm = 0;
            uint64_t tris = 0;
            bool desenhado = false;
        };
        std::map<uint32_t, Alvo> alvos;
        uint64_t texturasDeAlvo = 0;
        Vert fila[3]{};
        uint32_t nfila = 0;
        uint32_t larg = 640, alt = 512;
        // estatisticas
        uint64_t trisDesenhados = 0, trisOutroAlvo = 0, desenhos = 0, uploads = 0, bytesUpload = 0;
        std::map<uint32_t, uint64_t> trisPorFbp;
        // lote atual (mesmo estado): triangulos acumulados
        std::vector<float> lote;
        std::string chaveLote;
        std::unordered_map<std::string, GLuint> texturas;

        explicit Gs(Gl &g) : gl(g) {}

        int ctx() const { return ((prmodecont & 1u) ? bits(prim, 9, 1) : bits(prmode, 9, 1)) ? 1 : 0; }
        uint64_t primEf() const { return (prmodecont & 1u) ? prim : (prim & 7u) | (prmode & ~7ull); }

        // --- uploads (host -> local) ---
        void comecaTransfer()
        {
            trxX = trxY = 0;
            trxAtivo = bits(0, 0, 1) == 0;
        }
        void imagem(const uint8_t *dados, uint32_t bytes)
        {
            descarrega(); // o lote pendente le a VRAM de antes do upload
            const uint32_t dbp = bits(bitblt, 32, 14), dbw = bits(bitblt, 48, 6), dpsm = bits(bitblt, 56, 6);
            const uint32_t dsax = bits(trxpos, 32, 11), dsay = bits(trxpos, 48, 11);
            const uint32_t rrw = bits(trxreg, 0, 12), rrh = bits(trxreg, 32, 12);
            if (rrw == 0 || rrh == 0)
                return;
            const GSSwizzle::Format &f = GSSwizzle::GetFormat(dpsm);
            if (f.kind == GSSwizzle::Kind::Invalid)
                return;
            ++uploads;
            bytesUpload += bytes;
            const uint32_t bitsPx = f.kind == GSSwizzle::Kind::Bits32 ? 32 : f.kind == GSSwizzle::Kind::Bits24 ? 24 : f.kind == GSSwizzle::Kind::Bits16 ? 16 : f.kind == GSSwizzle::Kind::Bits8 ? 8 : 4;
            const uint64_t total = uint64_t(bytes) * 8u / bitsPx;
            for (uint64_t k = 0; k < total && trxY < rrh; ++k)
            {
                uint32_t v = 0;
                const uint64_t b = k * bitsPx;
                if (bitsPx == 4)
                    v = (dados[b >> 3] >> (b & 4)) & 0xFu;
                else
                    for (uint32_t j = 0; j < bitsPx / 8; ++j)
                        v |= uint32_t(dados[(b >> 3) + j]) << (8 * j);
                const auto loc = GSSwizzle::Locate(f, dbp, dbw, (dsax + trxX) & 2047u, (dsay + trxY) & 2047u);
                if (f.kind == GSSwizzle::Kind::Bits24)
                {
                    uint32_t velho;
                    std::memcpy(&velho, &vram[loc.byte], 4);
                    v = (velho & 0xFF000000u) | (v & 0x00FFFFFFu);
                    std::memcpy(&vram[loc.byte], &v, 4);
                }
                else
                    GSSwizzle::StoreAt(f, &vram[loc.byte], loc.shift, v);
                if (++trxX == rrw)
                {
                    trxX = 0;
                    ++trxY;
                }
            }
            texturas.clear(); // a VRAM mudou: a decodificacao das texturas e refeita (fora do jogo; sem cache por conteudo)
        }

        uint32_t le(uint32_t psm, uint32_t base, uint32_t bw, uint32_t x, uint32_t y) const
        {
            const GSSwizzle::Format &f = GSSwizzle::GetFormat(psm);
            if (f.kind == GSSwizzle::Kind::Invalid)
                return 0;
            const auto loc = GSSwizzle::Locate(f, base, bw, x & 2047u, y & 2047u);
            return GSSwizzle::LoadAt(f, &vram[loc.byte], loc.shift);
        }

        // cor 32 bits (alfa 0..0x80) de um texel de 16/24 bits pela TEXA
        uint32_t expande16(uint32_t v) const
        {
            const uint32_t r = (v & 31u) << 3, g = ((v >> 5) & 31u) << 3, b = ((v >> 10) & 31u) << 3;
            const bool aem = bits(texa, 15, 1);
            const uint32_t a = (v & 0x8000u) ? bits(texa, 32, 8) : ((aem && (v & 0x7FFFu) == 0) ? 0u : bits(texa, 0, 8));
            return r | (g << 8) | (b << 16) | (a << 24);
        }

        // Decodifica a textura do TEX0 atual para RGBA (alfa ainda na escala do GS) e sobe para a GL.
        GLuint textura(uint64_t t0, uint32_t &tw, uint32_t &th)
        {
            const uint32_t tbp = bits(t0, 0, 14), tbw = bits(t0, 14, 6), psm = bits(t0, 20, 6);
            tw = 1u << std::min<uint32_t>(bits(t0, 26, 4), 10);
            th = 1u << std::min<uint32_t>(bits(t0, 30, 4), 10);
            const uint32_t cbp = bits(t0, 37, 14), cpsm = bits(t0, 51, 4), csa = bits(t0, 56, 5);
            char k[96];
            std::snprintf(k, sizeof(k), "%llx-%llx", (unsigned long long)(t0 & 0x1FFFFFFFFFFFFFFFull), (unsigned long long)texa);
            auto it = texturas.find(k);
            if (it != texturas.end())
                return it->second;
            std::vector<uint32_t> clut;
            const bool p8 = psm == 0x13 || psm == 0x1B, p4 = psm == 0x14 || psm == 0x24 || psm == 0x2C;
            if (p8 || p4)
            {
                const uint32_t n = p8 ? 256u : 16u;
                clut.resize(n);
                for (uint32_t i = 0; i < n; ++i)
                {
                    uint32_t x, y;
                    if (p8)
                    {
                        const uint32_t p = (i & 0xE7u) | ((i & 0x08u) << 1) | ((i & 0x10u) >> 1);
                        x = p & 15u;
                        y = p >> 4;
                    }
                    else
                    {   // CSM1, 4 bits: 8x2 por bloco de 16 cores; CSA escolhe o bloco
                        const uint32_t e = csa * 16u + i;
                        const uint32_t p = (e & 0xE7u) | ((e & 0x08u) << 1) | ((e & 0x10u) >> 1);
                        x = p & 15u;
                        y = p >> 4;
                        if (cpsm != 0)
                        {
                            x = (csa & 15u) * 8u % 16u + (i & 7u);
                            y = (csa / 2u) * 2u + (i >> 3);
                        }
                    }
                    const uint32_t c = le(cpsm, cbp, 1, x, y);
                    clut[i] = cpsm == 0 ? c : expande16(c);
                }
            }
            std::vector<uint32_t> px(static_cast<size_t>(tw) * th);
            for (uint32_t y = 0; y < th; ++y)
                for (uint32_t x = 0; x < tw; ++x)
                {
                    const uint32_t v = le(psm, tbp, tbw, x, y);
                    uint32_t c;
                    if (p8 || p4)
                        c = clut[v & (clut.size() - 1u)];
                    else if (psm == 0x00)
                        c = v;
                    else if (psm == 0x01)
                    {
                        const bool aem = bits(texa, 15, 1);
                        c = (v & 0xFFFFFFu) | (((aem && (v & 0xFFFFFFu) == 0) ? 0u : bits(texa, 0, 8)) << 24);
                    }
                    else
                        c = expande16(v);
                    px[static_cast<size_t>(y) * tw + x] = c;
                }
            GLuint t = 0;
            glGenTextures(1, &t);
            glBindTexture(GL_TEXTURE_2D, t);
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, tw, th, 0, GL_RGBA, GL_UNSIGNED_BYTE, px.data());
            texturas[k] = t;
            return t;
        }

        Alvo &alvo(uint32_t fbp, uint32_t fbw, uint32_t psm)
        {
            auto it = alvos.find(fbp);
            if (it != alvos.end())
                return it->second;
            Alvo a;
            a.fbw = fbw ? fbw : 8u;
            a.psm = psm;
            const uint32_t W = gl.larg, H = gl.alt;
            std::vector<uint32_t> px(static_cast<size_t>(W) * H, 0u);
            for (uint32_t y = 0; y < H; ++y)
                for (uint32_t x = 0; x < std::min(W, a.fbw * 64u); ++x)
                {
                    uint32_t v = le(psm == 0x02 || psm == 0x0A ? psm : (psm == 0x01 ? 0x01 : 0x00), fbp * 32u, a.fbw, x, y);
                    if (psm == 0x02 || psm == 0x0A)
                        v = expande16(v);
                    const uint32_t al = std::min<uint32_t>(255u, ((v >> 24) * 255u) / 128u);
                    px[static_cast<size_t>(y) * W + x] = (v & 0xFFFFFFu) | (al << 24);
                }
            glGenTextures(1, &a.cor);
            glBindTexture(GL_TEXTURE_2D, a.cor);
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, W, H, 0, GL_RGBA, GL_UNSIGNED_BYTE, px.data());
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST);
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST);
            glGenRenderbuffers(1, &a.prof);
            glBindRenderbuffer(GL_RENDERBUFFER, a.prof);
            glRenderbufferStorage(GL_RENDERBUFFER, GL_DEPTH_COMPONENT32F, W, H);
            glGenFramebuffers(1, &a.fbo);
            glBindFramebuffer(GL_FRAMEBUFFER, a.fbo);
            glFramebufferTexture2D(GL_FRAMEBUFFER, GL_COLOR_ATTACHMENT0, GL_TEXTURE_2D, a.cor, 0);
            glFramebufferRenderbuffer(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT, GL_RENDERBUFFER, a.prof);
            glClearDepthf(0.0f);
            glClear(GL_DEPTH_BUFFER_BIT);
            return alvos.emplace(fbp, a).first->second;
        }

        // --- estado do desenho e lotes ---
        std::string chaveEstado() const
        {
            const int c = ctx();
            char k[256];
            const uint64_t p = primEf();
            std::snprintf(k, sizeof(k), "%llx|%llx|%llx|%llx|%llx|%llx|%llx|%llx|%llx|%llx|%llx",
                          (unsigned long long)(p & 0x7F8u), (unsigned long long)tex0[c], (unsigned long long)tex1[c], (unsigned long long)clamp[c],
                          (unsigned long long)alpha[c], (unsigned long long)test[c], (unsigned long long)zbuf[c], (unsigned long long)scissor[c],
                          (unsigned long long)fogcol, (unsigned long long)texa, (unsigned long long)frame[c]);
            return k;
        }

        // O lote e desenhado com o estado de quando comecou (o registrador que fecha o lote ja mudou o estado atual).
        struct Regs
        {
            uint64_t prim, prmode, prmodecont, fogcol, texa;
            uint64_t tex0[2], tex1[2], clamp[2], alpha[2], test[2], frame[2], zbuf[2], scissor[2];
        };
        Regs regsLote{};
        Regs pegaRegs() const
        {
            Regs r{prim, prmode, prmodecont, fogcol, texa, {}, {}, {}, {}, {}, {}, {}, {}};
            for (int i = 0; i < 2; ++i)
            {
                r.tex0[i] = tex0[i]; r.tex1[i] = tex1[i]; r.clamp[i] = clamp[i]; r.alpha[i] = alpha[i];
                r.test[i] = test[i]; r.frame[i] = frame[i]; r.zbuf[i] = zbuf[i]; r.scissor[i] = scissor[i];
            }
            return r;
        }
        void poeRegs(const Regs &r)
        {
            prim = r.prim; prmode = r.prmode; prmodecont = r.prmodecont; fogcol = r.fogcol; texa = r.texa;
            for (int i = 0; i < 2; ++i)
            {
                tex0[i] = r.tex0[i]; tex1[i] = r.tex1[i]; clamp[i] = r.clamp[i]; alpha[i] = r.alpha[i];
                test[i] = r.test[i]; frame[i] = r.frame[i]; zbuf[i] = r.zbuf[i]; scissor[i] = r.scissor[i];
            }
        }
        void descarrega()
        {
            if (lote.empty())
                return;
            const Regs atual = pegaRegs();
            poeRegs(regsLote);
            desenhaLote();
            poeRegs(atual);
        }
        void desenhaLote()
        {
            const int c = ctx();
            const uint64_t p = primEf();
            const bool tme = bits(p, 4, 1), fge = bits(p, 5, 1), abe = bits(p, 6, 1), fst = bits(p, 8, 1);
            glUseProgram(gl.prog);
            const uint32_t fbp = bits(frame[c], 0, 9), fbw = bits(frame[c], 16, 6), fpsm = bits(frame[c], 24, 6);
            Alvo &destino = alvo(fbp, fbw, fpsm);
            destino.desenhado = true;
            glBindFramebuffer(GL_FRAMEBUFFER, destino.fbo);
            glViewport(0, 0, gl.larg, gl.alt);
            // FBMSK: bits mascarados nao sao escritos (so o caso comum: canais inteiros)
            const uint32_t msk = bits(frame[c], 32, 32);
            glColorMask((msk & 0xFFu) != 0xFFu, (msk & 0xFF00u) != 0xFF00u, (msk & 0xFF0000u) != 0xFF0000u, (msk & 0xFF000000u) != 0xFF000000u);
            glUniform1i(gl.uUsaTex, tme);
            glUniform1i(gl.uAlvoTex, 0);
            glUniform2f(gl.uEscala, 1.0f, 1.0f);
            if (tme)
            {
                uint32_t tw, th;
                glActiveTexture(GL_TEXTURE0);
                const uint32_t tbp = bits(tex0[c], 0, 14);
                auto rt = (tbp % 32u) == 0u ? alvos.find(tbp / 32u) : alvos.end();
                if (rt != alvos.end() && rt->second.desenhado && rt->second.fbo != destino.fbo)
                {
                    tw = 1u << std::min<uint32_t>(bits(tex0[c], 26, 4), 10);
                    th = 1u << std::min<uint32_t>(bits(tex0[c], 30, 4), 10);
                    glBindTexture(GL_TEXTURE_2D, rt->second.cor);
                    glUniform1i(gl.uAlvoTex, 1);
                    glUniform2f(gl.uEscala, float(tw) / float(gl.larg), float(th) / float(gl.alt));
                    ++texturasDeAlvo;
                }
                else
                    glBindTexture(GL_TEXTURE_2D, textura(tex0[c], tw, th));
                const bool lin = bits(tex1[c], 5, 1);
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, lin ? GL_LINEAR : GL_NEAREST);
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, lin ? GL_LINEAR : GL_NEAREST);
                const uint32_t wms = bits(clamp[c], 0, 2), wmt = bits(clamp[c], 2, 2);
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, wms == 0 ? GL_REPEAT : GL_CLAMP_TO_EDGE);
                glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, wmt == 0 ? GL_REPEAT : GL_CLAMP_TO_EDGE);
                glUniform2f(gl.uTam, float(tw) * 16.0f, float(th) * 16.0f);
                glUniform1i(gl.uTfx, bits(tex0[c], 35, 2));
                glUniform1i(gl.uTcc, bits(tex0[c], 34, 1));
                glUniform1i(gl.uFst, fst);
            }
            const uint64_t te = test[c];
            glUniform1i(gl.uAtst, bits(te, 0, 1) ? int(bits(te, 1, 3)) : 1);
            glUniform1f(gl.uAref, float(bits(te, 4, 8)));
            glUniform1i(gl.uFog, fge);
            glUniform3f(gl.uFogCol, float(bits(fogcol, 0, 8)), float(bits(fogcol, 8, 8)), float(bits(fogcol, 16, 8)));
            // profundidade: ZTE/ZTST (Z maior = mais perto), ZMSK
            const bool zte = bits(te, 16, 1);
            const uint32_t ztst = bits(te, 17, 2);
            if (zte && ztst != 1)
            {
                glEnable(GL_DEPTH_TEST);
                glDepthFunc(ztst == 0 ? GL_NEVER : ztst == 2 ? GL_GEQUAL : GL_GREATER);
            }
            else
                glDisable(GL_DEPTH_TEST);
            glDepthMask(bits(zbuf[c], 32, 1) ? GL_FALSE : GL_TRUE);
            if (!zte)
            {   // sem teste o GS ainda escreve Z se ZMSK = 0
                glEnable(GL_DEPTH_TEST);
                glDepthFunc(GL_ALWAYS);
            }
            // mistura: (A - B) * C + D
            if (abe)
            {
                const uint64_t al = alpha[c];
                const uint32_t A = bits(al, 0, 2), B = bits(al, 2, 2), C = bits(al, 4, 2), D = bits(al, 6, 2);
                const GLenum fc = C == 0 ? GL_SRC_ALPHA : C == 1 ? GL_DST_ALPHA : GL_CONSTANT_ALPHA;
                const GLenum fcInv = C == 0 ? GL_ONE_MINUS_SRC_ALPHA : C == 1 ? GL_ONE_MINUS_DST_ALPHA : GL_ONE_MINUS_CONSTANT_ALPHA;
                glBlendColor(0, 0, 0, std::min(1.0f, float(bits(al, 32, 8)) / 128.0f));
                glEnable(GL_BLEND);
                glBlendEquation(GL_FUNC_ADD);
                if (A == 0 && B == 1 && D == 1) glBlendFunc(fc, fcInv);                              // Cs*C + Cd*(1-C)
                else if (A == 0 && B == 2 && D == 1) glBlendFunc(fc, GL_ONE);                        // Cs*C + Cd
                else if (A == 0 && B == 2 && D == 2) glBlendFunc(fc, GL_ZERO);                       // Cs*C
                else if (A == 1 && B == 0 && D == 0) glBlendFunc(fcInv, fc);                         // Cd*C + Cs*(1-C)
                else if (A == 2 && B == 0 && D == 1) { glBlendEquation(GL_FUNC_REVERSE_SUBTRACT); glBlendFunc(fc, GL_ONE); } // Cd - Cs*C
                else if (A == B) glBlendFunc(D == 0 ? GL_ONE : GL_ZERO, D == 1 ? GL_ONE : GL_ZERO);  // so D
                else glBlendFunc(fc, fcInv);
            }
            else
                glDisable(GL_BLEND);
            // scissor
            const uint64_t sc = scissor[c];
            glEnable(GL_SCISSOR_TEST);
            const uint32_t x0 = bits(sc, 0, 11), x1 = bits(sc, 16, 11), y0 = bits(sc, 32, 11), y1 = bits(sc, 48, 11);
            glScissor(x0, y0, x1 >= x0 ? x1 - x0 + 1 : 0, y1 >= y0 ? y1 - y0 + 1 : 0);
            glBindBuffer(GL_ARRAY_BUFFER, gl.vbo);
            glBufferData(GL_ARRAY_BUFFER, lote.size() * 4, lote.data(), GL_STREAM_DRAW);
            glDrawArrays(GL_TRIANGLES, 0, static_cast<GLsizei>(lote.size() / 12));
            ++desenhos;
            lote.clear();
        }

        void triangulo(const Vert &a, const Vert &b, const Vert &c3, bool plano)
        {
            const int c = ctx();
            const uint32_t fbp = bits(frame[c], 0, 9);
            ++trisPorFbp[fbp];
            if (fbpAlvo == 0xFFFFFFFFu)
            {
                ++trisOutroAlvo;
                return;
            }
            const std::string k = chaveEstado();
            if (k != chaveLote || lote.empty())
            {
                descarrega();
                chaveLote = k;
                regsLote = pegaRegs();
            }
            const Vert *vs[3] = {&a, &b, &c3};
            for (const Vert *v : vs)
            {
                const Vert &cor = plano ? c3 : *v; // IIP = 0: a cor do ultimo vertice
                const float val[12] = {v->x, v->y, v->z, v->w, cor.r, cor.g, cor.b, cor.a, v->s, v->t, v->q, v->fog};
                lote.insert(lote.end(), val, val + 12);
            }
            ++trisDesenhados;
        }

        void vertice(uint64_t xyz, bool f, bool kick)
        {
            const int c = ctx();
            const float ofx = float(bits(xyoff[c], 0, 16)) / 16.0f, ofy = float(bits(xyoff[c], 32, 16)) / 16.0f;
            Vert v;
            v.x = float(bits(xyz, 0, 16)) / 16.0f - ofx;
            v.y = float(bits(xyz, 16, 16)) / 16.0f - ofy;
            const uint32_t zpsm = bits(zbuf[c], 24, 4);
            const double zmax = zpsm == 0 ? 4294967295.0 : zpsm == 1 ? 16777215.0 : 65535.0;
            const uint32_t z = f ? bits(xyz, 32, 24) : static_cast<uint32_t>(xyz >> 32);
            v.z = static_cast<float>(std::min(1.0, double(z) / zmax));
            v.r = float(bits(rgbaq, 0, 8));
            v.g = float(bits(rgbaq, 8, 8));
            v.b = float(bits(rgbaq, 16, 8));
            v.a = float(bits(rgbaq, 24, 8));
            const uint64_t p = primEf();
            if (bits(p, 8, 1)) // FST: UV em texels 12.4 (o shader divide pelo tamanho x16)
            {
                v.s = float(bits(uv, 0, 14));
                v.t = float(bits(uv, 16, 14));
                v.q = 1.0f;
            }
            else
            {
                uint32_t s32 = static_cast<uint32_t>(st), t32 = static_cast<uint32_t>(st >> 32), q32 = static_cast<uint32_t>(rgbaq >> 32);
                std::memcpy(&v.s, &s32, 4);
                std::memcpy(&v.t, &t32, 4);
                std::memcpy(&v.q, &q32, 4);
                if (v.q == 0.0f || !std::isfinite(v.q))
                    v.q = 1.0f;
            }
            v.fog = f ? float(bits(xyz, 56, 8)) : float(bits(fog, 56, 8));
            const uint32_t tipo = bits(p, 0, 3);
            const bool plano = !bits(p, 3, 1);
            if (tipo == 6) // sprite: 2 vertices
            {
                fila[nfila++] = v;
                if (nfila == 2)
                {
                    nfila = 0;
                    if (kick)
                    {
                        Vert a = fila[0], b = fila[1];
                        Vert c1 = a, c2 = b;
                        c1.x = b.x; c1.s = b.s; c1.z = b.z;
                        c2.x = a.x; c2.s = a.s;
                        c1.r = c2.r = b.r; c1.g = c2.g = b.g; c1.b = c2.b = b.b; c1.a = c2.a = b.a; a.r = b.r; a.g = b.g; a.b = b.b; a.a = b.a;
                        a.z = b.z; c2.z = b.z;
                        triangulo(a, c1, b, false);
                        triangulo(a, b, c2, false);
                    }
                }
                return;
            }
            if (tipo < 3) // pontos e linhas: fora nesta etapa
            {
                nfila = 0;
                return;
            }
            if (nfila < 3)
                fila[nfila++] = v;
            if (nfila == 3)
            {
                if (kick)
                    triangulo(fila[0], fila[1], fila[2], plano);
                if (tipo == 4) { fila[0] = fila[1]; fila[1] = fila[2]; nfila = 2; }
                else if (tipo == 5) { fila[1] = fila[2]; nfila = 2; }
                else nfila = 0;
            }
        }

        // ouvinte do leitor do GIF
        void tag(uint64_t, uint64_t) {}
        void reg(uint8_t r, uint64_t v)
        {
            using namespace nativo;
            switch (r)
            {
            case PRIM: prim = v; nfila = 0; break;
            case RGBAQ: rgbaq = v; break;
            case ST: st = v; break;
            case UV: uv = v; break;
            case FOG: fog = v; break;
            case XYZF2: vertice(v, true, true); break;
            case XYZF3: vertice(v, true, false); break;
            case XYZ2: vertice(v, false, true); break;
            case XYZ3: vertice(v, false, false); break;
            case TEX0_1: case TEX0_2: tex0[r - TEX0_1] = v; break;
            case CLAMP_1: case CLAMP_2: clamp[r - CLAMP_1] = v; break;
            case TEX1_1: case TEX1_2: tex1[r - TEX1_1] = v; break;
            case XYOFFSET_1: case XYOFFSET_2: xyoff[r - XYOFFSET_1] = v; break;
            case PRMODECONT: prmodecont = v; break;
            case PRMODE: prmode = v; break;
            case TEXCLUT: texclut = v; break;
            case TEXA: texa = v; break;
            case FOGCOL: fogcol = v; break;
            case SCISSOR_1: case SCISSOR_2: scissor[r - SCISSOR_1] = v; break;
            case ALPHA_1: case ALPHA_2: alpha[r - ALPHA_1] = v; break;
            case TEST_1: case TEST_2: test[r - TEST_1] = v; break;
            case FBA_1: case FBA_2: fba[r - FBA_1] = v; break;
            case FRAME_1: case FRAME_2: frame[r - FRAME_1] = v; break;
            case ZBUF_1: case ZBUF_2: zbuf[r - ZBUF_1] = v; break;
            case BITBLTBUF: bitblt = v; break;
            case TRXPOS: trxpos = v; break;
            case TRXREG: trxreg = v; break;
            case TRXDIR: trxX = trxY = 0; break;
            default: break;
            }
        }
        const uint8_t *fonteImagem = nullptr; // base do pacote em leitura (as palavras do IMAGE saem daqui)
        void imagem(uint32_t inicio, uint32_t qwords) { imagem(fonteImagem + inicio * 4u, qwords * 16u); }
    };

    // Le um pacote GIF que esta num buffer de bytes.
    void lePacote(Gs &gs, nativo::EstadoGif &e, const uint8_t *p, uint32_t bytes)
    {
        gs.fonteImagem = p;
        nativo::leGifPalavras([&](uint32_t k) { uint32_t w; std::memcpy(&w, p + k * 4u, 4); return w; }, 0u, bytes / 16u, gs, e);
    }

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
        gs.texturas.clear();
    };

    // 1a passada: so conta os triangulos por alvo; o FRAME mais usado vira a imagem
    Gs conta(gl);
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
    Gs gs(gl);
    estadoInicial(gs);
    gs.fbpAlvo = melhor;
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
