# BitsFlow × MicroBlocks: Implementation Plan

Goal: make the **BitsFlow** board (ESP32‑S3) a first‑class **MicroBlocks** target, and **self‑host** the MicroBlocks web IDE with BitsFlow firmware built in. The work goes in a new project, `/Volumes/External/workspace/bitsflow-microblocks`, next to the existing MicroPython repo.

---

## 1. Hardware summary (from `SCH_Schematic1_2026-12-10.pdf`, V0.1)

| Function | Part | ESP32‑S3 GPIO | Notes |
|---|---|---|---|
| MCU module | ESP32‑S3‑WROOM‑1‑**N8R8** or **N16R8** | – | 8 or 16 MB flash, 8 MB **octal** PSRAM (the schematic says N8R2 and needs updating) |
| 5×5 RGB display | 25× WS2812, one chain, row‑major | **IO1** (R1_IN) | Powered from VBUS (5 V), data at 3.3 V. LED1 = top‑left, and each row runs left → right |
| Light sensor | ALS‑PT19 phototransistor + 10 K | **IO2** (LUM_OUT, ADC1_CH1) | Analog |
| I²C bus | 10 K pull‑ups | **IO4 = SCL, IO5 = SDA** | Shared by both sensors |
| Accelerometer/gyro | BMI270 | I²C `0x69` | INT1/INT2 not connected |
| Magnetometer | QMC5883L | I²C `0x0D` | DRDY not connected |
| Microphone | MSM261D4030H1CPM (PDM) | **IO6 = CLK, IO7 = DATA** | Needs I²S‑PDM RX |
| Buzzer | Passive 4 kHz buzzer, MMBT3904 driver | **IO15** (BUZZ) | PWM/LEDC tone |
| Button A | Tactile, 10 K pull‑up, RC debounce | **IO41** | Active low |
| Button B | Tactile, 10 K pull‑up, RC debounce | **IO42** | Active low |
| BOOT / RESET | Tactile switches | IO0 / EN | |
| USB | Type‑C, native USB | IO19 (D‑) / IO20 (D+) | USB‑CDC; no UART bridge |
| Header U1 (5‑pin) | VCC, GND, P1, P2, P3 | **IO9, IO10, IO11** | Grove/servo‑style header |
| Edge connector (PCIe x1 shape) | A/B sides mirrored | IO3, IO46, IO12, IO13, IO14, IO21, IO47, IO48, IO45, RXD0 (IO44), TXD0 (IO43) | + 3.3 V, GND, VSYS |

> [!WARNING]
> **Strapping and special pins on the edge connector:** IO3, IO45 and IO46 are ESP32‑S3 strapping pins, and IO43/IO44 are UART0. They are fine as GPIO, but they must not be pulled the wrong way at boot. The board docs must warn about this.

> [!NOTE]
> **Module:** only N8R8 and N16R8 are in use, both with octal PSRAM (`qio_opi`). Octal PSRAM takes up IO35–IO37, and the schematic leaves those pins unconnected, so there is no conflict. The schematic's "N8R2" label should be fixed in the next hardware revision.

**Pin convention:** MicroBlocks pin numbers are the **raw ESP32 GPIO numbers**. For example, `digital write pin 12` drives GPIO12. There is no P0…Pn remapping. The built‑in board pins (1, 2, 4, 5, 6, 7, 15, 41, 42, plus 19/20 for USB) are listed in the docs as reserved.

---

## 2. How MicroBlocks is built (what we need to change)

MicroBlocks is open source (MPL‑2.0). Everything lives in one repo, **smallvm** (the official repo is on Bitbucket, `john_maloney/smallvm`; GitHub mirrors exist).

