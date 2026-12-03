#!/usr/bin/env python3
# R2, fase 2, fatia B: malha nativa na GPU (PS2X_GS_NATIVE_MESH=1). O VU1 nativo do 4dfe/2cfd:520 manda a ENTRADA do
# lote (cabecalho, registros de 6 qwords, ossos) em vez do pacote GIF; um compute shader faz a conta e grava os
# vertices direto no VBO do raster. A CPU roda a versao exata so no ultimo vertice (estado do VU identico).
# PS2X_GS_MESH_GPU=0: a mesma conta na CPU da thread do GS (referencia). Uso: 91-malha.py <r1tree>
import sys, os
T = sys.argv[1]
RT = os.path.join(T, 'runtime/ps2xRuntime')
edits = []
def E(path, anchor, new, mode): edits.append((os.path.join(RT, path), anchor, new, mode))

# ------------------------------------------------------------------ marca e tamanho do cabecalho
E('include/runtime/gs/gs_types.h', 'constexpr uint64_t kGsNativeStripMarkHi = 0x5049525453564E44ull;\n', '''// R2 (malha nativa): mesma ideia, outra marca; depois dela vem o tag GIF do lote e a entrada do VU1 (cabecalho de
// kGsNativeMeshHeaderQw qwords, os registros de 6 qwords dos vertices e os ossos usados).
constexpr uint64_t kGsNativeMeshMarkLo = (1ull << 15) | (0x2A5C3E1Eull << 16) | (1ull << 60);
constexpr uint32_t kGsNativeMeshHeaderQw = 22u;
''', 'after')

