#!/usr/bin/env python3
# R2, fase 2, fatia A ("faixa nativa", PS2X_GS_NATIVE_STRIP=1): o XGKICK do VU1 nativo vai ao GS com um qword de marca;
# o frontend manda a faixa inteira (NLOOP x ST/RGBAQ/XYZF2) ao backend num comando so; o raster converte a faixa de uma
# vez (o primeiro triangulo pelo rasterSubmit, os outros juntos no mesmo run). Uso: 68-faixa.py <r1tree> [--check]
import sys, os

T = sys.argv[1]
CHECK = '--check' in sys.argv
RT = os.path.join(T, 'runtime/ps2xRuntime')
edits = []  # (arquivo, ancora, novo, modo) modo: before/after/replace

def E(path, anchor, new, mode):
    edits.append((os.path.join(RT, path), anchor, new, mode))

# ---------------------------------------------------------------- gs_types.h: marca
E('include/runtime/gs/gs_types.h',
'''struct GSPrimitiveBatch
{
    std::array<GSVertex, 3> vertices{};
    uint8_t vertexCount = 0;
    GSDrawState state{};
};
''', '''
// R2 (faixa nativa, PS2X_GS_NATIVE_STRIP=1): qword de marca na frente de um pacote do XGKICK do VU1 nativo. Como tag GIF
// seria NLOOP 0 com EOP e bits 16..45 (sem uso no GS real) = 0x2A5C3E1D; REGS = "DNVSTRIP". O frontend tira a marca e
// manda a faixa ao backend num comando so; qualquer pacote que nao for faixa simples segue pelo caminho normal.
constexpr uint64_t kGsNativeStripMarkLo = (1ull << 15) | (0x2A5C3E1Dull << 16) | (1ull << 60);
constexpr uint64_t kGsNativeStripMarkHi = 0x5049525453564E44ull;
''', 'after')

