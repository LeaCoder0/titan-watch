"""Frame, archive and image formats, on made-up data."""
import json
import os
import sys
import tempfile
import unittest

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from titan_watch import bridge, dial
from titan_watch.protocol import frame


def sample_face() -> bytes:
    hdr = bytearray(0x2c)
    hdr[0:6] = b"sample"
    hdr[0x1e:0x22] = dial.DIAL_MAGIC.to_bytes(4, "little")
    layout = {"name": "sample", "resolution_ratio": "466x466", "item": [{"widget": "text", "type": "hour"}]}
    return dial.build(bytes(hdr), [
        ("dial.json", json.dumps(layout).encode()),
        ("bg_0565.bmp", dial.encode_0565(Image.new("RGB", (466, 466), (0, 0, 248)))),
        ("Time_0_8888.png", dial.encode_8888(Image.new("RGBA", (8, 12), (255, 255, 255, 128)))),
    ])


class Frames(unittest.TestCase):
    def test_request(self):
        f = frame.build_frame(frame.CMD_DEVICE_INFO, seq=1, crc=False)
        self.assertEqual(f.hex(), "c1010101" "0001" "0b00" "000000" "0000")

    def test_battery_reply(self):
        # batt_info {4086 mV, charging, 71%}, then device_color = 65, which is not the battery
        body = bytes.fromhex("c1810001" "0001" "0f00" "000000" "5a0708f61f10011847" "a80141")
        body = body[:6] + len(body).to_bytes(2, "little") + body[8:]
        got = frame.decode_battery(body + frame.crc16_ccitt_false(body).to_bytes(2, "little"))
        self.assertEqual((got["battery_pct"], got["charge_status"], got["millivolts"]), (71, 1, 4086))


class Faces(unittest.TestCase):
    def test_archive_round_trip(self):
        face = sample_face()
        self.assertTrue(dial.check(face)["crc_ok"])
        self.assertEqual(dial.build(*dial.parse(face)), face)

    def test_images(self):
        im = Image.new("RGB", (30, 20), (248, 252, 0))
        self.assertEqual(dial.decode_image(dial.encode_0565(im)).getpixel((3, 3)), (255, 255, 0))
        px = Image.new("RGBA", (5, 7), (1, 2, 3, 4))
        self.assertEqual(dial.decode_image(dial.encode_8888(px)).tobytes(), px.tobytes())

    def test_pack_and_unpack(self):
        with tempfile.TemporaryDirectory() as d:
            base, photo, out = (os.path.join(d, n) for n in ("base.bin", "photo.png", "out.bin"))
            with open(base, "wb") as f:
                f.write(sample_face())
            Image.new("RGB", (800, 600), (200, 0, 0)).save(photo)
            self.assertTrue(dial.pack_image(photo, base, out, name="mine")["crc_ok"])
            self.assertEqual(bridge.check_face(out)["files"], 3)
            dial.unpack(out, os.path.join(d, "x"))
            with Image.open(os.path.join(d, "x", "images", "bg_0565.png")) as bg:
                self.assertEqual(bg.getpixel((233, 233)), (206, 0, 0))
                self.assertEqual(bg.getpixel((0, 0)), (0, 0, 0))


if __name__ == "__main__":
    unittest.main()
