# SPDX-License-Identifier: GPL-3.0-or-later
"""Build an HA configuration-root ZIP from a Studio folder and optional Lite export."""

import argparse
import json
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def collect(house, lite=None, vehicles=None):
    base = json.loads((house / "house.json").read_text(encoding="utf-8"))
    files = {}

    def take(root, name):
        if not re.fullmatch(r"[a-zA-Z0-9_-]{1,100}\.(?:glb|png|webp|jpg|jpeg)", name):
            raise ValueError(f"Invalid asset {name}")
        path = root / name
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Missing file or symlink {path}")
        files[name] = path
        return name

    views = None
    if lite:
        preview = json.loads((lite / "house.json").read_text(encoding="utf-8"))
        views = {f["id"]: f for f in preview["floors"]}
        if list(views) != [f["id"] for f in base["floors"]]:
            raise ValueError("Lite floors differ from the Blender export")
    portraits = {}
    if vehicles:
        snapshots = json.loads((vehicles / "house.json").read_text(encoding="utf-8"))
        if [f["id"] for f in snapshots["floors"]] != [f["id"] for f in base["floors"]]:
            raise ValueError("Vehicle floors differ from the Blender export")
        for floor, snapshot in zip(base["floors"], snapshots["floors"], strict=True):
            if snapshot["model"] != floor["model"]:
                raise ValueError("Rebuild vehicle views from this house export")
            portraits[floor["id"]] = {
                v["node"]: v["inspection"]
                for v in snapshot.get("vehicles", [])
                if "inspection" in v
            }
    for floor in base["floors"]:
        take(house, floor["model"])
        if floor.get("bake"):
            take(house, floor["bake"]["map"])
        for room in floor.get("rooms", []):
            for image in room.get("appliance_images", {}).values():
                take(house, image)
        for vehicle in floor.get("vehicles", []):
            info = portraits.get(floor["id"], {}).get(vehicle["node"])
            if info:
                take(vehicles, info["image"])
                vehicle["inspection"] = info
            elif "inspection" in vehicle:
                take(house, vehicle["inspection"]["image"])
        if views is None:
            if floor.get("image"):
                raise ValueError(
                    "Pass the original Studio folder first and a separate --lite folder"
                )
            continue
        view = views[floor["id"]]
        if any(
            view.get(key) != floor.get(key)
            for key in ("model", "camera", "rooms", "elevation", "bake")
        ):
            raise ValueError("Rebuild Lite from this house export")
        for key in ("image", "dusk", "night"):
            floor[key] = take(lite, view[key])
        # A stair circuit can have a separate arrival image one floor up.
        for field in ("zones", "light_links"):
            overlay = {z["id"]: z for z in view.get(field, [])}
            for zone in floor.get(field, []):
                if zone["id"] not in overlay:
                    raise ValueError("Rebuild Lite from this house export")
                zone["overlay"] = take(lite, overlay[zone["id"]]["overlay"])
        for key, fields in [("gate", ["open", "open_away"]), ("vehicle", ["away"])]:
            if key not in floor:
                continue
            for field in fields:
                if field in view[key]:
                    floor[key][field] = {
                        sky: take(lite, image)
                        for sky, image in view[key][field].items()
                    }
    return base, files


def package(house, output, lite=None, vehicles=None):
    if not re.fullmatch("[a-z][a-z0-9_]{0,47}", house.name):
        raise ValueError("Use the exported house folder with its original ID")
    data, files = collect(house, lite, vehicles)
    prefix = "zen_baan/" + house.name + "/"
    with ZipFile(output, "x", ZIP_DEFLATED) as archive:
        archive.writestr(
            prefix + "house.json",
            json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        )
        for name, path in sorted(files.items()):
            archive.write(path, prefix + name)
    print(f"{output} contains {len(files) + 1} files under {prefix}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("house", type=Path, help="Original Studio export folder")
    p.add_argument("output", type=Path, help="New .zip filename")
    p.add_argument(
        "--lite", type=Path, help="Optional folder created by Zen Baan export-lite"
    )
    p.add_argument(
        "--vehicles",
        type=Path,
        help="Optional folder created by Zen Baan export-vehicles",
    )
    args = p.parse_args()
    package(args.house, args.output, args.lite, args.vehicles)
