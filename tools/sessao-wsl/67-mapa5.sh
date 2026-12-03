#!/bin/bash
R=/root/gh/repo/builds/r2work/r1tree/runtime/ps2xRuntime
D=${WIN_SCRATCH}/ref
cp $R/src/lib/gs/gs_raster_backend.cpp $R/include/runtime/gs/gs_backend.h $D/ 2>/dev/null
ls $R/include/runtime/gs/
grep -rn "rasterSubmit(" $R/src | grep -v "bool rasterSubmit" | head
grep -n "Submit\|class \|WantsRawGif" $R/src/lib/gs/gs_raster_backend.cpp | head -40
grep -n "enum class Op" -A 20 $R/include/runtime/gs/gs_threaded_backend.h
