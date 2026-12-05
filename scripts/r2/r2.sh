#!/bin/bash
# R2: reconstrói a árvore de trabalho do runtime (r1tree), compila (PC e RK3326), linka e monta o pacote do R36H.
#
#   scripts/r2/r2.sh montar          # cria $WORK/r1tree e $WORK/raylib-src a partir da base + patches deste repo
#   scripts/r2/r2.sh build-pc        # runtime x86_64 + link -> $WORK/godhand-R1-x64
#   scripts/r2/r2.sh build-arm       # runtime aarch64 + link + strip -> $WORK/godhand-R1
#   scripts/r2/r2.sh pacote          # zip para o aparelho -> $REPO/GodHand-R2-raster-<hash>.zip (fora do git)
#
# Pré-requisitos (uma vez, ver README.md): scripts/setup_base.sh, scripts/build_rk3326.sh generate/vu1/state/build
# (isso cria source/godhand-recomp com o código gerado do SEU disco, build-x64 e build-rk3326 da base, e
# builds/rk3326/stage1.state) e o sysroot (scripts/make_sysroot.sh). Nada aqui envia dados do jogo para o git:
# $WORK fica dentro de builds/, que o .gitignore ignora.
set -euo pipefail
REPO=$(cd "$(dirname "$0")/../.." && pwd)
BASE=${BASE:-$REPO/source/godhand-recomp}
WORK=${WORK:-$REPO/builds/r2work}
SYSROOT=${RK3326_SYSROOT:-$REPO/source/rk3326-sysroot}
TREE=$WORK/r1tree
mkdir -p "$WORK"

montar() {
    [ -d "$BASE/runtime" ] || { echo "falta a base em $BASE (rode scripts/setup_base.sh)"; exit 1; }
    rm -rf "$TREE"
    mkdir -p "$TREE"
    # a base inteira, sem builds nem código gerado (o runtime é compilado aqui; o jogo vem do build da base)
    (cd "$BASE" && tar cf - --exclude='build-*' --exclude=generated --exclude=generated_modules --exclude=game_data .) | (cd "$TREE" && tar xf -)
    # o CMake da base exige o codigo gerado: links para o da base (dados do jogo, nunca copiados para o git)
    for d in generated generated_modules game_data; do [ -e "$BASE/$d" ] && ln -s "$BASE/$d" "$TREE/$d"; done
    (cd "$TREE" && patch -p1 -s < "$REPO/patches/R0-tela.patch" && patch -p1 -s < "$REPO/patches/R2-arvore-completa.patch")
    # R2_EXTRA="R2-cow-pendencia-WIP.patch R2-ssbo-bloco-condicional.patch": patches de patches/ aplicados por cima, em ordem
    for p in ${R2_EXTRA:-}; do
        (cd "$TREE" && patch -p1 -s < "$REPO/patches/$p") || { echo "falhou ao aplicar $p"; exit 1; }
        echo "aplicado: $p"
    done
    echo "r1tree montada em $TREE"
    # raylib com o page flip da R0 (o build da base baixou o raylib em _deps)
    local src
    src=$(ls -d "$BASE"/build-rk3326/_deps/raylib-src 2>/dev/null || ls -d "$BASE"/build-x64/_deps/raylib-src)
    rm -rf "$WORK/raylib-src"
    cp -a "$src" "$WORK/raylib-src"
    (cd "$WORK/raylib-src" && patch -p2 -s < "$REPO/patches/R0-raylib-rcore_drm.patch")
    echo "raylib com o patch da R0 em $WORK/raylib-src"
}

