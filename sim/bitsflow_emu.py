"""BitsFlow ESP32-S3 emulator harness built on espressif/esp-emulator (esp-emu).

Boots the real compiled BitsFlow MicroBlocks firmware (dist/vm_bitsflow_sim_all.bin),
attaches virtual I2C models for BMI270 (0x69) and QMC5883L (0x0D), and provides a
MicroBlocks serial RPC client over --uart-tcp.
"""

from __future__ import annotations

import math
import os
import shutil
import socket
import struct
import subprocess
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FIRMWARE = ROOT / "dist" / "vm_bitsflow_sim_all.bin"
DEFAULT_ELF = ROOT / "smallvm" / ".pio" / "build" / "bitsflow-sim" / "firmware.elf"

# MicroBlocks primitive set indices (smallvm/vm/interp.h)
PRIM_SET = {
    "vars": 0,
    "data": 1,
    "misc": 2,
    "io": 3,
    "sensors": 4,
    "serial": 5,
    "display": 6,
    "file": 7,
    "net": 8,
    "ble": 9,
    "radio": 10,
    "tft": 11,
}

# MicroBlocks serial protocol message IDs
MSG_DELETE_CHUNK = 2
MSG_START_CHUNK = 3
MSG_STOP_ALL = 6
MSG_GET_VERSION = 12
MSG_DELETE_ALL_CODE = 14
MSG_TASK_STARTED = 16
MSG_TASK_DONE = 17
MSG_TASK_RETURNED_VALUE = 18
MSG_TASK_ERROR = 19
MSG_OUTPUT_VALUE = 20
MSG_VERSION = 22
MSG_PING = 26
MSG_CHUNK_CODE_16 = 32


def find_esp_emu() -> str:
    for candidate in (
        os.environ.get("ESP_EMU"),
        shutil.which("esp-emu"),
        str(Path.home() / ".local" / "bin" / "esp-emu"),
        str(Path.home() / ".esp-emu" / "bin" / "esp-emu"),
    ):
        if candidate and Path(candidate).is_file():
            return candidate
    raise FileNotFoundError(
        "esp-emu not found. Install via: "
        "curl -fsSL https://raw.githubusercontent.com/espressif/esp-emulator/main/install.sh | sh"
    )


def _i16_le_regs(base_reg: int, values: list[int]) -> list[str]:
    regs: list[str] = []
    for i, val in enumerate(values):
        raw = struct.pack("<h", max(-32768, min(32767, int(val))))
        regs.append(f"reg=0x{base_reg + 2 * i:02x}=0x{raw[0]:02x}")
        regs.append(f"reg=0x{base_reg + 2 * i + 1:02x}=0x{raw[1]:02x}")
    return regs


def build_qmc5883l_i2c_arg(mag_x: int = 1024, mag_y: int = 0, mag_z: int = 512) -> str:
    """Return an esp-emu --i2c-dev spec for the QMC5883L magnetometer at 0x0D."""
    parts = [
        "0:0x0d",
        "reg=0x0d=0xff",  # Chip ID = 0xFF
        "reg=0x06=0x01",  # Status: DRDY=1
    ]
    parts.extend(_i16_le_regs(0x00, [mag_x, mag_y, mag_z]))
    return ",".join(parts)


def build_bmi270_i2c_arg(
    raw_ax: int = 0,
    raw_ay: int = 0,
    raw_az: int = 16384,
    temp_c: float = 25.0,
) -> str:
    """Return an esp-emu --i2c-dev spec for the BMI270 IMU at 0x69.

    Note: In +/-2g range, 1g = 16384 LSB.
    Temperature formula in sensorPrims.cpp: (rawTemp >> 9) + 23.
    """
    raw_temp = int((temp_c - 23.0) * 512)
    parts = [
        "0:0x69",
        "reg=0x00=0x24",  # Chip ID = 0x24
        "reg=0x21=0x01",  # INTERNAL_STATUS = init_ok (0x01)
    ]
    parts.extend(_i16_le_regs(0x0C, [raw_ax, raw_ay, raw_az]))
    parts.extend(_i16_le_regs(0x22, [raw_temp]))
    return ",".join(parts)


