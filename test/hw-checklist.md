# BitsFlow Physical Hardware Sign-off Checklist

Use this checklist when testing on real **BitsFlow (N8R8 / N16R8)** boards.

## 1. Flashing & Connection
- [ ] **CLI flash:** run `./firmware/flash.sh n16r8` (or `n8r8`) over USB-C. Board boots without boot-looping (confirms `qio_opi` octal PSRAM + partition table).
- [ ] **WebSerial connect:** open the hosted IDE in Chrome/Edge → Connect (USB) → board identifies as **`BitsFlow`** and auto-loads **LED Display, Basic Sensors, Tone, Radio, BitsFlow**.
- [ ] **Browser firmware update:** Settings → `update firmware on board` → select **BitsFlow (16 MB)** or **BitsFlow (8 MB)** → flashes cleanly from your own host (no `microblocks.fun` requests in DevTools Network tab).
- [ ] **BLE IDE:** disconnect USB, power board, connect via Connect → BLE → board connects and runs blocks wirelessly.

## 2. 5×5 WS2812 RGB Display (GPIO 1)
- [ ] `plot x=1 y=1` lights **top-left** LED (LED1).
- [ ] `plot x=5 y=1` lights **top-right** LED (LED5).
- [ ] `plot x=1 y=5` lights **bottom-left** LED (LED21).
- [ ] `set display color` changes matrix color; full-white 5×5 pattern runs comfortably without overheating or USB brown-out (30% brightness cap).
- [ ] `scroll text "HI"` reads upright and left-to-right when Buttons A/B are on left/right.

## 3. Buttons, Buzzer, Light Sensor, Mic
- [ ] `button A` (GPIO 41) reads `true` only while left button is pressed.
- [ ] `button B` (GPIO 42) reads `true` only while right button is pressed.
- [ ] `play tone 440` plays a clear 440 Hz tone on the buzzer (GPIO 15); `stop tone` silences it.
- [ ] `light level` (GPIO 2) increases under a flashlight and drops when covered.
- [ ] `microphone loudness` (PDM CLK=6, DATA=7) rises when clapping/speaking and drops in silence.

## 4. BMI270 Accelerometer (`0x69`) & QMC5883L Compass (`0x0D`)
- [ ] Board flat face-up: `tilt x ≈ 0`, `tilt y ≈ 0`, `tilt z ≈ +100` (or `-100`—note sign if flipped).
- [ ] Tilt right → `tilt x` positive; tilt forward/back → `tilt y` changes smoothly.
- [ ] `temperature (°C)` reads near room temperature (+ self-heating offset).
- [ ] Rotate board 360° flat: `compass heading (°)` sweeps smoothly `0..359` and `compass direction` updates `N/NE/E/SE/S/SW/W/NW`.

## 5. Micro:bit-Style ESP-NOW Radio (2 Boards)
- [ ] **BitsFlow ↔ BitsFlow (MicroBlocks):** both boards on group `7`.
  - Board 1 calls `radio send number 42` → Board 2 `radio message received?` is `true`, `radio last number` = `42`.
  - Board 1 calls `radio send string "hello"` → Board 2 `radio last string` = `"hello"`.
  - Board 1 calls `radio send pair "temp" = 25` → Board 2 `radio last string` = `"temp"`, `radio last number` = `25`.
  - Change Board 2 to group `8` → Board 2 ignores Board 1's messages.
- [ ] **BitsFlow MicroPython → BitsFlow MicroBlocks interop:**
  - MicroPython board calls `radio.on(); radio.send("hi")` → MicroBlocks board receives `"hi"` in `radio last string`.

## 6. GPIO User Pins
- [ ] Header U1 pins (`9`, `10`, `11`): `digital write` / `digital read` / `analog read` work with raw GPIO numbers.
- [ ] Edge connector GPIO (`12`, `13`, `14`, `21`, `47`, `48`): `digital write` toggles LED/multimeter as expected.
