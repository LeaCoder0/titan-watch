"""Titan / iDO "creek" BLE frame codec.

Frame (verified against 1284 captured frames):
    off size field
    0   1    magic 0xC1
    1   1    seq          (RX seq = 0x80 | TX seq)
    2   1    direction    0x01 = host->watch (TX), 0x00 = watch->host (RX)
    3   1    version      always 0x01
    4   2    command id   BIG-ENDIAN u16
    6   2    length       LITTLE-ENDIAN u16 = 11 + payload_len (excludes CRC)
    8   3    reserved     00 00 00
    11  N    payload      protobuf wire-format
    -2  2    CRC16/CCITT-FALSE, little-endian, over frame[:-2]

TX payload-bearing frames omit the CRC (watch does not check inbound CRC);
we always append CRC=0x0000 for uniformity, which the watch accepts.
"""
from __future__ import annotations
import struct

MAGIC = 0xC1
DIR_TX = 0x01
DIR_RX = 0x00
HEADER_LEN = 11

# Known wire command ids (creek protocol).
CMD_DEVICE_INFO = 0x0001   # carries battery + charge status (field 11)


def crc16_ccitt_false(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if (crc & 0x8000) else (crc << 1) & 0xFFFF
    return crc


def build_frame(cmd: int, payload: bytes = b"", seq: int = 0, crc: bool = True) -> bytes:
    """Build a host->watch frame. crc=False appends 0x0000 (watch ignores it)."""
    length = HEADER_LEN + len(payload)
    hdr = struct.pack(">BBBBH", MAGIC, seq & 0xFF, DIR_TX, 0x01, cmd)   # note: cmd big-endian
    hdr += struct.pack("<H", length)          # length little-endian
    hdr += b"\x00\x00\x00"                     # reserved
    body = hdr + payload
    trailer = struct.pack("<H", crc16_ccitt_false(body) if crc else 0x0000)
    return body + trailer


def parse_frame(data: bytes) -> dict:
    """Parse a frame (bytes or hex str). Returns fields + protobuf-decoded payload."""
    if isinstance(data, str):
        data = bytes.fromhex(data)
    if len(data) < HEADER_LEN + 2 or data[0] != MAGIC:
        raise ValueError(f"not a C1 frame: {data[:2].hex()}")
    seq = data[1]
    direction = data[2]
    cmd = struct.unpack(">H", data[4:6])[0]
    length = struct.unpack("<H", data[6:8])[0]
    total = len(data)
    has_crc = (length == total - 2)
    payload = data[HEADER_LEN:length] if has_crc else data[HEADER_LEN:]
    crc_ok = None
    if has_crc:
        stored = struct.unpack("<H", data[-2:])[0]
        crc_ok = (crc16_ccitt_false(data[:-2]) == stored)
    return {
        "seq": seq,
        "dir": "TX" if direction == DIR_TX else "RX",
        "cmd": cmd,
        "cmd_hex": f"0x{cmd:04x}",
        "length": length,
        "total": total,
        "has_crc": has_crc,
        "crc_ok": crc_ok,
        "req_seq": seq & 0x7F if direction == DIR_RX else seq,
        "payload": payload,
        "fields": parse_protobuf(payload),
    }


def parse_protobuf(buf: bytes) -> dict:
    """Minimal protobuf wire-format decoder: {field_no: value(s)}."""
    out: dict = {}
    i = 0
    while i < len(buf):
        tag, i = _varint(buf, i)
        if tag is None:
            break
        field_no, wtype = tag >> 3, tag & 0x7
        if wtype == 0:      # varint
            val, i = _varint(buf, i)
        elif wtype == 2:    # length-delimited (bytes/string/nested)
            ln, i = _varint(buf, i)
            if ln is None or i + ln > len(buf):
                break
            val = buf[i:i+ln]
            i += ln
        elif wtype == 5:    # 32-bit
            val = struct.unpack("<I", buf[i:i+4])[0]; i += 4
        elif wtype == 1:    # 64-bit
            val = struct.unpack("<Q", buf[i:i+8])[0]; i += 8
        else:
            break
        out.setdefault(field_no, []).append(val)
    return out


def _varint(buf: bytes, i: int):
    shift = 0
    result = 0
    while i < len(buf):
        b = buf[i]; i += 1
        result |= (b & 0x7F) << shift
        if not (b & 0x80):
            return result, i
        shift += 7
    return None, i


def decode_battery(rx_frame: bytes) -> dict:
    """From a device-info (0x0001) response, extract battery % + charge status.

    deviceinfo.proto: field 11 = batt_info {1 voltage mV, 2 status, 3 batt_level %};
    field 21 is device_color, not battery.
    """
    p = parse_frame(rx_frame)
    if p["cmd"] != CMD_DEVICE_INFO:
        raise ValueError(f"not a device-info response: {p['cmd_hex']}")
    return battery_from_fields(p["fields"])


def battery_from_fields(f: dict) -> dict:
    """Battery fields of a parsed device-info payload (see decode_battery)."""
    batt = parse_protobuf(f.get(11, [b""])[0] or b"")
    return {
        "battery_pct": batt.get(3, [None])[0],
        "charge_status": batt.get(2, [0])[0],    # Batt_status: 0 normal, 1 charging, 2 full, 3 low
        "millivolts": batt.get(1, [None])[0],
        "chip": (f.get(18, [b""])[0] or b"").decode("latin1") or None,
    }
