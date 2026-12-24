"""titan-watch CLI — talk to a Titan/Fastrack (iDO "creek") watch over BLE.

Requires the watch to be reachable from this adapter: either disconnected from
the phone (rarely holds), or connect via a CSR dongle whose MAC has been cloned
to the phone's (see spoof.sh). Use --adapter hciX to target the dongle.
"""
import argparse
import asyncio
import os
import sys
import time

DEFAULT_MAC = os.environ.get("TITAN_WATCH_MAC")   # unset: the first watch found advertising


def main(argv=None):
    p = argparse.ArgumentParser(prog="titan-watch")
    p.add_argument("--adapter", help="BlueZ adapter, e.g. hci1 (the spoofed CSR dongle)")
    p.add_argument("--mac", default=DEFAULT_MAC, help="watch BLE MAC, e.g. AA:BB:CC:DD:EE:FF (default: $TITAN_WATCH_MAC, "
                        "else the first watch found); see `scan`")
    sub = p.add_subparsers(dest="cmd", required=True)

    ps = sub.add_parser("scan", help="scan for iDO/creek watches")
    ps.add_argument("--all", action="store_true", help="show every BLE device")
    ps.add_argument("--seconds", type=float, default=10.0)

    sub.add_parser("faces", help="list installed watch faces (via phone)")
    pf = sub.add_parser("face-delete", help="DELETE a watch face by filename (destructive)")
    pf.add_argument("name", help="face filename (from `faces`)")
    pf.add_argument("--yes", action="store_true", help="confirm deletion")

    pi = sub.add_parser("install-face",
                        help="install a custom face.bin to the watch via the app hook")
    pi.add_argument("path", help="face.bin from Dial Studio's 'Export face .bin'")
    pi.add_argument("--timeout", type=float, default=180.0,
                    help="seconds to wait for you to Apply the face in-app (default 180)")
    pi.add_argument("--keep", action="store_true",
                    help="leave custom_face.bin staged afterwards (default: auto-remove)")
    pi.add_argument("--name",
                    help="install as a NEW watch-face entry under this name (e.g. myface) "
                         "instead of overwriting the slot of the face you apply")

    sub.add_parser("unstage",
                   help="remove a staged custom_face.bin (restore normal face downloads)")

    pu = sub.add_parser("unpack",
                        help="explode a face.bin into a readable dir (dial.json + PNGs)")
    pu.add_argument("path", help="face .bin to unpack")
    pu.add_argument("-o", "--out", help="output dir (default: <bin name>.unpacked/)")
    pu.add_argument("--no-images", action="store_true",
                    help="don't decode RGB565 images to PNG (dump raw instead)")

    pk = sub.add_parser("backups",
                        help="list/pull faces the hook auto-archived (media/.../backups)")
    pk.add_argument("--pull", metavar="DIR", nargs="?", const="captures/faces",
                    help="pull all backups into DIR (default: captures/faces)")

    pp = sub.add_parser("pack",
                        help="build a face.bin from an image (resized to the watch resolution)")
    pp.add_argument("image", help="source image (any size/format)")
    pp.add_argument("--base", required=True, help="base face .bin (provides layout + resources)")
    pp.add_argument("-o", "--out", required=True, help="output face .bin")
    pp.add_argument("--name", help="face name (header + dial.json)")
    pp.add_argument("--dim", type=float, default=0.0, help="darken 0..1 for text legibility (e.g. 0.35)")
    pp.add_argument("--no-circle", action="store_true", help="don't circle-crop the image")

    pb = sub.add_parser("battery", help="read battery percent + charge status")
    pb.add_argument("--via", choices=["ble", "phone"], default="phone",
                    help="'phone' = bridge through the patched app over adb (reliable); "
                         "'ble' = direct BLE from this machine (needs spoofed dongle)")
    pb.add_argument("--attempts", type=int, default=5)
    pb.add_argument("-q", "--quiet", action="store_true")

    a = p.parse_args(argv)

    if a.cmd == "scan":
        from .scan import scan, print_scan
        rows = asyncio.run(scan(a.seconds, a.all))
        print_scan(rows)
        return 0

    if a.cmd == "faces":
        from . import bridge
        try:
            r = bridge.list_faces()
        except Exception as e:
            print(f"error: {e}", file=sys.stderr); return 1
        used = r.get("space_used"); tot = r.get("space_total")
        print(f"installed: {r['count']}   current: {r['current']}"
              + (f"   used: {used}/{tot} B" if used is not None else ""))
        for x in r["faces"]:
            mark = " *" if x["name"] == r["current"] else "  "
            kind = "custom" if x["type"] == 6 else "stock"
            print(f" {mark} {x['name']:<24} {kind:<7} {x['size']} B")
        return 0

    if a.cmd == "face-delete":
        if not a.yes:
            print("refusing without --yes (this permanently deletes the face)",
                  file=sys.stderr)
            return 1
        from . import bridge
        try:
            ok = bridge.delete_face(a.name)
        except Exception as e:
            print(f"error: {e}", file=sys.stderr); return 1
        print(f"deleted {a.name}: {'ok' if ok else 'no ack'}")
        return 0

    if a.cmd == "install-face":
        from . import bridge
        try:
            info = bridge.stage_face(a.path, name=a.name)
        except Exception as e:
            print(f"error: {e}", file=sys.stderr); return 1
        crc = "ok" if info["crc_ok"] else \
            f"MISMATCH (stored {info['crc_stored']:#010x} calc {info['crc_calc']:#010x})"
        print(f"staged {a.path}  ({info['size']} B, {info['files']} files, crc {crc})")
        if not info["crc_ok"]:
            print("  warning: CRC mismatch — the export may be corrupt, staging anyway",
                  file=sys.stderr)
        if a.name:
            nm = a.name if a.name.endswith(".bin") else a.name + ".bin"
            print(f"  will install as NEW entry: {nm} (won't overwrite the applied slot)")
        print("→ In the app, open a watch face and tap Apply/Install "
              "(any 466x466 face works as the slot).")
        print(f"  waiting up to {int(a.timeout)}s for the injection…")
        n = bridge.wait_for_injection(a.timeout)
        if n is None:
            print(f"no injection detected within {int(a.timeout)}s — the face is still "
                  f"staged.\n  Apply it in-app and re-check, or `titan-watch unstage` to "
                  f"remove it.", file=sys.stderr)
            return 1
        match = " ✓ matches your file" if n == info["size"] else \
            f" (expected {info['size']} — mismatch, check the upload)"
        print(f"injected {n} B{match}")
        if a.keep:
            print("left staged (--keep); run `titan-watch unstage` when done.")
        else:
            time.sleep(4)   # let any in-flight read finish before removing
            print("removed custom_face.bin — the watch will get the original face again now."
                  if bridge.unstage_face() else
                  "warning: could not confirm custom_face.bin removal; "
                  "run `titan-watch unstage`.")
        return 0

    if a.cmd == "unstage":
        from . import bridge
        print("unstaged (custom_face.bin removed)" if bridge.unstage_face()
              else "nothing staged (or removal not confirmed)")
        return 0

    if a.cmd == "unpack":
        from . import dial
        out = a.out or (os.path.splitext(os.path.basename(a.path))[0] + ".unpacked")
        try:
            m = dial.unpack(a.path, out, decode_images=not a.no_images)
        except Exception as e:
            print(f"error: {e}", file=sys.stderr); return 1
        arc = m["archive"]
        print(f"unpacked {a.path} -> {out}/")
        print(f"  archive: {arc['name']}  {arc['files']} files  {arc['size']} B  "
              f"crc {'ok' if arc['crc_ok'] else 'MISMATCH'}")
        if m["dial"]:
            ds = m["dial"]
            print(f"  dial: {ds['resolution']} type {ds['dial_type']} on {ds['platform']}  "
                  f"{ds['shown']}/{ds['items']} widgets shown")
        kinds = {}
        for f in m["files"]:
            k = f["kind"].split(" ")[0]
            kinds[k] = kinds.get(k, 0) + 1
        print("  " + ", ".join(f"{v} {k}" for k, v in sorted(kinds.items())))
        print(f"  see {out}/manifest.json for the full file table")
        return 0

    if a.cmd == "backups":
        from . import bridge
        rows = bridge.list_backups()
        if not rows:
            print("no backups yet — apply a face in the app and the hook archives it.")
            return 0
        print(f"{len(rows)} archived face(s) in {bridge.BACKUP_DIR}:")
        for name, size in rows:
            print(f"  {name:<28} {size} B")
        if a.pull is not None:
            dest = a.pull if os.path.isabs(a.pull) else \
                os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), a.pull)
            pulled = bridge.pull_backups(dest)
            print(f"pulled {len(pulled)} -> {dest}")
        return 0

    if a.cmd == "pack":
        from . import dial
        try:
            info = dial.pack_image(a.image, a.base, a.out, name=a.name,
                                   dim=a.dim, circle=not a.no_circle)
        except Exception as e:
            print(f"error: {e}", file=sys.stderr); return 1
        print(f"packed {a.out}  ({info['size']} B, {info['files']} files, "
              f"{info['resolution']} {info['bg_format']}, crc {'ok' if info['crc_ok'] else 'MISMATCH'})")
        print(f"  image resized to {info['resolution']} (from base's resolution_ratio)")
        return 0

    if a.cmd == "battery":
        try:
            if a.via == "phone":
                from . import bridge
                res = bridge.read_battery()
            else:
                from .client import read_battery
                res = asyncio.run(read_battery(a.mac, verbose=not a.quiet,
                                               attempts=a.attempts, adapter=a.adapter))
        except Exception as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
        pct, st = res.get("battery_pct"), res.get("charge_status")
        states = {0: "normal", 1: "charging", 2: "full", 3: "low"}
        print(f"battery: {pct}%  ({states.get(st, st)})  chip={res.get('chip')}")
        return 0


if __name__ == "__main__":
    sys.exit(main())
