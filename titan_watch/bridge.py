"""Phone-bridge transport: drive the watch through the patched Titan app via ADB.

The patched app (com.titan.smartworld) holds a stable BLE link to the watch and
runs an injector (com.ido.ble.Inject) that watches a trigger file. We write a
creek frame to that file over adb; the app relays it to the watch; the reply
surfaces in logcat under tag IDO_RX. This needs no dongle and no direct Linux
BLE link — the phone is the (reliable) BLE transport.

Requires: adb on PATH, the patched app installed AND connected to the watch.
"""
from __future__ import annotations
import re
import struct
import subprocess
import time
import zlib
from .protocol import frame as F

PKG = "com.titan.smartworld"
TRIGGER = f"/storage/emulated/0/Android/data/{PKG}/files/titan_cmd"
# custom-face slot the Cap hook reads: the app's external MEDIA dir (no permission
# needed, and stays visible to PC/MTP + file managers, unlike Android/data).
CUSTOM_DIR = f"/storage/emulated/0/Android/media/{PKG}/WatchFace"
CUSTOM_FACE = f"{CUSTOM_DIR}/custom_face.bin"
CUSTOM_NAME = f"{CUSTOM_DIR}/custom_face.name"   # optional target name -> installs as new entry
BACKUP_DIR = f"/storage/emulated/0/Android/media/{PKG}/backups"   # hook auto-archives every applied face here
LAUNCH_ACT = f"{PKG}/fastrack.reflex.ui.splash.SplashComposeActivity"
_RX = re.compile(r"IDO_RX\s*:\s*([0-9a-f]+)")
_INJECTED = re.compile(r"INJECTED (\d+)B")
DIAL_MAGIC = 0x5AA54321


def _adb(*args, capture=True, timeout=20):
    return subprocess.run(["adb", *args], capture_output=capture, text=True, timeout=timeout)


def app_running() -> bool:
    r = _adb("shell", "pidof", PKG)
    return bool(r.stdout.strip())


def ensure_connected(wait: float = 16.0):
    """Make sure the app is running & has an active watch link (poller + writes)."""
    _adb("shell", "am", "start", "-n", LAUNCH_ACT)
    # wait until the injector poller has started (proves a live GATT write happened)
    deadline = time.time() + wait
    while time.time() < deadline:
        r = _adb("logcat", "-d", "-s", "IDO_INJECT:E")
        if "poller started" in r.stdout:
            return True
        time.sleep(1)
    return False


def send_and_read(frame: bytes, resp_seq: int, timeout: float = 8.0) -> bytes | None:
    """Write one frame via the app; return the matching IDO_RX reply bytes."""
    _adb("logcat", "-c")
    _adb("shell", f"echo -n {frame.hex()} > {TRIGGER}")
    prefix = f"c1{resp_seq:02x}"
    deadline = time.time() + timeout
    while time.time() < deadline:
        r = _adb("logcat", "-d", "-s", "IDO_RX:E")
        for m in _RX.finditer(r.stdout):
            h = m.group(1)
            if h.startswith(prefix):
                return bytes.fromhex(h)
        time.sleep(0.4)
    return None


def request(cmd: int, payload: bytes = b"", seq: int = 0x7e, ensure: bool = True) -> dict:
    """Send a creek command through the phone bridge; return the parsed reply."""
    if ensure and not app_running():
        ensure_connected()
    frame = F.build_frame(cmd, payload, seq=seq, crc=False)
    reply = send_and_read(frame, resp_seq=0x80 | seq)
    if reply is None:
        raise RuntimeError("no reply via phone bridge — is the app open and the "
                           "watch connected? (try: adb shell am start -n " + LAUNCH_ACT + ")")
    return F.parse_frame(reply)


CMD_WATCHFACE = 0x0016


def list_faces(seq: int = 0x70) -> dict:
    """List installed watch faces + the current one + storage."""
    reply = request(CMD_WATCHFACE, b"\x08\x00", seq=seq)   # field1=0 -> list
    f = reply["fields"]
    faces = []
    for e in f.get(10, []):
        s = F.parse_protobuf(e)
        faces.append({
            "name": s.get(4, [b""])[0].decode("latin1"),
            "type": s.get(1, [None])[0],      # 2=stock, 6=custom/photo
            "slot": s.get(2, [None])[0],
            "size": s.get(3, [None])[0],
        })
    total = f.get(11, [None])[0]
    used = f.get(12, [None])[0]      # field 12 = USED bytes (sum of face sizes)
    return {
        "faces": faces,
        "current": f.get(14, [b""])[0].decode("latin1"),
        "count": f.get(5, [None])[0],
        "space_total": total,
        "space_used": used,
        "space_free": (total - used) if (total is not None and used is not None) else None,
    }