# ------------------------------------------------------------------ referencia de CPU + virtual
CPUREF = r'''// R2 (malha nativa): a conta do 4dfe/2cfd:520 em float simples, a partir da entrada que o VU1 manda (mesma conta do
// compute shader do raster). Escreve a saida como o programa (NLOOP x ST, RGBA, XYZ com o ADC) e devolve NLOOP.
// Cabecalho (qwords): 0 (count, vi3, vi8, 'MESH'), 1 (base dos ossos, quantos), 2-5 vf1-vf4, 6-9 vf9-vf12, 10 vf25,
// 11-17 C200-C206, 18 C211, 19-21 a saida exata do ultimo vertice; depois 6 x count registros e os ossos.
struct GSNativeMesh
{
    static void ld(const uint8_t *p, uint32_t qw, float o[4]) { std::memcpy(o, p + static_cast<size_t>(qw) * 16u, 16); }
    static void ldi(const uint8_t *p, uint32_t qw, int32_t o[4]) { std::memcpy(o, p + static_cast<size_t>(qw) * 16u, 16); }
    static int32_t ftoi(float x)
    {
        if (x >= 2147483648.0f) return 0x7FFFFFFF;
        if (x < -2147483648.0f || x != x) return static_cast<int32_t>(0x80000000u);
        return static_cast<int32_t>(x);
    }
    static uint32_t clipFlags(const float c[4])
    {
        const float a = c[3] < 0.0f ? -c[3] : c[3];
        uint32_t f = 0u;
        for (uint32_t i = 0; i < 3u; ++i)
        {
            if (c[i] > a) f |= 1u << (i * 2u);
            if (c[i] < -a) f |= 2u << (i * 2u);
        }
        return f;
    }
    static uint32_t compute(const uint8_t *pl, uint32_t bytes, std::vector<uint8_t> &out)
    {
        constexpr uint32_t H = kGsNativeMeshHeaderQw;
        if (!pl || bytes < H * 16u)
            return 0u;
        int32_t h0[4], h1[4];
        ldi(pl, 0u, h0);
        ldi(pl, 1u, h1);
        const uint32_t count = static_cast<uint32_t>(h0[0]);
        const int32_t vi3 = h0[1], vi8 = h0[2], boneBase = h1[0];
        const uint32_t boneCount = static_cast<uint32_t>(h1[1]);
        if (count == 0u || count > 2048u || bytes < (H + 6u * count + boneCount) * 16u)
            return 0u;
        float V[4][4], Cl[4][4], v25[4], C[7][4], c211[4];
        for (uint32_t i = 0; i < 4u; ++i) { ld(pl, 2u + i, V[i]); ld(pl, 6u + i, Cl[i]); }
        ld(pl, 10u, v25);
        for (uint32_t i = 0; i < 7u; ++i) ld(pl, 11u + i, C[i]);
        ld(pl, 18u, c211);
        const uint32_t boneOff = H + 6u * count;
        float k001, k127;
        { const uint32_t a = 0x3C23D70Au, b = 0x3C010204u; std::memcpy(&k001, &a, 4); std::memcpy(&k127, &b, 4); }
        out.assign(static_cast<size_t>(count) * 48u, 0u);
        static thread_local std::vector<float> scr;
        static thread_local std::vector<uint32_t> flg;
        scr.resize(static_cast<size_t>(count) * 3u);
        flg.resize(count);
        for (uint32_t k = 0; k < count; ++k)
        {
            const uint32_t rb = H + 6u * k;
            float P[4];
            int32_t col[4], uv[4], bi[4], wi[4], ni[4];
            ld(pl, rb, P); ldi(pl, rb + 1u, col); ldi(pl, rb + 2u, uv); ldi(pl, rb + 3u, bi); ldi(pl, rb + 4u, wi); ldi(pl, rb + 5u, ni);
            int32_t pw; std::memcpy(&pw, &P[3], 4);
            const int32_t vi15 = static_cast<int16_t>(pw & 0xFFFF);
            const float w[3] = {static_cast<float>(wi[0]) * k001, static_cast<float>(wi[1]) * k001, static_cast<float>(wi[2]) * k001};
            float B[3][4][4];
            for (uint32_t j = 0; j < 3u; ++j)
                for (uint32_t r = 0; r < 4u; ++r)
                {
                    const uint32_t idx = static_cast<uint32_t>((static_cast<int32_t>(bi[1 + j] & 0x3FF) + static_cast<int32_t>(r)) - boneBase);
                    if (idx < boneCount) ld(pl, boneOff + idx, B[j][r]);
                    else for (int l = 0; l < 4; ++l) B[j][r][l] = 0.0f;
                }
            float M[4][4];
            for (uint32_t r = 0; r < 4u; ++r)
                for (uint32_t l = 0; l < 4u; ++l)
                    M[r][l] = (B[0][r][l] * w[0] + B[1][r][l] * w[1]) + B[2][r][l] * w[2];
            float world[4], proj[4], clipv[4];
            for (uint32_t l = 0; l < 4u; ++l)
                world[l] = ((M[0][l] * P[0] + M[1][l] * P[1]) + M[2][l] * P[2]) + M[3][l];
            for (uint32_t l = 0; l < 4u; ++l)
            {
                proj[l] = ((V[0][l] * world[0] + V[1][l] * world[1]) + V[2][l] * world[2]) + V[3][l];
                clipv[l] = ((Cl[0][l] * world[0] + Cl[1][l] * world[1]) + Cl[2][l] * world[2]) + Cl[3][l];
            }
            const float q = proj[3] != 0.0f ? 1.0f / proj[3] : 1.0f;
            const float nr[3] = {static_cast<float>(ni[0]) * k127, static_cast<float>(ni[1]) * k127, static_cast<float>(ni[2]) * k127};
            float n[3], L[3], lc[3];
            for (uint32_t l = 0; l < 3u; ++l) n[l] = (M[0][l] * nr[0] + M[1][l] * nr[1]) + M[2][l] * nr[2];
            for (uint32_t l = 0; l < 3u; ++l) { const float a = (C[0][l] * n[0] + C[1][l] * n[1]) + C[2][l] * n[2]; L[l] = a > 0.0f ? a : 0.0f; }
            for (uint32_t l = 0; l < 3u; ++l) lc[l] = ((C[4][l] * L[0] + C[5][l] * L[1]) + C[6][l] * L[2]) + v25[l];
            float c[4];
            for (uint32_t l = 0; l < 4u; ++l) c[l] = static_cast<float>(col[l]) * C[3][l];
            c[3] *= v25[3];
            for (uint32_t l = 0; l < 3u; ++l) c[l] *= lc[l];
            int32_t o[12];
            const float st[3] = {(static_cast<float>(uv[0]) * (1.0f / 4096.0f) + c211[0]) * q, (static_cast<float>(uv[1]) * (1.0f / 4096.0f) + c211[1]) * q,
                                 (1.0f + c211[2]) * q};
            std::memcpy(o, st, 12);
            o[3] = 0;
            for (uint32_t l = 0; l < 4u; ++l) o[4 + l] = ftoi(c[l] < 255.0f ? c[l] : 255.0f);
            float s[3];
            for (uint32_t l = 0; l < 3u; ++l) { s[l] = proj[l] * q; scr[k * 3u + l] = s[l]; o[8 + l] = ftoi(s[l] * 16.0f); }
            o[11] = ftoi(C[1][3] * 16.0f);
            flg[k] = clipFlags(clipv);
            if (k >= 2u)
            {
                const float *a = &scr[(k - 2u) * 3u], *b = &scr[(k - 1u) * 3u];
                const float d20x = a[0] - b[0], d20y = a[1] - b[1], d21x = s[0] - b[0], d21y = s[1] - b[1];
                const float z = (vi15 & vi8) == 0 ? d20x * d21y - d21x * d20y : d21x * d20y - d20x * d21y;
                const bool adc = (flg[k] | flg[k - 1u] | flg[k - 2u]) != 0u || (vi15 & vi3) != 0 || z < 0.0f;
                if (adc)
                    o[11] = static_cast<int32_t>(static_cast<uint16_t>(static_cast<int16_t>(o[11] & 0xFFFF) + vi3));
            }
            std::memcpy(out.data() + static_cast<size_t>(k) * 48u, o, 48);
        }
        return count;
    }
};

'''
E('include/runtime/gs/gs_backend.h', 'class GSRasterBackend\n{', CPUREF + 'class GSRasterBackend\n{', 'replace')
E('include/runtime/gs/gs_backend.h', '#include <cstring>\n', '#include <vector>\n', 'after')
E('include/runtime/gs/gs_backend.h', '''        GSNativeStrip::forEachTriangle(state, qw, nloop, u, v, [&](const GSPrimitiveBatch &b) { Submit(b); });
    }
''', '''
    // R2 (malha nativa): a entrada do VU1 de um lote do 4dfe/2cfd:520. O padrao faz a conta na CPU e segue como faixa.
    virtual void SubmitNativeMesh(const GSDrawState &state, const uint8_t *payload, uint32_t bytes, uint16_t u, uint16_t v)
    {
        static thread_local std::vector<uint8_t> out;
        const uint32_t count = GSNativeMesh::compute(payload, bytes, out);
        if (count != 0u)
            SubmitNativeStrip(state, out.data(), count, u, v);
    }
''', 'after')