# ---------------------------------------------------------------- gs_backend.h: leitura da faixa + virtual
E('include/runtime/gs/gs_backend.h', '#include <cstdint>\n', '#include <cstring>\n', 'after')
E('include/runtime/gs/gs_backend.h', 'class GSRasterBackend\n{', '''// R2 (faixa nativa): leitura de um pacote PACKED NLOOP x (ST, RGBAQ, XYZF2), igual a GS::writeRegisterPacked, e a fila de
// vertices do GS::vertexKick (triangulo, faixa, leque). u/v: UV atual do GS (o pacote nao traz UV).
struct GSNativeStrip
{
    static void readVertex(const uint8_t *qw, uint32_t k, uint16_t u, uint16_t v, GSVertex &out, bool &adc)
    {
        const uint8_t *p = qw + 48u * k;
        uint64_t lo, hi;
        std::memcpy(&lo, p, 8); std::memcpy(&hi, p + 8, 8); // ST
        const uint32_t sBits = static_cast<uint32_t>(lo), tBits = static_cast<uint32_t>(lo >> 32), qBits = static_cast<uint32_t>(hi);
        std::memcpy(&out.s, &sBits, 4); std::memcpy(&out.t, &tBits, 4); std::memcpy(&out.q, &qBits, 4);
        if (out.q == 0.0f)
            out.q = 1.0f;
        std::memcpy(&lo, p + 16, 8); std::memcpy(&hi, p + 24, 8); // RGBAQ
        out.r = static_cast<uint8_t>(lo & 0xFFu); out.g = static_cast<uint8_t>((lo >> 32) & 0xFFu);
        out.b = static_cast<uint8_t>(hi & 0xFFu); out.a = static_cast<uint8_t>((hi >> 32) & 0xFFu);
        std::memcpy(&lo, p + 32, 8); std::memcpy(&hi, p + 40, 8); // XYZF2
        out.x = static_cast<float>(static_cast<uint16_t>(lo & 0xFFFFu)) / 16.0f;
        out.y = static_cast<float>(static_cast<uint16_t>((lo >> 32) & 0xFFFFu)) / 16.0f;
        out.z = static_cast<float>(static_cast<uint32_t>((hi >> 4) & 0xFFFFFFu));
        out.fog = static_cast<uint8_t>((hi >> 36) & 0xFFu);
        out.u = u;
        out.v = v;
        adc = ((hi >> 47) & 1u) != 0u;
    }

    template <typename F>
    static void forEachTriangle(const GSDrawState &state, const uint8_t *qw, uint32_t nloop, uint16_t u, uint16_t v, F &&draw)
    {
        GSPrimitiveBatch batch{};
        batch.state = state;
        batch.vertexCount = 3u;
        GSVertex q[3];
        uint32_t count = 0u;
        for (uint32_t k = 0; k < nloop; ++k)
        {
            bool adc = false;
            readVertex(qw, k, u, v, q[count], adc);
            if (++count < 3u)
                continue;
            if (!adc)
            {
                batch.vertices[0] = q[0]; batch.vertices[1] = q[1]; batch.vertices[2] = q[2];
                draw(static_cast<const GSPrimitiveBatch &>(batch));
            }
            if (state.prim.type == GS_PRIM_TRISTRIP) { q[0] = q[1]; q[1] = q[2]; count = 2u; }
            else if (state.prim.type == GS_PRIM_TRIFAN) { q[1] = q[2]; count = 2u; }
            else count = 0u;
        }
    }
};

class GSRasterBackend
{''', 'replace')
E('include/runtime/gs/gs_backend.h', '    virtual void GsReset() {}\n', '''
    // R2 (faixa nativa): uma faixa inteira de um XGKICK (estado do GS ja com o PRIM do tag). O padrao faz o que o frontend
    // faria: um Submit por triangulo desenhado.
    virtual void SubmitNativeStrip(const GSDrawState &state, const uint8_t *qw, uint32_t nloop, uint16_t u, uint16_t v)
    {
        GSNativeStrip::forEachTriangle(state, qw, nloop, u, v, [&](const GSPrimitiveBatch &b) { Submit(b); });
    }
''', 'after')

# ---------------------------------------------------------------- backend em thread
E('include/runtime/gs/gs_threaded_backend.h', '    void GsReset() override;\n',
  '    void SubmitNativeStrip(const GSDrawState &state, const uint8_t *qw, uint32_t nloop, uint16_t u, uint16_t v) override;\n', 'after')
E('include/runtime/gs/gs_threaded_backend.h', '        GsReset,\n    };', '        GsReset,\n        NativeStrip,\n    };', 'replace')
E('src/lib/gs/gs_threaded_backend.cpp', '''    struct WriteVramArgs
    {''', '''    struct NativeStripArgs // R2 (faixa nativa): seguido de nloop x 48 bytes
    {
        GSDrawState state;
        uint32_t nloop;
        uint16_t u;
        uint16_t v;
    };

''', 'before')
E('src/lib/gs/gs_threaded_backend.cpp', '''        case Op::GsReset:
            m_inner->GsReset();
            break;
''', '''        case Op::NativeStrip:
        {
            const NativeStripArgs a = readAt<NativeStripArgs>(payload);
            if (!discardDraws())
                m_inner->SubmitNativeStrip(a.state, payload + sizeof(NativeStripArgs), a.nloop, a.u, a.v);
            break;
        }
''', 'after')
E('src/lib/gs/gs_threaded_backend.cpp', '''void GSThreadedBackend::GsReset()
{
    Enqueue(Op::GsReset, nullptr, 0u);
}
''', '''
void GSThreadedBackend::SubmitNativeStrip(const GSDrawState &state, const uint8_t *qw, uint32_t nloop, uint16_t u, uint16_t v)
{
    if (!qw || nloop == 0u)
        return;
    static thread_local std::vector<uint8_t> record;
    const NativeStripArgs args{state, nloop, u, v};
    const size_t bytes = sizeof(args) + static_cast<size_t>(nloop) * 48u;
    record.resize(bytes);
    std::memcpy(record.data(), &args, sizeof(args));
    std::memcpy(record.data() + sizeof(args), qw, static_cast<size_t>(nloop) * 48u);
    Enqueue(Op::NativeStrip, record.data(), static_cast<uint32_t>(bytes));
}
''', 'after')

