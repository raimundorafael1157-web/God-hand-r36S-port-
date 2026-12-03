#!/usr/bin/env python3
# R2, fatia B, passo 1: "cauda" do 4dfe:520. Native4dfe.skip pula os primeiros vertices (so ajusta vi4/vi6/vi7);
# PS2X_VU1_TAILCHECK=K roda numa copia so os K ultimos vertices e compara o estado final com a execucao inteira.
import sys, os
T = sys.argv[1]
RT = os.path.join(T, 'runtime/ps2xRuntime/src/lib/vu')
edits = []
def E(f, a, new, mode): edits.append((os.path.join(RT, f), a, new, mode))

E('vu1_native_4dfe.inl', '        uint32_t paths[4]; // cd8f: 0 = vi11 (marcado), 1 = recortado, 2 = de costas, 3 = desenhado\n',
  '        uint32_t skip; // R2 (fatia B): vertices iniciais pulados (a GPU faz); 0 = todos\n', 'after')
E('vu1_native_4dfe.inl', '        vi[4] = i16(vi[4] + 2);                     // 0x118\n', '''        if (n.skip != 0u)
        {   // R2 (fatia B): comeca no vertice "skip", com os ponteiros e o contador como estariam ali
            vi[4] = i16(vi[4] + 6 * static_cast<int32_t>(n.skip));
            vi[6] = i16(vi[6] + 3 * static_cast<int32_t>(n.skip));
            vi[7] = i16(vi[7] - static_cast<int32_t>(n.skip));
        }
''', 'after')
E('ps2_vu1_core.cpp', '    const bool ran = which == 0 ? native4dfeRun(vu, n) : nativeCd8fRun(vu, n, endPath);\n', '''    // R2 (fatia B, diagnostico): PS2X_VU1_TAILCHECK=K roda, numa copia, so os K ultimos vertices e compara o estado final
    // com o da execucao inteira (o que a GPU nao refaz: registradores, clip, flags, QW 215/216 e a memoria fora da saida
    // dos vertices pulados).
    static const uint32_t tailK = [] { const char *v = std::getenv("PS2X_VU1_TAILCHECK"); return v ? static_cast<uint32_t>(std::atoi(v)) : 0u; }();
    alignas(16) static thread_local Native4dfe tail;
    static thread_local std::vector<uint8_t> tailMem;
    const bool tailOn = which == 0 && tailK != 0u && count > tailK;
    if (tailOn)
    {
        tail = n;
        tailMem.assign(vuData, vuData + 0x4000u);
        tail.mem = tailMem.data();
        tail.skip = count - tailK;
    }
''', 'before')
E('ps2_vu1_core.cpp', '''    if (!ran || n.vertices != count)
    {
        std::memcpy(vuData + keepQw * 16u, keep, 32u);
        return false;
    }
''', '''    if (tailOn)
    {
        static uint64_t calls = 0u, good = 0u, bad[8] = {};
        static const char *names[8] = {"abortou", "vf", "vi", "acc", "qpi", "clip", "mac/sticky", "memoria"};
        ++calls;
        bool ok = native4dfeRun(vu, tail) && tail.vertices == tailK;
        if (!ok)
            ++bad[0];
        else
        {
            bool b[8] = {};
            for (uint32_t r = 1; r < 32u; ++r)
                b[1] |= std::memcmp(&tail.R[r], &n.R[r], 16) != 0;
            for (uint32_t r = 1; r < 16u; ++r)
                b[2] |= static_cast<int16_t>(tail.vi[r]) != static_cast<int16_t>(n.vi[r]);
            b[3] = std::memcmp(&tail.R[32], &n.R[32], 16) != 0;
            b[4] = std::memcmp(&tail.q, &n.q, 4) || std::memcmp(&tail.p, &n.p, 4) || std::memcmp(&tail.i, &n.i, 4);
            b[5] = tail.clip != n.clip;
            b[6] = tail.lastMac != n.lastMac || tail.stickyScalar != n.stickyScalar ||
                   _mm_movemask_ps(tail.stickyZero) != _mm_movemask_ps(n.stickyZero) || _mm_movemask_ps(tail.stickySign) != _mm_movemask_ps(n.stickySign);
            const uint32_t outFrom = (static_cast<uint32_t>(static_cast<uint16_t>(n.vi[5])) + 1u) * 16u % 0x4000u;
            const uint32_t outBytes = 3u * 16u * (count - tailK);
            for (uint32_t a = 0; a < 0x4000u; a += 16u)
            {
                const uint32_t rel = (a + 0x4000u - outFrom) % 0x4000u;
                if (rel < outBytes)
                    continue;
                if (std::memcmp(tailMem.data() + a, vuData + a, 16) != 0) { b[7] = true; break; }
            }
            for (int k = 1; k < 8; ++k)
                if (b[k]) { ++bad[k]; ok = false; }
        }
        good += ok ? 1u : 0u;
        if ((calls & 4095u) == 0u)
            std::fprintf(stderr, "[vu1-cauda] K=%u: chamadas %llu identicas %llu | %s %llu %s %llu %s %llu %s %llu %s %llu %s %llu %s %llu %s %llu\\n", tailK,
                         (unsigned long long)calls, (unsigned long long)good, names[0], (unsigned long long)bad[0], names[1], (unsigned long long)bad[1],
                         names[2], (unsigned long long)bad[2], names[3], (unsigned long long)bad[3], names[4], (unsigned long long)bad[4],
                         names[5], (unsigned long long)bad[5], names[6], (unsigned long long)bad[6], names[7], (unsigned long long)bad[7]);
    }
    if (!ran || n.vertices != count)
    {
        std::memcpy(vuData + keepQw * 16u, keep, 32u);
        return false;
    }
''', 'replace')

texts = {}; ok = True
for path, a, new, mode in edits:
    t = texts.get(path) or open(path, encoding='utf-8').read()
    if t.count(a) != 1:
        print('ANCORA', t.count(a), path, repr(a[:80])); ok = False; continue
    t = t.replace(a, a + new) if mode == 'after' else t.replace(a, new + a) if mode == 'before' else t.replace(a, new)
    texts[path] = t
if not ok: sys.exit(1)
for p, t in texts.items():
    open(p, 'w', encoding='utf-8').write(t); print('editado', p)
