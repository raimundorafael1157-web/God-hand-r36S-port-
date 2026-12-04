// Renderizador proprio, etapa 1: inventario de um quadro da lista de desenho, fora do jogo.
//
// Le um dump da RAM do EE (PS2X_RAMDUMP) e percorre a cadeia do VIF1 com o MESMO leitor do jogo
// (runtime/ps2xRuntime/include/runtime/nativo/vif1_leitor.h). Serve para:
//   - conferir o leitor reaproveitavel e o leitor do GIF contra o otwalk.py (03/12: 1.901 execucoes, 9.012 UNPACK,
//     1.728 DIRECT, 331 uploads IMAGE, PRIM 613, TEX0_1 395 no dump +40);
//   - medir o que o renderizador proprio vai ter de desenhar: execucoes por programa, estados de desenho distintos
//     (textura + mistura + teste + alvo), e quantos desenhos sobram juntando execucoes seguidas com o mesmo estado.
//
// Compilar:  g++ -O2 -std=c++17 -I <arvore>/runtime/ps2xRuntime/include tools/nativo/quadro.cpp -o quadro
// Usar:      ./quadro <ramdump.bin> [buf 0|1 | 0x<tadr>]
//            (a cabeca da cadeia fica em *(0x754C80 + buf*0x80), como no otwalk.py)
#include "runtime/nativo/vif1_leitor.h"

#include <cstdio>
#include <cstdlib>
#include <map>
#include <set>
#include <string>
#include <tuple>
#include <vector>

namespace
{
    const char *nomeReg(uint8_t r)
    {
        switch (r)
        {
        case nativo::PRIM: return "PRIM"; case nativo::TEX0_1: return "TEX0_1"; case nativo::TEX0_2: return "TEX0_2";
        case nativo::CLAMP_1: return "CLAMP_1"; case nativo::TEX1_1: return "TEX1_1"; case nativo::TEXFLUSH: return "TEXFLUSH";
        case nativo::ALPHA_1: return "ALPHA_1"; case nativo::TEST_1: return "TEST_1"; case nativo::FRAME_1: return "FRAME_1";
        case nativo::ZBUF_1: return "ZBUF_1"; case nativo::SCISSOR_1: return "SCISSOR_1"; case nativo::BITBLTBUF: return "BITBLTBUF";
        case nativo::TRXPOS: return "TRXPOS"; case nativo::TRXREG: return "TRXREG"; case nativo::TRXDIR: return "TRXDIR";
        case nativo::RGBAQ: return "RGBAQ"; case nativo::ST: return "ST"; case nativo::UV: return "UV";
        case nativo::XYZ2: return "XYZ2"; case nativo::XYZF2: return "XYZF2"; case nativo::XYZ3: return "XYZ3";
        case nativo::TEXA: return "TEXA"; case nativo::FBA_1: return "FBA_1"; case nativo::PABE: return "PABE";
        case nativo::XYOFFSET_1: return "XYOFFSET_1"; case nativo::FOGCOL: return "FOGCOL"; case nativo::TEXCLUT: return "TEXCLUT";
        case nativo::COLCLAMP: return "COLCLAMP"; case nativo::DTHE: return "DTHE"; case nativo::PRMODECONT: return "PRMODECONT";
        default: return nullptr;
        }
    }

    // O estado do GS que decide se dois desenhos podem virar um so (contexto 1, o que o jogo usa na luta).
    struct Estado
    {
        uint64_t tex0 = 0, tex1 = 0, clamp = 0, alpha = 0, test = 0, frame = 0, zbuf = 0, fba = 0;
        auto chave() const { return std::make_tuple(tex0, tex1, clamp, alpha, test, frame, zbuf, fba); }
    };

    struct Inventario
    {
        nativo::Fluxo &fl;
        Estado gs;
        nativo::EstadoGif gif; // a tag em andamento continua no DIRECT seguinte
        uint64_t texflushDesdeExec = 0;
        // contagens
        std::map<uint32_t, uint64_t> mscalPorPrograma;
        uint32_t programa = 0;
        std::map<uint32_t, uint64_t> execPorPrograma; // MSCNT conta no programa do ultimo MSCAL
        uint64_t execs = 0, unpacks = 0, bytesUnpack = 0, unpacksRef = 0, bytesRef = 0;
        uint64_t directs = 0, bytesDirect = 0, imagens = 0, bytesImagem = 0, tagsGif = 0, packed = 0, reglist = 0;
        std::map<uint8_t, uint64_t> regs;
        std::set<std::tuple<uint32_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t>> estados;
        std::set<uint64_t> texturas; // TEX0 sem os bits de funcao/CLUT load
        uint64_t desenhosJuntos = 0, prim2d = 0;
        bool temUltimo = false;
        std::tuple<uint32_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t> ultimo;
        std::set<uint64_t> malhas; // endereco + tamanho dos REF