# ------------------------------------------------------------------ fila
E('include/runtime/gs/gs_threaded_backend.h', '    void SubmitNativeStrip(const GSDrawState &state, const uint8_t *qw, uint32_t nloop, uint16_t u, uint16_t v) override;\n',
  '    void SubmitNativeMesh(const GSDrawState &state, const uint8_t *payload, uint32_t bytes, uint16_t u, uint16_t v) override;\n', 'after')
E('include/runtime/gs/gs_threaded_backend.h', '        NativeStrip,\n', '        NativeMesh,\n', 'after')
E('src/lib/gs/gs_threaded_backend.cpp', '    struct NativeStripArgs // R2 (faixa nativa): seguido de nloop x 48 bytes\n', '''    struct NativeMeshArgs // R2 (malha nativa): seguido da entrada do VU1
    {
        GSDrawState state;
        uint32_t bytes;
        uint16_t u;
        uint16_t v;
    };

''', 'before')
E('src/lib/gs/gs_threaded_backend.cpp', '''        case Op::NativeStrip:
''', '''        case Op::NativeMesh:
        {
            const NativeMeshArgs a = readAt<NativeMeshArgs>(payload);
            if (!discardDraws())
            {
                // a conta le floats/ints com memcpy; o compute recebe uma copia alinhada
                static thread_local std::vector<uint8_t> aligned;
                aligned.assign(payload + sizeof(NativeMeshArgs), payload + sizeof(NativeMeshArgs) + a.bytes);
                m_inner->SubmitNativeMesh(a.state, aligned.data(), a.bytes, a.u, a.v);
            }
            break;
        }
''', 'before')
E('src/lib/gs/gs_threaded_backend.cpp', '''void GSThreadedBackend::SubmitNativeStrip(''', '''void GSThreadedBackend::SubmitNativeMesh(const GSDrawState &state, const uint8_t *payload, uint32_t bytes, uint16_t u, uint16_t v)
{
    if (!payload || bytes == 0u)
        return;
    static thread_local std::vector<uint8_t> record;
    const NativeMeshArgs args{state, bytes, u, v};
    record.resize(sizeof(args) + bytes);
    std::memcpy(record.data(), &args, sizeof(args));
    std::memcpy(record.data() + sizeof(args), payload, bytes);
    Enqueue(Op::NativeMesh, record.data(), static_cast<uint32_t>(record.size()));
}

void GSThreadedBackend::SubmitNativeStrip(''', 'replace')

# ------------------------------------------------------------------ raster e GPU backend
E('include/runtime/gs/gs_raster_backend.h', '    void SubmitNativeStrip(const GSDrawState &state, const uint8_t *qw, uint32_t nloop, uint16_t u, uint16_t v) override;\n',
  '    void SubmitNativeMesh(const GSDrawState &state, const uint8_t *payload, uint32_t bytes, uint16_t u, uint16_t v) override;\n', 'after')
E('src/lib/gs/gs_raster_backend.cpp', 'void GSRasterGlesBackend::SubmitNativeStrip(', '''void GSRasterGlesBackend::SubmitNativeMesh(const GSDrawState &state, const uint8_t *payload, uint32_t bytes, uint16_t u, uint16_t v)
{
    Timer t(m_counts.submitNs);
    m_compute->SubmitNativeMesh(state, payload, bytes, u, v);
}
void GSRasterGlesBackend::SubmitNativeStrip(''', 'replace')
E('include/runtime/gs/gs_gpu_backend.h', '    void SubmitNativeStrip(const GSDrawState &state, const uint8_t *qw, uint32_t nloop, uint16_t u, uint16_t v) override; // R2\n',
  '    void SubmitNativeMesh(const GSDrawState &state, const uint8_t *payload, uint32_t bytes, uint16_t u, uint16_t v) override; // R2\n', 'after')
E('src/lib/gs/gpu/gs_gpu_backend.cpp', '''void GSGpuBackend::SubmitNativeStrip(''', '''// R2 (malha nativa): com o estado pronto para o raster (faixa de triangulos, STQ), a conta vai para o compute shader do
// raster, que grava os vertices direto no VBO; fora disso (ou PS2X_GS_MESH_GPU=0), a conta de CPU e segue como faixa.
void GSGpuBackend::SubmitNativeMesh(const GSDrawState &state, const uint8_t *payload, uint32_t bytes, uint16_t u, uint16_t v)
{
    static const bool gpuMesh = [] { const char *e = std::getenv("PS2X_GS_MESH_GPU"); return !(e && *e == '0'); }();
    Impl &d = *m_impl;
    GSPrimitiveBatch probe{};
    probe.state = state;
    probe.vertexCount = 3u;
    const bool fast = gpuMesh && state.prim.type == GS_PRIM_TRISTRIP && !state.prim.fst && !g_fieldSkipping && !fallback() &&
                      !(m_shadow && m_shadow->pending) && !shadowActive() && d.ensure() && d.rasterReady && d.rasterReason(probe) < 0;
    if (fast)
    {
        ++g_fieldSkipSubmits;
        ++d.contentRevision;
        if (d.rasterSubmitMesh(probe, payload, bytes))
            return;
        --g_fieldSkipSubmits;
    }
    GSRasterBackend::SubmitNativeMesh(state, payload, bytes, u, v);
}

void GSGpuBackend::SubmitNativeStrip(''', 'replace')