# ---------------------------------------------------------------- backend raster (repassa ao compute/raster)
E('include/runtime/gs/gs_raster_backend.h', '    void GsReset() override;\n',
  '    void SubmitNativeStrip(const GSDrawState &state, const uint8_t *qw, uint32_t nloop, uint16_t u, uint16_t v) override;\n', 'after')
E('src/lib/gs/gs_raster_backend.cpp', 'void GSRasterGlesBackend::GsReset() { m_compute->GsReset(); }\n', '''void GSRasterGlesBackend::SubmitNativeStrip(const GSDrawState &state, const uint8_t *qw, uint32_t nloop, uint16_t u, uint16_t v)
{
    Timer t(m_counts.submitNs);
    m_compute->SubmitNativeStrip(state, qw, nloop, u, v);
}
''', 'after')
E('include/runtime/gs/gs_gpu_backend.h', '    void Submit(const GSPrimitiveBatch &batch) override;\n',
  '    void SubmitNativeStrip(const GSDrawState &state, const uint8_t *qw, uint32_t nloop, uint16_t u, uint16_t v) override; // R2\n', 'after')
E('src/lib/gs/gpu/gs_gpu_backend.cpp', '''void GSGpuBackend::LoadClut(const GSTex0Reg &tex0, const GSTexClutReg &texclut)
{''', '''// R2 (faixa nativa): com o estado pronto para o raster, o primeiro triangulo passa pelo rasterSubmit (texturas, alvos,
// run) e os outros so sao convertidos e somados ao mesmo run (o rasterSubmit juntaria todos: mesmo estado). Fora disso,
// um Submit por triangulo, como o frontend faria.
void GSGpuBackend::SubmitNativeStrip(const GSDrawState &state, const uint8_t *qw, uint32_t nloop, uint16_t u, uint16_t v)
{
    Impl &d = *m_impl;
    GSPrimitiveBatch probe{};
    probe.state = state;
    probe.vertexCount = 3u;
    const bool fast = !g_fieldSkipping && !fallback() && !(m_shadow && m_shadow->pending) && !shadowActive() && d.ensure() &&
                      d.rasterReady && d.rasterReason(probe) < 0;
    if (!fast)
    {
        GSRasterBackend::SubmitNativeStrip(state, qw, nloop, u, v);
        return;
    }
    bool first = true, raster = true;
    GSNativeStrip::forEachTriangle(state, qw, nloop, u, v, [&](const GSPrimitiveBatch &b)
    {
        if (!raster)
        {
            Submit(b);
            return;
        }
        ++g_fieldSkipSubmits;
        ++d.contentRevision;
        if (first)
        {
            first = false;
            if (d.rasterSubmit(b))
                return;
            raster = false; // alvo nao carregou: o resto da faixa vai pelo caminho de sempre
            --g_fieldSkipSubmits;
            Submit(b);
            return;
        }
        d.rasterAppendTriangle(b);
    });
}

void GSGpuBackend::LoadClut(const GSTex0Reg &tex0, const GSTexClutReg &texclut)
{''', 'replace')
E('src/lib/gs/gpu/gs_gpu_raster.inc', '''    // R2 (diagnostico): PS2X_GS_GLCHECK=1 confere''', '''    // R2 (faixa nativa): triangulo seguinte de uma faixa cujo primeiro triangulo ja passou por rasterSubmit. Mesmo estado e
    // mesma textura: o rasterSubmit juntaria no mesmo run; aqui so converte (mesma conta) e soma ao run.
    void rasterAppendTriangle(const GSPrimitiveBatch &batch)
    {
        static const bool slow = [] { const char *a = std::getenv("PS2X_GS_RASTER_SPLITORDER"), *b = std::getenv("PS2X_GS_RASTER_EAGER");
                                      return (a && *a == '1') || (b && *b == '1'); }();
        if (slow || rasterRuns.empty() || rasterRunBreak)
        {
            rasterSubmit(batch);
            return;
        }
        const uint64_t t0 = rnow();
        const GSDrawState &s = batch.state;
        const auto &c = s.context;
        RasterRun &last = rasterRuns.back();
        const float ofx = static_cast<float>(c.xyoffset.ofx) / 16.0f, ofy = static_cast<float>(c.xyoffset.ofy) / 16.0f;
        const double zmax = (c.zbuf.psm & 0xFu) == 1u ? 16777215.0 : 65535.0;
        const auto zf = [&](double z) { return static_cast<float>((std::floor(std::min(std::max(z, 0.0), zmax)) + 1.0) / 16777218.0); };
        const float tw = static_cast<float>(last.texW), th = static_cast<float>(last.texH);
        float mnx = 1e9f, mny = 1e9f, mxx = -1e9f, mxy = -1e9f;
        for (int i = 0; i < 3; ++i)
        {
            const GSVertex &v = batch.vertices[i];
            const float x = v.x - ofx + 0.5f, y = v.y - ofy + 0.5f;
            float ss = v.s, tt = v.t, qq = v.q;
            if (s.prim.fst)
            {
                ss = static_cast<float>(v.u) / 16.0f / tw;
                tt = static_cast<float>(v.v) / 16.0f / th;
                qq = 1.0f;
            }
            rasterPushVertex(x, y, zf(v.z), v, ss, tt, qq, v.fog / 255.0f);
            mnx = std::min(mnx, x); mny = std::min(mny, y); mxx = std::max(mxx, x); mxy = std::max(mxy, y);
        }
        int bx0 = static_cast<int>(std::floor(mnx)), by0 = static_cast<int>(std::floor(mny));
        int bx1 = static_cast<int>(std::ceil(mxx)), by1 = static_cast<int>(std::ceil(mxy));
        bx0 = std::max(bx0, static_cast<int>(c.scissor.x0)); by0 = std::max(by0, static_cast<int>(c.scissor.y0));
        bx1 = std::min(bx1, static_cast<int>(c.scissor.x1)); by1 = std::min(by1, static_cast<int>(c.scissor.y1));
        if (bx0 <= bx1 && by0 <= by1)
        {
            if (!rtDirty) { rtDirtyX0 = bx0; rtDirtyY0 = by0; rtDirtyX1 = bx1; rtDirtyY1 = by1; }
            else { rtDirtyX0 = std::min(rtDirtyX0, bx0); rtDirtyY0 = std::min(rtDirtyY0, by0); rtDirtyX1 = std::max(rtDirtyX1, bx1); rtDirtyY1 = std::max(rtDirtyY1, by1); }
            rtDirty = true;
        }
        lastRunBox[0] = std::min(lastRunBox[0], bx0); lastRunBox[1] = std::min(lastRunBox[1], by0);
        lastRunBox[2] = std::max(lastRunBox[2], bx1); lastRunBox[3] = std::max(lastRunBox[3], by1);
        last.count += 3u;
        ++rstat.prims;
        rstat.convertNs += rnow() - t0;
    }

    // R2 (diagnostico): PS2X_GS_GLCHECK=1 confere''', 'replace')

