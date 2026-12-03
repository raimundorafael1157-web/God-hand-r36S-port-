#!/bin/bash
R=/root/gh/repo/builds/r2work/r1tree/runtime/ps2xRuntime
D=${WIN_SCRATCH}/ref
cp $R/src/lib/gs/ps2_gif_arbiter.cpp $R/src/lib/ps2_async_vif.cpp $R/src/lib/vu/ps2_vu1_impl.inl $D/
cp $R/include/runtime/ps2_gif_arbiter.h $D/ 2>/dev/null
wc -l $D/ps2_gif_arbiter.cpp $D/ps2_async_vif.cpp
grep -n "submitGif\|bool active\|std::thread\|processGIFPacket\|gifCallback\|m_gs\." $D/ps2_async_vif.cpp | head -40