SHADER = r'''#version 310 es
precision highp float;
precision highp int;
layout(local_size_x = 64) in;
layout(std430, binding = 16) readonly buffer MeshIn { uint mIn[]; };
layout(std430, binding = 17) readonly buffer MeshJobs { uvec4 mJob[]; };
layout(std430, binding = 18) writeonly buffer MeshOut { float mOut[]; };
layout(std430, binding = 19) buffer MeshTmp { vec4 mTmp[]; };
uint gBase;
vec4 Q(uint q) { uint o = gBase + q * 4u; return uintBitsToFloat(uvec4(mIn[o], mIn[o + 1u], mIn[o + 2u], mIn[o + 3u])); }
ivec4 QI(uint q) { uint o = gBase + q * 4u; return ivec4(uvec4(mIn[o], mIn[o + 1u], mIn[o + 2u], mIn[o + 3u])); }
int s16(int v) { return (v << 16) >> 16; }
int ftoi(float x) { return x >= 2147483648.0 ? 2147483647 : (x < -2147483648.0 ? (-2147483647 - 1) : int(x)); }
uint clipFlags(vec4 c)
{
    float a = abs(c.w);
    uint f = 0u;
    if (c.x > a) f |= 1u; if (c.x < -a) f |= 2u;
    if (c.y > a) f |= 4u; if (c.y < -a) f |= 8u;
    if (c.z > a) f |= 16u; if (c.z < -a) f |= 32u;
    return f;
}
void main()
{
    uvec4 ja = mJob[gl_WorkGroupID.x * 2u], jb = mJob[gl_WorkGroupID.x * 2u + 1u];
    gBase = ja.x;
    uint count = ja.y, outV = ja.z, tmp = ja.w;
    float ofx = uintBitsToFloat(jb.x), ofy = uintBitsToFloat(jb.y), zmax = uintBitsToFloat(jb.z);
    ivec4 h0 = QI(0u), h1 = QI(1u);
    int vi3 = h0.y, vi8 = h0.z, boneBase = h1.x;
    uint boneCount = uint(h1.y);
    vec4 V0 = Q(2u), V1 = Q(3u), V2 = Q(4u), V3 = Q(5u), K0 = Q(6u), K1 = Q(7u), K2 = Q(8u), K3 = Q(9u), v25 = Q(10u);
    vec4 C0 = Q(11u), C1 = Q(12u), C2 = Q(13u), C3 = Q(14u), C4 = Q(15u), C5 = Q(16u), C6 = Q(17u), c211 = Q(18u);
    float k001 = uintBitsToFloat(0x3C23D70Au), k127 = uintBitsToFloat(0x3C010204u);
    uint boneOff = 22u + 6u * count;
    for (uint k = gl_LocalInvocationID.x; k < count; k += 64u)
    {
        uint rb = 22u + 6u * k;
        vec4 P = Q(rb);
        ivec4 col = QI(rb + 1u), uv = QI(rb + 2u), bi = QI(rb + 3u), wi = QI(rb + 4u), ni = QI(rb + 5u);
        int vi15 = s16(int(floatBitsToUint(P.w) & 0xFFFFu));
        vec3 w = vec3(wi.xyz) * k001;
        vec4 M[4];
        for (int r = 0; r < 4; ++r)
        {
            vec4 acc = vec4(0.0);
            for (int j = 0; j < 3; ++j)
            {
                uint idx = uint(((bi[j + 1] & 0x3FF) + r) - boneBase);
                vec4 row = idx < boneCount ? Q(boneOff + idx) : vec4(0.0);
                acc = j == 0 ? row * w[0] : acc + row * w[j];
            }
            M[r] = acc;
        }
        vec4 world = ((M[0] * P.x + M[1] * P.y) + M[2] * P.z) + M[3];
        vec4 proj = ((V0 * world.x + V1 * world.y) + V2 * world.z) + V3;
        vec4 clipv = ((K0 * world.x + K1 * world.y) + K2 * world.z) + K3;
        float q = proj.w != 0.0 ? 1.0 / proj.w : 1.0;
        vec3 nr = vec3(ni.xyz) * k127;
        vec3 n = ((M[0] * nr.x + M[1] * nr.y) + M[2] * nr.z).xyz;
        vec3 L = max(((C0 * n.x + C1 * n.y) + C2 * n.z).xyz, vec3(0.0));
        vec3 lc = (((C4 * L.x + C5 * L.y) + C6 * L.z) + v25).xyz;
        vec4 c = vec4(col) * C3;
        c.w *= v25.w;
        c.xyz *= lc;
        c = min(c, vec4(255.0));
        uvec4 rgba = uvec4(ivec4(ftoi(c.x), ftoi(c.y), ftoi(c.z), ftoi(c.w))) & 0xFFu;
        vec3 s = proj.xyz * q;
        uint X = uint(ftoi(s.x * 16.0)) & 0xFFFFu, Y = uint(ftoi(s.y * 16.0)) & 0xFFFFu;
        uint Z = (uint(ftoi(s.z * 16.0)) >> 4u) & 0xFFFFFFu;
        uint F = (uint(ftoi(C1.w * 16.0)) >> 4u) & 0xFFu;
        vec3 st = vec3(vec2(uv.xy) * (1.0 / 4096.0) + c211.xy, 1.0 + c211.z) * q;
        if (st.z == 0.0) st.z = 1.0;
        float x = float(X) / 16.0 - ofx + 0.5, y = float(Y) / 16.0 - ofy + 0.5;
        float zf = (floor(clamp(float(Z), 0.0, zmax)) + 1.0) / 16777218.0;
        uint fl = clipFlags(clipv) | ((vi15 & vi3) != 0 ? 0x100u : 0u) | ((vi15 & vi8) != 0 ? 0x200u : 0u);
        uint t = (tmp + k) * 4u;
        mTmp[t] = vec4(x, y, zf, float(F) / 255.0);
        mTmp[t + 1u] = vec4(rgba) / 255.0;
        mTmp[t + 2u] = vec4(st, uintBitsToFloat(fl));
        mTmp[t + 3u] = vec4(s, 0.0);
    }
    memoryBarrierBuffer();
    barrier();
    for (uint k = gl_LocalInvocationID.x; k < count; k += 64u)
    {
        if (k < 2u) continue;
        uint t0 = (tmp + k - 2u) * 4u, t1 = (tmp + k - 1u) * 4u, t2 = (tmp + k) * 4u;
        uint f0 = floatBitsToUint(mTmp[t0 + 2u].w), f1 = floatBitsToUint(mTmp[t1 + 2u].w), f2 = floatBitsToUint(mTmp[t2 + 2u].w);
        vec3 a = mTmp[t0 + 3u].xyz, b = mTmp[t1 + 3u].xyz, s = mTmp[t2 + 3u].xyz;
        vec2 d20 = a.xy - b.xy, d21 = s.xy - b.xy;
        float z = (f2 & 0x200u) == 0u ? d20.x * d21.y - d21.x * d20.y : d21.x * d20.y - d20.x * d21.y;
        bool adc = ((f0 | f1 | f2) & 0x3Fu) != 0u || (f2 & 0x100u) != 0u || z < 0.0;
        uint o = (outV + 3u * (k - 2u)) * 11u;
        for (uint i = 0u; i < 3u; ++i)
        {
            uint tv = adc ? t2 : (i == 0u ? t0 : (i == 1u ? t1 : t2));
            vec4 p = mTmp[tv], cc = mTmp[tv + 1u], q3 = mTmp[tv + 2u];
            uint e = o + i * 11u;
            mOut[e] = p.x; mOut[e + 1u] = p.y; mOut[e + 2u] = p.z;
            mOut[e + 3u] = cc.x; mOut[e + 4u] = cc.y; mOut[e + 5u] = cc.z; mOut[e + 6u] = cc.w;
            mOut[e + 7u] = q3.x; mOut[e + 8u] = q3.y; mOut[e + 9u] = q3.z; mOut[e + 10u] = p.w;
        }
    }
}
'''
E('src/lib/gs/gpu/gs_gpu_raster.inc', '''    // R2 (faixa nativa): triangulo seguinte de uma faixa''', '''    // R2 (malha nativa): o lote vira um run com vertices reservados no VBO; o compute shader da malha preenche o VBO
    // depois do upload em rasterDraw. Um triangulo degenerado de mentira passa pelo rasterSubmit para montar o run
    // (textura, alvos, estado) igual aos outros. A area suja e a do scissor (as posicoes so existem na GPU).
    GLuint rMeshProgram = 0u, rMeshIn = 0u, rMeshJobBuf = 0u, rMeshTmp = 0u;
    size_t rMeshTmpSize = 0u;
    std::vector<uint32_t> meshIn, meshJobs;
    uint32_t meshTmpVerts = 0u;
    uint64_t meshBatches = 0u, meshVertsTotal = 0u, meshDispatches = 0u, meshNs = 0u;
    bool rasterSubmitMesh(const GSPrimitiveBatch &dummy, const uint8_t *payload, uint32_t bytes)
    {
        if (!rMeshProgram || bytes < kGsNativeMeshHeaderQw * 16u)
            return false;
        uint32_t count = 0u;
        std::memcpy(&count, payload, 4);
        if (count < 3u || count > 2048u)
            return false;
        if (!rasterSubmit(dummy) || rasterRuns.empty())
            return false;
        RasterRun &last = rasterRuns.back();
        const uint32_t first = static_cast<uint32_t>(rasterVerts.size() / 11u);
        const uint32_t nv = 3u * (count - 2u);
        rasterVerts.resize(rasterVerts.size() + static_cast<size_t>(nv) * 11u, 0.0f);
        last.count += nv;
        const auto &c = dummy.state.context;
        const int bx0 = c.scissor.x0, by0 = c.scissor.y0, bx1 = c.scissor.x1, by1 = c.scissor.y1;
        if (!rtDirty) { rtDirtyX0 = bx0; rtDirtyY0 = by0; rtDirtyX1 = bx1; rtDirtyY1 = by1; }
        else { rtDirtyX0 = std::min(rtDirtyX0, bx0); rtDirtyY0 = std::min(rtDirtyY0, by0); rtDirtyX1 = std::max(rtDirtyX1, bx1); rtDirtyY1 = std::max(rtDirtyY1, by1); }
        rtDirty = true;
        lastRunBox[0] = std::min(lastRunBox[0], bx0); lastRunBox[1] = std::min(lastRunBox[1], by0);
        lastRunBox[2] = std::max(lastRunBox[2], bx1); lastRunBox[3] = std::max(lastRunBox[3], by1);
        const uint32_t off = static_cast<uint32_t>(meshIn.size());
        meshIn.resize(off + (bytes + 3u) / 4u, 0u);
        std::memcpy(meshIn.data() + off, payload, bytes);
        const float ofx = static_cast<float>(c.xyoffset.ofx) / 16.0f, ofy = static_cast<float>(c.xyoffset.ofy) / 16.0f;
        const float zmax = (c.zbuf.psm & 0xFu) == 1u ? 16777215.0f : 65535.0f;
        uint32_t fb[3];
        std::memcpy(&fb[0], &ofx, 4); std::memcpy(&fb[1], &ofy, 4); std::memcpy(&fb[2], &zmax, 4);
        meshJobs.insert(meshJobs.end(), {off, count, first, meshTmpVerts, fb[0], fb[1], fb[2], 0u});
        meshTmpVerts += count;
        ++meshBatches;
        meshVertsTotal += count;
        return true;
    }

    void rasterMeshDispatch()
    {
        const uint64_t t0 = rnow();
        if (!rMeshIn)
        {
            gl().GenBuffers(1, &rMeshIn);
            gl().GenBuffers(1, &rMeshJobBuf);
            gl().GenBuffers(1, &rMeshTmp);
        }
        gl().BindBuffer(kShaderStorageBuffer, rMeshIn);
        gl().BufferData(kShaderStorageBuffer, static_cast<GLsizeiptr>(meshIn.size() * 4u), meshIn.data(), kStreamDraw);
        gl().BindBuffer(kShaderStorageBuffer, rMeshJobBuf);
        gl().BufferData(kShaderStorageBuffer, static_cast<GLsizeiptr>(meshJobs.size() * 4u), meshJobs.data(), kStreamDraw);
        const size_t tmpBytes = static_cast<size_t>(meshTmpVerts) * 64u;
        if (tmpBytes > rMeshTmpSize)
        {
            rMeshTmpSize = std::max(tmpBytes, rMeshTmpSize * 2u);
            gl().BindBuffer(kShaderStorageBuffer, rMeshTmp);
            gl().BufferData(kShaderStorageBuffer, static_cast<GLsizeiptr>(rMeshTmpSize), nullptr, kStreamDraw);
        }
        gl().BindBufferBase(kShaderStorageBuffer, 16u, rMeshIn);
        gl().BindBufferBase(kShaderStorageBuffer, 17u, rMeshJobBuf);
        gl().BindBufferBase(kShaderStorageBuffer, 18u, rtVbo);
        gl().BindBufferBase(kShaderStorageBuffer, 19u, rMeshTmp);
        gl().UseProgram(rMeshProgram);
        gl().DispatchCompute(static_cast<GLuint>(meshJobs.size() / 8u), 1u, 1u);
        gl().MemBarrier(kAllBarriers);
        gl().UseProgram(rDrawProgram);
        ++meshDispatches;
        meshIn.clear();
        meshJobs.clear();
        meshTmpVerts = 0u;
        meshNs += rnow() - t0;
        if ((meshDispatches & 2047u) == 1u)
            std::fprintf(stderr, "[gs-malha] lotes na GPU %llu (%.1f vertices cada), dispatches %llu, %.3f ms por dispatch\\n",
                         (unsigned long long)meshBatches, meshBatches ? static_cast<double>(meshVertsTotal) / static_cast<double>(meshBatches) : 0.0,
                         (unsigned long long)meshDispatches, meshNs / 1e6 / static_cast<double>(meshDispatches));
    }

    // R2 (faixa nativa): triangulo seguinte de uma faixa''', 'replace')
