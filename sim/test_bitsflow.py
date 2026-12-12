#!/usr/bin/env python3
"""End-to-end automated tests for BitsFlow MicroBlocks firmware running in esp-emu."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bitsflow_emu import BitsFlowEmulator


def test_suite() -> None:
    print("=== BitsFlow Emulator Test Suite (esp-emu ESP32-S3) ===")

    # Run 1: Board flat (+1g Z), 25C, QMC5883L pointing East (x=1024, y=0, z=512 -> 90 deg)
    with BitsFlowEmulator(
        uart_port=15565,
        control_port=15566,
        mag=(1024, 0, 512),
        accel=(0, 0, 16384),
        temp_c=25.0,
    ) as emu:
        # 1. Version & board identity
        ver = emu.get_version()
        print(f"[PASS] Board version : {ver!r}")
        assert "BitsFlow" in ver, f"Expected BitsFlow in {ver!r}"

        # 2. Control channel
        pong = emu.control("ping")
        print(f"[PASS] Control TCP   : {pong!r}")
        assert pong == "ok"

        # 3. QMC5883L Compass & Magnetometer (I2C 0x0D)
        mx = emu.call_prim("sensors", "magX")
        my = emu.call_prim("sensors", "magY")
        mz = emu.call_prim("sensors", "magZ")
        mfield = emu.call_prim("sensors", "magneticField")
        heading = emu.call_prim("sensors", "compassHeading")
        print(f"[PASS] QMC5883L mag  : x={mx}, y={my}, z={mz}, field={mfield}, heading={heading} deg")
        assert (mx, my, mz) == (1024, 0, 512), f"Unexpected mag: {(mx, my, mz)}"
        assert mfield == 1024 + 0 + 512, f"Unexpected field: {mfield}"
        assert heading == 90, f"Expected 90 deg East, got {heading}"

        # 4. BMI270 Accelerometer & Temperature (I2C 0x69)
        tx = emu.call_prim("sensors", "tiltX")
        ty = emu.call_prim("sensors", "tiltY")
        tz = emu.call_prim("sensors", "tiltZ")
        temp = emu.call_prim("sensors", "temperature")
        print(f"[PASS] BMI270 IMU    : tilt=({tx}, {ty}, {tz}), temp={temp} C")
        assert tx == 0 and ty == 0 and tz == 100, f"Expected (0, 0, 100), got {(tx, ty, tz)}"
        assert temp == 25, f"Expected 25 C, got {temp}"

        # 5. Buttons A/B & Light Level
        btn_a = emu.button_a()
        btn_b = emu.button_b()
        light = emu.call_prim("display", "lightLevel")
        print(f"[PASS] IO / Light    : buttonA={btn_a}, buttonB={btn_b}, lightLevel={light}")
        assert isinstance(btn_a, bool) and isinstance(btn_b, bool)
        assert isinstance(light, int) and 0 <= light <= 1000

        # 6. 5x5 WS2812 Display (RMT on GPIO 1)
        emu.call_prim("display", "mbPlot", [1, 1], is_reporter=False)
        emu.call_prim("display", "mbDisplayOff", [], is_reporter=False)
        print("[PASS] 5x5 Display   : mbPlot(1,1) & mbDisplayOff OK")

        # 7. Micro:bit-style Radio over ESP-NOW
        dev_id = emu.call_prim("radio", "deviceID")
        emu.call_prim("radio", "setGroup", [42], is_reporter=False)
        emu.call_prim("radio", "setChannel", [7], is_reporter=False)
        emu.call_prim("radio", "setPower", [6], is_reporter=False)
        emu.call_prim("radio", "sendInteger", [1234], is_reporter=False)
        emu.call_prim("radio", "sendString", ["hello"], is_reporter=False)
        emu.call_prim("radio", "sendPair", ["temp", 25], is_reporter=False)
        got_msg = emu.call_prim("radio", "messageReceived")
        print(f"[PASS] ESP-NOW Radio : deviceID={dev_id!r}, sendInt/Str/Pair OK, rx={got_msg}")
        assert isinstance(dev_id, str) and len(dev_id) == 8
        assert got_msg is False

    # Run 2: Verify compass heading updates when magnetometer vector rotates (South = 180 deg)
    with BitsFlowEmulator(
        uart_port=15567,
        control_port=15568,
        mag=(0, -1024, 0),
        accel=(0, 16384, 0),  # raw_ay=+1g -> BitsFlow tiltX=+100
        temp_c=31.0,
    ) as emu:
        heading = emu.call_prim("sensors", "compassHeading")
        tx = emu.call_prim("sensors", "tiltX")
        temp = emu.call_prim("sensors", "temperature")
        print(f"[PASS] Rotated check : heading={heading} deg, tiltX={tx}, temp={temp} C")
        assert heading == 180, f"Expected 180 deg South, got {heading}"
        assert tx == 100, f"Expected tiltX=100, got {tx}"
        assert temp == 31, f"Expected 31 C, got {temp}"

    print("\nALL BITSFLOW EMULATOR TESTS PASSED!")


if __name__ == "__main__":
    test_suite()
