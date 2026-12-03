#!/usr/bin/env python3
# R2, fatia B, passo 2: conta rapida do 4dfe:520 (vertice a vertice, sem o pipelining, sem flags exceto o teste de
# face) + PS2X_VU1_FASTCHECK=1 (compara a saida com a execucao exata) + PS2X_VU1_CAUDA=K (rapida ate count-K, exata
# nos K ultimos para o estado do VU).
import sys, os
T = sys.argv[1]
RT = os.path.join(T, 'runtime/ps2xRuntime/src/lib/vu')
edits = []
def E(f, a, new, mode): edits.append((os.path.join(RT, f), a, new, mode))

FAST = r'''
    // ---------------------------------------------------------------------------------------------------------------
    // R2 (fatia B): saida dos vertices [0, upto) do 4dfe:520 vertice a vertice, sem o pipelining e sem as flags (menos
    // o teste de face, que usa o mesmo nF do programa). Mesmas operacoes e mesma ordem da transcricao acima (vnorm na
    // escrita, ACC cru). Grava ST/RGBA/XYZ(+ADC) na saida como o programa. h devolve as telas e o clip como estariam no
    // vertice "upto", para a cauda exata continuar dali. false: DIV por zero (o chamador roda a versao exata).
    // ---------------------------------------------------------------------------------------------------------------
    struct Fast4dfeHist { __m128 s1, s2; uint32_t clip; };
    static VU1_FORCE_INLINE __m128 fB(__m128 v, uint32_t l)
    {
        switch (l)
        {
        case 0u: return _mm_shuffle_ps(v, v, _MM_SHUFFLE(0, 0, 0, 0));
        case 1u: return _mm_shuffle_ps(v, v, _MM_SHUFFLE(1, 1, 1, 1));
        case 2u: return _mm_shuffle_ps(v, v, _MM_SHUFFLE(2, 2, 2, 2));
        default: return _mm_shuffle_ps(v, v, _MM_SHUFFLE(3, 3, 3, 3));
        }
    }
    static VU1_FORCE_INLINE __m128 fMat(__m128 a, __m128 b, __m128 c, __m128 v)
    {
        return _mm_add_ps(_mm_add_ps(_mm_mul_ps(a, fB(v, 0u)), _mm_mul_ps(b, fB(v, 1u))), _mm_mul_ps(c, fB(v, 2u)));
    }
    static bool native4dfeFast(const VU1Interpreter &vu, const Native4dfe &st, uint8_t *mem, uint32_t upto, Fast4dfeHist &h)
    {
        constexpr uint32_t XYZ = 0xEu;
        const float k001 = std::bit_cast<float>(0x3C23D70Au), k127 = std::bit_cast<float>(0x3C010204u);
        const int32_t top = static_cast<int32_t>(vu.m_state.top & 0x3FFu);
        const auto L = [&](int32_t q) { return ldq(mem, qaddr(q, 0)); };
        const __m128 zero = _mm_setzero_ps(), vf0 = kVf0();
        const __m128 v1 = vnorm(st.R[1]), v2 = vnorm(st.R[2]), v3 = vnorm(st.R[3]), v4 = vnorm(st.R[4]);
        const __m128 v9 = vnorm(st.R[9]), v10 = vnorm(st.R[10]), v11 = vnorm(st.R[11]), v12 = vnorm(st.R[12]), v25 = vnorm(st.R[25]);
        const __m128 c200 = vnorm(L(200)), c201 = vnorm(L(201)), c202 = vnorm(L(202)), c203 = vnorm(L(203));
        const __m128 c204 = vnorm(L(204)), c205 = vnorm(L(205)), c206 = vnorm(L(206)), c211 = vnorm(L(211));
        const __m128 k255 = _mm_set1_ps(255.0f);
        const __m128 wMask = destMask(0x1u), xyzMask = destMask(XYZ);
        const int32_t vi3 = st.vi[3], vi8 = st.vi[8];
        const float fog = lane(c201, 3) + 0.0f;
        static thread_local Native4dfe x; // so para o nF do teste de face (fast, sticky e vuMutable)
        x.fast = st.fast;
        x.vuMutable = st.vuMutable;
        x.stickyZero = x.stickySign = zero;
        x.stickyScalar = 0u;
        x.exactOps = 0u;
        __m128 s1 = L(215), s2 = L(216);
        uint32_t clip = st.clip;
        float stw = lane(st.R[6], 3);
        int32_t vi6 = static_cast<int16_t>(top + 256 + 1);
        for (uint32_t k = 0; k < upto; ++k)
        {
            const int32_t rb = top + 2 + 6 * static_cast<int32_t>(k);
            const __m128 pos = vnorm(L(rb));
            const __m128 w = vnorm(_mm_mul_ps(vnorm(itof<0u>(L(rb + 4))), _mm_set1_ps(k001)));
            const uint32_t q3 = qaddr(rb, 3);
            const int32_t b1 = static_cast<int16_t>(ldw(mem, q3 + 4u) & 0xFFFFu);
            const int32_t b2 = static_cast<int16_t>(ldw(mem, q3 + 8u) & 0xFFFFu);
            const int32_t b3 = static_cast<int16_t>(ldw(mem, q3 + 12u) & 0xFFFFu);
            const int32_t vi15 = static_cast<int16_t>(ldw(mem, qaddr(rb, 0) + 12u) & 0xFFFFu);
            __m128 M[4];
            for (int r = 0; r < 4; ++r)
                M[r] = vnorm(fMat(vnorm(L(b1 + r)), vnorm(L(b2 + r)), vnorm(L(b3 + r)), w));
            const __m128 world = vnorm(_mm_add_ps(fMat(M[0], M[1], M[2], pos), _mm_mul_ps(M[3], fB(vf0, 3u))));
            const __m128 proj = _mm_add_ps(fMat(v1, v2, v3, world), _mm_mul_ps(v4, fB(vf0, 3u)));
            const __m128 clipv = _mm_add_ps(fMat(v9, v10, v11, world), _mm_mul_ps(v12, fB(vf0, 3u)));
            // CLIP (vertice k) e FCAND 0x3FFFF
            {
                const uint32_t wBits = static_cast<uint32_t>(_mm_extract_ps(clipv, 3));
                const int32_t limit = (wBits & 0x7F800000u) != 0u ? static_cast<int32_t>(wBits & 0x7FFFFFFFu) : 0x007FFFFF;
                alignas(16) uint32_t lanes[4];
                _mm_store_ps(reinterpret_cast<float *>(lanes), clipv);
                uint32_t flags = 0u;
                for (uint32_t c = 0; c < 3u; ++c)
                {
                    if (static_cast<int32_t>(lanes[c]) > limit) flags |= 1u << (c * 2u);
                    if (static_cast<int32_t>(lanes[c] ^ 0x80000000u) > limit) flags |= 2u << (c * 2u);
                }
                clip = ((clip << 6) | flags) & 0xFFFFFFu;
            }
            const float den = vu.normalizeOperand(lane(proj, 3));
            if (den == 0.0f)
                return false;
            uint32_t ignored = 0u;
            const __m128 qn = _mm_set1_ps(vnormScalar(vu.normalizeResult(vu.normalizeOperand(1.0f) / den, ignored)));
            // normal e luz
            const __m128 nrm = vnorm(_mm_mul_ps(vnorm(itof<0u>(L(rb + 5))), _mm_set1_ps(k127)));
            const __m128 nl = vnorm(_mm_add_ps(vnorm(_mm_add_ps(fMat(M[0], M[1], M[2], nrm), _mm_mul_ps(vf0, fB(vf0, 3u)))), vf0));
            const __m128 l = vnorm(_mm_max_ps(vnorm(_mm_add_ps(fMat(c200, c201, c202, nl), _mm_mul_ps(vf0, fB(vf0, 3u)))), fB(vf0, 0u)));
            const __m128 lc = vnorm(_mm_add_ps(fMat(c204, c205, c206, l), _mm_mul_ps(v25, fB(vf0, 3u))));
            // cor
            __m128 c = vnorm(itof<0u>(L(rb + 1)));
            c = vnorm(_mm_mul_ps(c, c203));
            c = blendDest(c, vnorm(_mm_mul_ps(c, v25)), 0x1u);
            c = blendDest(c, vnorm(_mm_mul_ps(c, lc)), XYZ);
            const __m128 rgba = ftoi<0u>(vnorm(_mm_min_ps(c, k255)));
            // tela, XYZ e ST
            __m128 s = _mm_mul_ps(vnorm(proj), qn);
            s = _mm_or_ps(_mm_and_ps(s, xyzMask), _mm_and_ps(_mm_set1_ps(fog), wMask));
            __m128 xyz = ftoi<4u>(vnorm(s));
            __m128 stv = _mm_setr_ps(0.0f, 0.0f, 1.0f, stw);
            stv = blendDest(stv, itof<12u>(L(rb + 2)), 0xCu);
            stv = blendDest(stv, _mm_add_ps(c211, vnorm(stv)), XYZ);
            stv = _mm_mul_ps(vnorm(stv), qn);
            stw = lane(stv, 3);
            // face (mesmo nF do programa) e ADC
            const __m128 n19 = vnorm(s1), n20 = vnorm(s2);
            const __m128 d20 = vnorm(_mm_sub_ps(n20, n19)), d21 = vnorm(_mm_sub_ps(vnorm(s), n19));
            const bool taken = (vi15 & vi8) != 0;
            uint32_t crossMac = 0u;
            if (!taken)
                nF<FK::Opmsub>(x, XYZ, d21, d20, nF<FK::Opmula>(x, XYZ, d20, d21, zero), &crossMac);
            else
                nF<FK::Opmsub>(x, XYZ, d20, d21, nF<FK::Opmula>(x, XYZ, d21, d20, zero), &crossMac);
            const int32_t vi1 = ((clip & 0x3FFFFu) != 0u ? 1 : 0) | (vi15 & vi3) | (32 & static_cast<int32_t>(crossMac));
            if (vi1 != 0)
            {
                const int32_t vi9 = static_cast<int16_t>(static_cast<int16_t>(static_cast<uint32_t>(_mm_extract_ps(xyz, 3)) & 0xFFFFu) + vi3);
                xyz = blendDest(xyz, _mm_castsi128_ps(_mm_set1_epi32(static_cast<int32_t>(static_cast<uint16_t>(vi9 & 0xFFFF)))), 0x1u);
            }
            _mm_storeu_ps(reinterpret_cast<float *>(mem + qaddr(vi6, 0)), stv);
            _mm_storeu_ps(reinterpret_cast<float *>(mem + qaddr(vi6, 1)), rgba);
            _mm_storeu_ps(reinterpret_cast<float *>(mem + qaddr(vi6, 2)), xyz);
            vi6 = static_cast<int16_t>(vi6 + 3);
            s2 = s1;
            s1 = s;
        }
        h.s1 = s1;
        h.s2 = s2;
        h.clip = clip;
        return true;
    }
'''
E('vu1_native_4dfe.inl', '''        // 0x508 XGKICK vi5 (feito pelo chamador), 0x510 E, 0x518 NOP
        return true;
    }
''', FAST, 'after')

