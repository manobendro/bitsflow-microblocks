#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DIST="$ROOT/hosting/dist"

# Load emsdk if emcc not already in PATH
if ! command -v emcc >/dev/null 2>&1; then
    if [[ -f "$ROOT/.emsdk/emsdk_env.sh" ]]; then
        # shellcheck disable=SC1091
        EMSDK_QUIET=1 source "$ROOT/.emsdk/emsdk_env.sh"
    else
        echo "emcc not found and .emsdk not installed." >&2
        exit 1
    fi
fi

# 1. Stage BitsFlow firmware binaries into precompiled/
if [[ -f "$ROOT/dist/vm_bitsflow_n8r8_all.bin" ]]; then
    cp "$ROOT/dist/vm_bitsflow_n8r8_all.bin" "$ROOT/smallvm/precompiled/"
fi
if [[ -f "$ROOT/dist/vm_bitsflow_n16r8_all.bin" ]]; then
    cp "$ROOT/dist/vm_bitsflow_n16r8_all.bin" "$ROOT/smallvm/precompiled/"
fi

# 2. Build BitsFlow Boardie WASM simulator
echo "=== Building BitsFlow Boardie WASM simulator ==="
(cd "$ROOT/smallvm/boardie" && ./buildBoardie.sh)

# 3. Build MicroBlocks Web IDE WASM bundle
echo "=== Building MicroBlocks Web IDE WASM bundle ==="
(cd "$ROOT/smallvm/chromeApp/emscripten" && ./buildEmcc.sh)

# 4. Assemble Cloudflare Pages static output in hosting/dist/
echo "=== Packaging hosting/dist/ ==="
rm -rf "$DIST"
mkdir -p "$DIST"
# Dereference symlinks (img, precompiled, translations) for Cloudflare Pages
cp -RL "$ROOT/smallvm/chromeApp/webapp/." "$DIST/"
cp "$DIST/microblocks.html" "$DIST/index.html"
cp "$ROOT/hosting/_headers" "$DIST/_headers"

# 5. Bundle modified MPL-2.0 source files alongside the hosted IDE
"$ROOT/hosting/build-mpl-source.sh" "$DIST/bitsflow-microblocks-mpl-source.zip"

echo "Done! Output size:"
du -sh "$DIST"
ls -lh "$DIST/gp_wasm."* "$DIST/boardie/run_boardie."*
