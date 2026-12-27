# SPDX-License-Identifier: GPL-3.0-or-later
"""Offline visibility data for the Zen Baan studio shader (glTF coordinates)."""

import math
import struct
import zlib
from copy import deepcopy

from mathutils import Vector
from mathutils.bvhtree import BVHTree

SUN = Vector((-0.58, 1, -0.32)).normalized()
RAYS = [
    Vector((math.cos(i * 2.4), 0.32 + (i % 4) * 0.39, math.sin(i * 2.4))).normalized()
    for i in range(12)
]


def pixels_png(path, size, rows):
    # A linear RG data texture. Red is visibility, green is direct sun.
    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data))
        )

    header = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(rows, 9))
        + chunk(b"IEND", b"")
    )


def read(doc, blob, index):
    a = doc["accessors"][index]
    view = doc["bufferViews"][a["bufferView"]]
    count = {"SCALAR": 1, "VEC3": 3}[a["type"]]
    code = {5121: "B", 5123: "H", 5125: "I", 5126: "f"}[a["componentType"]]
    fmt = struct.Struct("<" + code * count)
    start = view.get("byteOffset", 0) + a.get("byteOffset", 0)
    step = view.get("byteStride", fmt.size)
    return [fmt.unpack_from(blob, start + i * step) for i in range(a["count"])]


def attribute(doc, blob, channels, data):
    start = len(blob)
    blob.extend(data)
    blob.extend(bytes(-len(blob) % 4))
    doc["bufferViews"].append(
        dict(buffer=0, byteOffset=start, byteLength=len(data), target=34962)
    )
    doc["accessors"].append(
        dict(
            bufferView=len(doc["bufferViews"]) - 1,
            componentType=5121,
            normalized=True,
            count=len(data) // channels,
            type="SCALAR" if channels == 1 else "VEC4",
        )
    )
    return len(doc["accessors"]) - 1


def bake(doc, blob, instances, floor, folder, size):
    if doc.get("images") or doc.get("skins"):
        raise ValueError(
            "Studio bake needs solid material colors and rigid meshes. Disable Bake for textured or skinned models"
        )
    points = []
    faces = []
    surfaces = []
    used = set()
    for node, mat, moving in instances:
        index = node["mesh"]
        if index in used:
            # Instances share geometry, but sunlight depends on location.
            node["mesh"] = len(doc["meshes"])
            doc["meshes"].append(deepcopy(doc["meshes"][index]))
        used.add(index)
        for part in doc["meshes"][node["mesh"]]["primitives"]:
            attrs = part["attributes"]
            if part.get("mode", 4) != 4 or "NORMAL" not in attrs or part.get("targets"):
                raise ValueError(
                    "Bake supports rigid triangle meshes with normals. Use Standard for morphs, lines or points"
                )
            vertices = [mat @ Vector(v) for v in read(doc, blob, attrs["POSITION"])]
            normal_mat = mat.to_3x3().inverted_safe().transposed()
            normals = [
                (normal_mat @ Vector(n)).normalized()
                for n in read(doc, blob, attrs["NORMAL"])
            ]
            surfaces.append((attrs, vertices, normals, moving))
            alpha = (
                doc.get("materials", [])[part["material"]].get("alphaMode", "OPAQUE")
                if "material" in part
                else "OPAQUE"
            )
            if moving or alpha == "BLEND":
                continue
            offset = len(points)
            points.extend(vertices)
            indices = (
                [v[0] + offset for v in read(doc, blob, part["indices"])]
                if "indices" in part
                else list(range(offset, len(points)))
            )
            faces.extend(zip(indices[::3], indices[1::3], indices[2::3]))
    if not faces:
        raise ValueError("Add a static floor mesh to bake lighting")
    tree = BVHTree.FromPolygons(points, faces, all_triangles=True)

    def visibility(p):
        hits = 0.0
        for ray in RAYS:
            distance = tree.ray_cast(p, ray, 1.5)[3]
            if distance is not None:
                hits += 1 - distance / 1.5
        ao = 1 - 0.85 * hits / len(RAYS)
        sun = 1.0 if tree.ray_cast(p, SUN)[0] is None else 0.08
        return round(255 * ao), round(255 * sun)

    for attrs, verts, normals, moving in surfaces:
        colors = bytearray()
        sunlight = bytearray()
        for p, n in zip(verts, normals):
            ao, sun = (255, 255) if moving else visibility(p + n * 0.012)
            colors.extend((max(160, ao), 255, 255, 255))
            sunlight.append(sun)
        attrs["COLOR_0"] = attribute(doc, blob, 4, colors)
        attrs["_SUN"] = attribute(doc, blob, 1, sunlight)
    x0 = min(p.x for p in points) - 0.04
    z0 = min(p.z for p in points) - 0.04
    w = max(p.x for p in points) - x0 + 0.04
    d = max(p.z for p in points) - z0 + 0.04
    data = bytearray()
    for j in range(size):
        data.append(0)
        for i in range(size):
            ao, sun = visibility(
                Vector((x0 + w * (i + 0.5) / size, 0.016, z0 + d * (j + 0.5) / size))
            )
            data.extend((ao, sun, 0))
    name = floor["id"] + "-bake.png"
    pixels_png(folder / name, size, data)
    floor["bake"] = dict(map=name, uv=[-x0, -z0, 1 / w, 1 / d])
