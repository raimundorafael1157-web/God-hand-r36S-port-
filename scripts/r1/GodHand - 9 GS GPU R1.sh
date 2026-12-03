#!/bin/bash
# God Hand R36H - FASE R1-A: GS desenhado pela GPU Mali (OpenGL ES 3.2). ~9 minutos. Experimental.
# Pacote completo: o binário e o save da luta vêm em pedaços dentro de ports/godhand-r1 (não depende de outras pastas).
HERE="$(cd "$(dirname "$0")" && pwd)"
PKG="$HERE/godhand-r1"
LOG="$PKG/r1-atalho.log"
TTY=/dev/tty1
sudo -n chmod 666 "$TTY" 2>/dev/null
[ -w "$TTY" ] || TTY=/dev/null
msg() { echo "$(date +%H:%M:%S) $*" >> "$LOG"; echo "$*" > "$TTY"; }
fail() { msg "ERRO: $*"; msg "(mande a pasta ports/godhand-r1/ENVIAR)"; mkdir -p "$PKG/ENVIAR"; cp "$LOG" "$PKG/ENVIAR/" 2>/dev/null; sleep 30; exit 1; }
msg "== R1 atalho iniciado (pasta: $PKG)"
[ -d "$PKG" ] || fail "pasta godhand-r1 não encontrada ao lado deste atalho"
SUDO=""
if command -v sudo >/dev/null 2>&1 && sudo -n true 2>/dev/null; then SUDO="sudo -E"; fi
R_SHA=$(awk '/godhand-R1$/ {print $1}' "$PKG/SHA256SUMS-R1" 2>/dev/null)
# o hash do state vem do SHA256SUMS-R1 (o state muda quando é refeito); o valor fixo é o do state antigo
S_SHA=$(awk '/stage1.state$/ {print $1}' "$PKG/SHA256SUMS-R1" 2>/dev/null)
[ -n "$S_SHA" ] || S_SHA=f68916198fc945a774ceb65ec96aad85048120729b24be7d9af1860f6ba77655
[ -n "$R_SHA" ] || fail "SHA256SUMS-R1 ausente"
join() { # nome sha
    if [ -f "$PKG/run/$1" ] && [ "$(sha256sum "$PKG/run/$1" | cut -d' ' -f1)" = "$2" ]; then cp "$PKG/run/$1" "$PKG/$1"; return 0; fi
    if [ -f "$PKG/$1" ] && [ "$(sha256sum "$PKG/$1" | cut -d' ' -f1)" = "$2" ]; then return 0; fi
    N=$(ls "$PKG"/$1.gz.part-* 2>/dev/null | wc -l)
    msg "Juntando $N pedaços de $1..."
    cat "$PKG"/$1.gz.part-* | gzip -dc > "$PKG/$1.tmp" 2>>"$LOG" && mv "$PKG/$1.tmp" "$PKG/$1"
    [ "$(sha256sum "$PKG/$1" 2>/dev/null | cut -d' ' -f1)" = "$2" ] || { rm -f "$PKG/$1"; fail "$1 não confere ($N pedaços encontrados). Copie a pasta godhand-r1 de novo."; }
    msg "$1 conferido"
}
join godhand-R1 "$R_SHA"
join stage1.state "$S_SHA"
ISO=""
for d in /roms/ps2 /roms2/ps2 /storage/roms/ps2 /roms /roms2; do
    f=$(ls "$d"/*.[iI][sS][oO] 2>/dev/null | grep -i "god.*hand" | head -1)
    [ -n "$f" ] && { ISO="$f"; break; }
done
[ -n "$ISO" ] || fail "ISO do God Hand não encontrada (procurei .iso com 'God Hand' no nome em roms/ps2)"
msg "ISO: $ISO"
# A partição do sistema (/home/ark) é pequena e ficou cheia com as cópias dos testes anteriores.
# 1) Apaga SÓ as pastas de execução criadas pelos nossos testes em /home/ark (cópias de programa, save e logs antigos;
#    os pacotes e resultados no cartão, em roms/ports, não são tocados).
for old in godhand-teste-run godhand-fase0-run godhand-mb-run godhand-r0-run godhand-r1-run; do
    if [ -d "$HOME/$old" ]; then
        msg "Limpando $HOME/$old ($(du -sm "$HOME/$old" 2>/dev/null | cut -f1) MB, cópia de teste antigo)"
        rm -rf "${HOME:?}/$old"
    fi
done
msg "Espaço livre em $HOME agora: $(df -m "$HOME" | awk 'NR==2 {print $4}') MB"
# 2) Roda direto do cartão (roms/ports/godhand-r1/run), sem copiar nada para /home/ark.
RUN="$PKG/run"
mkdir -p "$RUN" || fail "não consegui criar $RUN"
cp /bin/true "$RUN/.exectest" 2>/dev/null; chmod +x "$RUN/.exectest" 2>/dev/null
if ! "$RUN/.exectest" 2>/dev/null; then
    msg "O cartão não permite executar programas; usando $HOME/godhand-r1-run"
    RUN="$HOME/godhand-r1-run"
    mkdir -p "$RUN" || fail "não consegui criar $RUN"
fi
rm -f "$PKG/run/.exectest"
msg "Pasta de execução: $RUN (livre: $(df -m "$RUN" | awk 'NR==2 {print $4}') MB)"
cp "$PKG/run_r1.sh" "$PKG/monitor_r1.sh" "$RUN/" || fail "cópia dos scripts para $RUN falhou"
mv -f "$PKG/godhand-R1" "$PKG/stage1.state" "$RUN/" 2>/dev/null || cp "$PKG/godhand-R1" "$PKG/stage1.state" "$RUN/" || fail "cópia para $RUN falhou (espaço?)"
chmod +x "$RUN/godhand-R1" 2>/dev/null
# duração e rodadas vêm do run_r1.sh (linha "# DURACAO: ..."), para o texto não ficar velho a cada pacote
DUR=$(sed -n 's/^# DURACAO: //p' "$PKG/run_r1.sh" 2>/dev/null | head -1)
msg "R2: ${DUR:-alguns minutos}. Não mexa até voltar ao menu."
(cd "$RUN" && R1_PKG="$PKG" $SUDO sh ./run_r1.sh "$ISO" > "$PKG/r1-atalho-saida.txt" 2>&1)
CODE=$?
mkdir -p "$PKG/ENVIAR"
cp "$PKG/r1-atalho-saida.txt" "$PKG/ENVIAR/" 2>/dev/null
msg "Pronto (código $CODE): mande TODOS os arquivos da pasta ports/godhand-r1/ENVIAR"
cp "$LOG" "$PKG/ENVIAR/" 2>/dev/null
sleep 10
