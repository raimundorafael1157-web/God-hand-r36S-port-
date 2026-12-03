#!/bin/bash
H=/root/gh/repo/analises/historico/2026-11-30-e98dba04/ENVIAR
for t in N M N2 M2; do
  echo "-- $t"
  grep -a 'gs-raster\] raster [0-9]' $H/r1-$t.log | tail -1 | sed 's/| motivos.*//' | cut -c1-420
  grep -aE 'flush do compute \(todos|rasterDraw|ms por apresentacao|gs-prof\] GSThread' $H/r1-$t.log | tail -3 | cut -c1-300
  grep -a 'GSThread' $H/r1-$t-monitor.txt 2>/dev/null | tail -1 | grep -o '([A-Za-z]*Thread) [0-9]* [0-9]*' | tr '\n' ' '; echo
done
