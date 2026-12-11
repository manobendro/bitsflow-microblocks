#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ESPTOOL="$ROOT/.venv/bin/esptool"

VARIANT="${1:-n16r8}"
PORT="${2:-}"
IMG="$ROOT/dist/vm_bitsflow_${VARIANT}_all.bin"

if [[ ! -f "$IMG" ]]; then
    echo "Firmware image not found: $IMG" >&2
    echo "Run ./firmware/build.sh $VARIANT first." >&2
    exit 1
fi

PORT_ARGS=()
if [[ -n "$PORT" ]]; then
    PORT_ARGS=(--port "$PORT")
fi

"$ESPTOOL" --chip esp32s3 "${PORT_ARGS[@]}" --baud 460800 write-flash -z 0x0 "$IMG"
