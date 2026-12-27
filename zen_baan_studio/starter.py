# SPDX-License-Identifier: GPL-3.0-or-later
"""An original, editable two-storey courtyard example. No external assets."""

import math
import bmesh
import bpy
from . import add_marker


def create(scene):
    scene.zen_baan.slug = "courtyard"
    scene.zen_baan.label = "Courtyard"
    scene.zen_baan.bake = True
    scene.unit_settings.system = "METRIC"
    scene.render.fps = 24
    scene.frame_end = 49
    palette = {}

    def material(color):
        if color not in palette:
            mat = bpy.data.materials.new("Courtyard " + color)
            rgb = [(int(color[i : i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4)]
            mat.diffuse_color = (*rgb, 1)
            mat.roughness = 0.72
            shader = mat.node_tree.nodes.get("Principled BSDF")
            shader.inputs["Base Color"].default_value = (*rgb, 1.0)
            shader.inputs["Roughness"].default_value = 0.72
            palette[color] = mat
        return palette[color]

    oak = "BA8050"
    walnut = "70442A"
    canvas = "F7F0D9"
    stone = "DCCBAE"
    coal = "283837"
    leaf = "408560"
    sage = "739C86"
    clay = "CE6E45"
    brass = "D9A059"
    sky = "A3C8D1"

    def floor(key, title, z):
        col = bpy.data.collections.new("ZB_Floor_" + key)
        scene.collection.children.link(col)
        col.zen_baan.elevation = z
        col.zen_baan.label = title
        return col

    cache = {}

    def block(name, x, y, z, w, d, h, color, bevel=0.012, shape="box", angle=0):
        key = (w, d, h, color, bevel, shape)
        if key not in cache:
            bm = bmesh.new()
            if shape == "box":
                bmesh.ops.create_cube(bm, size=1.0)
            elif shape == "pot":
                bmesh.ops.create_cone(
                    bm, cap_ends=True, segments=24, radius1=0.4, radius2=0.5, depth=1
                )
            else:
                bmesh.ops.create_icosphere(bm, radius=0.5, subdivisions=2)
            bmesh.ops.scale(bm, vec=(w, d, h), verts=list(bm.verts))
            if bevel and shape == "box":
                bmesh.ops.bevel(
                    bm,
                    geom=list(bm.edges),
                    offset=min(bevel, min(w, d, h) * 0.39),
                    segments=3,
                    affect="EDGES",
                )
            bm.normal_update()
            mesh = bpy.data.meshes.new(name)
            bm.to_mesh(mesh)
            bm.free()
            mesh.materials.append(material(color))
            cache[key] = mesh
        obj = bpy.data.objects.new(name, cache[key])
        coll.objects.link(obj)
        obj.location = (x, y, z + coll.zen_baan.elevation)
        obj.rotation_euler.z = math.radians(angle)
        return obj

    def marker(kind, key, x, y, z):
        obj = add_marker(coll, kind, key, (x, y, z + coll.zen_baan.elevation))
        obj.hide_render = True
        return obj

    def room(key, label, x, y, w, d):
        obj = marker("Room", key, x, y, 0.07)
        obj.scale = (w / 2, d / 2, 0.07)
        obj.zen_baan.label = label

    def lamp(key, title, x, y, z=2.35):
        light = marker("Light", key, x, y, z)
        light.zen_baan.label = title
        return light

    def plant(x, y, z=0, s=1):
        block(
            "Planter",
            x,
            y,
            z + 0.2 * s,
            0.51 * s,
            0.51 * s,
            0.4 * s,
            canvas,
            shape="pot",
        )
        for i in range(9):
            a = i * 2.4
            obj = block(
                "Leaf",
                x + s * 0.175 * math.cos(a),
                y + s * 0.175 * math.sin(a),
                z + s * (0.54 + 0.17 * (i % 3)),
                s * 0.22,
                s * 0.12,
                s * 0.65,
                [leaf, "8EA851", "335F49"][i % 3],
                shape="leaf",
            )
            obj.rotation_euler.z = a
            obj.rotation_euler.y = 0.95 - 0.35 * (i % 3)

    def shell(w, d, cy):
        block("Plinth", 0, cy, -0.14, w + 0.12, d + 0.12, 0.24, walnut, 0.03)
        for i in range(16):
            block(
                "Ash flooring",
                0,
                cy - d / 2 + (i + 0.5) * d / 16,
                -0.012,
                w,
                d / 16 - 0.007,
                0.024,
                ["D6A875", "DFB886", "E8BF8D", "D9AF83"][i % 4],
                0.002,
            )
        block("Rear wall", 0, cy + d / 2, 1.21, w, 0.16, 2.42, canvas)
        block("West wall", -w / 2, cy, 1.21, 0.16, d, 2.42, canvas)
        block("Cut wall", w / 2, cy, 0.22, 0.12, d, 0.44, canvas)
        block("Sill", w / 2, cy, 0.45, 0.15, d, 0.035, oak)
        for x in [-1.8, 1.8]:
            block("Window recess", x, cy + d / 2 - 0.094, 1.57, 2.43, 0.04, 1.44, coal)
            for i in range(3):
                block(
                    "Glazing",
                    x + 0.79 * (i - 1),
                    cy + d / 2 - 0.12,
                    1.57,
                    0.75,
                    0.025,
                    1.34,
                    sky,
                )
            block("Oak sill", x, cy + d / 2 - 0.17, 0.83, 2.56, 0.24, 0.075, oak)

    coll = floor("ground", "Garden level", 0)
    shell(8, 5.3, 0.35)
    room("living", "Living room", -1.95, 0.35, 4.1, 5.3)
    room("kitchen", "Kitchen", 2.05, 0.35, 3.9, 5.3)
    room("garden", "Courtyard", 0, -3.43, 8, 2.26)
    lamp("reading", "Reading light", -2.35, 0.45)
    lamp("dining", "Dining light", 1.58, -0.15)
    lamp("worktop", "Kitchen counter", 2.92, 1.9)
    lamp("path", "Garden path", 0, -3.2, 1.45)
    block("Rug", -2, 0.3, 0.026, 3.4, 3.35, 0.046, stone, 0.02)
    for x in [-3.27, -0.73]:
        block("Sofa arm", x, -0.85, 0.42, 0.25, 1.06, 0.62, sage, 0.095)
    block("Sofa base", -2, -0.85, 0.24, 2.52, 1.02, 0.35, "567F6D", 0.08)
    block("Sofa back", -2, -1.28, 0.62, 2.42, 0.27, 0.74, sage, 0.1)
    for x in [-2.58, -1.42]:
        block("Seat", x, -0.76, 0.46, 1.12, 0.73, 0.21, "94B39B", 0.08)
        block(
            "Cushion", x, -1.07, 0.78, 1.09, 0.23, 0.53, "94B39B", 0.09
        ).rotation_euler.x = -0.14
    for x in [-2.87, -1.13]:
        block(
            "Pillow", x, -0.89, 0.76, 0.44, 0.24, 0.43, clay, 0.09, angle=14
        ).rotation_euler.y = 0.18
    block("Table base", -2, 0.48, 0.23, 0.96, 0.51, 0.38, walnut, 0.06)
    block("Table top", -2, 0.48, 0.45, 1.48, 0.84, 0.11, oak, 0.07)
    plant(-2.4, 0.53, 0.51, 0.33)
    block("Media unit", -1.96, 2.46, 0.28, 2.67, 0.55, 0.55, walnut, 0.035)
    for x in [-2.82, -1.96, -1.10]:
        block("Cabinet", x, 2.17, 0.3, 0.82, 0.04, 0.44, oak)
    block("Screen base", -1.95, 2.36, 0.59, 0.8, 0.28, 0.07, coal)
    block("TV", -1.95, 2.36, 1.14, 1.83, 0.095, 1.05, "111921")
    panel = marker("TV", "den", -1.95, 2.305, 1.14)
    panel.zen_baan.width = 1.77
    panel.zen_baan.height = 0.99
    plant(-3.53, 1.95)
    for y in (-0.95, 0.18):
        block("Frame", -3.88, y, 1.58, 0.06, 0.92, 1.12, walnut)
        block("Mat", -3.84, y, 1.58, 0.03, 0.85, 1.05, canvas)
        block("Print", -3.81, y, 1.58, 0.03, 0.65, 0.75, clay if y < 0 else sage)
        block("Sun", -3.78, y + 0.1, 1.7, 0.025, 0.29, 0.29, brass, shape="leaf")
    block("Book", -1.72, 0.42, 0.52, 0.34, 0.23, 0.042, coal, angle=-12)
    block("Book", -1.72, 0.42, 0.56, 0.32, 0.23, 0.037, canvas, angle=4)
    block("Kitchen base", 2, 2.42, 0.45, 3.61, 0.87, 0.9, "365F55")
    for i in range(6):
        x = 0.5 + i * 0.60
        block("Panel", x, 1.96, 0.46, 0.57, 0.04, 0.82, "557762")
        block("Handle", x, 1.93, 0.72, 0.22, 0.038, 0.035, brass)
    block("Counter", 2, 2.4, 0.93, 3.73, 0.98, 0.09, canvas)
    block("Extractor", 2.84, 2.58, 1.95, 0.94, 0.66, 0.15, coal)
    block("Flue", 2.84, 2.76, 2.18, 0.36, 0.31, 0.42, coal)
    block("Hob", 2.84, 2.34, 1, 0.74, 0.64, 0.052, coal)
    marker("Stove", "hob", 2.84, 2.34, 1.032)
    for x in [2.68, 3]:
        for y in [2.19, 2.49]:
            block("Burner", x, y, 1.027, 0.24, 0.24, 0.005, "555B57", shape="pot")
    block("Basin", 1.23, 2.41, 0.992, 0.91, 0.55, 0.04, "829892", 0.04)
    block("Tap", 1.23, 2.71, 1.14, 0.055, 0.055, 0.35, brass)
    block("Spout", 1.23, 2.6, 1.31, 0.055, 0.27, 0.055, brass)
    block("Kitchen island", 1.98, 0.1, 0.46, 2.32, 0.97, 0.92, oak, 0.05)
    block("Stone top", 1.98, 0, 0.96, 2.6, 1.34, 0.12, canvas, 0.055)
    plant(2.89, 0.18, 1.02, 0.43)
    for x in [1.3, 2.53]:
        block("Stool", x, -0.94, 0.36, 0.33, 0.33, 0.7, walnut, shape="pot")
        block("Stool seat", x, -0.94, 0.74, 0.53, 0.53, 0.11, clay, shape="pot")
    block("Garden", 0, -3.46, -0.14, 8.1, 2.25, 0.26, "769352")
    for x in (-3.3, -2.54, 2.6, 3.41):
        plant(x, -3.48, s=1.33 if abs(x) > 3 else 0.88)
    for y in (-2.65, -3.39, -4.13):
        block("Paver", 0, y, 0.014, 2.16, 0.64, 0.057, stone)
    for x in (-3.95, -1.18, 1.18, 3.95):
        block("Post", x, -4.52, 0.57, 0.18, 0.19, 1.14, canvas)
    for x in (-2.58, 2.58):
        block("Garden wall", x, -4.52, 0.36, 2.67, 0.12, 0.73, canvas)
    gate = block("ZB_Gate_front", 0, -4.54, 0.48, 2.18, 0.08, 0.89, coal, 0.025)
    for i in range(15):
        slat = block("Slat", 0.14 * (i - 7), -0.052, 0, 0.074, 0.025, 0.8, oak)
        slat.parent = gate
    gate.keyframe_insert(data_path="location", frame=1)
    gate.location.x = 2.32
    gate.keyframe_insert(data_path="location", frame=49)
    gate.animation_data.action.name = "Front_Open"
    gate.zen_baan.clip = gate.animation_data.action.name
    scene.frame_set(1)

    coll = floor("upper", "Upper floor", 3)
    shell(7.2, 4.6, 0.7)
    room("sleep", "Bedroom", 0, 0.7, 7.2, 4.6)
    lamp("bedside", "Bedside lights", -1.25, 1.61)
    lamp("study", "Desk lamp", 2.25, 1.73)
    block("Woven rug", -1, 0.44, 0.03, 3.77, 3.46, 0.05, stone)
    block("Bed frame", -1, 0.76, 0.27, 2.57, 3.35, 0.42, walnut, 0.035)
    block("Headboard", -1, 2.51, 0.71, 2.69, 0.13, 1.34, oak, 0.045)
    block("Mattress", -1, 0.74, 0.6, 2.43, 3.21, 0.36, canvas, 0.092)
    block("Duvet", -1, 0.28, 0.817, 2.51, 2.37, 0.23, "FFF9EA", 0.088)
    block("Throw", -1, -0.34, 0.952, 2.52, 0.7, 0.085, sage, 0.04)
    for x in (-1.6, -0.4):
        block("Pillow", x, 1.92, 0.895, 1.07, 0.66, 0.24, canvas, 0.106)
    for x in (-2.83, 0.83):
        block("Nightstand", x, 2.05, 0.4, 0.69, 0.69, 0.77, oak, 0.04)
        block("Lamp base", x, 2.05, 0.99, 0.10, 0.1, 0.42, brass, shape="pot")
        block("Shade", x, 2.05, 1.28, 0.44, 0.44, 0.37, canvas, shape="pot")
    block("Desk", 2.46, 2.22, 0.76, 1.76, 0.8, 0.11, oak)
    for x in (1.7, 3.22):
        block("Desk side", x, 2.22, 0.37, 0.08, 0.76, 0.74, walnut)
    block("Chair", 2.38, 1.33, 0.36, 0.62, 0.6, 0.69, clay, 0.11)
    block("Back", 2.38, 1.08, 0.81, 0.62, 0.12, 0.58, clay, 0.05)
    plant(2.95, -0.84, s=1.38)
    block("Balcony", 0, -2.06, -0.074, 7.25, 0.88, 0.148, oak)
    block("Rail", 0, -2.48, 0.92, 7.22, 0.08, 0.086, coal)
    for i in range(25):
        block("Spindle", 0.3 * (i - 12), -2.48, 0.46, 0.039, 0.038, 0.92, coal)
    scene.frame_set(1)
