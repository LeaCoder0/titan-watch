"""creek "dial" watch-face archive: parse, unpack, and RGB565 image codec.

A .bin face is a flat archive:
  0x00  name[16]                (face id, null-padded)
  0x1e  magic  u32 LE = 0x5AA54321
  0x25  count  u16 LE           (number of files)
  0x28  crc32  u32 LE           (zlib/IEEE CRC of the file-table + data region)
  0x2c  file table              (count x 38-byte entries)
          name[30] null-padded, offset u32 LE, size u32 LE
  ...   concatenated file data

Images are files named *_0565.bmp in the creek RGB565 format:
  byte0  type (0x04 = RGB565)
  1..3   packed dims u24 LE = (height<<13)|(width<<2)
  4..    LZ4 block -> width*height*2 bytes of little-endian RGB565
"""
from __future__ import annotations
import json
import os
import struct
import zlib

DIAL_MAGIC = 0x5AA54321
TYPE_RGB565 = 0x04
TYPE_JPEG = 0x07          # 4-byte creek header + embedded JPEG (custom photo dials)
TYPE_ARGB8888 = 0x18
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


# ----------------------------- archive -----------------------------
def parse(path_or_bytes):
    """Return (header_bytes[:0x2c], [(name, data_bytes), ...])."""
    if isinstance(path_or_bytes, (bytes, bytearray)):
        d = bytes(path_or_bytes)
    else:
        with open(path_or_bytes, "rb") as fh:
            d = fh.read()
    if len(d) < 0x2c:
        raise ValueError("file too small to be a dial archive")
    hdr = d[:0x2c]
    n = struct.unpack_from("<H", d, 0x25)[0]          # authoritative file count
    off, ents = 0x2c, []
    for _ in range(n):
        if off + 38 > len(d):
            break
        name = d[off:off + 30].split(b"\0")[0]
        if not name:
            break
        o, s = struct.unpack_from("<II", d, off + 30)
        ents.append((name.decode("latin1"), d[o:o + s]))
        off += 38
    return hdr, ents


def build(hdr, ents):
    """Rebuild an archive from a header template + [(name, data), ...]."""
    n = len(ents)
    table, data, cur = bytearray(), bytearray(), 0x2c + n * 38
    for name, content in ents:
        nm = name.encode("latin1")[:30]
        table += nm + b"\0" * (30 - len(nm)) + struct.pack("<II", cur, len(content))
        data += content
        cur += len(content)
    body = bytes(table) + bytes(data)
    h = bytearray(hdr)
    struct.pack_into("<H", h, 0x25, n)
    struct.pack_into("<I", h, 0x28, zlib.crc32(body) & 0xffffffff)
    return bytes(h) + body


def check(path_or_bytes) -> dict:
    """Validate archive magic + CRC; return a summary dict."""
    if isinstance(path_or_bytes, (bytes, bytearray)):
        d = bytes(path_or_bytes)
    else:
        with open(path_or_bytes, "rb") as fh:
            d = fh.read()
    if len(d) < 0x2c:
        raise ValueError("file too small to be a dial archive")
    magic = struct.unpack_from("<I", d, 0x1e)[0]
    if magic != DIAL_MAGIC:
        raise ValueError(f"not a creek dial archive (magic {magic:#010x})")
    n = struct.unpack_from("<H", d, 0x25)[0]
    stored = struct.unpack_from("<I", d, 0x28)[0]
    calc = zlib.crc32(d[0x2c:]) & 0xffffffff
    return {"size": len(d), "files": n, "crc_ok": stored == calc,
            "crc_stored": stored, "crc_calc": calc,
            "name": d[:16].split(b"\0")[0].decode("latin1")}


# ------------------------- RGB565 image codec -------------------------
def _parse_img_header(data: bytes):
    if len(data) < 4:
        raise ValueError("too short for a creek image header")
    packed = data[1] | (data[2] << 8) | (data[3] << 16)
    return data[0], (packed >> 2) & 0x7FF, (packed >> 13) & 0x7FF   # type, w, h


def _decompress(payload: bytes, raw_len: int) -> bytes:
    import lz4.block
    try:
        return lz4.block.decompress(payload, uncompressed_size=raw_len)
    except lz4.block.LZ4BlockError:
        if len(payload) < raw_len:
            raise
        return payload[:raw_len]   # uncompressed variant


def decode_0565(data: bytes):
    """Decode a creek type-0x04 RGB565 image (bytes) to a PIL RGB Image."""
    from PIL import Image
    type_code, w, h = _parse_img_header(data)
    if type_code != TYPE_RGB565:
        raise ValueError(f"not RGB565 (type 0x{type_code:02x})")
    raw = _decompress(data[4:], w * h * 2)
    out = bytearray(w * h * 3)
    j = 0
    for i in range(0, w * h * 2, 2):
        p = raw[i] | (raw[i + 1] << 8)
        r, g, b = (p >> 11) & 0x1F, (p >> 5) & 0x3F, p & 0x1F
        out[j] = (r << 3) | (r >> 2)
        out[j + 1] = (g << 2) | (g >> 4)
        out[j + 2] = (b << 3) | (b >> 2)
        j += 3
    return Image.frombytes("RGB", (w, h), bytes(out))


