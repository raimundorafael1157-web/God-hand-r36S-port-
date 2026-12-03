#!/usr/bin/env python3
# TAILCHECK com a cauda semeada pela conta rapida (telas 215/216, clip e vf6.w), comparando a memoria inteira.
import sys, os
p = os.path.join(sys.argv[1], 'runtime/ps2xRuntime/src/lib/vu/ps2_vu1_core.cpp')
s = open(p, encoding='utf-8').read()
old = '''        tail.mem = tailMem.data();
        tail.skip = count - tailK;
    }
'''
new = '''        tail.mem = tailMem.data();
        tail.skip = count - tailK;
        Fast4dfeHist th{};
        if (native4dfeFast(vu, n, tailMem.data(), count - tailK, th))
        {
            storeDest(reinterpret_cast<float *>(tailMem.data() + 215u * 16u), th.s1, 0xEu);
            storeDest(reinterpret_cast<float *>(tailMem.data() + 216u * 16u), th.s2, 0xEu);
            tail.clip = th.clip;
        }
    }
'''
assert s.count(old) == 1; s = s.replace(old, new)
old2 = '            const uint32_t outBytes = 3u * 16u * (count - tailK);\n'
assert s.count(old2) == 1; s = s.replace(old2, '            const uint32_t outBytes = 0u; // semeada: a rapida escreve a saida dos pulados\n')
open(p, 'w', encoding='utf-8').write(s); print('ok')