def encode_short_msg(cmd: int, chunk_id: int = 0) -> bytes:
    return bytes([0xFA, cmd & 0xFF, chunk_id & 0xFF])


def encode_long_msg(cmd: int, chunk_id: int, body: bytes) -> bytes:
    # MicroBlocks long messages (0xFB) end with a 0xFE terminator byte included in length.
    n = len(body) + 1
    return bytes([0xFB, cmd & 0xFF, chunk_id & 0xFF, n & 0xFF, (n >> 8) & 0xFF]) + body + b"\xfe"


def _make_string_obj(s: str) -> bytes:
    raw = s.encode("utf-8") + b"\x00"
    pad = (4 - (len(raw) % 4)) % 4
    padded = raw + (b"\x00" * pad)
    word_count = len(padded) // 4
    header = (word_count << 4) | 4  # StringType = 4
    return struct.pack("<I", header) + padded


def _encode_prim_call_chunk(
    prim_set: str,
    prim_name: str,
    args: list[Any] | None = None,
    is_reporter: bool = True,
) -> tuple[int, bytes]:
    """Assemble a MicroBlocks 16-bit bytecode chunk that calls one primitive and returns."""
    args = args or []
    set_idx = PRIM_SET[prim_set]

    # Build instructions (list of uint16) and string literals (placed after code).
    code: list[int] = []
    # Track (instruction_index_of_pushLiteral, string_value)
    str_fixups: list[tuple[int, str]] = []

    for a in args:
        if isinstance(a, bool):
            # pushImmediate (op 2): falseObj=0, trueObj=4
            imm = 4 if a else 0
            code.append((imm << 8) | 2)
        elif isinstance(a, int):
            if -64 <= a <= 63:
                imm = ((a << 1) | 1) & 0xFF
                code.append((imm << 8) | 2)
            else:
                # pushLargeInteger (op 3): arg is low 8 bits? No, 2 words:
                # Let's encode as pushHugeInteger (op 4): 2 extra 16-bit words (signed 31-bit int obj)
                obj_val = ((a << 1) | 1) & 0xFFFFFFFF
                code.append(4)  # op 4: pushHugeInteger_op
                code.append(obj_val & 0xFFFF)
                code.append((obj_val >> 16) & 0xFFFF)
        elif isinstance(a, str):
            # pushLiteral (op 5): arg is offset in 16-bit half-words from ip after op
            str_fixups.append((len(code), a))
            code.append(5)  # placeholder, arg filled after code size is known
        else:
            raise TypeError(f"Unsupported arg type: {type(a)}")

    # Primitive call instruction:
    # word 0: (argCount << 8) | (37 if reporter else 36)
    # word 1: (set_idx << 10) | halfword_offset_from_word1_to_prim_name_obj
    op = 37 if is_reporter else 36
    code.append(((len(args) & 0xFF) << 8) | op)
    prim_word1_idx = len(code)
    code.append(0)  # placeholder

    if is_reporter:
        code.append(35)  # returnResult_op
    else:
        code.append(0)  # halt_op

    # Align literal pool to 4-byte (2-halfword) boundary
    if len(code) % 2 != 0:
        code.append(21)  # noop_op

    lit_start_hw = len(code)
    literals = bytearray()

    # Add prim name string object first
    prim_obj_hw = lit_start_hw + (len(literals) // 2)
    literals.extend(_make_string_obj(prim_name))
    prim_offset = prim_obj_hw - prim_word1_idx
    code[prim_word1_idx] = ((set_idx & 0x3F) << 10) | (prim_offset & 0x3FF)

    # Add string argument objects and patch pushLiteral instructions
    for idx, s in str_fixups:
        obj_hw = lit_start_hw + (len(literals) // 2)
        literals.extend(_make_string_obj(s))
        # In interp.c: pushLiteral_op uses ip + arg (where ip already advanced past instruction)
        offset = obj_hw - (idx + 1)
        code[idx] = ((offset & 0xFF) << 8) | 5

    chunk_type = 2 if is_reporter else 1  # reporter=2, command=1
    payload = bytes([chunk_type]) + b"".join(struct.pack("<H", w) for w in code) + bytes(literals)
    return chunk_type, payload


def decode_mb_value(body: bytes) -> Any:
    """Decode a MicroBlocks serialized value from taskReturnedValueMsg / outputValueMsg."""
    if not body:
        return None
    dtype = body[0]
    if dtype == 1 and len(body) >= 5:  # IntegerType
        return struct.unpack("<i", body[1:5])[0]
    if dtype == 2:  # StringType
        return body[1:].decode("utf-8", errors="replace")
    if dtype == 3 and len(body) >= 2:  # BooleanType
        return body[1] != 0
    return body


class BitsFlowEmulator:
    """Manages an esp-emu process running BitsFlow firmware + MicroBlocks TCP RPC."""

    def __init__(
        self,
        firmware: Path = DEFAULT_FIRMWARE,
        elf: Path | None = DEFAULT_ELF,
        uart_port: int = 15555,
        control_port: int = 15556,
        mag: tuple[int, int, int] = (1024, 0, 512),
        accel: tuple[int, int, int] = (0, 0, 16384),
        temp_c: float = 25.0,
        cosim_log: Path | None = None,
        timeout: str | None = None,
    ):
        self.firmware = Path(firmware)
        self.elf = Path(elf) if elf and Path(elf).is_file() else None
        self.uart_port = uart_port
        self.control_port = control_port
        self.mag = mag
        self.accel = accel
        self.temp_c = temp_c
        self.cosim_log = cosim_log
        self.timeout = timeout
        self.proc: subprocess.Popen | None = None
        self.sock: socket.socket | None = None
        self._rx_buf = bytearray()
        self._next_chunk = 10

    def build_cmd(self) -> list[str]:
        cmd = [
            find_esp_emu(),
            "--chip", "esp32s3",
            "--psram-size", "8M",
            "--firmware", str(self.firmware),
            "--uart-tcp", f"127.0.0.1:{self.uart_port}",
            "--control-tcp", f"127.0.0.1:{self.control_port}",
            "--i2c-dev", build_qmc5883l_i2c_arg(*self.mag),
            "--i2c-dev", build_bmi270_i2c_arg(*self.accel, temp_c=self.temp_c),
        ]
        if self.elf:
            cmd.extend(["--elf", str(self.elf)])
        if self.cosim_log:
            cmd.extend(["--cosim-log", str(self.cosim_log)])
        if self.timeout:
            cmd.extend(["--timeout", self.timeout])
        return cmd

    def start(self, boot_timeout: float = 10.0) -> str:
        self.proc = subprocess.Popen(
            self.build_cmd(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        # Wait for UART TCP socket to accept connections
        deadline = time.time() + boot_timeout
        while time.time() < deadline:
            if self.proc.poll() is not None:
                err = self.proc.stderr.read().decode(errors="replace")
                raise RuntimeError(f"esp-emu exited early ({self.proc.returncode}):\n{err}")
            try:
                self.sock = socket.create_connection(("127.0.0.1", self.uart_port), timeout=0.5)
                self.sock.settimeout(0.2)
                break
            except OSError:
                time.sleep(0.1)
        if self.sock is None:
            self.stop()
            raise TimeoutError("Timed out waiting for esp-emu UART TCP port")

        # Poll getVersion until MicroBlocks VM responds
        while time.time() < deadline:
            self.sock.sendall(encode_short_msg(MSG_GET_VERSION, 0))
            msg = self._read_msg(timeout=0.4)
            while msg is not None:
                if msg[0] == MSG_VERSION:
                    return decode_mb_value(msg[2])
                msg = self._read_msg(timeout=0.05)
        self.stop()
        raise TimeoutError("Timed out waiting for MicroBlocks VM version reply")

    def stop(self) -> None:
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
            self.sock = None
        if self.proc:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
            self.proc = None

    def __enter__(self) -> "BitsFlowEmulator":
        self.start()
        return self

    def __exit__(self, *exc) -> None:
        self.stop()

    def control(self, command: str) -> str:
        with socket.create_connection(("127.0.0.1", self.control_port), timeout=2.0) as cs:
            cs.sendall((command.strip() + "\n").encode("utf-8"))
            return cs.recv(4096).decode("utf-8", errors="replace").strip()

    def _read_msg(self, timeout: float = 2.0) -> tuple[int, int, bytes] | None:
        assert self.sock is not None
        deadline = time.time() + timeout
        while time.time() < deadline:
            # Parse from buffer first
            while self._rx_buf and self._rx_buf[0] not in (0xFA, 0xFB):
                del self._rx_buf[0]
            if len(self._rx_buf) >= 3 and self._rx_buf[0] == 0xFA:
                cmd, cid = self._rx_buf[1], self._rx_buf[2]
                del self._rx_buf[:3]
                return (cmd, cid, b"")
            if len(self._rx_buf) >= 5 and self._rx_buf[0] == 0xFB:
                cmd, cid = self._rx_buf[1], self._rx_buf[2]
                length = self._rx_buf[3] | (self._rx_buf[4] << 8)
                if len(self._rx_buf) >= 5 + length:
                    body = bytes(self._rx_buf[5 : 5 + length])
                    del self._rx_buf[: 5 + length]
                    return (cmd, cid, body)
            try:
                data = self.sock.recv(4096)
                if data:
                    self._rx_buf.extend(data)
            except socket.timeout:
                pass
        return None

    def get_version(self) -> str:
        assert self.sock is not None
        self.sock.sendall(encode_short_msg(MSG_GET_VERSION, 0))
        deadline = time.time() + 3.0
        while time.time() < deadline:
            msg = self._read_msg(timeout=0.5)
            if msg and msg[0] == MSG_VERSION:
                return decode_mb_value(msg[2])
        raise TimeoutError("No version reply")

    def call_op(self, opcode: int, timeout: float = 3.0) -> Any:
        """Execute a zero-argument reporter VM opcode (e.g. 92=buttonA, 93=buttonB)."""
        assert self.sock is not None
        cid = self._next_chunk
        self._next_chunk = 10 + ((self._next_chunk - 9) % 200)
        payload = bytes([2]) + struct.pack("<HH", opcode & 0xFF, 35)  # op, returnResult_op
        self.sock.sendall(encode_long_msg(MSG_CHUNK_CODE_16, cid, payload))
        self.sock.sendall(encode_short_msg(MSG_START_CHUNK, cid))

        deadline = time.time() + timeout
        while time.time() < deadline:
            msg = self._read_msg(timeout=0.5)
            if msg is None:
                continue
            cmd, rcid, body = msg
            if rcid != cid:
                continue
            if cmd == MSG_TASK_RETURNED_VALUE:
                return decode_mb_value(body)
            if cmd == MSG_TASK_ERROR:
                err_code = body[0] if body else -1
                raise RuntimeError(f"MicroBlocks VM error {err_code} calling op {opcode}")
        raise TimeoutError(f"Timed out calling op {opcode}")

    def button_a(self) -> bool:
        return bool(self.call_op(92))

    def button_b(self) -> bool:
        return bool(self.call_op(93))

    def call_prim(
        self,
        prim_set: str,
        prim_name: str,
        args: list[Any] | None = None,
        is_reporter: bool = True,
        timeout: float = 3.0,
    ) -> Any:
        assert self.sock is not None
        cid = self._next_chunk
        self._next_chunk = 10 + ((self._next_chunk - 9) % 200)

        _, payload = _encode_prim_call_chunk(prim_set, prim_name, args, is_reporter=is_reporter)
        self.sock.sendall(encode_long_msg(MSG_CHUNK_CODE_16, cid, payload))
        self.sock.sendall(encode_short_msg(MSG_START_CHUNK, cid))

        deadline = time.time() + timeout
        while time.time() < deadline:
            msg = self._read_msg(timeout=0.5)
            if msg is None:
                continue
            cmd, rcid, body = msg
            if rcid != cid:
                continue
            if cmd == MSG_TASK_RETURNED_VALUE:
                return decode_mb_value(body)
            if cmd == MSG_TASK_DONE and not is_reporter:
                return None
            if cmd == MSG_TASK_ERROR:
                err_code = body[0] if body else -1
                raise RuntimeError(
                    f"MicroBlocks VM error {err_code} calling [{prim_set}:{prim_name}]({args})"
                )
        raise TimeoutError(f"Timed out calling [{prim_set}:{prim_name}]({args})")


def compass_heading_from_mag(x: int, y: int) -> int:
    b = math.atan2(float(x), float(y)) * 180.0 / math.pi
    if b < 0:
        b += 360.0
    return int(b)
