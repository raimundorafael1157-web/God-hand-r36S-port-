#!/bin/bash
# Densidade de comandos VIF e entropia: regiões R3/R9/R10 da RAM x arquivos de modelo do disco.
D=$(ls -t /root/gh/repo/builds/pc-runs/pc-ramdump-*/ramdump-30.bin | head -1)
ISO=$(find /root/gh/disc -iname '*.iso' | head -1)
python3 -I /root/gh/vifnosarquivos.py "$D" "$ISO" /root/gh/repo/source/godhand-recomp/tools/snr2 \
    1628d0c-16fb77c 1e587ac-1e935fc 1edd3ec-1efa43c -- \
    pl/pl00.dat pl/pl01.dat em/em00.dat em/em01.dat st0/r000.dat st0/r001.dat om/om00.dat etc/core.dat
