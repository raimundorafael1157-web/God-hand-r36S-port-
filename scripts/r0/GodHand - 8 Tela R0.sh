#!/bin/bash
# God Hand R36H - FASE R0 (Tela): o jogo apresentando imagem na tela. ~20 minutos. Experimental (cópia descartável).
# Só LÊ godhand-B e stage1.state de ports/godhand-teste (hashes conferidos). Não altera o pacote de produção.
HERE="$(cd "$(dirname "$0")" && pwd)"
PKG="$HERE/godhand-r0"
PROD="$HERE/godhand-teste"
TTY=/dev/tty1
sudo -n chmod 666 "$TTY" 2>/dev/null
[ -w "$TTY" ] || TTY=/dev/null
msg() { echo "$*" | tee -a "$PKG/r0-atalho.log" > "$TTY"; }
SUDO=""
if command -v sudo >/dev/null 2>&1 && sudo -n true 2>/dev/null; then SUDO="sudo -E"; fi
B_SHA=56db0e177bd8e1b66bab8807881252c9cd8361250edff9640ef587d89ef49ca4
S_SHA=f68916198fc945a774ceb65ec96aad85048120729b24be7d9af1860f6ba77655
T_SHA=$(awk '/godhand-T$/ {print $1}' "$PKG/SHA256SUMS-T")
if [ ! -f "$PKG/godhand-T" ] || [ "$(sha256sum "$PKG/godhand-T" | cut -d' ' -f1)" != "$T_SHA" ]; then
    msg "Juntando os pedaços do godhand-T..."
    cat "$PKG"/godhand-T.gz.part-* | gzip -dc > "$PKG/godhand-T.tmp" && mv "$PKG/godhand-T.tmp" "$PKG/godhand-T"
fi
[ "$(sha256sum "$PKG/godhand-T" | cut -d' ' -f1)" = "$T_SHA" ] || { msg "ERRO: godhand-T não confere. Copie os pedaços de novo."; sleep 15; exit 1; }
[ "$(sha256sum "$PROD/godhand-B" 2>/dev/null | cut -d' ' -f1)" = "$B_SHA" ] || { msg "ERRO: godhand-B ausente ou diferente."; sleep 15; exit 1; }
[ "$(sha256sum "$PROD/stage1.state" 2>/dev/null | cut -d' ' -f1)" = "$S_SHA" ] || { msg "ERRO: stage1.state ausente ou diferente."; sleep 15; exit 1; }
ISO=""
for d in /roms/ps2 /roms2/ps2 /storage/roms/ps2; do f=$(ls "$d"/*[Gg]od*[Hh]and*.iso 2>/dev/null | head -1); [ -n "$f" ] && { ISO="$f"; break; }; done
[ -n "$ISO" ] || { msg "ISO do God Hand não encontrada em roms/ps2."; sleep 10; exit 1; }
RUN="$HOME/godhand-r0-run"
mkdir -p "$RUN"
msg "Copiando para $RUN ..."
cp "$PKG/godhand-T" "$PKG/run_r0.sh" "$PKG/monitor_r0.sh" "$RUN/"
cp "$PROD/godhand-B" "$PROD/stage1.state" "$RUN/"
chmod +x "$RUN/godhand-T" "$RUN/godhand-B"
msg "R0: ~20 min. A tela vai mostrar o jogo (bem devagar). Não mexa até voltar ao menu."
(cd "$RUN" && R0_PKG="$PKG" $SUDO sh ./run_r0.sh "$ISO" > "$PKG/r0-atalho-saida.txt" 2>&1)
msg "Pronto: resultados em ports/godhand-r0"
sleep 10