E('src/lib/gs/gpu/gs_gpu_raster.inc', '''        gl().BufferData(kArrayBuffer, static_cast<GLsizeiptr>(rasterVerts.size() * sizeof(float)), rasterVerts.data(), kStreamDraw);
''', '''        if (!meshJobs.empty())
            rasterMeshDispatch(); // R2 (malha nativa): preenche os vertices reservados
''', 'after')
E('src/lib/gs/gpu/gs_gpu_raster.inc', '''        rZWriteProgram = link(zvs, zfs);
''', '''        {   // R2 (malha nativa, PS2X_GS_NATIVE_MESH=1): a conta do 4dfe/2cfd:520 em compute
            static const char *meshSrc = R"GLSL(''' + SHADER + ''')GLSL";
            const GLuint cs = compileStage(static_cast<GLenum>(0x91B9u), std::string(meshSrc));
            if (cs)
            {
                const GLuint p = gl().CreateProgram();
                gl().AttachShader(p, cs);
                gl().LinkProgram(p);
                GLint ok = 0;
                gl().GetProgramiv(p, kLinkStatus, &ok);
                gl().DeleteShader(cs);
                if (ok)
                    rMeshProgram = p;
                else
                {
                    GLint length = 0;
                    gl().GetProgramiv(p, kInfoLogLength, &length);
                    std::string log(static_cast<size_t>(std::max(length, 1)), '\\0');
                    gl().GetProgramInfoLog(p, length, nullptr, log.data());
                    std::fprintf(stderr, "[gs-malha] link falhou:\\n%s\\n", log.c_str());
                    gl().DeleteProgram(p);
                }
            }
            std::fprintf(stderr, "[gs-malha] shader da malha nativa: %s\\n", rMeshProgram ? "ok" : "falhou (a conta fica na CPU)");
        }
''', 'after')

