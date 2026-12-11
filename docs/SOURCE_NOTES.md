# smallvm source notes (checked at upstream `dev` 3ac54f23, VM v410)

Where BitsFlow support plugs in. All changes go under `#if defined(BITSFLOW)`.

| Area | File / symbol | Existing code to reuse |
|---|---|---|
| Board flag helpers | `vm/mem.h` – `HAS_LED_MATRIX`, `HAS_A_B_BUTTONS` lists | add `BITSFLOW` to both |
| Board definition | `vm/ioPrims.cpp` – `#elif defined(...)` blocks with `BOARD_TYPE`, `PIN_BUTTON_A/B`, `reservedPin[]`, `DEFAULT_TONE_PIN`, `PIN_LED` | `ESP32_S3` block (49 pins) + `ARDUINO_Mbits` (buttons) |
| 5×5 display | `vm/outputPrims.cpp` – `updateNeoPixelDisplay()`, `turnOffInternalNeoPixels()`, `initNeoPixelPin()` | `M5Atom_Matrix` / `Mbits` path: 25 NeoPixels, row-major, colour via `mbDisplayColor` → just pin 1 |
| Light level | `vm/outputPrims.cpp` – `primLightLevel()` | `FOXBIT` style `analogRead(2)` |
| Accelerometer | `vm/sensorPrims.cpp` – `DATABOT_V3` BMI270 driver (`bmi270config.h`) | same driver, address **0x69** instead of 0x68, axis mapping TBD |
| Magnetometer | `vm/sensorPrims.cpp` ~L2336 magnetometer autodetect | add QMC5883L @ 0x0D (new) |
| Microphone | `vm/sensorPrims.cpp` – `USE_DIGITAL_MICROPHONE` I²S PDM block (`ARDUINO_XIAO_ESP32S3`, M5 Core2) | same, pins CLK=6 DATA=7 |
| Temperature | `primMBTemp` → `readTemperature()` | ESP32-S3 internal sensor, or BMI270 temp |
| Radio | `vm/radioPrims.cpp` – nRF only, stubs on other chips | **new** ESP-NOW implementation of the same prims |
| ESP-NOW | `vm/netPrims.cpp` L947+ – existing ESP-NOW broadcast message prims | share init / WiFi channel handling with radio |
| PIO env | `platformio.ini` – `[env:esp32-s3]` | copy → `bitsflow-n8r8`, `bitsflow-n16r8` with `-D BITSFLOW`, `qio_opi` |
| IDE firmware | `ide/ESPTool.gp` – `vmNameForBoard`, `baudForBoard`; fetches from `microblocks.fun/downloads/latest/vm/` or embedded `precompiled/` | add BitsFlow; ship as `*_all.bin` merged image so our partition table is used |
| IDE board libs | `ide/MicroBlocksRuntime.gp` L1211, L1317, L2437 – board-type lists | add `'BitsFlow'` next to `'Mbits'` |
| Web IDE | `chromeApp/emscripten/buildEmcc.sh` → `gp_wasm.{js,wasm,data}` into `chromeApp/webapp/` | data bundle embeds **all** `precompiled/*` – trim to BitsFlow only to stay under the 25 MiB Cloudflare Pages file limit |

## Gotchas
- The ESP32 flasher writes the **stock 4 MB partition table** unless the binary name contains `_all.bin` (all-in-one at 0x0). BitsFlow images must be merged `_all.bin` images.
- Upstream `[env:esp32-s3]` has no PSRAM; BitsFlow envs must set `board_build.arduino.memory_type = qio_opi`.
