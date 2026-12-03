#!/usr/bin/env python3
# R2 (diagnostico, PS2X_GS_WAIT_STATS=1): onde a thread do GS gasta o tempo: por comando da fila, relogio e CPU da
# thread (a diferenca e tempo bloqueado, por exemplo no driver da GPU), e tempo sem trabalho. Linhas [gs-ops] a cada 2 s.
import sys, os
p = os.path.join(sys.argv[1], 'runtime/ps2xRuntime/src/lib/gs/gs_threaded_backend.cpp')
s = open(p, encoding='utf-8').read()
reps = [
 ('''    std::atomic<int64_t> g_gsWaitWindowNs{0};
''', '''    std::atomic<int64_t> g_gsWaitWindowNs{0};
    // R2 (diagnostico): tempo da thread do GS por comando (so a thread do GS escreve)
    uint64_t g_opWall[32] = {}, g_opCpu[32] = {}, g_opCount[32] = {}, g_idleNs = 0u, g_opWindowStart = 0u;
    uint64_t gsThreadCpuNs()
    {
        timespec ts{};
        clock_gettime(CLOCK_THREAD_CPUTIME_ID, &ts);
        return static_cast<uint64_t>(ts.tv_sec) * 1000000000ull + static_cast<uint64_t>(ts.tv_nsec);
    }
    uint64_t gsWallNs()
    {
        return static_cast<uint64_t>(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now().time_since_epoch()).count());
    }
    void gsOpsMaybePrint()
    {
        const uint64_t now = gsWallNs();
        if (g_opWindowStart == 0u) { g_opWindowStart = now; return; }
        if (now - g_opWindowStart < 2000000000ull) return;
        static const char *names[17] = {"mxcsr", "submit", "clut", "transf", "upload", "texflush", "wvram", "sync", "present", "estado",
                                        "vertices", "call", "rawgif", "vsync", "reset", "faixa", "malha"};
        char line[1400];
        int n = std::snprintf(line, sizeof line, "[gs-ops] janela %.2f s: sem trabalho %.0f ms |", (now - g_opWindowStart) / 1e9, g_idleNs / 1e6);
        for (int i = 0; i < 17 && n < 1300; ++i)
            if (g_opCount[i])
                n += std::snprintf(line + n, sizeof line - n, " %s %llux %.0f/%.0f ms", names[i], (unsigned long long)g_opCount[i], g_opWall[i] / 1e6, g_opCpu[i] / 1e6);
        std::fprintf(stderr, "%s (relogio/CPU)\\n", line);
        for (int i = 0; i < 32; ++i) g_opWall[i] = g_opCpu[i] = g_opCount[i] = 0u;
        g_idleNs = 0u;
        g_opWindowStart = now;
    }
'''),
 ('''        offset += 5u + length;
        switch (op)
        {
        case Op::Mxcsr:''', '''        offset += 5u + length;
        const uint64_t opWall0 = g_gsWaitStats ? gsWallNs() : 0u, opCpu0 = g_gsWaitStats ? gsThreadCpuNs() : 0u;
        struct OpTimer
        {
            uint32_t index;
            uint64_t wall0, cpu0;
            ~OpTimer()
            {
                if (!g_gsWaitStats) return;
                g_opWall[index & 31u] += gsWallNs() - wall0;
                g_opCpu[index & 31u] += gsThreadCpuNs() - cpu0;
                ++g_opCount[index & 31u];
            }
        } opTimer{static_cast<uint32_t>(op), opWall0, opCpu0};
        switch (op)
        {
        case Op::Mxcsr:'''),
 ('''        std::vector<uint8_t> chunk;
        {
            std::unique_lock<std::mutex> lock(m_queueMutex);
            m_workCv.wait(lock, [&]
                          { return m_stop || !m_pending.empty(); });''', '''        std::vector<uint8_t> chunk;
        const uint64_t idle0 = g_gsWaitStats ? gsWallNs() : 0u;
        {
            std::unique_lock<std::mutex> lock(m_queueMutex);
            m_workCv.wait(lock, [&]
                          { return m_stop || !m_pending.empty(); });
            if (g_gsWaitStats)
            {
                g_idleNs += gsWallNs() - idle0;
                gsOpsMaybePrint();
            }'''),
]
for a, b in reps:
    assert s.count(a) == 1, a[:60]
    s = s.replace(a, b)
if '#include <time.h>' not in s:
    s = '#include <time.h>\n' + s
open(p, 'w', encoding='utf-8').write(s); print('ok')
