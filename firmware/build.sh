#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PIO="$ROOT/.venv/bin/pio"
ESPTOOL="$ROOT/.venv/bin/esptool"
DIST="$ROOT/dist"
mkdir -p "$DIST"

build_target() {
    local env="$1"
    local flash_size="$2"
    local out="$DIST/vm_${env//-/_}_all.bin"

    echo "=== Building $env ($flash_size) ==="
    (cd "$ROOT/smallvm" && "$PIO" run -e "$env")

    local bdir="$ROOT/smallvm/.pio/build/$env"
    "$ESPTOOL" --chip esp32s3 merge-bin \
        -o "$out" \
        --flash-mode dio \
        --flash-freq 80m \
        --flash-size "$flash_size" \
        0x0 "$bdir/bootloader.bin" \
        0x8000 "$bdir/partitions.bin" \
        0xe000 "$ROOT/smallvm/esp32/boot_app0.bin" \
        0x10000 "$bdir/firmware.bin"

    echo "Created $out ($(stat -f%z "$out" 2>/dev/null || stat -c%s "$out") bytes)"
}

case "${1:-all}" in
    n8r8)  build_target bitsflow-n8r8 8MB ;;
    n16r8) build_target bitsflow-n16r8 16MB ;;
    sim)   build_target bitsflow-sim 8MB ;;
    all)
        build_target bitsflow-n8r8 8MB
        build_target bitsflow-n16r8 16MB
        build_target bitsflow-sim 8MB
        ;;
    *)
        echo "Usage: $0 [n8r8|n16r8|sim|all]" >&2
        exit 1
        ;;
esac