def delete_face(name: str, seq: int = 0x71) -> bool:
    """DELETE a watch face by filename (0x0016 subcommand field1=2). Destructive."""
    nb = name.encode("latin1")
    payload = b"\x08\x02\x12" + bytes([len(nb)]) + nb   # field1=2 = DELETE
    reply = request(CMD_WATCHFACE, payload, seq=seq)
    return reply["cmd"] == CMD_WATCHFACE   # empty-payload ACK


def check_face(path: str) -> dict:
    """Validate a face .bin is a well-formed creek dial archive before pushing."""
    with open(path, "rb") as fh:
        d = fh.read()
    if len(d) < 0x2c:
        raise ValueError("file too small to be a dial archive")
    magic = struct.unpack_from("<I", d, 0x1e)[0]
    if magic != DIAL_MAGIC:
        raise ValueError(f"not a creek dial archive (magic {magic:#010x}, "
                         f"expected {DIAL_MAGIC:#010x})")
    n = struct.unpack_from("<H", d, 0x25)[0]
    crc_stored = struct.unpack_from("<I", d, 0x28)[0]
    crc_calc = zlib.crc32(d[0x2c:]) & 0xffffffff
    return {"size": len(d), "files": n, "crc_ok": crc_stored == crc_calc,
            "crc_stored": crc_stored, "crc_calc": crc_calc}


def stage_face(path: str, name: str = None) -> dict:
    """Validate + push a face .bin to the app's custom-face slot; ensure the app is live.

    The Cap hook overwrites the bytes of whatever face the app next uploads with
    this file, so re-applying any face in-app sends *this* face to the watch.

    If `name` is given, also stage a custom_face.name so the face installs on the
    watch under that name (a NEW entry) instead of overwriting the applied slot.
    Without `name`, any prior custom_face.name is removed (overwrite behaviour).
    """
    info = check_face(path)
    _adb("shell", "mkdir", "-p", CUSTOM_DIR)
    r = _adb("push", path, CUSTOM_FACE)
    if r.returncode != 0:
        raise RuntimeError("adb push failed: " + (r.stderr or "").strip())
    if name:
        nm = name if name.endswith(".bin") else name + ".bin"
        _adb("shell", f"printf %s {nm} > {CUSTOM_NAME}")
    else:
        _adb("shell", "rm", "-f", CUSTOM_NAME)
    if not app_running():
        ensure_connected()
    return info


def wait_for_injection(timeout: float = 180.0, poll: float = 1.0) -> int | None:
    """Clear the hook log then wait for the app to read+inject our face.

    Returns the injected byte count once the hook fires (user taps Apply in-app),
    or None on timeout.
    """
    _adb("logcat", "-c")
    deadline = time.time() + timeout
    while time.time() < deadline:
        r = _adb("logcat", "-d", "-s", "IDO_CAP:E")
        m = _INJECTED.search(r.stdout)
        if m:
            return int(m.group(1))
        time.sleep(poll)
    return None


def unstage_face() -> bool:
    """Remove the staged custom_face.bin (+ name) so normal faces upload as usual again."""
    _adb("shell", "rm", "-f", CUSTOM_FACE, CUSTOM_NAME)
    r = _adb("shell", "ls", CUSTOM_FACE)
    return "No such file" in (r.stdout + r.stderr)


def list_backups() -> list:
    """List face .bin files the hook has auto-archived on the device."""
    r = _adb("shell", f"ls -la {BACKUP_DIR}/*.bin 2>/dev/null")
    out = []
    for ln in r.stdout.splitlines():
        parts = ln.split()
        if len(parts) >= 8 and parts[-1].endswith(".bin"):
            out.append((parts[-1].rsplit("/", 1)[-1], int(parts[4])))
    return out


def pull_backups(dest: str) -> list:
    """Pull all auto-archived backups into dest/; return [(name, size), ...]."""
    import os
    os.makedirs(dest, exist_ok=True)
    pulled = []
    for name, size in list_backups():
        r = _adb("pull", f"{BACKUP_DIR}/{name}", os.path.join(dest, name))
        if r.returncode == 0:
            pulled.append((name, size))
    return pulled


def read_battery(seq: int = 0x7e) -> dict:
    reply = request(F.CMD_DEVICE_INFO, b"", seq=seq)
    if reply["cmd"] != F.CMD_DEVICE_INFO:
        raise RuntimeError(f"unexpected reply cmd {reply['cmd_hex']}")
    fields = reply["fields"]
    return {
        "battery_pct": fields.get(21, [None])[0],
        "charge_status": fields.get(22, [None])[0],
        "chip": (fields.get(18, [b""])[0] or b"").decode("latin1") or None,
    }
