#!/bin/bash
# Grava a RAM do EE na luta (PS2X_RAMDUMP), lista a ISO com o isoinfo e procura as regiões da captura na ISO.
set -u
REPO=/root/gh/repo
command -v isoinfo >/dev/null || DEBIAN_FRONTEND=noninteractive apt-get install -y -qq genisoimage > /dev/null 2>&1
ISO=$(find /root/gh/disc -iname '*.iso' | head -1)
isoinfo -l -i "$ISO" > /root/gh/iso-lista.txt 2>/dev/null
echo "arquivos na ISO: $(grep -c '\[' /root/gh/iso-lista.txt)"
cd "$REPO"
B="PS2X_GS_GPU=1 PS2X_GS_ASYNC_PRESENT=0 PS2X_VU1_NATIVE=replace PS2X_GS_RENDERER=raster"
out=$(env $B PS2X_RAMDUMP=30 tools/r1/run_pc.sh ramdump "$REPO/builds/r2work/godhand-R1-x64" 45 | head -1)
D=$(ls "$out"/ramdump-30.bin 2>/dev/null || find "$out" -name 'ramdump-*.bin' | head -1)
echo "dump: $D ($(stat -c %s "$D" 2>/dev/null) bytes)"
python3 -I /root/gh/origem.py "$D" "$ISO" /root/gh/iso-lista.txt R3:1628d0c-16fb77c R9:1e587ac-1e935fc R10:1edd3ec-1efa43c R5:172602c-1741d7c R2:150f2ec-15913bc