# ---------------------------------------------------------------- frontend
E('include/runtime/gs/gs_frontend.h', '    void writeRegisterPacked(uint8_t regDesc, uint64_t lo, uint64_t hi);\n',
  '    bool processNativeStripUnlocked(const uint8_t *data, uint32_t sizeBytes); // R2 (faixa nativa)\n', 'after')
E('src/lib/gs/gs_frontend.cpp', '''    if (!g_gifCont.active && tryProcessNativeImageUploadPacket(data, sizeBytes))''', '''    // R2 (faixa nativa): pacote do XGKICK do VU1 nativo com o qword de marca. Faixa simples: um comando so para o backend;
    // qualquer outra coisa segue daqui sem a marca, pelo caminho normal.
    if (sizeBytes >= 32u && loadLE64(data) == kGsNativeStripMarkLo && loadLE64(data + 8) == kGsNativeStripMarkHi)
    {
        if (!g_gifCont.active && processNativeStripUnlocked(data + 16, sizeBytes - 16u))
            return;
        data += 16;
        sizeBytes -= 16u;
    }

''', 'before')
E('src/lib/gs/gs_frontend.cpp', 'bool GS::processNativePackedGIFPacket(const uint8_t *data, uint32_t sizeBytes)\n{', '''bool GS::processNativeStripUnlocked(const uint8_t *p, uint32_t sizeBytes)
{
    static uint64_t accepted = 0u, rejected = 0u, vertices = 0u;
    const auto reject = [&]
    {
        if ((++rejected & 4095u) == 1u)
            std::fprintf(stderr, "[gs-faixa] pacotes pelo caminho normal: %llu (aceitos %llu)\\n", (unsigned long long)rejected, (unsigned long long)accepted);
        return false;
    };
    if (!m_backend || m_rawGif || sizeBytes < 16u)
        return reject();
    const uint64_t tagLo = loadLE64(p), tagHi = loadLE64(p + 8);
    const uint32_t nloop = static_cast<uint32_t>(tagLo & 0x7FFFu);
    const bool shape = ((tagLo >> 15) & 1u) != 0u && ((tagLo >> 46) & 1u) != 0u && ((tagLo >> 58) & 3u) == GIF_FMT_PACKED &&
                       ((tagLo >> 60) & 0xFu) == 3u && (tagHi & 0xFFFu) == 0x412u && nloop != 0u &&
                       sizeBytes == 16u + nloop * 48u;
    if (!shape)
        return reject();
    m_curQ = 1.0f;
    writeRegisterUnlocked(GS_REG_PRIM, (tagLo >> 47) & 0x7FFu); // o PRE do tag
    if (m_prim.type != GS_PRIM_TRIANGLE && m_prim.type != GS_PRIM_TRISTRIP && m_prim.type != GS_PRIM_TRIFAN)
        return reject(); // o processamento normal escreve o mesmo PRIM de novo
    const uint8_t *qw = p + 16;
    GSPrimitiveBatch batch = buildDrawBatch(0);
    updatePreferredDisplaySourceForDraw(batch);
    m_backend->SubmitNativeStrip(batch.state, qw, nloop, m_curU, m_curV);
    // registradores e fila de vertices como o processamento normal deixaria
    GSVertex last;
    bool adc = false;
    GSNativeStrip::readVertex(qw, nloop - 1u, m_curU, m_curV, last, adc);
    m_curS = last.s; m_curT = last.t; m_curQ = last.q;
    m_curR = last.r; m_curG = last.g; m_curB = last.b; m_curA = last.a;
    uint32_t keep = 0u, from = 0u;
    if (m_prim.type == GS_PRIM_TRIANGLE)
        keep = nloop % 3u, from = nloop - keep;
    else
        keep = std::min<uint32_t>(nloop, 2u), from = nloop - keep;
    for (uint32_t i = 0; i < keep; ++i)
        GSNativeStrip::readVertex(qw, from + i, m_curU, m_curV, m_vtxQueue[i], adc);
    if (m_prim.type == GS_PRIM_TRIFAN && nloop >= 3u)
        GSNativeStrip::readVertex(qw, 0u, m_curU, m_curV, m_vtxQueue[0], adc);
    m_vtxCount = static_cast<int>(keep);
    m_vtxIndex = static_cast<int>(nloop);
    m_backend->Flush();
    vertices += nloop;
    if ((++accepted & 65535u) == 1u)
        std::fprintf(stderr, "[gs-faixa] faixas nativas %llu (%.1f vertices cada), pelo caminho normal %llu\\n", (unsigned long long)accepted,
                     static_cast<double>(vertices) / static_cast<double>(accepted), (unsigned long long)rejected);
    return true;
}

bool GS::processNativePackedGIFPacket(const uint8_t *data, uint32_t sizeBytes)
{''', 'replace')

