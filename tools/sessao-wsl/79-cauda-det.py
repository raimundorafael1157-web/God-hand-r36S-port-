#!/usr/bin/env python3
# Detalha as diferencas da cauda: q/p/i separados, mac x sticky, e amostras de enderecos de memoria diferentes.
import sys, os
p = os.path.join(sys.argv[1], 'runtime/ps2xRuntime/src/lib/vu/ps2_vu1_core.cpp')
s = open(p, encoding='utf-8').read()
old = '''                if (std::memcmp(tailMem.data() + a, vuData + a, 16) != 0) { b[7] = true; break; }
            }'''
new = '''                if (std::memcmp(tailMem.data() + a, vuData + a, 16) != 0)
                {
                    b[7] = true;
                    static int shown = 0;
                    if (shown < 16)
                    {
                        ++shown;
                        uint32_t x[4], y[4]; std::memcpy(x, tailMem.data() + a, 16); std::memcpy(y, vuData + a, 16);
                        std::fprintf(stderr, "[vu1-cauda-mem] qw %u (top %u, vi5 %u, n %u, rel saida %d): cauda %08x %08x %08x %08x / inteira %08x %08x %08x %08x\\n",
                                     a / 16u, vu.m_state.top & 0x3FFu, static_cast<uint32_t>(static_cast<uint16_t>(n.vi[5])), count,
                                     static_cast<int>(a / 16u) - static_cast<int>(outFrom / 16u), x[0], x[1], x[2], x[3], y[0], y[1], y[2], y[3]);
                    }
                }
            }
            {
                static uint64_t dq = 0, dp = 0, di = 0, dmac = 0, dst = 0;
                dq += std::memcmp(&tail.q, &n.q, 4) != 0; dp += std::memcmp(&tail.p, &n.p, 4) != 0; di += std::memcmp(&tail.i, &n.i, 4) != 0;
                dmac += tail.lastMac != n.lastMac;
                dst += tail.stickyScalar != n.stickyScalar || _mm_movemask_ps(tail.stickyZero) != _mm_movemask_ps(n.stickyZero) ||
                       _mm_movemask_ps(tail.stickySign) != _mm_movemask_ps(n.stickySign);
                if ((calls & 4095u) == 0u)
                    std::fprintf(stderr, "[vu1-cauda-det] q %llu p %llu i %llu mac %llu sticky %llu\\n", (unsigned long long)dq, (unsigned long long)dp,
                                 (unsigned long long)di, (unsigned long long)dmac, (unsigned long long)dst);
            }'''
assert s.count(old) == 1
s = s.replace(old, new)
open(p, 'w', encoding='utf-8').write(s); print('ok')
