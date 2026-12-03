#!/bin/bash
R=/root/gh/repo/builds/r2work/r1tree/runtime/ps2xRuntime
grep -rln "DispatchCompute" $R/src $R/include | head
F=$(grep -rln "PFN.*DISPATCHCOMPUTE\|DispatchCompute)" $R/src $R/include | head -1)
echo "== $F"
grep -n "GetIntegerv\|MemBarrier\|BindBufferBase\|BufferSubData\|CopyBufferSubData" $R/src/lib/gs/gpu/*.h $R/src/lib/gs/gpu/*.inc $R/src/lib/gs/gpu/*.cpp 2>/dev/null | grep -v "gl()\." | head -20
grep -n "kShaderStorageBuffer\b\|kStreamDraw\b\|kShaderStorageBarrierBit\b\|kArrayBuffer\b" $R/src/lib/gs/gpu/*.cpp $R/src/lib/gs/gpu/*.inc | grep "constexpr" | head
grep -rn "rasterVerts\.\(clear\|resize\|data\)" $R/src/lib/gs/gpu/ | head