def decode_8888(data: bytes):
    """Decode a creek type-0x18 ARGB8888 image (bytes) to a PIL RGBA Image.

    Stored little-endian as R,G,B,A per pixel, LZ4-compressed to w*h*4 bytes.
    """
    from PIL import Image
    type_code, w, h = _parse_img_header(data)
    if type_code != TYPE_ARGB8888:
        raise ValueError(f"not ARGB8888 (type 0x{type_code:02x})")
    raw = _decompress(data[4:], w * h * 4)
    return Image.frombytes("RGBA", (w, h), raw)


def decode_jpeg(data: bytes):
    """Decode a creek type-0x07 image: 4-byte header + embedded JPEG."""
    from PIL import Image
    import io
    return Image.open(io.BytesIO(data[4:])).convert("RGB")


def decode_image(data: bytes):
    """Decode any supported creek image (0x04 RGB565 / 0x07 JPEG / 0x18 ARGB8888)."""
    t = data[0]
    if t == TYPE_RGB565:
        return decode_0565(data)
    if t == TYPE_JPEG:
        return decode_jpeg(data)
    if t == TYPE_ARGB8888:
        return decode_8888(data)
    raise ValueError(f"unsupported creek image type 0x{t:02x}")


def _is_creek_image(data: bytes) -> bool:
    return len(data) >= 4 and data[0] in (TYPE_RGB565, TYPE_JPEG, TYPE_ARGB8888)


def _img_header(w: int, h: int, type_code: int) -> bytes:
    packed = ((h & 0x7FF) << 13) | ((w & 0x7FF) << 2)
    return bytes([type_code, packed & 0xFF, (packed >> 8) & 0xFF, (packed >> 16) & 0xFF])


def encode_0565(im) -> bytes:
    """Encode a PIL RGB image to creek type-0x04 (LZ4 RGB565). Pure-python pixels."""
    import lz4.block
    im = im.convert("RGB")
    w, h = im.size
    src = im.tobytes()                       # RGB, row-major
    raw = bytearray(w * h * 2)
    j = 0
    for i in range(0, len(src), 3):
        r, g, b = src[i], src[i + 1], src[i + 2]
        p = ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | ((b & 0xF8) >> 3)
        raw[j] = p & 0xFF; raw[j + 1] = (p >> 8) & 0xFF; j += 2
    comp = lz4.block.compress(bytes(raw), mode="high_compression", store_size=False)
    return _img_header(w, h, TYPE_RGB565) + comp


def encode_8888(im) -> bytes:
    """Encode a PIL RGBA image to creek type-0x18 (LZ4 ARGB8888, stored R,G,B,A).

    Supports transparency (alpha channel) — unlike RGB565/JPEG.
    """
    import lz4.block
    im = im.convert("RGBA")
    w, h = im.size
    comp = lz4.block.compress(im.tobytes(), mode="high_compression", store_size=False)
    return _img_header(w, h, TYPE_ARGB8888) + comp


def encode_jpeg(im, quality: int = 90) -> bytes:
    """Encode a PIL RGB image to creek type-0x07 (4-byte header + JPEG)."""
    import io
    im = im.convert("RGB"); w, h = im.size
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=quality)
    return _img_header(w, h, TYPE_JPEG) + buf.getvalue()


def pack_image(image_path: str, base_path: str, out_path: str, name: str = None,
               dim: float = 0.0, circle: bool = True) -> dict:
    """Build a face .bin from an image, using base_path for the layout + resources.

    The image is resized (cover-fit) to the resolution the BASE face declares
    (`resolution_ratio`), optionally dimmed and circle-cropped, encoded in the
    base's own background format (RGB565 or JPEG), and written into every bg_*.
    """
    from PIL import Image, ImageEnhance, ImageDraw
    hdr, ents = parse(base_path)
    by = {n: d for n, d in ents}
    if "dial.json" not in by:
        raise ValueError("base has no dial.json")
    dj = json.loads(by["dial.json"])
    res = str(dj.get("resolution_ratio", "466x466")).lower()
    try:
        W, H = (int(x) for x in res.split("x"))
    except Exception:
        W = H = 466
    # cover-fit to the watch resolution
    im = Image.open(image_path).convert("RGB")
    s = max(W / im.width, H / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    lft = (im.width - W) // 2; top = (im.height - H) // 2
    im = im.crop((lft, top, lft + W, top + H))
    if dim > 0:
        im = ImageEnhance.Brightness(im).enhance(max(0.0, 1.0 - dim))
    if circle:
        m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).ellipse([0, 0, W - 1, H - 1], fill=255)
        im = Image.composite(im, Image.new("RGB", (W, H), (0, 0, 0)), m)
    # match the base's background format (first bg_*), default RGB565
    bg0 = next((by[n] for n in by if n.startswith("bg_") and _is_creek_image(by[n])), None)
    use_jpeg = bool(bg0) and bg0[0] == TYPE_JPEG
    enc = encode_jpeg(im) if use_jpeg else encode_0565(im)
    # write name into header + dial.json
    if name:
        nm = name[:16].encode("latin1")
        hdr = bytearray(hdr); hdr[0:16] = nm + b"\0" * (16 - len(nm)); hdr = bytes(hdr)
        dj["name"] = name
    new = []
    for n, d in ents:
        if n.startswith("bg_") and _is_creek_image(d):
            new.append((n, enc))
        elif n == "dial.json":
            new.append((n, json.dumps(dj, separators=(",", ":")).encode()))
        else:
            new.append((n, d))
    with open(out_path, "wb") as f:
        f.write(build(hdr, new))
    info = check(out_path)
    info.update(resolution=f"{W}x{H}", bg_format=("jpeg" if use_jpeg else "rgb565"))
    return info