        void exec(char tipo, uint32_t startPC, uint32_t, uint32_t)
        {
            ++execs;
            if (tipo == 'M')
            {
                programa = startPC;
                ++mscalPorPrograma[startPC];
            }
            ++execPorPrograma[programa];
            const auto k = std::tuple_cat(std::make_tuple(programa), gs.chave());
            estados.insert(k);
            if (!temUltimo || k != ultimo)
                ++desenhosJuntos;
            ultimo = k;
            temUltimo = true;
        }
        void unpack(const nativo::InfoUnpack &u)
        {
            ++unpacks;
            bytesUnpack += u.palavras * 4u;
            if (u.ref)
            {
                ++unpacksRef;
                bytesRef += u.palavras * 4u;
                malhas.insert((uint64_t(u.dados) << 20) ^ (u.palavras * 4u));
            }
        }
        void direct(uint32_t inicio, uint32_t qw)
        {
            ++directs;
            bytesDirect += qw * 16u;
            nativo::leGif(fl, inicio, qw, *this, gif);
        }
        // GIF
        void tag(uint64_t lo, uint64_t)
        {
            ++tagsGif;
            const uint32_t flg = (lo >> 58) & 3u;
            packed += flg == 0;
            reglist += flg == 1;
            imagens += flg >= 2;
        }
        void imagem(uint32_t, uint32_t qw)
        {
            bytesImagem += qw * 16u;
        }
        void reg(uint8_t r, uint64_t v)
        {
            ++regs[r];
            switch (r)
            {
            case nativo::TEX0_1: gs.tex0 = v; texturas.insert(v & 0x0007FFFFFFFFFFFFull); break; // ate TFX/TCC
            case nativo::TEX1_1: gs.tex1 = v; break;
            case nativo::CLAMP_1: gs.clamp = v; break;
            case nativo::ALPHA_1: gs.alpha = v; break;
            case nativo::TEST_1: gs.test = v; break;
            case nativo::FRAME_1: gs.frame = v; break;
            case nativo::ZBUF_1: gs.zbuf = v; break;
            case nativo::FBA_1: gs.fba = v; break;
            case nativo::XYZ2: case nativo::XYZF2: ++prim2d; break; // vertices desenhados direto pelo DIRECT (2D/HUD/efeitos)
            default: break;
            }
        }
    };
}

int main(int argc, char **argv)
{
    if (argc < 2)
    {
        std::fprintf(stderr, "uso: %s <ramdump.bin> [buf 0|1 | 0x<tadr>]\n", argv[0]);
        return 1;
    }
    FILE *f = std::fopen(argv[1], "rb");
    if (!f)
    {
        std::perror(argv[1]);
        return 1;
    }
    std::vector<uint8_t> ram(0x02000000u);
    const size_t lidos = std::fread(ram.data(), 1, ram.size(), f);
    std::fclose(f);
    if (lidos < 0x01000000u)
    {
        std::fprintf(stderr, "dump curto: %zu bytes\n", lidos);
        return 1;
    }
    uint32_t tadr;
    const std::string arg = argc > 2 ? argv[2] : "0";
    if (arg.rfind("0x", 0) == 0)
        tadr = static_cast<uint32_t>(std::strtoul(arg.c_str(), nullptr, 16));
    else
        tadr = nativo::palavraRam(ram.data(), 0x754C80u + static_cast<uint32_t>(std::atoi(arg.c_str())) * 0x80u);

    nativo::Fluxo fl;
    fl.monta(ram.data(), tadr);
    nativo::EstadoVif vif;
    Inventario inv{fl};
    nativo::percorre(fl, vif, inv);

    std::printf("cadeia: tadr 0x%x, %u tags de DMA, %u palavras no fluxo\n", tadr, fl.tags, fl.total);
    std::printf("execucoes do VU1: %llu\n", (unsigned long long)inv.execs);
    for (auto &[pc, n] : inv.execPorPrograma)
        std::printf("  programa 0x%04x: %llu execucoes (%llu MSCAL)\n", pc, (unsigned long long)n,
                    (unsigned long long)inv.mscalPorPrograma[pc]);
    std::printf("UNPACK: %llu (%llu KB); de REF (malha fixa): %llu (%llu KB), %zu blocos distintos\n",
                (unsigned long long)inv.unpacks, (unsigned long long)(inv.bytesUnpack / 1024), (unsigned long long)inv.unpacksRef,
                (unsigned long long)(inv.bytesRef / 1024), inv.malhas.size());
    std::printf("DIRECT: %llu (%llu KB); tags GIF %llu (PACKED %llu, REGLIST %llu); IMAGE %llu (%llu KB)\n",
                (unsigned long long)inv.directs, (unsigned long long)(inv.bytesDirect / 1024), (unsigned long long)inv.tagsGif,
                (unsigned long long)inv.packed, (unsigned long long)inv.reglist, (unsigned long long)inv.imagens,
                (unsigned long long)(inv.bytesImagem / 1024));
    std::printf("vertices desenhados pelo DIRECT (2D, HUD, efeitos): %llu\n", (unsigned long long)inv.prim2d);
    std::printf("registradores do GS nos DIRECT:");
    for (auto &[r, n] : inv.regs)
        if (const char *nome = nomeReg(r))
            std::printf(" %s %llu", nome, (unsigned long long)n);
    std::printf("\n");
    std::printf("texturas distintas (TEX0): %zu\n", inv.texturas.size());
    std::printf("estados de desenho distintos (programa + TEX0/TEX1/CLAMP/ALPHA/TEST/FRAME/ZBUF/FBA): %zu\n", inv.estados.size());
    std::printf("desenhos juntando execucoes seguidas com o mesmo estado: %llu (de %llu execucoes)\n",
                (unsigned long long)inv.desenhosJuntos, (unsigned long long)inv.execs);
    std::printf("UNPACK fora do caminho comum (mascara, CL<WL): %llu\n", (unsigned long long)vif.semSuporte);
    return 0;
}
