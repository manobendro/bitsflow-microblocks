# BitsFlow × MicroBlocks

First-class [MicroBlocks](https://microblocks.fun/) firmware, block library, ESP32-S3 hardware-in-the-loop emulator, and self-hosted Web IDE (with a MakeCode-style side-mounted board simulator) for the **BitsFlow** educational board (**ESP32-S3 N8R8 / N16R8**).

- **Live Web IDE & Simulator:** [https://bitsflow-microblocks.pages.dev](https://bitsflow-microblocks.pages.dev)

## Features

- **Full BitsFlow ESP32-S3 hardware support (`N8R8` & `N16R8`, octal PSRAM):**
  - **5×5 WS2812 RGB Matrix** (`GPIO 1`, RMT driver, 30% safety brightness cap, custom color support)
  - **Buttons A & B** (`GPIO 41` / `GPIO 42`) and **Passive Buzzer** (`GPIO 15`, LEDC tone output)
  - **BMI270 6-axis IMU** (`I²C 0x69` — tilt X/Y/Z & temperature) and **QMC5883L Magnetometer** (`I²C 0x0D` — compass heading & cardinal direction)
  - **I²S PDM Microphone** (`CLK=6`, `DATA=7` — loudness) and **ALS-PT19 Light Sensor** (`GPIO 2`)
  - **Micro:bit-compatible Radio over ESP-NOW:** Stock MicroBlocks `Radio` blocks (`send number`, `send string`, `send pair`, `set group`, `set channel`) work across BitsFlow / ESP32 boards and interoperate with BitsFlow MicroPython radio packets.
- **Side-mounted Browser Simulator:** Interactive MakeCode-style left-docked BitsFlow SVG simulator (LED matrix, buttons A/B/A+B, Start/Stop/Restart transport bar, speaker indicator, and live sensor sliders) that auto-loads on startup and collapses cleanly when coding or connecting physical USB/BLE hardware.
- **Automated Hardware-in-the-Loop Tests:** `esp-emu` ESP32-S3 emulator harness (`sim/`) booting the real compiled BitsFlow firmware against virtual BMI270 and QMC5883L I²C devices.

## Repository Layout

- `smallvm/` — Git submodule ([`manobendro/bitsflow-smallvm`](https://github.com/manobendro/bitsflow-smallvm), `bitsflow` branch) containing the MicroBlocks VM & Web IDE fork
- `board/` — Schematic (`SCH_Schematic1_V0.1.pdf`), board SVG, and [pinout](board/pinout.md)
- `firmware/` — Firmware build (`build.sh`) and flashing (`flash.sh`) scripts producing merged `_all.bin` images in `dist/`
- `libraries/` — `BitsFlow.ubl` MicroBlocks library
- `sim/` — `esp-emu` ESP32-S3 emulator runner (`run.sh`) and end-to-end test suite (`test_bitsflow.py`)
- `hosting/` — Emscripten Web IDE + simulator build (`build-webapp.sh`), MPL-2.0 source bundler (`build-mpl-source.sh`), and Cloudflare Pages configuration
- `test/` — Physical hardware sign-off checklist ([`hw-checklist.md`](test/hw-checklist.md))
- `docs/` — [Implementation plan](docs/PLAN.md) and [source notes](docs/SOURCE_NOTES.md)

## Quick Start

### 1. Clone & set up Python toolchain

```sh
git clone --recursive https://github.com/manobendro/bitsflow-microblocks.git
cd bitsflow-microblocks
uv venv .venv && uv pip install --python .venv platformio esptool
```

### 2. Build & flash BitsFlow firmware

```sh
# Build n8r8 (8 MB), n16r8 (16 MB), and sim merged binaries into dist/
./firmware/build.sh all

# Flash a physical BitsFlow board over USB-C (n16r8 or n8r8)
./firmware/flash.sh n16r8
```

### 3. Run automated ESP32-S3 emulator tests

```sh
python3 sim/test_bitsflow.py
```

### 4. Build & preview the Web IDE + side-mounted simulator locally

```sh
./hosting/build-webapp.sh
./hosting/serve-local.sh
```

## License

- **This repository (`bitsflow-microblocks`):** Licensed under the [MIT License](LICENSE).
- **MicroBlocks VM & Web IDE (`smallvm/` submodule and precompiled VM/WASM binaries):** Licensed under the **Mozilla Public License 2.0 (MPL-2.0)**. Every hosted deployment and CI build automatically bundles all modified MPL-2.0 source files at `/bitsflow-microblocks-mpl-source.zip` (also linked from **Settings → MPL-2.0 source code** inside the Web IDE).
