#!/usr/bin/env python3
"""Split the working designer into a local static frontend (html/css/js files)."""
import re, pathlib, base64

base = pathlib.Path(__file__).parent


def split(base_bin: pathlib.Path = None, src_html: pathlib.Path = None,
          out_dir: pathlib.Path = None, face_name: str = "starter layout"):
    """Split designer.html into dial-studio/{index.html,style.css,app.js,data.js}.

    base_bin: the face .bin embedded as BASE_ARCHIVE (its resource files back
    'Export face .bin'). None embeds nothing; load a .bin in the page instead.
    """
    src = (src_html or (base / "designer.html")).read_text()
    out = out_dir or (base / "dial-studio")
    out.mkdir(exist_ok=True)

    style = re.search(r"<style>(.*?)</style>", src, re.S).group(1).strip()
    script = re.search(r"<script>(.*?)</script>", src, re.S).group(1).strip()
    markup = src.split("</style>", 1)[1].split("<script>", 1)[0].strip()

    # pull the two data consts into data.js, rest into app.js
    data_lines, app_lines = [], []
    for ln in script.splitlines():
        if ln.startswith("const TEMPLATE =") or ln.startswith("const DEFAULT_BG ="):
            data_lines.append(ln)
        else:
            app_lines.append(ln)

    base_b64 = base64.b64encode(base_bin.read_bytes()).decode() if base_bin else ""
    data_lines.append(f'const BASE_ARCHIVE = "{base_b64}";  // resource files for Export face .bin (empty: load a .bin first)')

    (out / "style.css").write_text(style + "\n")
    (out / "data.js").write_text("\n".join(data_lines) + "\n")
    (out / "app.js").write_text("\n".join(app_lines) + "\n")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dial Studio — {face_name}</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
{markup}
<script src="data.js"></script>
<script src="app.js"></script>
</body>
</html>
"""
    (out / "index.html").write_text(html)

    (out / "README.md").write_text(
        "# Dial Studio (local)\n\n"
        f"Watch-face widget layout editor ({face_name}). "
        "100% local — no server or internet needed.\n\n"
        "## Run\n"
        "- Double-click **index.html** (opens via file://), or\n"
        "- `cd dial-studio && python3 -m http.server 8080` then open http://localhost:8080\n\n"
        "## Use\n"
        "Drag/resize widgets on the 466x466 face, show/hide them, edit X/Y/W/H + color,\n"
        "load a background image, then **Export face .bin** (or dial.json / background).\n"
        "The export needs a base face: use **Load face .bin** first (the page ships without one).\n\n"
        "## Retarget to another face\n"
        "`python3 retarget.py <face.bin>` writes a copy with that face embedded to\n"
        "`dial-studio.local/` (git-ignored, because it holds the face's own artwork).\n")

    print("wrote local frontend to", out)
    for f in sorted(out.iterdir()):
        print(f"  {f.name:12} {f.stat().st_size:>8} B")
    return out


if __name__ == "__main__":
    split()