# ---------------------------------------------------------------- VU1: marca no XGKICK do nativo
E('src/lib/vu/ps2_vu1_impl.inl', 'inline uint64_t g_xgkickSubmitNs = 0, g_xgkickSubmitBytes = 0, g_xgkickSubmits = 0;\n', '''// R2 (faixa nativa, PS2X_GS_NATIVE_STRIP=1): ligado pelo native4dfeReplace em volta do XGKICK dele.
inline thread_local bool g_vu1NativeStripKick = false;
inline bool vu1NativeStripEnabled()
{
    static const bool on = [] { const char *v = std::getenv("PS2X_GS_NATIVE_STRIP"); return v && *v == '1'; }();
    return on;
}
''', 'after')
E('src/lib/vu/ps2_vu1_impl.inl', '''        m_activeMemory->submitGifPacket(GifPathId::Path1, m_xgkick.packet.data(), m_xgkick.totalBytes);
''', '''        if (g_vu1NativeStripKick && vu1NativeStripEnabled())
        {
            // R2 (faixa nativa): o mesmo pacote, pelo mesmo caminho (ordem com PATH2/PATH3), com o qword de marca na frente
            static thread_local std::vector<uint8_t> marked;
            marked.resize(16u + m_xgkick.totalBytes);
            const uint64_t mark[2] = {kGsNativeStripMarkLo, kGsNativeStripMarkHi};
            std::memcpy(marked.data(), mark, 16u);
            std::memcpy(marked.data() + 16u, m_xgkick.packet.data(), m_xgkick.totalBytes);
            m_activeMemory->submitGifPacket(GifPathId::Path1, marked.data(), static_cast<uint32_t>(marked.size()));
        }
        else
            m_activeMemory->submitGifPacket(GifPathId::Path1, m_xgkick.packet.data(), m_xgkick.totalBytes);
''', 'replace')
E('src/lib/vu/ps2_vu1_core.cpp', '''    vu.startXgkick(static_cast<uint32_t>(static_cast<uint16_t>(n.vi[5])));
    xgkickAdvance(vu, std::numeric_limits<uint64_t>::max() / 2u);
''', '''    g_vu1NativeStripKick = true; // R2 (faixa nativa)
    vu.startXgkick(static_cast<uint32_t>(static_cast<uint16_t>(n.vi[5])));
    xgkickAdvance(vu, std::numeric_limits<uint64_t>::max() / 2u);
    g_vu1NativeStripKick = false;
''', 'replace')

# ---------------------------------------------------------------- aplica
texts = {}
ok = True
for path, anchor, new, mode in edits:
    if path not in texts:
        texts[path] = open(path, encoding='utf-8').read()
    t = texts[path]
    n = t.count(anchor)
    if n != 1:
        print(f'ANCORA {n}x em {path}:\n{anchor[:120]!r}')
        ok = False
        continue
    if mode == 'after':
        t = t.replace(anchor, anchor + new)
    elif mode == 'before':
        t = t.replace(anchor, new + anchor)
    else:
        t = t.replace(anchor, new)
    texts[path] = t
if not ok:
    sys.exit(1)
if CHECK:
    print('ancoras ok:', len(edits))
    sys.exit(0)
for path, t in texts.items():
    open(path, 'w', encoding='utf-8').write(t)
    print('editado', path)