# ---- core: checagem e modo cauda
E('ps2_vu1_core.cpp', '''    alignas(16) static thread_local Native4dfe tail;
''', '''    // R2 (fatia B): PS2X_VU1_CAUDA=K: conta rapida ate count-K, exata nos K ultimos (estado do VU como a inteira).
    // PS2X_VU1_FASTCHECK=1 (diagnostico): a rapida em todos os vertices numa copia, comparada com a exata.
    static const uint32_t caudaK = [] { const char *v = std::getenv("PS2X_VU1_CAUDA"); return v ? static_cast<uint32_t>(std::atoi(v)) : 0u; }();
    static const bool fastCheck = [] { const char *v = std::getenv("PS2X_VU1_FASTCHECK"); return v && *v == '1'; }();
    static thread_local std::vector<uint8_t> fastMem;
    Fast4dfeHist fastHist{};
    bool fastChecked = false;
    if (which == 0 && fastCheck)
    {
        fastMem.assign(vuData, vuData + 0x4000u);
        fastChecked = native4dfeFast(vu, n, fastMem.data(), count, fastHist);
    }
    if (which == 0 && caudaK != 0u && count > caudaK + 2u && !fastCheck)
    {
        static uint64_t fastNs = 0u, fastCalls = 0u, fastFail = 0u;
        const auto f0 = std::chrono::steady_clock::now();
        Fast4dfeHist hist{};
        if (native4dfeFast(vu, n, vuData, count - caudaK, hist))
        {
            storeDest(reinterpret_cast<float *>(vuData + 215u * 16u), hist.s1, 0xEu);
            storeDest(reinterpret_cast<float *>(vuData + 216u * 16u), hist.s2, 0xEu);
            n.clip = hist.clip;
            n.skip = count - caudaK;
        }
        else
            ++fastFail;
        fastNs += static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - f0).count());
        if ((++fastCalls & 16383u) == 0u)
            std::fprintf(stderr, "[vu1-cauda] K=%u: conta rapida %.2f us por chamada, %llu chamadas sem rapida (DIV por zero)\\n", caudaK,
                         fastNs / 1000.0 / static_cast<double>(fastCalls), (unsigned long long)fastFail);
    }
''', 'before')
E('ps2_vu1_core.cpp', '''    if (!ran || n.vertices != count)
    {
        std::memcpy(vuData + keepQw * 16u, keep, 32u);
        return false;
    }
''', '''    if (fastChecked && ran && n.vertices == count)
    {
        static uint64_t calls = 0u, verts = 0u, exact = 0u, st1 = 0u, rgb1 = 0u, xy1 = 0u, z1 = 0u, big = 0u, adc = 0u, hist = 0u;
        ++calls;
        const uint32_t out = static_cast<uint32_t>(static_cast<uint16_t>(n.vi[5])) + 1u;
        for (uint32_t k = 0; k < count; ++k)
        {
            int32_t a[12], b[12];
            for (uint32_t j = 0; j < 3u; ++j)
            {
                std::memcpy(a + 4 * j, fastMem.data() + qaddr(static_cast<int32_t>(out + 3u * k + j), 0), 16);
                std::memcpy(b + 4 * j, vuData + qaddr(static_cast<int32_t>(out + 3u * k + j), 0), 16);
            }
            ++verts;
            const bool stSame = std::memcmp(a, b, 12) == 0; // ST.xyz (w nao vai ao GS)
            const bool rgbSame = std::memcmp(a + 4, b + 4, 16) == 0;
            const bool xyzSame = std::memcmp(a + 8, b + 8, 16) == 0;
            if (stSame && rgbSame && xyzSame) { ++exact; continue; }
            bool bigDiff = false;
            if (!stSame) { ++st1; for (int j = 0; j < 3; ++j) { float fa, fb; std::memcpy(&fa, a + j, 4); std::memcpy(&fb, b + j, 4); if (std::fabs(fa - fb) > 1e-4f * std::max(1.0f, std::fabs(fb))) bigDiff = true; } }
            if (!rgbSame) { ++rgb1; for (int j = 4; j < 8; ++j) if (std::abs(a[j] - b[j]) > 1) bigDiff = true; }
            if (a[8] != b[8] || a[9] != b[9]) { ++xy1; for (int j = 8; j < 10; ++j) if (std::abs(a[j] - b[j]) > 1) bigDiff = true; }
            if (a[10] != b[10]) { ++z1; if (std::abs(a[10] - b[10]) > 16) bigDiff = true; }
            if ((a[11] & 0x8000) != (b[11] & 0x8000)) { ++adc; if (k >= 2u) bigDiff = true; }
            if (bigDiff) ++big;
        }
        alignas(16) uint32_t h1[4], h2[4], r1[4], r2[4];
        _mm_store_ps(reinterpret_cast<float *>(h1), fastHist.s1); _mm_store_ps(reinterpret_cast<float *>(h2), fastHist.s2);
        std::memcpy(r1, vuData + 215u * 16u, 16); std::memcpy(r2, vuData + 216u * 16u, 16);
        if (std::memcmp(h1, r1, 12) || std::memcmp(h2, r2, 12) || fastHist.clip != n.clip)
            ++hist;
        if ((calls & 4095u) == 0u)
            std::fprintf(stderr, "[vu1-rapida] chamadas %llu vertices %llu identicos %llu (%.3f%%) | difere ST %llu RGBA %llu XY %llu Z %llu ADC %llu | grandes %llu | telas/clip finais diferentes %llu\\n",
                         (unsigned long long)calls, (unsigned long long)verts, (unsigned long long)exact, 100.0 * exact / std::max<uint64_t>(verts, 1u),
                         (unsigned long long)st1, (unsigned long long)rgb1, (unsigned long long)xy1, (unsigned long long)z1, (unsigned long long)adc,
                         (unsigned long long)big, (unsigned long long)hist);
    }
    if (!ran || n.vertices + n.skip != count)
    {
        std::memcpy(vuData + keepQw * 16u, keep, 32u);
        return false;
    }
''', 'replace')
E('ps2_vu1_core.cpp', '    const uint64_t cycles = which == 0 ? 66ull * n.vertices + (n.lastSkip ? 88u : 89u)',
  '    const uint64_t cycles = which == 0 ? 66ull * (n.vertices + n.skip) + (n.lastSkip ? 88u : 89u)', 'replace')

texts = {}; ok = True
for path, a, new, mode in edits:
    t = texts.get(path) or open(path, encoding='utf-8').read()
    if t.count(a) != 1:
        print('ANCORA', t.count(a), path, repr(a[:90])); ok = False; continue
    t = t.replace(a, a + new) if mode == 'after' else t.replace(a, new + a) if mode == 'before' else t.replace(a, new)
    texts[path] = t
if not ok: sys.exit(1)
for p, t in texts.items():
    open(p, 'w', encoding='utf-8').write(t); print('editado', p)
