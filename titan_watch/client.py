"""Live BLE client for Titan/iDO ("creek") watches — connect + read battery."""
from __future__ import annotations
import asyncio
from bleak import BleakClient, BleakScanner
from .protocol import frame as F

# Verified for Titan S4001 ("creek") hardware via live sniffing:
SVC = "00000ff0-0000-1000-8000-00805f9b34fb"
CH_WRITE = "00000001-0000-1000-8000-00805f9b34fb"   # host -> watch
CH_NOTIFY = "00000002-0000-1000-8000-00805f9b34fb"  # watch -> host


async def find(address_or_name: str | None, timeout: float = 12.0, adapter: str | None = None):
    """Locate the watch by MAC or name (None: any device advertising the watch service).
    Returns a BLEDevice or None.
    adapter: BlueZ device like 'hci1' (the spoofed CSR dongle)."""
    kw = {"adapter": adapter} if adapter else {}
    if address_or_name:
        dev = await BleakScanner.find_device_by_address(address_or_name, timeout=timeout, **kw)
        if dev:
            return dev
    return await BleakScanner.find_device_by_filter(
        lambda d, adv: (bool(address_or_name) and address_or_name.lower() in (d.name or "").lower())
        or SVC in [u.lower() for u in (adv.service_uuids or [])],
        timeout=timeout, **kw,
    )


def _complete_frame(buf: bytearray):
    """If buf holds a complete C1 frame, return (frame_bytes, rest); else None.
    RX frames carry a CRC, so total = length_field + 2."""
    if len(buf) < 8 or buf[0] != 0xC1:
        return None
    length = buf[6] | (buf[7] << 8)
    total = length + 2  # RX frames include the CRC trailer
    if len(buf) >= total:
        return bytes(buf[:total]), buf[total:]
    return None


async def read_battery(address: str | None, seq: int = 1, verbose: bool = True,
                       attempts: int = 5, adapter: str | None = None) -> dict:
    last_err = None
    for attempt in range(attempts):
        try:
            return await _read_once(address, seq, verbose, adapter)
        except Exception as e:
            last_err = e
            if verbose:
                print(f"  attempt {attempt+1} failed: {type(e).__name__}: {e}")
            await asyncio.sleep(2)
    raise RuntimeError(f"read_battery failed after {attempts} attempts: {last_err}")


async def _read_once(address: str | None, seq: int, verbose: bool, adapter: str | None = None) -> dict:
    dev = await find(address, adapter=adapter)
    if not dev:
        raise RuntimeError(f"{address or 'no watch'} not advertising (disconnect it from the phone)")
    buf = bytearray()
    result_frame: list[bytes] = []
    got = asyncio.Event()

    def on_notify(_char, data: bytes):
        if verbose:
            print(f"  <= {bytes(data).hex()}")
        buf.extend(bytes(data))
        while True:
            done = _complete_frame(buf)
            if not done:
                break
            frame, rest = done
            buf[:] = rest
            try:
                p = F.parse_frame(frame)
                if p["cmd"] == F.CMD_DEVICE_INFO and p["dir"] == "RX":
                    result_frame.append(frame)
                    got.set()
            except Exception:
                pass

    cli = BleakClient(dev, timeout=20, **({"adapter": adapter} if adapter else {}))
    await cli.connect()
    try:
        if verbose:
            print(f"connected: {dev.address}  mtu={getattr(cli, 'mtu_size', '?')}")
        await cli.start_notify(CH_NOTIFY, on_notify)
        req = F.build_frame(F.CMD_DEVICE_INFO, b"", seq=seq, crc=False)
        if verbose:
            print(f"  => {req.hex()}  (device-info / battery request)")
        await cli.write_gatt_char(CH_WRITE, req, response=True)
        await asyncio.wait_for(got.wait(), timeout=8.0)
        return F.decode_battery(result_frame[0])
    finally:
        try:
            await cli.disconnect()
        except Exception:
            pass