| Part | Location in smallvm | What it does | Change for BitsFlow |
|---|---|---|---|
| **VM firmware** | `vm/` (C/C++, Arduino‑ESP32 + PlatformIO) | Bytecode interpreter plus primitives: `ioPrims`, `displayPrims`, `sensorPrims`, `soundPrims`, `radioPrims`, … | Add a `BITSFLOW` board target |
| **PlatformIO envs** | `platformio.ini` | One `[env:…]` per board | Add `[env:bitsflow]` |
| **IDE** | `ide/*.gp` (GP language) | Board detection, firmware‑install menu, default libraries per board | Register the "BitsFlow" board |
| **Libraries** | `Libraries/**.ubl` | Block libraries (text format) | Add a `BitsFlow` library and reuse existing ones |
| **Web IDE** | `webapp/` (GP VM compiled to WASM) | Browser IDE, connects over WebSerial/WebBLE | Build it and host it ourselves |
| **Prebuilt firmware** | `precompiled/` | Firmware the IDE flashes (ESP32 via esptool‑js) | Add `vm_bitsflow_n8r8.bin` and `vm_bitsflow_n16r8.bin` |

> [!NOTE]
> I worked out the exact file and symbol names (for example how `BOARD_TYPE` strings and pin tables are defined) from what I know of the repo. I could not browse it here, so Phase 0 includes checking them against the current upstream source before we write any code.

---

## 3. Target project layout

```
/Volumes/External/workspace/bitsflow-microblocks/
├── README.md                    # setup, build, flash, host
├── smallvm/                     # git submodule → our fork of MicroBlocks (branch: bitsflow)
├── board/
│   ├── SCH_Schematic1.pdf       # copy of the schematic
│   ├── pinout.md                # pin table above (ESP32 GPIO numbering, reserved pins)
│   ├── bitsflow_n8r8.json       # PlatformIO custom board definitions
│   └── bitsflow_n16r8.json
├── firmware/
│   ├── build.sh                 # pio run -e bitsflow_n8r8 / bitsflow_n16r8 → dist/*.bin
│   └── flash.sh                 # esptool.py write_flash (merged image)
├── libraries/                   # BitsFlow .ubl libraries (also copied into the fork)
├── hosting/
│   ├── build-webapp.sh          # build the smallvm webapp + inject our firmware → hosting/dist/
│   ├── _headers                 # Cloudflare Pages: .wasm MIME, cache rules, security headers
│   ├── _redirects               # Cloudflare Pages SPA fallback (if needed)
│   └── wrangler.toml            # Cloudflare Pages project config (wrangler pages deploy)
├── test/
│   └── hw-checklist.md          # manual hardware test script
└── .github/workflows/ (or CI of choice)  # build firmware + webapp artifacts
```

**Keeping up with upstream (private fork):** the fork is a **private** repo. Keep all BitsFlow changes small and inside `#ifdef BITSFLOW` blocks on a `bitsflow` branch. Add upstream as a second remote and rebase on every MicroBlocks release. The rebase only stays cheap if the diff stays small and stays inside those `#ifdef BITSFLOW` blocks.

---

## 4. Phases

### Phase 0: Set up the project and check assumptions
1. Create `bitsflow-microblocks/` with `git init`, add the smallvm fork as a submodule, and copy in the schematic.
2. Build an existing ESP32‑S3 env (for example the generic ESP32‑S3 one) and flash it to a BitsFlow board **unchanged**. This proves the toolchain, USB‑CDC and IDE connection work.
3. Read `ioPrims`, `displayPrims` and `sensorPrims`, plus the IDE board lists, and confirm the exact places to change. Look at a similar board as a template: **M5Atom Matrix** (5×5 WS2812 display) and the **micro:bit / Calliope** (buttons, accelerometer, compass, light level).
4. Check whether upstream already supports BMI270 and QMC5883L, and whether ESP32 radio (ESP‑NOW) exists.

**Done when:** a stock MicroBlocks VM runs on BitsFlow and the web IDE connects to it.

