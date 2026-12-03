#!/bin/bash
cd /root/gh/repo
python3 -I tools/ia/analisar_rodada.py analises/historico/2026-11-30-a5c26cff/ENVIAR --ref analises/referencias/pc-compute-gsfield-4945.ppm 2>&1 | grep -E "^\| |rodadas:" | head -12
