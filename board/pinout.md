# BitsFlow pinout (schematic V0.1)

Module: **ESP32-S3-WROOM-1-N8R8** or **N16R8** (octal PSRAM). The schematic label "N8R2" is outdated.

MicroBlocks pin numbers are the **raw ESP32 GPIO numbers** (e.g. `digital write 12` drives GPIO12).

## Built-in hardware (reserved)

| GPIO | Net | Function |
|---|---|---|
| 0 | BOOT | Boot button (strapping) |
| 1 | R1_IN | 5×5 WS2812 matrix data; LED1 = top-left, row-major, left → right |
| 2 | LUM_OUT | ALS-PT19 light sensor (ADC1_CH1) |
| 4 | SCL | I²C clock (BMI270 @ 0x69, QMC5883L @ 0x0D) |
| 5 | SDA | I²C data |
| 6 | MIC_CLK | PDM microphone clock (MSM261D4030H1CPM) |
| 7 | MIC_DATA | PDM microphone data |
| 15 | BUZZ | Passive buzzer via MMBT3904 |
| 19 / 20 | D- / D+ | Native USB (CDC) |
| 26–32 | – | SPI flash (module internal) |
| 33–37 | – | Octal PSRAM (module internal) |
| 41 | BTN_A | Button A, active low, 10 K pull-up |
| 42 | BTN_B | Button B, active low, 10 K pull-up |

## User pins

| GPIO | Where | ADC | Notes |
|---|---|---|---|
| 9 | Header U1 P1 | ADC1_CH8 | |
| 10 | Header U1 P2 | ADC1_CH9 | |
| 11 | Header U1 P3 | ADC2_CH0 | ADC2: not usable while WiFi is on |
| 3 | Edge A1/B1 | ADC1_CH2 | Strapping (JTAG select), use with care |
| 46 | Edge A2/B2 | – | Strapping (ROM log), input-only at boot |
| 12 | Edge A3/B3 | ADC2_CH1 | |
| 13 | Edge A4/B4 | ADC2_CH2 | |
| 14 | Edge A5/B5 | ADC2_CH3 | |
| 21 | Edge A6/B6 | – | |
| 47 | Edge A7/B7 | – | |
| 48 | Edge A8/B8 | – | |
| 45 | Edge A9/B9 | – | Strapping (VDD_SPI), keep low at boot |
| 44 | Edge A10/B10 | – | RXD0 (UART0) |
| 43 | Edge A11/B11 | – | TXD0 (UART0) |

Edge connector power: +3.3 V (A12/A13, B12/B13), GND, VSYS (A17/A18, B17/B18).