### Phase 1: Firmware core board support
In `vm/` under `#if defined(BITSFLOW)`:
- **Board identity:** `BOARD_TYPE "BitsFlow"`, so the IDE detects the board automatically.
- **PlatformIO envs** `[env:bitsflow_n8r8]` and `[env:bitsflow_n16r8]`. Both use `-D BITSFLOW -D ESP32_S3`, `ARDUINO_USB_CDC_ON_BOOT=1`, `board_build.arduino.memory_type = qio_opi` (octal PSRAM) and `BOARD_HAS_PSRAM`. They differ only in flash size and partition table (8 MB vs 16 MB). Use PSRAM for a larger MicroBlocks object store and bigger WiFi/BLE buffers.
- **Pin map:** identity mapping, so MicroBlocks pin N = GPIO N. The `analog read` table is limited to ADC‑capable GPIOs (ADC1 is preferred, because ADC2 is unusable while WiFi is on). Writing to a reserved board pin (display, I²C, mic, buzzer, buttons, USB) is allowed but documented as "may break the built‑in hardware".
- **Buttons:** `button A` → IO41 and `button B` → IO42, active low.
- **5×5 display:** route MicroBlocks' built‑in display primitives (`display`, `plot`, `unplot`, `scroll text`, `clear`) to the WS2812 matrix on IO1 using the RMT driver. Pixel (x, y), 1‑based like micro:bit, maps to LED index `(y-1)*5 + (x-1)`: LED1 is top‑left and each row is filled left → right. Add a global brightness cap (default about 20%) for power and heat, plus an optional colour (an extra BitsFlow block).
- **Tone:** default `play tone` / `play note` output → IO15 using LEDC.
- **Light level:** `light level` → ADC on IO2, scaled 0–100.
- **Temperature:** `temperature` → the ESP32‑S3 internal temperature sensor.

**Done when:** the basic and LED Display blocks work exactly as they do on a micro:bit.

### Phase 2: Firmware sensors
- **Accelerometer (BMI270 @ 0x69):** `acceleration x/y/z`, `tilt`, `acceleration` magnitude. The BMI270 needs its ~8 KB config blob uploaded at init. Port the init sequence from the existing driver at `bitsflowbit-micropython/src/bitsflow/driver/bmi270_accelerometer.c`. Map the axes to micro:bit orientation using the existing `coordinate_system.c` logic.
- **Gestures:** shake / face up / face down / tilt, computed in the VM the same way the micro:bit library does it.
- **Compass (QMC5883L @ 0x0D):** `magnetic field x/y/z` and `compass heading` with tilt compensation, plus a `calibrate compass` block. Store calibration data in NVS or the file system.
- **Microphone (PDM, IO6/IO7):** `loudness` (0–100) via I²S PDM RX in the background with RMS. Optional `clap` / loud‑sound event.

**Done when:** the **Basic Sensors** and **Tone** libraries work unchanged on BitsFlow.

### Phase 3: Wireless (micro:bit‑style radio is in v1)
- **WiFi / BLE:** use the existing ESP32 MicroBlocks support (WiFi library, BLE IDE connection). Confirm these work on the S3 build.
- **Radio:** implement MicroBlocks' existing **Radio library primitives** (`radio send number/string/pair`, `radio set group`, `radio set channel`, `radio set power`, `radio message received?`, `radio last number/string`, `radio signal strength`) on top of **ESP‑NOW**. That way the stock `Radio` library blocks work unchanged on BitsFlow.
  - Transport: ESP‑NOW broadcast to `FF:FF:FF:FF:FF:FF`. The 1‑byte group ID goes in the packet header and is filtered on receive. The micro:bit `channel` setting maps to the WiFi channel.
  - Packet format: a small header (magic, version, group, type) followed by the micro:bit‑style payload (number, string, or pair). This mirrors the existing `drv_radio.c` from the MicroPython repo, so **BitsFlow MicroBlocks and BitsFlow MicroPython boards can talk to each other**. That is a goal; the packet format will be checked against `drv_radio.c`.
  - RSSI comes from the ESP‑NOW receive info and is reported as `signal strength`.
  - Coexistence: radio and WiFi share the same radio hardware and channel. Document that radio follows the WiFi channel while WiFi is connected.
  - micro:bit (nRF) boards **cannot** receive ESP‑NOW, so the docs will say radio works between ESP32 boards only.

### Phase 4: IDE and libraries
- Register **"BitsFlow"** in the IDE (`ide/*.gp`):
  - board‑name → default libraries (auto‑load **BitsFlow**, Basic Sensors, LED Display, Tone)
  - add **"BitsFlow (8 MB)"** and **"BitsFlow (16 MB)"** to the **"Update firmware on board"** menu, pointing at the matching `precompiled/vm_bitsflow_*.bin`
- Write `libraries/BitsFlow.ubl`: blocks for colour display, brightness, light level, loudness and compass calibrate, with the BitsFlow branding and icon.
- Optional: translations (Bengali `bn` and others) through the existing MicroBlocks translation files.

