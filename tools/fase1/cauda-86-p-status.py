#!/usr/bin/env python3
# P do primeiro vertice na conta rapida (Fast4dfeHist.p) aplicado depois da cauda; checagem do status final.
import sys, os
T = sys.argv[1]
inl = os.path.join(T, 'runtime/ps2xRuntime/src/lib/vu/vu1_native_4dfe.inl')
core = os.path.join(T, 'runtime/ps2xRuntime/src/lib/vu/ps2_vu1_core.cpp')
s = open(inl, encoding='utf-8').read()
reps = [
 ('    struct Fast4dfeHist { __m128 s1, s2; uint32_t clip; };', '    struct Fast4dfeHist { __m128 s1, s2; uint32_t clip; float p; bool hasP; };'),
 ('''            const __m128 nl = vnorm(_mm_add_ps(vnorm(_mm_add_ps(fMat(M[0], M[1], M[2], nrm), _mm_mul_ps(vf0, fB(vf0, 3u)))), vf0));
''', '''            const __m128 nl = vnorm(_mm_add_ps(vnorm(_mm_add_ps(fMat(M[0], M[1], M[2], nrm), _mm_mul_ps(vf0, fB(vf0, 3u)))), vf0));
            if (k == 0u)
            {   // 0x238 ERLENG P,vf31 do prologo (so o 1o vertice)
                const float ex = vu.normalizeOperand(lane(nl, 0)), ey = vu.normalizeOperand(lane(nl, 1)), ez = vu.normalizeOperand(lane(nl, 2));
                const float len = std::sqrt(ex * ex + ey * ey + ez * ez);
                h.p = len != 0.0f ? 1.0f / len : len;
                h.hasP = true;
            }
'''),
 ('''    static bool native4dfeFast(const VU1Interpreter &vu, const Native4dfe &st, uint8_t *mem, uint32_t upto, Fast4dfeHist &h)
    {
''', '''    static bool native4dfeFast(const VU1Interpreter &vu, const Native4dfe &st, uint8_t *mem, uint32_t upto, Fast4dfeHist &h)
    {
        h.hasP = false;
'''),
]
for a, b in reps:
    assert s.count(a) == 1, a[:60]; s = s.replace(a, b)
open(inl, 'w', encoding='utf-8').write(s)
c = open(core, encoding='utf-8').read()
reps = [
 # cauda real: guarda o P e aplica depois da execucao
 ('''            n.clip = hist.clip;
            n.skip = count - caudaK;
''', '''            n.clip = hist.clip;
            n.skip = count - caudaK;
            caudaP = hist.p;
            caudaHasP = hist.hasP;
'''),
 ('''    Fast4dfeHist fastHist{};
''', '''    Fast4dfeHist fastHist{};
    float caudaP = 0.0f;
    bool caudaHasP = false;
'''),
 ('''    if (!ran || n.vertices + n.skip != count)
    {
        std::memcpy(vuData + keepQw * 16u, keep, 32u);
        return false;
    }
''', '''    if (!ran || n.vertices + n.skip != count)
    {
        std::memcpy(vuData + keepQw * 16u, keep, 32u);
        return false;
    }
    if (caudaHasP)
        n.p = caudaP;
'''),
 # tailcheck: P semeado e status final
 ('''            tail.clip = th.clip;
        }
''', '''            tail.clip = th.clip;
            tailP = th.p;
            tailHasP = th.hasP;
        }
'''),
 ('''    alignas(16) static thread_local Native4dfe tail;
''', '''    alignas(16) static thread_local Native4dfe tail;
    float tailP = 0.0f;
    bool tailHasP = false;
'''),
 ('''        bool ok = native4dfeRun(vu, tail) && tail.vertices == tailK;
''', '''        bool ok = native4dfeRun(vu, tail) && tail.vertices == tailK;
        if (tailHasP)
            tail.p = tailP;
        {
            const auto nibS = [](uint32_t m) { return ((m & 0xFu) ? 1u : 0u) | ((m & 0xF0u) ? 2u : 0u) | ((m & 0xF00u) ? 4u : 0u) | ((m & 0xF000u) ? 8u : 0u); };
            const auto statusOf = [&](const Native4dfe &x)
            {
                const uint32_t sticky = (_mm_movemask_ps(x.stickyZero) ? 1u : 0u) | (_mm_movemask_ps(x.stickySign) ? 2u : 0u) | x.stickyScalar | nibS(x.lastMac);
                return ((x.statusIn & 0xFF0u) & ~0x30u) | nibS(x.lastMac) | ((sticky & 0x3Fu) << 6);
            };
            static uint64_t statusBad = 0u, statusCalls = 0u;
            ++statusCalls;
            if ((statusOf(tail) & 0xFFFu) != (statusOf(n) & 0xFFFu))
                ++statusBad;
            if ((statusCalls & 4095u) == 0u)
                std::fprintf(stderr, "[vu1-cauda-status] status final diferente em %llu de %llu\\n", (unsigned long long)statusBad, (unsigned long long)statusCalls);
        }
'''),
]
for a, b in reps:
    assert c.count(a) == 1, a[:70]; c = c.replace(a, b)
open(core, 'w', encoding='utf-8').write(c); print('ok')
