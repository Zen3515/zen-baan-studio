"""Verify the optional assets in a private house ZIP without starting Blender."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from tools.package_house import package


class HouseAssets(unittest.TestCase):
    def test_individual_views(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            house, photos = root / "home", root / "photos"
            house.mkdir()
            photos.mkdir()
            vehicle = {"node": "Bike", "wheels": 2}
            room = {"appliance_images": {"washer": "washer.webp"}}
            floor = {
                "id": "ground",
                "model": "ground.glb",
                "rooms": [room],
                "vehicles": [vehicle],
            }
            data = {"floors": [floor]}
            (house / "house.json").write_text(json.dumps(data))
            (house / "ground.glb").write_bytes(b"model")
            (house / "washer.webp").write_bytes(b"washer")
            vehicle["inspection"] = {"image": "bike.webp"}
            (photos / "house.json").write_text(json.dumps(data))
            (photos / "bike.webp").write_bytes(b"bike")
            out = root / "test.zip"
            package(house, out, vehicles=photos)
            with ZipFile(out) as z:
                folder = "zen_baan/home/"
                self.assertEqual(z.read(folder + "bike.webp"), b"bike")
                self.assertEqual(z.read(folder + "washer.webp"), b"washer")
                self.assertEqual(json.loads(z.read(folder + "house.json")), data)
            vehicle["inspection"] = {"image": "../bike.webp"}
            (photos / "house.json").write_text(json.dumps(data))
            with self.assertRaises(ValueError):
                package(house, root / "invalid.zip", vehicles=photos)