# ------------------------------------------------------------------ frontend
E('include/runtime/gs/gs_frontend.h', '    bool processNativeStripUnlocked(const uint8_t *data, uint32_t sizeBytes); // R2 (faixa nativa)\n',
  '    void processNativeMeshUnlocked(const uint8_t *data, uint32_t sizeBytes); // R2 (malha nativa)\n', 'after')
E('src/lib/gs/gs_frontend.cpp', '''    // R2 (faixa nativa): pacote do XGKICK do VU1 nativo com o qword de marca.''', '''    // R2 (malha nativa): entrada do VU1 de um lote (o pacote GIF nao existe; a conta e do backend).
    if (sizeBytes >= 48u && loadLE64(data) == kGsNativeMeshMarkLo && loadLE64(data + 8) == kGsNativeStripMarkHi)
    {
        processNativeMeshUnlocked(data + 16, sizeBytes - 16u);
        return;
    }
''', 'before')
E('src/lib/gs/gs_frontend.cpp', 'bool GS::processNativeStripUnlocked(const uint8_t *p, uint32_t sizeBytes)\n{', '''void GS::processNativeMeshUnlocked(const uint8_t *p, uint32_t sizeBytes)
{
    static uint64_t batches = 0u, cpuSide = 0u, bad = 0u;
    if (sizeBytes < 16u + kGsNativeMeshHeaderQw * 16u)
    {
        ++bad;
        return;
    }
    const uint64_t tagLo = loadLE64(p);
    const uint32_t nloop = static_cast<uint32_t>(tagLo & 0x7FFFu);
    const uint8_t *payload = p + 16;
    const uint32_t bytes = sizeBytes - 16u;
    uint32_t count = 0u;
    std::memcpy(&count, payload, 4);
    if (count != nloop || count == 0u)
    {
        if ((++bad & 1023u) == 1u)
            std::fprintf(stderr, "[gs-malha] lote invalido (count %u, nloop %u): %llu\\n", count, nloop, (unsigned long long)bad);
        return;
    }
    m_curQ = 1.0f;
    writeRegisterUnlocked(GS_REG_PRIM, (tagLo >> 47) & 0x7FFu); // o PRE do tag
    if (!m_backend || m_rawGif)
    {
        // backends que recebem o GIF cru: monta o pacote com a conta de CPU e segue pelo caminho normal
        static thread_local std::vector<uint8_t> out, packet;
        if (GSNativeMesh::compute(payload, bytes, out) == 0u)
            return;
        packet.assign(p, p + 16);
        packet.insert(packet.end(), out.begin(), out.end());
        ++cpuSide;
        processGIFPacket(packet.data(), static_cast<uint32_t>(packet.size()));
        return;
    }
    GSPrimitiveBatch batch = buildDrawBatch(0);
    updatePreferredDisplaySourceForDraw(batch);
    m_backend->SubmitNativeMesh(batch.state, payload, bytes, m_curU, m_curV);
    // registradores como depois do pacote: ST/RGBAQ do ultimo vertice (saida exata, qwords 19-21 do cabecalho)
    GSVertex last;
    bool adc = false;
    GSNativeStrip::readVertex(payload + 19u * 16u, 0u, m_curU, m_curV, last, adc);
    m_curS = last.s; m_curT = last.t; m_curQ = last.q;
    m_curR = last.r; m_curG = last.g; m_curB = last.b; m_curA = last.a;
    m_vtxCount = 0;
    m_vtxIndex = static_cast<int>(nloop);
    m_backend->Flush();
    if ((++batches & 65535u) == 1u)
        std::fprintf(stderr, "[gs-malha] lotes de malha nativa %llu (GIF cru %llu, invalidos %llu)\\n", (unsigned long long)batches,
                     (unsigned long long)cpuSide, (unsigned long long)bad);
}

bool GS::processNativeStripUnlocked(const uint8_t *p, uint32_t sizeBytes)
{''', 'replace')

