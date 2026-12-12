#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ESP_EMU="${ESP_EMU:-$(command -v esp-emu || echo "$HOME/.local/bin/esp-emu")}"
FW="${1:-$ROOT/dist/vm_bitsflow_sim_all.bin}"
ELF="$ROOT/smallvm/.pio/build/bitsflow-sim/firmware.elf"

if [[ ! -x "$ESP_EMU" ]]; then
    echo "esp-emu not found. Install via:" >&2
    echo "  curl -fsSL https://raw.githubusercontent.com/espressif/esp-emulator/main/install.sh | sh" >&2
    exit 1
fi

if [[ ! -f "$FW" ]]; then
    echo "Firmware not found: $FW — building bitsflow-sim..."
    "$ROOT/firmware/build.sh" sim
fi

UART_PORT="${BITSFLOW_UART_PORT:-15555}"
CTRL_PORT="${BITSFLOW_CTRL_PORT:-15556}"

echo "Starting BitsFlow ESP32-S3 emulator:"
echo "  Firmware : $FW"
echo "  UART TCP : 127.0.0.1:$UART_PORT (MicroBlocks serial)"
echo "  Control  : 127.0.0.1:$CTRL_PORT (ping / reset / flash)"
echo "  Sensors  : BMI270 @ 0x69 (flat +1g, 25C), QMC5883L @ 0x0D (East 90 deg)"

exec "$ESP_EMU" \
    --chip esp32s3 \
    --psram-size 8M \
    --firmware "$FW" \
    --elf "$ELF" \
    --uart-tcp "127.0.0.1:$UART_PORT" \
    --control-tcp "127.0.0.1:$CTRL_PORT" \
    --i2c-dev "0:0x0d,reg=0x0d=0xff,reg=0x06=0x01,reg=0x00=0x00,reg=0x01=0x04,reg=0x02=0x00,reg=0x03=0x00,reg=0x04=0x00,reg=0x05=0x02" \
    --i2c-dev "0:0x69,reg=0x00=0x24,reg=0x21=0x01,reg=0x0c=0x00,reg=0x0d=0x00,reg=0x0e=0x00,reg=0x0f=0x00,reg=0x10=0x00,reg=0x11=0x40,reg=0x22=0x00,reg=0x23=0x04" \
    "${@:2}"