### Phase 5: Self‑hosted web IDE on Cloudflare Pages
1. **Build:** `hosting/build-webapp.sh` checks out the fork and builds `webapp/` (GP WASM, plus the IDE `.gp` files and libraries packed into the data bundle). It copies `vm_bitsflow_n8r8.bin` and `vm_bitsflow_n16r8.bin` into `precompiled/` and writes the output to `hosting/dist/`.
2. **Deploy:** run `wrangler pages deploy hosting/dist`, or let CI deploy on every push. Cloudflare Pages provides HTTPS and a CDN automatically, which covers the secure‑context requirement for WebSerial/WebBLE.
   - `_headers`: `Content-Type: application/wasm` for `.wasm`, long `Cache-Control` for hashed or versioned assets, and `no-cache` for `index.html`, the service worker and the firmware manifest, so updates show up right away.
   - **Pages file limit is 25 MiB per file** (20k files total). Check the size of the WASM and data bundle. If any file is over the limit, split it or move it to Cloudflare R2 and point to it from the app.
   - Custom domain (for example `blocks.bitsflow.xyz`) through Cloudflare DNS.
   - Keep the upstream service worker if there is one, so the IDE also works offline once loaded.
3. **Firmware install from the browser:** confirm that the IDE flashes BitsFlow over esptool‑js from **our** Pages site (same origin, no CORS issues), without depending on microblocks.fun. Remove or redirect any hard‑coded upstream URLs (update checks, library downloads, help links).
4. **Optional desktop builds:** upstream build scripts can produce a branded standalone IDE (macOS/Windows/Linux) if needed later.

> [!CAUTION]
> **Private fork vs MPL‑2.0:** keeping the *repository* private is fine. However, once the hosted IDE (WASM/JS) and the firmware binaries are **distributed** to users, MPL‑2.0 §3.2 requires making the source of the **modified MicroBlocks files** available to those users and telling them how to get it. **Plan:** CI publishes `bitsflow-microblocks-mpl-source.zip` (the modified MPL files plus the upstream commit ID) on the Pages site, linked from the IDE's About dialog. Our own new files (BitsFlow drivers in separate files, hosting config, branding) can stay private. I'm not a lawyer; confirm this if it matters commercially.

### Phase 6: Testing, CI and release
- `test/hw-checklist.md`: a step‑by‑step manual test for every block (buttons, display, each sensor axis, tone, loudness, light, radio between two boards, WiFi).
- CI: on every push, build both firmware images and the webapp bundle, create the MPL source zip, and deploy to Cloudflare Pages (preview deploys for branches, production for `main`).
- Radio interop test: a BitsFlow board running MicroBlocks and one running MicroPython exchange number, string and pair messages.
- Version scheme: `<upstream MicroBlocks version>-bitsflow.<n>`.

---

## 5. Milestones

```mermaid
flowchart LR
  P0["Phase 0: stock VM runs on BitsFlow"] --> P1["Phase 1: buttons, display, tone, light"]
  P1 --> P2["Phase 2: accel, compass, mic"]
  P2 --> P3["Phase 3: WiFi, BLE, micro:bit-style ESP-NOW radio"]
  P1 --> P4["Phase 4: IDE board entry and libraries"]
  P4 --> P5["Phase 5: web IDE on Cloudflare Pages"]
  P3 --> P6["Phase 6: test, CI, release"]
  P5 --> P6
```

---

## 6. Decisions

| # | Question | Decision |
|---|---|---|
| 1 | Module | N8R8 and N16R8 (octal PSRAM), built as two firmware targets |
| 2 | Pin naming | Raw ESP32 GPIO numbers |
| 3 | LED order | Leftmost LED is first in each row; row 1 = top, so the chain is row‑major |
| 4 | Radio | micro:bit‑style Radio blocks over ESP‑NOW, in v1 |
| 5 | Hosting | Cloudflare Pages (static SPA) |
| 6 | Upstream | Private fork, with an MPL source bundle published (see the caution in Phase 5) |

**Remaining assumptions to check on hardware:** row R1 is the **top** row when the board is held with buttons A/B on the left/right. The BMI270/QMC5883L axis orientation will be checked in Phase 2.
