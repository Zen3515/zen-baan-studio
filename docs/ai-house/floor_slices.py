# SPDX-License-Identifier: GPL-3.0-or-later
"""Plot aligned top-down evidence from binary PLY centres. See WORKFLOW.md."""

import argparse
import json
import math
import re
from pathlib import Path

import numpy as np
from PIL import Image


def vertices(path):
    types = {
        "float": "f4",
        "double": "f8",
        "int": "i4",
        "uint": "u4",
        "uchar": "u1",
        "char": "i1",
        "short": "i2",
        "ushort": "u2",
        "float32": "f4",
        "float64": "f8",
        "uint8": "u1",
        "int8": "i1",
        "int16": "i2",
        "uint16": "u2",
        "int32": "i4",
        "uint32": "u4",
    }
    fields = []
    count = None
    with path.open("rb") as f:
        if f.readline(64).strip() != b"ply":
            raise ValueError("Expected PLY")
        fmt = False
        in_vertices = False
        while True:
            line = f.readline(16384)
            if not line or f.tell() > 2**20:
                raise ValueError("Incomplete or oversized header")
            row = line.decode("ascii").split()
            if not row or row[0] in ("comment", "obj_info"):
                continue
            if row[0] == "format":
                fmt = row[1:] == ["binary_little_endian", "1.0"]
            elif row[0] == "element":
                in_vertices = row[1] == "vertex"
                if count is None:
                    if not in_vertices:
                        raise ValueError("Expected vertices first")
                    count = int(row[2])
                elif in_vertices:
                    raise ValueError("Repeated vertex block")
            elif row[0] == "property" and in_vertices:
                if len(row) != 3 or row[1] not in types:
                    raise ValueError("Expected scalar vertex fields")
                fields.append((row[2], "<" + types[row[1]]))
            elif row == ["end_header"]:
                break
        offset = f.tell()
    dtype = np.dtype(fields)
    if not fmt or not count or count < 1 or not set("xyz").issubset(dtype.names):
        raise ValueError("Need binary little-endian PLY with x, y, z fields")
    if offset + count * dtype.itemsize > path.stat().st_size:
        raise ValueError("Truncated vertex data")
    return np.memmap(path, dtype=dtype, mode="r", offset=offset, shape=(count,))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ply", type=Path)
    parser.add_argument("settings", type=Path)
    parser.add_argument("output", type=Path, help="New folder")
    args = parser.parse_args()
    cfg = json.loads(args.settings.read_text(encoding="utf-8"))
    basis = np.array(cfg["world_to_guide"], dtype=float)
    origin = np.array(cfg.get("origin_world", [0, 0, 0]), dtype=float)
    if (
        basis.shape != (3, 3)
        or origin.shape != (3,)
        or not np.isfinite(origin).all()
        or not np.allclose(basis @ basis.T, np.eye(3), atol=1e-5)
        or not np.isclose(np.linalg.det(basis), 1)
    ):
        raise ValueError("Use an orthonormal, right-handed basis and a finite origin")
    raw = vertices(args.ply)
    xyz = np.column_stack([raw[k] for k in "xyz"])
    q = (xyz[np.isfinite(xyz).all(axis=1)] - origin) @ basis.T
    if not len(q):
        raise ValueError("Empty point cloud")
    print(
        "Guide XYZ percentiles (0.5, 50, 99.5)",
        np.percentile(q, [0.5, 50, 99.5], axis=0),
    )
    if "bounds" in cfg:
        x0, y0, x1, y1 = cfg["bounds"]
        width = cfg.get("width", 1400)
        if not (x1 > x0 and y1 > y0 and isinstance(width, int) and 32 <= width <= 4096):
            raise ValueError("Check bounds and width")
        scale = width / (x1 - x0)
        height = math.ceil((y1 - y0) * scale)
        if not 1 <= height <= 4096:
            raise ValueError("Adjust width so the map height is 1–4096 pixels")
        x, y, _ = q.T
        q = q[(x >= x0) & (x < x1) & (y > y0) & (y <= y1)]
        if not len(q):
            raise ValueError("No centres in the requested crop")
        cfg.update(width=width, height=height, pixels_per_unit=scale)
    elif cfg.get("slices"):
        raise ValueError("Provide common XY bounds for all slices")
    for name, (lo, hi) in cfg.get("slices", {}).items():
        if not re.fullmatch("[a-z][a-z0-9_]*", name) or not lo < hi:
            raise ValueError("Check slice names and height ranges")
    args.output.mkdir(parents=True, exist_ok=False)
    x, y, z = q.T
    low, high = np.percentile(z, [0.1, 99.9])
    counts, edges = np.histogram(z, bins=500, range=(low, high))
    np.savetxt(
        args.output / "heights.csv",
        np.column_stack((edges[:-1], edges[1:], counts)),
        delimiter=",",
        header="lower_z,upper_z,centres",
        comments="",
        fmt=["%.9g", "%.9g", "%d"],
    )
    cfg["counts"] = {}
    for name, (lo, hi) in cfg.get("slices", {}).items():
        take = (z >= lo) & (z < hi)
        u = ((x[take] - x0) * scale).astype(int).clip(0, width - 1)
        v = ((y1 - y[take]) * scale).astype(int).clip(0, height - 1)
        grid = np.bincount(v * width + u, minlength=width * height).reshape(
            height, width
        )
        # Spread centres a few pixels so thin walls are legible. No wrapping at edges.
        padded = np.pad(grid, 1)
        density = sum(
            padded[j : j + height, i : i + width] for j in range(3) for i in range(3)
        )
        tone = 255 - np.minimum(245, 75 * np.log1p(density))
        Image.fromarray(tone.astype(np.uint8)).save(args.output / (name + ".png"))
        cfg["counts"][name] = int(take.sum())
        print(
            name,
            cfg["counts"][name],
            "centres" if take.any() else "EMPTY — check frame and range",
        )
    (args.output / "projection.json").write_text(
        json.dumps(cfg, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