# ----------------------------- unpack -----------------------------
def unpack(bin_path: str, out_dir: str, decode_images: bool = True) -> dict:
    """Explode a face .bin into a readable directory.

    Layout:
      <out>/dial.json        pretty-printed layout
      <out>/images/*.png     decoded RGB565 backgrounds/previews (+ raw .png assets)
      <out>/raw/*            everything else, verbatim
      <out>/manifest.json    per-file offset/size/kind + validity + dial summary
    """
    summary = check(bin_path)
    hdr, ents = parse(bin_path)
    images = os.path.join(out_dir, "images")
    raw = os.path.join(out_dir, "raw")
    os.makedirs(images, exist_ok=True)
    os.makedirs(raw, exist_ok=True)

    # offsets from the original file table (for the manifest)
    with open(bin_path, "rb") as fh:
        d = fh.read()
    offsets = {}
    off = 0x2c
    while off + 38 <= len(d):
        nm = d[off:off + 30].split(b"\0")[0]
        if not nm or not all(32 <= c < 127 for c in nm):
            break
        o, s = struct.unpack_from("<II", d, off + 30)
        offsets[nm.decode("latin1")] = (o, s)
        off += 38

    used = set()

    def dest(subdir, fname):
        """Return a collision-free relative path under subdir (the archive has
        genuine duplicate-named, different-content entries)."""
        base, ext = os.path.splitext(fname)
        cand, i = fname, 2
        while os.path.join(subdir, cand).lower() in used:
            cand = f"{base}__{i}{ext}"
            i += 1
        rel = os.path.join(subdir, cand)
        used.add(rel.lower())
        return rel

    files, dial_summary = [], None
    for name, data in ents:
        o, s = offsets.get(name, (None, len(data)))
        rec = {"name": name, "offset": o, "size": s,
               "first_byte": f"0x{data[0]:02x}" if data else None}
        if name == "dial.json" and dial_summary is None:
            dj = json.loads(data)
            with open(os.path.join(out_dir, "dial.json"), "w") as f:
                json.dump(dj, f, indent=2, ensure_ascii=False)
            used.add("dial.json")
            rec["kind"], rec["output"] = "dial.json", "dial.json"
            items = dj.get("item", [])
            dial_summary = {
                "name": dj.get("name"), "dial_type": dj.get("dial_type"),
                "resolution": dj.get("resolution_ratio"), "platform": dj.get("platform"),
                "items": len(items),
                "shown": sum(1 for it in items if not it.get("enable_hidden")),
                "widget_types": sorted({it.get("type") for it in items if it.get("type")}),
            }
        elif not data:
            rel = dest("raw", name)
            open(os.path.join(out_dir, rel), "wb").close()
            rec["kind"], rec["output"] = "empty", rel
        elif data[:8] == PNG_MAGIC:                       # a genuine PNG asset
            rel = dest("images", name)
            with open(os.path.join(out_dir, rel), "wb") as f:
                f.write(data)
            rec["kind"], rec["output"] = "png", rel
        elif decode_images and _is_creek_image(data):     # creek RGB565 / ARGB8888
            t, w, h = _parse_img_header(data)
            kind = "rgb565" if t == TYPE_RGB565 else "argb8888"
            try:
                rel = dest("images", os.path.splitext(name)[0] + ".png")
                decode_image(data).save(os.path.join(out_dir, rel))
                rec.update(kind=f"{kind} {w}x{h}", output=rel)
            except Exception as e:
                rel = dest("raw", name)
                with open(os.path.join(out_dir, rel), "wb") as f:
                    f.write(data)
                rec.update(kind=f"{kind} (decode failed)", output=rel, error=str(e))
        else:
            rel = dest("raw", name)
            with open(os.path.join(out_dir, rel), "wb") as f:
                f.write(data)
            rec["kind"], rec["output"] = f"binary (0x{data[0]:02x})", rel
        files.append(rec)

    manifest = {"source": os.path.abspath(bin_path), "archive": summary,
                "dial": dial_summary, "file_count": len(files), "files": files}
    with open(os.path.join(out_dir, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    return manifest
