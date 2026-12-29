"""Headless checks for placement, validation and non-destructive export."""

import json
import sys
import tempfile
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import zen_baan_studio as studio
from zen_baan_studio.model import plan


def rejects(fn, expected):
    try:
        fn()
    except ValueError as exc:
        assert expected in str(exc), exc
    else:
        raise AssertionError(f"Expected rejection: {expected}")


studio.register()
try:
    ctx = bpy.context
    scene = ctx.scene
    rejects(lambda: plan(scene), "Add a floor")
    bpy.ops.zen_baan.add_floor(key="loft", elevation=3)
    bpy.ops.mesh.primitive_cube_add(location=(0, 0, 3.1))
    bpy.ops.zen_baan.add_marker(kind="Room", key="den")
    room = ctx.object
    bpy.ops.zen_baan.add_marker(kind="Light", key="work")
    lamp = ctx.object
    lamp.location = (1, 0.5, 5.25)
    lamp.zen_baan.room = "wrong"
    rejects(lambda: plan(scene), "no room")
    lamp.zen_baan.room = ""
    for key in ("gate", "gate_switch", "gate_lock", "gate_latch_problem"):
        lamp.zen_baan.key = key
        rejects(lambda: plan(scene), "lower-case ID")
    lamp.zen_baan.key = ""
    lamp.name = "Custom lamp"
    lamp.zen_baan.role = "LIGHT"
    lamp.zen_baan.key = "task"
    second = studio.add_marker(ctx.collection, "Light", "task", (0, 0, 4))
    rejects(lambda: plan(scene), "duplicate light")
    second.zen_baan.key = "other"
    room.rotation_euler.z = 0.5
    ctx.view_layer.update()
    rejects(lambda: plan(scene), "world axes")
    room.rotation_euler.z = 0
    ctx.view_layer.update()
    scene.frame_set(22)
    with tempfile.TemporaryDirectory() as tmp:
        for baked in (False, True):
            scene.zen_baan.slug = "studio" if baked else "standard"
            scene.zen_baan.bake = baked
            scene.zen_baan.resolution = 64
            path = studio.export_home(ctx, tmp)
            data = json.loads((path / "house.json").read_text())
            floor = data["floors"][0]
            assert floor["rooms"][0]["bounds"] == [-2, -1.5, 2, 1.5]
            zone = next(z for z in floor["zones"] if z["id"] == "task")
            assert zone["at"] == [1, 2.25, -0.5] and zone["room"] == "den"
            assert floor["elevation"] == 3
            assert floor["camera"]["target"] == [0, 3.1, 0]
            doc, _ = studio.exporter.unpack(path / "loft.glb")
            assert len(doc["meshes"]) == 1  # startup cube stayed out
            assert ("bake" in floor) == baked
            assert ("_SUN" in doc["meshes"][0]["primitives"][0]["attributes"]) == baked
            assert (path / "loft-bake.png").exists() == baked
            rejects(lambda: studio.export_home(ctx, tmp), "exists")
            assert ctx.scene.frame_current == 22 and ctx.active_object == lamp
        scene.zen_baan.slug = "bad"
        bad = studio.add_marker(ctx.collection, "Gate", "dummy", (0, 0, 0))
        bad.zen_baan.clip = "missing_action"
        rejects(lambda: studio.export_home(ctx, tmp), "missing Action")
        assert not (Path(tmp) / "bad").exists()
        assert not list(Path(tmp).glob(".zen_baan_*"))
    print("Zen Baan layout, standard GLB, bake, selection and validation passed")
finally:
    studio.unregister()
