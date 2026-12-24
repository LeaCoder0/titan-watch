#!/usr/bin/env python3
"""Rebuild the local Dial Studio editor targeting a specific face .bin.

  python3 retarget.py <face.bin>

Extracts the face's dial.json (as the editor's starting layout) + its first
background (as the default backdrop), embeds the whole archive as BASE_ARCHIVE
(so 'Export face .bin' rebuilds on THIS face's resource files), and writes
dial-studio.local/{index.html,style.css,app.js,data.js} (git-ignored).
"""
import sys, io, json, base64, pathlib

base = pathlib.Path(__file__).parent
sys.path.insert(0, str(base.parent))          # titan-watch package root
from titan_watch import dial                   # parser + RGB565 codec
import build_designer, build_local


def main(face_path):
    face_path = pathlib.Path(face_path).resolve()
    info = dial.check(face_path)
    if not info["crc_ok"]:
        print(f"warning: CRC mismatch in {face_path.name} — building anyway", file=sys.stderr)
    _, ents = dial.parse(face_path)
    by = {n: d for n, d in ents}

    if "dial.json" not in by:
        sys.exit("no dial.json in that archive")
    dj = json.loads(by["dial.json"])
    tpl_min = json.dumps(dj, separators=(",", ":"))

    # background -> PNG data URI. Prefer the dial's own 'background' widget reference
    # (custom faces use background_*_0565.jpg / type-0x07 JPEG); fall back to bg_0.
    bg_ref = None
    for it in dj.get("item", []):
        if it.get("type") == "background":
            bg_ref = it.get("picture") or it.get("array_img")
            break
    bg_name = bg_ref if (bg_ref and bg_ref in by) else None
    if not bg_name:
        bg_name = next((n for n in by if n.startswith("bg_") and n.lower().endswith("0565.bmp")), None)
    if not bg_name:
        bg_name = next((n for n in by if "background" in n.lower() and dial._is_creek_image(by[n])), None)
    if not bg_name:
        sys.exit("no background image found in that archive")
    im = dial.decode_image(by[bg_name])
    buf = io.BytesIO(); im.save(buf, "PNG")
    datauri = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()

    (base / "designer.html").write_text(build_designer.render(tpl_min, datauri))
    out = base / "dial-studio.local"
    build_local.split(base_bin=face_path, face_name=info["name"], out_dir=out)
    print(f"\nDial Studio retargeted to {info['name']} "
          f"({info['size']} B, {info['files']} files, {len(dj.get('item', []))} widgets)")
    print(f"open: file://{(out / 'index.html')}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: retarget.py <face.bin>")
    main(sys.argv[1])
