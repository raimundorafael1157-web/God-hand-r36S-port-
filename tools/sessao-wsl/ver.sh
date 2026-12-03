#!/bin/bash
# Mostra o andamento da validação no PC.
cat /root/gh/pc.log
f=$(ls -t /root/gh/repo/builds/pc-runs/*/run.log 2>/dev/null | head -1)
echo "--- $f"
grep -aE "gs-gpu\]|gs-raster\] (raster|GS trad|autoteste)|llvmpipe|State loaded|rror|bench\] t=" "$f" | tail -8 | cut -c1-200