# ------------------------------------------------------------------ VU1: entrada do lote em vez do XGKICK
E('src/lib/vu/vu1_native_4dfe.inl', '    static bool native4dfeFast(const VU1Interpreter &vu, const Native4dfe &st, uint8_t *mem, uint32_t upto, Fast4dfeHist &h)\n',
  '    static bool native4dfeFast(const VU1Interpreter &vu, const Native4dfe &st, uint8_t *mem, uint32_t upto, Fast4dfeHist &h, uint32_t from = 0u)\n', 'replace')
E('src/lib/vu/vu1_native_4dfe.inl', '        int32_t vi6 = static_cast<int16_t>(top + 256 + 1);\n        for (uint32_t k = 0; k < upto; ++k)\n',
  '        int32_t vi6 = static_cast<int16_t>(top + 256 + 1 + 3 * static_cast<int32_t>(from));\n        for (uint32_t k = from; k < upto; ++k)\n', 'replace')
E('src/lib/vu/ps2_vu1_core.cpp', '    const bool ran = which == 0 ? native4dfeRun(vu, n) : nativeCd8fRun(vu, n, endPath);\n', '''    // R2 (fase 2, fatia B: malha nativa, PS2X_GS_NATIVE_MESH=1): em vez da conta e do XGKICK, a entrada do lote vai ao GS
    // (a GPU faz a conta). A versao exata roda so no ultimo vertice, semeada pela conta rapida (P do 1o vertice, telas e
    // clip dos 3 anteriores): o estado do VU sai identico (PS2X_VU1_TAILCHECK). So faixas de triangulos com o tag de
    // sempre (PACKED, ST/RGBAQ/XYZF2); o resto segue pelo caminho de antes.
    static const bool meshOn = [] { const char *v = std::getenv("PS2X_GS_NATIVE_MESH"); return v && *v == '1'; }();
    static thread_local std::vector<uint8_t> meshPayload;
    bool meshMode = false;
    uint64_t meshTag[2] = {0u, 0u};
    if (which == 0 && meshOn && vu1NativeStripEnabled() && vu.m_activeMemory && count >= 5u && caudaK == 0u && !fastCheck && !tailOn && n.skip == 0u)
    {
        std::memcpy(meshTag, vuData + qaddr(static_cast<int32_t>(top), 0), 16);
        const uint64_t tl = meshTag[0], th = meshTag[1];
        const bool shape = (tl & 0x7FFFu) == count && ((tl >> 15) & 1u) != 0u && ((tl >> 46) & 1u) != 0u && ((tl >> 58) & 3u) == 0u &&
                           ((tl >> 60) & 0xFu) == 3u && (th & 0xFFFu) == 0x412u && ((tl >> 47) & 7u) == 4u;
        if (shape)
        {
            int32_t lo = 0x7FFFFFFF, hi = -1;
            for (uint32_t k = 0; k < count; ++k)
            {
                const uint32_t a3 = qaddr(static_cast<int32_t>(top + 2u + 6u * k + 3u), 0);
                for (uint32_t l = 1; l < 4u; ++l)
                {
                    const int32_t a = static_cast<int32_t>(ldw(vuData, a3 + 4u * l) & 0x3FFu);
                    lo = std::min(lo, a);
                    hi = std::max(hi, a);
                }
            }
            const uint32_t boneCount = std::min<uint32_t>(static_cast<uint32_t>(hi - lo + 4), 1024u);
            constexpr uint32_t H = kGsNativeMeshHeaderQw;
            meshPayload.assign(static_cast<size_t>(H + 6u * count + boneCount) * 16u, 0u);
            uint8_t *pl = meshPayload.data();
            const uint32_t h0[4] = {count, static_cast<uint32_t>(n.vi[3]), static_cast<uint32_t>(n.vi[8]), 0x4D455348u};
            const uint32_t h1[4] = {static_cast<uint32_t>(lo), boneCount, 0u, 0u};
            std::memcpy(pl, h0, 16);
            std::memcpy(pl + 16, h1, 16);
            static const int regs[9] = {1, 2, 3, 4, 9, 10, 11, 12, 25};
            for (int i = 0; i < 9; ++i)
                _mm_storeu_ps(reinterpret_cast<float *>(pl + (2 + i) * 16), n.R[regs[i]]);
            for (int i = 0; i < 7; ++i)
                std::memcpy(pl + (11 + i) * 16, vuData + qaddr(200 + i, 0), 16);
            std::memcpy(pl + 18 * 16, vuData + qaddr(211, 0), 16);
            for (uint32_t q = 0; q < 6u * count; ++q)
                std::memcpy(pl + static_cast<size_t>(H + q) * 16u, vuData + qaddr(static_cast<int32_t>(top + 2u + q), 0), 16);
            for (uint32_t i = 0; i < boneCount; ++i)
                std::memcpy(pl + static_cast<size_t>(H + 6u * count + i) * 16u, vuData + qaddr(lo + static_cast<int32_t>(i), 0), 16);
            Fast4dfeHist hp{}, hh{};
            if (native4dfeFast(vu, n, vuData, 1u, hp, 0u) && native4dfeFast(vu, n, vuData, count - 1u, hh, count - 4u))
            {
                storeDest(reinterpret_cast<float *>(vuData + 215u * 16u), hh.s1, 0xEu);
                storeDest(reinterpret_cast<float *>(vuData + 216u * 16u), hh.s2, 0xEu);
                n.clip = hh.clip;
                n.skip = count - 1u;
                caudaP = hp.p;
                caudaHasP = hp.hasP;
                meshMode = true;
            }
        }
    }
''', 'before')
E('src/lib/vu/ps2_vu1_core.cpp', '''    g_vu1NativeStripKick = true; // R2 (faixa nativa)
    vu.startXgkick(static_cast<uint32_t>(static_cast<uint16_t>(n.vi[5])));
    xgkickAdvance(vu, std::numeric_limits<uint64_t>::max() / 2u);
    g_vu1NativeStripKick = false;
''', '''    if (meshMode)
    {   // R2 (malha nativa): marca + tag GIF + entrada; a saida exata do ultimo vertice vai nos qwords 19-21
        const uint32_t outQw = static_cast<uint32_t>(static_cast<uint16_t>(n.vi[5])) + 1u + 3u * (count - 1u);
        for (uint32_t j = 0; j < 3u; ++j)
            std::memcpy(meshPayload.data() + (19u + j) * 16u, vuData + qaddr(static_cast<int32_t>(outQw + j), 0), 16);
        static thread_local std::vector<uint8_t> packet;
        packet.resize(32u + meshPayload.size());
        const uint64_t mark[2] = {kGsNativeMeshMarkLo, kGsNativeStripMarkHi};
        std::memcpy(packet.data(), mark, 16);
        std::memcpy(packet.data() + 16, meshTag, 16);
        std::memcpy(packet.data() + 32, meshPayload.data(), meshPayload.size());
        vu.m_activeMemory->submitGifPacket(GifPathId::Path1, packet.data(), static_cast<uint32_t>(packet.size()));
    }
    else
    {
        g_vu1NativeStripKick = true; // R2 (faixa nativa)
        vu.startXgkick(static_cast<uint32_t>(static_cast<uint16_t>(n.vi[5])));
        xgkickAdvance(vu, std::numeric_limits<uint64_t>::max() / 2u);
        g_vu1NativeStripKick = false;
    }
''', 'replace')

texts = {}; ok = True
for path, a, new, mode in edits:
    t = texts.get(path) or open(path, encoding='utf-8').read()
    n = t.count(a)
    if n != 1:
        print('ANCORA', n, path, repr(a[:90])); ok = False; continue
    t = t.replace(a, a + new) if mode == 'after' else t.replace(a, new + a) if mode == 'before' else t.replace(a, new)
    texts[path] = t
if not ok: sys.exit(1)
if '--check' in sys.argv:
    print('ancoras ok', len(edits)); sys.exit(0)
for p, t in texts.items():
    open(p, 'w', encoding='utf-8').write(t); print('editado', p)
