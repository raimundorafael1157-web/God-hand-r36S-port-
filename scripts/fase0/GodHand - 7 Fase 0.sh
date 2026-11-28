#!/bin/bash
# God Hand R36H - FASE 0 (experimental): perfil da GameThread e luta sem pipeline gráfico. ~40 minutos.
# Não altera nada do pacote de produção: só LÊ godhand-B e stage1.state de ports/godhand-teste.
HERE="$(cd "$(dirname "$0")" && pwd)"
PKG="$HERE/godhand-fase0"
PROD="$HERE/godhand-teste"
TTY=/dev/tty1
sudo -n chmod 666 "$TTY" 2>/dev/null
[ -w "$TTY" ] || TTY=/dev/null
printf '\033c' > "$TTY"
msg() { echo "$*" | tee -a "$PKG/fase0-atalho.log" > "$TTY"; }
SUDO=""
if command -v sudo >/dev/null 2>&1 && sudo -n true 2>/dev/null; then SUDO="sudo -E"; fi
[ -d "$PKG" ] || { echo "falta ports/godhand-fase0" > "$TTY"; sleep 10; exit 1; }

# Hashes esperados dos arquivos de produção (não são alterados, só lidos).
B_SHA=56db0e177bd8e1b66bab8807881252c9cd8361250edff9640ef587d89ef49ca4
S_SHA=f68916198fc945a774ceb65ec96aad85048120729b24be7d9af1860f6ba77655
X_SHA=$(awk '/godhand-X$/ {print $1}' "$PKG/SHA256SUMS-X")

# godhand-X chega em pedaços: junta e confere.
if [ ! -f "$PKG/godhand-X" ] || [ "$(sha256sum "$PKG/godhand-X" | cut -d' ' -f1)" != "$X_SHA" ]; then
    msg "Juntando os pedaços do godhand-X..."
    cat "$PKG"/godhand-X.gz.part-* | gzip -dc > "$PKG/godhand-X.tmp" && mv "$PKG/godhand-X.tmp" "$PKG/godhand-X"
fi
[ "$(sha256sum "$PKG/godhand-X" | cut -d' ' -f1)" = "$X_SHA" ] || { msg "ERRO: godhand-X não confere. Copie os pedaços de novo."; sleep 15; exit 1; }
msg "godhand-X conferido."
[ "$(sha256sum "$PROD/godhand-B" 2>/dev/null | cut -d' ' -f1)" = "$B_SHA" ] || { msg "ERRO: ports/godhand-teste/godhand-B ausente ou diferente do pacote B."; sleep 15; exit 1; }
[ "$(sha256sum "$PROD/stage1.state" 2>/dev/null | cut -d' ' -f1)" = "$S_SHA" ] || { msg "ERRO: ports/godhand-teste/stage1.state ausente ou diferente."; sleep 15; exit 1; }
msg "godhand-B e stage1.state conferidos (só leitura)."

ISO=""
for d in /roms/ps2 /roms2/ps2 /storage/roms/ps2; do f=$(ls "$d"/*[Gg]od*[Hh]and*.iso 2>/dev/null | head -1); [ -n "$f" ] && { ISO="$f"; break; }; done
[ -n "$ISO" ] || { msg "ISO do God Hand não encontrada em roms/ps2."; sleep 10; exit 1; }

# Pasta de execução própria na memória interna (o cartão pode não permitir executar).
RUN="$HOME/godhand-fase0-run"
mkdir -p "$RUN"
msg "Copiando para $RUN ..."
cp "$PKG/godhand-X" "$PKG/run_fase0.sh" "$PKG/run_bench_f0.sh" "$PKG/run_ab.sh" "$RUN/"
cp "$PROD/godhand-B" "$PROD/stage1.state" "$RUN/"
[ -d "$PROD/stubs" ] && cp -r "$PROD/stubs" "$RUN/"
chmod +x "$RUN/godhand-X" "$RUN/godhand-B"
msg "FASE 0: ~40 min. Deixe carregando, fora da capa, sem mexer até aparecer Pronto."
(cd "$RUN" && F0_PKG="$PKG" $SUDO sh ./run_fase0.sh "$ISO" 2>&1 | tee "$TTY" > /dev/null)
msg "Pronto: resultados em ports/godhand-fase0 (fase0-*.txt, hostprof-*.txt, bench-cpu-*.log)"
sleep 15
