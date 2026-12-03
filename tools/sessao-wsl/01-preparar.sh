#!/bin/bash
# Copia o repositório para o disco do Linux, extrai a ISO do usuário e monta a base (setup_base.sh).
set -euo pipefail
SRC_WIN="$1"          # pasta repo2/passagem-claude (montada em /mnt/c)
SEVENZ="$2"           # o .7z da ISO
GH=/root/gh
mkdir -p "$GH/disc"
rm -rf "$GH/repo.new"
cp -a "$SRC_WIN" "$GH/repo.new"
if [ -d "$GH/repo/source" ]; then mv "$GH/repo/source" "$GH/repo.new/"; fi
if [ -d "$GH/repo/builds" ]; then mv "$GH/repo/builds" "$GH/repo.new/"; fi
rm -rf "$GH/repo"; mv "$GH/repo.new" "$GH/repo"
find "$GH/repo" -name '*.sh' -exec sed -i 's/\r$//' {} +
chmod +x "$GH/repo"/scripts/*.sh "$GH/repo"/scripts/*/*.sh "$GH/repo"/tools/*/*.sh 2>/dev/null || true
if [ -z "$(find "$GH/disc" -iname '*.iso' | head -1)" ]; then
    7z x -y -o"$GH/disc" "$SEVENZ" > "$GH/7z.log"
fi
find "$GH/disc" -type f | head
ISO=$(find "$GH/disc" -iname '*.iso' | head -1)
echo "ISO: $ISO"
sha256sum "$ISO"
cd "$GH/repo"
./scripts/setup_base.sh
