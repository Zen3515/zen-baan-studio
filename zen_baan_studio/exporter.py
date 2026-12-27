# SPDX-License-Identifier: GPL-3.0-or-later
"""Export without changing the source objects or existing house directories."""

import itertools
import json
import struct
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
from mathutils import Matrix, Quaternion, Vector

from .bake import bake
from .model import plan, rounded, valid_id


def unpack(path):
    raw = path.read_bytes()
    size = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20 : 20 + size])
    if not doc.get("meshes") or not doc.get("buffers"):
        raise ValueError(f"{path.name} contains no exported meshes. Check visibility")
    if any("uri" in a for a in doc.get("images", []) + doc["buffers"]):
        raise ValueError("Embed all textures and buffers")
    blob = bytearray(raw[28 + size : 28 + size + doc["buffers"][0]["byteLength"]])
    return doc, blob


def pack(path, doc, blob):
    doc["buffers"][0]["byteLength"] = len(blob)
    meta = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    meta += b" " * (-len(meta) % 4)
    blob.extend(bytes(-len(blob) % 4))
    head = struct.pack(
        "<4sIII4s", b"glTF", 2, 28 + len(meta) + len(blob), len(meta), b"JSON"
    )
    path.write_bytes(head + meta + struct.pack("<I4s", len(blob), b"BIN\x00") + blob)


def instances(doc):
    animated = {
        ch["target"].get("node")
        for a in doc.get("animations", [])
        for ch in a["channels"]
    }

    def visit(index, parent, moving):
        n = doc["nodes"][index]
        moving = moving or index in animated
        if "matrix" in n:
            a = n["matrix"]
            local = Matrix([a[i : i + 4] for i in range(0, 16, 4)]).transposed()
        else:
            x, y, z, w = n.get("rotation", [0, 0, 0, 1])
            local = Matrix.LocRotScale(
                Vector(n.get("translation", [0, 0, 0])),
                Quaternion((w, x, y, z)),
                Vector(n.get("scale", [1, 1, 1])),
            )
        mat = parent @ local
        if "mesh" in n:
            yield n, mat, moving
        for child in n.get("children", []):
            yield from visit(child, mat, moving)

    for root in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        yield from visit(root, Matrix.Identity(4), False)


def camera(doc, mesh_nodes, elevation, below):
    corners = []
    for n, m, _ in mesh_nodes:
        for part in doc["meshes"][n["mesh"]]["primitives"]:
            a = doc["accessors"][part["attributes"]["POSITION"]]
            corners.extend(
                m @ Vector(p) for p in itertools.product(*zip(a["min"], a["max"]))
            )
    if not corners:
        raise ValueError("No visible geometry on this floor")
    for point in corners:
        point.y += elevation
    # Frame the previous storey too, including the space occupied by its blur.
    own = corners
    corners = own + below
    mid = Vector([(min(c) + max(c)) / 2 for c in zip(*corners)])
    offsets = [p - mid for p in corners]
    width = max(abs(p.x - p.z) / 2**0.5 for p in offsets)
    height = max(abs(p.x + p.z - 2 * p.y) / 6**0.5 for p in offsets)
    span = max(width * 2, height * 3, 1) * 1.12
    return dict(target=rounded(mid), span=rounded((span, span / 1.5))), own


def finalize(path, floor, size, below):
    doc, blob = unpack(path)
    base = floor["elevation"]
    # GLBs are floor-local. One root preserves authored animation tracks even
    # when the source artist stacked floors in one world-space scene.
    if base:
        scene = doc["scenes"][doc.get("scene", 0)]
        doc["nodes"].append(dict(children=scene["nodes"], translation=[0, -base, 0]))
        scene["nodes"] = [len(doc["nodes"]) - 1]
    names = set()
    for a in doc.get("animations", []):
        name = a.get("name")
        if not name or name in names:
            raise ValueError(f"{path.name} — give each Action a distinct name")
        names.add(name)
    for key in ("gate", "vehicle"):
        if key not in floor:
            continue
        rule = floor[key]
        if rule["clip"] not in names:
            raise ValueError(
                f"{path.name} — missing Action {rule['clip']}. Available clips: {', '.join(sorted(names)) or 'none'}"
            )
        if not any(n.get("name") == rule["node"] for n in doc["nodes"]):
            raise ValueError(f"Missing exported node {rule['node']}")
    meshes = list(instances(doc))
    floor["camera"], own = camera(doc, meshes, base, below)
    if size:
        bake(doc, blob, meshes, floor, path.parent, size)
    pack(path, doc, blob)
    return own


def export_home(context, root):
    scene = context.scene
    options = scene.zen_baan
    key = valid_id(options.slug, "House folder")
    if context.mode != "OBJECT":
        raise ValueError("Switch to Object Mode to export")
    context.view_layer.update()
    floors = plan(scene)
    dest = Path(root) / key
    if dest.exists() or dest.is_symlink():
        raise ValueError(f"{dest} exists. Choose a new parent or house folder ID")
    if not dest.parent.is_dir():
        raise ValueError("Choose an existing parent directory")
    manifest = {
        "name": options.label.strip() or key.replace("_", " ").title(),
        "floors": [],
    }
    frame = scene.frame_current
    subframe = scene.frame_subframe
    active = context.view_layer.objects.active
    selected = list(context.selected_objects)
    try:
        scene.frame_set(scene.frame_start)
        with TemporaryDirectory(prefix=".zen_baan_", dir=dest.parent) as tmp:
            folder = Path(tmp)
            below = []
            for collection, floor in floors:
                path = folder / floor["model"]
                status = bpy.ops.export_scene.gltf(
                    filepath=str(path),
                    export_format="GLB",
                    collection=collection.name,
                    use_selection=False,
                    export_yup=True,
                    export_extras=False,
                    export_cameras=False,
                    export_lights=False,
                    export_apply=False,
                    export_animations=True,
                    export_animation_mode="ACTIONS",
                    export_current_frame=True,
                    export_anim_slide_to_zero=True,
                )
                if "FINISHED" not in status:
                    raise ValueError(f"Blender could not export {collection.name}")
                below = finalize(
                    path, floor, options.resolution if options.bake else 0, below
                )
                manifest["floors"].append(floor)
            (folder / "house.json").write_text(
                json.dumps(manifest, indent=2, ensure_ascii=False, allow_nan=False)
                + "\n",
                encoding="utf-8",
            )
            if dest.exists() or dest.is_symlink():
                raise ValueError("The destination was created during export")
            folder.rename(dest)
    finally:
        scene.frame_set(frame, subframe=subframe)
        for obj in context.selected_objects:
            if obj not in selected:
                obj.select_set(False)
        for obj in selected:
            obj.select_set(True)
        context.view_layer.objects.active = active
    return dest