# comando de link do jogo da base, trocando o runtime pelo da r1tree
linkar() { # build_da_base build_da_arvore saida
    local cmd
    cmd=$(cd "$1" && ninja -t commands godhand | tail -1)
    cmd=${cmd//runtime\/ps2xRuntime\/libps2_runtime.a/$2/runtime/ps2xRuntime/libps2_runtime.a}
    # o IOP tambem vem da arvore (antes ficava o da base: mudancas em runtime/ps2xIOP nao entravam)
    cmd=${cmd//runtime\/ps2xIOP\/libps2_iop.a/$2/runtime/ps2xIOP/libps2_iop.a}
    # R2_RAYLIB=arvore: o raylib com o page flip da R0 (o da base nao tem: PS2X_DRM_FLIP=1 nao fazia nada)
    if [ "${R2_RAYLIB:-}" = arvore ]; then
        cmd=${cmd//_deps\/raylib-build\/raylib\/libraylib.a/$2/_deps/raylib-build/raylib/libraylib.a}
    fi
    cmd=$(echo "$cmd" | sed -E "s# -o [^ ]+# -o $3#")
    (cd "$1" && sh -c "$cmd")
}

build_pc() {
    [ -f "$TREE/build-x64-R1/build.ninja" ] || cmake -G Ninja -S "$TREE" -B "$TREE/build-x64-R1" -DCMAKE_BUILD_TYPE=Release \
        -DPLATFORM=Desktop -DCMAKE_C_FLAGS=-msse4.1 -DCMAKE_CXX_FLAGS=-msse4.1 -DFETCHCONTENT_SOURCE_DIR_RAYLIB="$WORK/raylib-src"
    cmake --build "$TREE/build-x64-R1" --target ps2_runtime -j"$(nproc)"
    linkar "$BASE/build-x64" "$TREE/build-x64-R1" "$WORK/godhand-R1-x64"
    echo "PC: $WORK/godhand-R1-x64"
}

build_arm() {
    [ -f "$TREE/build-rk3326-R1/build.ninja" ] || RK3326_SYSROOT=$SYSROOT cmake -G Ninja -S "$TREE" -B "$TREE/build-rk3326-R1" \
        -DCMAKE_TOOLCHAIN_FILE="$TREE/cmake/aarch64-zig-glibc230.cmake" -DCMAKE_BUILD_TYPE=Release -DPLATFORM=DRM \
        -DFETCHCONTENT_SOURCE_DIR_RAYLIB="$WORK/raylib-src"
    RK3326_SYSROOT=$SYSROOT cmake --build "$TREE/build-rk3326-R1" --target ps2_runtime -j"$(nproc)"
    linkar "$BASE/build-rk3326" "$TREE/build-rk3326-R1" "$WORK/godhand-R1.unstripped"
    aarch64-linux-gnu-strip -o "$WORK/godhand-R1" "$WORK/godhand-R1.unstripped"
    sha256sum "$WORK/godhand-R1"
}

pacote() {
    local P=$WORK/pkg/ports/godhand-r1 h
    rm -rf "$WORK/pkg"
    mkdir -p "$P"
    cp "$REPO/scripts/r2/${R2_RUN:-run_r2.sh}" "$P/run_r1.sh" # R2_RUN=run_proprio.sh: rodadas do renderizador proprio
    cp "$REPO/scripts/r1/monitor_r1.sh" "$P/"
    cp "$REPO/scripts/r1/GodHand - 9 GS GPU R1.sh" "$WORK/pkg/ports/"
    cp "$REPO/scripts/r2/LEIA-ME-R1.txt" "$WORK/pkg/"
    gzip -9c "$WORK/godhand-R1" | split -b 4000000 -d - "$P/godhand-R1.gz.part-"
    gzip -9c "$REPO/builds/rk3326/stage1.state" | split -b 4000000 -d - "$P/stage1.state.gz.part-"
    (cd "$WORK" && sha256sum godhand-R1) > "$P/SHA256SUMS-R1"
    (cd "$REPO/builds/rk3326" && sha256sum stage1.state) >> "$P/SHA256SUMS-R1" # o atalho confere o state por aqui
    h=$(sha256sum "$WORK/godhand-R1" | cut -c1-8)
    (cd "$WORK/pkg" && rm -f "$REPO/GodHand-R2-raster-$h.zip" && zip -qr "$REPO/GodHand-R2-raster-$h.zip" LEIA-ME-R1.txt ports)
    echo "pacote: $REPO/GodHand-R2-raster-$h.zip"
}

case "${1:-}" in
    montar) montar ;;
    build-pc) build_pc ;;
    build-arm) build_arm ;;
    pacote) pacote ;;
    *) sed -n '2,12p' "$0"; exit 1 ;;
esac
