#!/usr/bin/env python3
# Reescrita das funcoes quentes, ferramenta 1: perfil por amostragem do codigo do jogo (PS2X_GUEST_PROFILE=<arquivo>).
# Mesma ideia do PS2X_PROFILE do Celosia (GPL-3.0, amarqs182/celosia): uma thread le, 1000 vezes por segundo, o pc e o
# ra do contexto do EE que esta rodando; aqui tambem a secao do ps2_prof (com PS2X_PROF=2), para separar o tempo do
# proprio codigo do jogo do VU1/GIF/VIF/espera do GS que ele dispara. Uso: 110-perfil.py <r1tree>
import sys, os
T = sys.argv[1]
RT = os.path.join(T, 'runtime/ps2xRuntime')

HEADER = r'''#pragma once

// Reescrita das funcoes quentes (R2, 30/11): perfil por amostragem do codigo do jogo. PS2X_GUEST_PROFILE=<arquivo>:
// uma thread le 1000 vezes por segundo o pc e o ra do contexto do EE que esta rodando (nulo: o EE nao roda codigo do
// jogo) e, com PS2X_PROF=2, a secao do ps2_prof em que a GameThread esta (ee, vu1, gif, vif, gs-wait...). A cada 5 s
// reescreve <arquivo> com linhas "pc ra n_secao0 ... n_secaoN"; tools/reescrita/perfil_funcoes.py da os nomes.
// PS2X_GUEST_PROFILE_START=<s>: comeca depois de tantos segundos. Ideia do PS2X_PROFILE do Celosia (GPL-3.0).
// A leitura do contexto e sem sincronizacao (amostragem: um valor de um instante proximo basta).

#include "ps2_prof.h"
#include "ps2_runtime.h"

#include <array>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <mutex>
#include <string>
#include <thread>
#include <unordered_map>
#if defined(__linux__)
#include <pthread.h>
#endif

namespace ps2x_guestprof
{
    inline std::atomic<const R5900Context *> g_context{nullptr};

    inline void startFromEnvironment()
    {
        static std::once_flag once;
        std::call_once(once, []
        {
            const char *path = std::getenv("PS2X_GUEST_PROFILE");
            if (!path || !*path)
                return;
            const char *startText = std::getenv("PS2X_GUEST_PROFILE_START");
            const double startAfter = startText ? std::atof(startText) : 0.0;
            std::fprintf(stderr, "[guest-prof] amostrando o EE em %s (a partir de %.0f s; secoes com PS2X_PROF=2)\n", path, startAfter);
            std::thread([file = std::string(path), startAfter]
            {
#if defined(__linux__)
                pthread_setname_np(pthread_self(), "GuestProfiler");
#endif
                std::this_thread::sleep_for(std::chrono::duration<double>(startAfter));
                constexpr int kSections = ps2x_prof::Count + 1; // a ultima: secao desconhecida (PS2X_PROF desligado)
                std::unordered_map<uint64_t, std::array<uint32_t, kSections>> samples;
                uint64_t total = 0u, idle = 0u;
                auto lastWrite = std::chrono::steady_clock::now();
                for (;;)
                {
                    std::this_thread::sleep_for(std::chrono::microseconds(1000));
                    ++total;
                    const R5900Context *ctx = g_context.load(std::memory_order_relaxed);
                    if (!ctx)
                        ++idle;
                    else
                    {
                        const uint32_t pc = ctx->pc;
                        uint32_t ra = 0u;
                        std::memcpy(&ra, &ctx->r[31], 4);
                        const int section = ps2x_prof::g_game.active.load(std::memory_order_relaxed)
                                                ? static_cast<int>(ps2x_prof::g_game.current.load(std::memory_order_relaxed))
                                                : ps2x_prof::Count;
                        auto &row = samples[(static_cast<uint64_t>(pc) << 32) | ra];
                        ++row[section < kSections ? section : ps2x_prof::Count];
                    }
                    const auto now = std::chrono::steady_clock::now();
                    if (now - lastWrite < std::chrono::seconds(5))
                        continue;
                    lastWrite = now;
                    if (std::FILE *f = std::fopen(file.c_str(), "w"))
                    {
                        std::fprintf(f, "total %llu\nidle %llu\nsections", (unsigned long long)total, (unsigned long long)idle);
                        for (int s = 0; s < ps2x_prof::Count; ++s)
                            std::fprintf(f, " %s", ps2x_prof::kNames[s]);
                        std::fprintf(f, " ?\n");
                        for (const auto &[key, row] : samples)
                        {
                            std::fprintf(f, "%08x %08x", static_cast<uint32_t>(key >> 32), static_cast<uint32_t>(key));
                            for (int s = 0; s < kSections; ++s)
                                std::fprintf(f, " %u", row[s]);
                            std::fputc('\n', f);
                        }
                        std::fclose(f);
                    }
                }
            }).detach();
        });
    }
}
'''
p = os.path.join(RT, 'include/ps2_guest_profile.h')
open(p, 'w', encoding='utf-8').write(HEADER)
print('escrito', p)

s_path = os.path.join(RT, 'src/lib/Kernel/EeScheduler.cpp')
s = open(s_path, encoding='utf-8').read()
reps = [
 ('#include "ps2_prof.h" // RK3326 port: GameThread section markers (bench)\n',
  '#include "ps2_prof.h" // RK3326 port: GameThread section markers (bench)\n#include "ps2_guest_profile.h" // R2: PS2X_GUEST_PROFILE (funcoes quentes do jogo)\n'),
 ('''    assertExecutor();
    m_running.store(true, std::memory_order_release);
''', '''    assertExecutor();
    m_running.store(true, std::memory_order_release);
    ps2x_guestprof::startFromEnvironment();
'''),
 ('''            loadSharedVu0Random(context);
            function(m_rdram, &context, &m_runtime);
            saveSharedVu0Random(context);
            m_guestExecuting.store(false, std::memory_order_release);
            m_insideInterrupt = false;
            m_transferPending = false;
        }
        catch (const EeDispatcherTransfer &)
        {
            ++g_loopStats.transfers;
''', '''            loadSharedVu0Random(context);
            ps2x_guestprof::g_context.store(&context, std::memory_order_relaxed);
            function(m_rdram, &context, &m_runtime);
            ps2x_guestprof::g_context.store(nullptr, std::memory_order_relaxed);
            saveSharedVu0Random(context);
            m_guestExecuting.store(false, std::memory_order_release);
            m_insideInterrupt = false;
            m_transferPending = false;
        }
        catch (const EeDispatcherTransfer &)
        {
            ps2x_guestprof::g_context.store(nullptr, std::memory_order_relaxed);
            ++g_loopStats.transfers;
'''),
 ('''        catch (...)
        {
            m_guestExecuting.store(false, std::memory_order_release);
            m_transferPending = false;
            m_running.store(false, std::memory_order_release);''', '''        catch (...)
        {
            ps2x_guestprof::g_context.store(nullptr, std::memory_order_relaxed);
            m_guestExecuting.store(false, std::memory_order_release);
            m_transferPending = false;
            m_running.store(false, std::memory_order_release);'''),
]
for a, b in reps:
    assert s.count(a) == 1, a[:70]
    s = s.replace(a, b)
open(s_path, 'w', encoding='utf-8').write(s)
print('editado', s_path)
