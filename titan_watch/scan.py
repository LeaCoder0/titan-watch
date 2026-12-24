"""BLE discovery for iDO/VeryFit watches (Titan Smart / Fastrack Reflex).

Standalone-usable scanner. Flags devices advertising service UUIDs known to
belong to this watch family.
"""
from __future__ import annotations
import asyncio
from bleak import BleakScanner

# 0x0ff0 is what the Titan S4001 advertises; the others are used by related models.
IDO_SERVICE_HINTS = {
    "00000ff0-0000-1000-8000-00805f9b34fb",
    "00002760-08c2-11e1-9073-0e8ac72e2014",
    "00002760-08c2-11e1-9073-0e8ac72e2000",
    "00000af0-0000-1000-8000-00805f9b34fb",
    "00008800-0000-1000-8000-00805f9b34fb",
    "0000fff0-0000-1000-8000-00805f9b34fb",
}
NAME_HINTS = ("titan", "fastrack", "reflex", "watch", "band", "fit", "ido")


def _looks_like_watch(name: str, svc_uuids: list[str]) -> bool:
    low = (name or "").lower()
    if any(h in low for h in NAME_HINTS):
        return True
    return bool(IDO_SERVICE_HINTS.intersection(u.lower() for u in svc_uuids))


async def scan(seconds: float = 10.0, all_devices: bool = False):
    found: dict[str, tuple[str, int, list[str]]] = {}

    def cb(dev, adv):
        found[dev.address] = (
            adv.local_name or dev.name or "?",
            adv.rssi,
            list(adv.service_uuids or []),
        )

    scanner = BleakScanner(detection_callback=cb)
    await scanner.start()
    await asyncio.sleep(seconds)
    await scanner.stop()

    rows = sorted(found.items(), key=lambda x: -(x[1][1] or -999))
    out = []
    for addr, (name, rssi, uuids) in rows:
        hit = _looks_like_watch(name, uuids)
        if all_devices or hit:
            out.append((addr, name, rssi, uuids, hit))
    return out


def print_scan(rows):
    if not rows:
        print("No watch-like devices found. If the watch is paired to the phone, "
              "disconnect it there (or turn off phone Bluetooth) so it advertises.")
        return
    for addr, name, rssi, uuids, hit in rows:
        mark = "  <-- iDO watch candidate" if hit else ""
        print(f"{addr}  rssi={rssi:>4}  name={name!r}{mark}")
        if uuids:
            print(f"           svc={uuids}")
