#!/bin/bash
W=${WIN_SCRATCH}/repo2/passagem-claude
sed 's/\r$//' "$W/scripts/r2/run_r2.sh" > /root/gh/repo/scripts/r2/run_r2.sh
bash -n /root/gh/repo/scripts/r2/run_r2.sh && echo "sintaxe ok"
wc -l /root/gh/repo/scripts/r2/run_r2.sh
grep -n "^runone [A-Z]" /root/gh/repo/scripts/r2/run_r2.sh
