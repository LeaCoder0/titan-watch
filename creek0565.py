#!/usr/bin/env python3
"""
creek0565 - codec for the Titan / Fastrack "creek" (Actions-Semi ats3085c)
smartwatch compressed RGB565 image format (files named *_0565.bmp).

Reverse-engineered from real watch-face files and the behaviour of the vendor app.

FILE FORMAT
-----------
Offset 0 : 1 byte   format/type code. 0x04 == RGB565.
Offset 1 : 3 bytes  24-bit little-endian packed dimensions:
                        packed = (height << 13) | (width << 2)
                        width  = (packed >> 2)  & 0x7FF   (11 bits)
                        height = (packed >> 13) & 0x7FF   (11 bits)
Offset 4 : N bytes  LZ4 *block* stream (no frame magic, no stored-size
                    prefix) that decompresses to width*height*2 bytes of
                    little-endian RGB565 pixels, row-major (top->bottom,
                    left->right).

Sample proof: bg_0_0565.bmp -> "04 48 47 3a ..."; 0x3a4748 = (466<<13)|(466<<2)
=> 466x466. data[4:] LZ4-decodes to exactly 434312 = 466*466*2 bytes.

NOTE on the type byte: the format also has an uncompressed RGB565 variant and
other pixel formats (0008 indexed, 888, 8888). All observed *_0565 captures use type 0x04 + LZ4.
"""

import struct
import lz4.block
import numpy as np
from PIL import Image

TYPE_RGB565 = 0x04
DEFAULT_SIZE = (466, 466)


def _parse_header(data: bytes):
    if len(data) < 4:
        raise ValueError("file too short for creek0565 header")
    type_code = data[0]
    packed = data[1] | (data[2] << 8) | (data[3] << 16)
    width = (packed >> 2) & 0x7FF
    height = (packed >> 13) & 0x7FF
    return type_code, width, height


def decode_0565(path) -> Image.Image:
    """Decode a *_0565.bmp file (path or bytes) to a PIL RGB Image."""
    if isinstance(path, (bytes, bytearray)):
        data = bytes(path)
    else:
        with open(path, "rb") as f:
            data = f.read()

    type_code, width, height = _parse_header(data)
    if type_code != TYPE_RGB565:
        raise ValueError(f"unsupported type code 0x{type_code:02x} (expected 0x04 RGB565)")

    raw_len = width * height * 2
    payload = data[4:]
    try:
        raw = lz4.block.decompress(payload, uncompressed_size=raw_len)
    except lz4.block.LZ4BlockError:
        # fall back to uncompressed RGB565 variant
        if len(payload) >= raw_len:
            raw = payload[:raw_len]
        else:
            raise

    px = np.frombuffer(raw, dtype="<u2").astype(np.uint32)
    r = ((px >> 11) & 0x1F) << 3
    g = ((px >> 5) & 0x3F) << 2
    b = (px & 0x1F) << 3
    # replicate high bits into the low bits for a full 0..255 range
    r |= r >> 5
    g |= g >> 6
    b |= b >> 5
    rgb = np.stack([r, g, b], axis=-1).astype(np.uint8).reshape(height, width, 3)
    return Image.fromarray(rgb, "RGB")


def _encode_header(width: int, height: int, type_code: int = TYPE_RGB565) -> bytes:
    packed = ((height & 0x7FF) << 13) | ((width & 0x7FF) << 2)
    return bytes([type_code & 0xFF,
                  packed & 0xFF,
                  (packed >> 8) & 0xFF,
                  (packed >> 16) & 0xFF])


def encode_0565(img_or_path, size=DEFAULT_SIZE, compress: bool = True) -> bytes:
    """Encode an image (PIL.Image or path) into the creek RGB565 format.

    Resizes to `size` (default 466x466). Returns the complete file bytes:
    4-byte header + LZ4 block of little-endian RGB565.
    Set compress=False for the raw (uncompressed) RGB565 variant.
    """
    if isinstance(img_or_path, Image.Image):
        im = img_or_path
    else:
        im = Image.open(img_or_path)

    im = im.convert("RGB")
    if size is not None and im.size != tuple(size):
        im = im.resize(tuple(size), Image.LANCZOS)
    width, height = im.size

    arr = np.asarray(im, dtype=np.uint32)          # (H, W, 3)
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    p = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | ((b & 0xF8) >> 3)
    raw = p.astype("<u2").tobytes()

    header = _encode_header(width, height)
    if compress:
        # raw LZ4 block, no stored-size prefix (watch derives size from header)
        payload = lz4.block.compress(raw, mode="high_compression",
                                     store_size=False)
    else:
        payload = raw
    return header + payload


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 3 and sys.argv[1] == "decode":
        decode_0565(sys.argv[2]).save(sys.argv[3])
        print("wrote", sys.argv[3])
    elif len(sys.argv) >= 3 and sys.argv[1] == "encode":
        out = encode_0565(sys.argv[2])
        with open(sys.argv[3], "wb") as f:
            f.write(out)
        print("wrote", sys.argv[3], len(out), "bytes")
    else:
        print("usage: creek0565.py [decode <in.bmp> <out.png> | encode <in.png> <out.bmp>]")
