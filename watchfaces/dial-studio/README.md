# Dial Studio (local)

Watch-face widget layout editor (starter layout). 100% local — no server or internet needed.

## Run
- Double-click **index.html** (opens via file://), or
- `cd dial-studio && python3 -m http.server 8080` then open http://localhost:8080

## Use
Drag/resize widgets on the 466x466 face, show/hide them, edit X/Y/W/H + color,
load a background image, then **Export face .bin** (or dial.json / background).
The export needs a base face: use **Load face .bin** first (the page ships without one).

## Retarget to another face
`python3 retarget.py <face.bin>` writes a copy with that face embedded to
`dial-studio.local/` (git-ignored, because it holds the face's own artwork).
