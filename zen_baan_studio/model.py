# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the 0.5.x house manifest from Blender collections. No HA credentials."""

import math
import re


FLOOR = "ZB_Floor_"
ROLES = {
    "Room": "ROOM",
    "Light": "LIGHT",
    "TV": "TV",
    "Stove": "STOVE",
    "Gate": "GATE",
    "Vehicle": "VEHICLE",
}
RESERVED = {
    "gate",
    "gate_switch",
    "gate_lock",
    "gate_latch_problem",
    "vehicle",
    "sky",
    "sun",
    "constructor",
    "prototype",
    "__proto__",
}


def valid_id(key, source):
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,47}", key) or key in RESERVED:
        raise ValueError(
            f"{source} — use a unique lower-case ID starting with a letter, e.g. living_main (max 48 characters)"
        )
    return key


def identify(obj):
    fields = obj.name.split("_", 2)
    prefix = len(fields) == 3 and fields[0] == "ZB" and fields[1] in ROLES
    props = obj.zen_baan
    role = props.role
    if role == "AUTO":
        role = ROLES[fields[1]] if prefix else "MODEL"
    key = props.key or (fields[2].lower() if prefix else "")
    return role, key


def rounded(values):
    return [round(v, 5) for v in values]


def point(obj, base):
    x, y, z = obj.matrix_world.translation
    return rounded((x, z - base, -y))


def room_box(obj):
    if obj.type != "EMPTY" or obj.empty_display_type != "CUBE":
        raise ValueError(f"{obj.name} — use a Cube Empty for a room")
    m = obj.matrix_world
    if any(abs(m[i][j]) > 0.0001 for i in range(3) for j in range(3) if i != j):
        raise ValueError(
            f"{obj.name} — room boxes must follow world axes. Clear rotation"
        )
    x, y, _ = m.translation
    dx, dy, _ = m.to_scale() * obj.empty_display_size
    if min(dx, dy) < 0.01:
        raise ValueError(f"{obj.name} — make the room wider than 2 cm")
    return rounded((x - dx, -y - dy, x + dx, -y + dy))


def room_for(rooms, obj, at):
    explicit = obj.zen_baan.room
    if explicit:
        if explicit not in rooms:
            raise ValueError(f"{obj.name} — no room {explicit} on this floor")
        return rooms[explicit]
    matches = []
    for room in rooms.values():
        x, z, X, Z = room["bounds"]
        if x <= at[0] < X and z <= at[2] < Z:
            matches.append(room)
    if len(matches) == 1:
        return matches[0]
    if not rooms and identify(obj)[0] == "LIGHT":
        return None
    raise ValueError(f"{obj.name} — place the marker in one room or set Room ID")


def plan(scene):
    if abs(scene.unit_settings.scale_length - 1) > 1e-5:
        raise ValueError(
            "Set Scene Units → Unit Scale to 1 (one Blender unit per metre)"
        )
    collections = [c for c in scene.collection.children if c.name.startswith(FLOOR)]
    if not collections:
        raise ValueError("Add a floor or name a top-level collection ZB_Floor_ground")
    result = []
    seen = set()
    objects = set()
    bases = set()

    def unique(kind, key, source):
        valid_id(key, source)
        if (kind, key) in seen:
            raise ValueError(f"{source} — duplicate {kind} ID {key} in the house")
        seen.add((kind, key))

    for coll in sorted(collections, key=lambda c: c.zen_baan.elevation):
        key = coll.name[len(FLOOR) :]
        unique("floor", key, coll.name)
        base = round(coll.zen_baan.elevation, 5)
        if base in bases:
            raise ValueError(f"{coll.name} — set a distinct floor elevation")
        bases.add(base)
        floor = dict(
            id=key,
            name=coll.zen_baan.label or key.replace("_", " ").title(),
            model=key + ".glb",
            elevation=base,
            zones=[],
        )
        rooms = {}
        markers = []
        if not any(o.type == "MESH" and o.data.polygons for o in coll.all_objects):
            raise ValueError(f"{coll.name} — add at least one mesh with faces")
        for obj in sorted(coll.all_objects, key=lambda o: o.name):
            if obj in objects:
                raise ValueError(f"{obj.name} — link each object to one floor only")
            objects.add(obj)
            if obj.parent and obj.parent.name not in coll.all_objects:
                raise ValueError(
                    f"{obj.name} — keep parent and child in the same floor"
                )
            if obj.instance_type == "COLLECTION":
                raise ValueError(
                    f"{obj.name} — make collection instances real before exporting"
                )
            role, ident = identify(obj)
            if role == "MODEL":
                continue
            p = obj.zen_baan
            title = p.label or ident.replace("_", " ").title()
            if role == "ROOM":
                unique("room", ident, obj.name)
                rooms[ident] = dict(id=ident, name=title, bounds=room_box(obj))
            elif role in {"GATE", "VEHICLE"}:
                unique("motion", role.lower() + "_default", obj.name)
                if not p.clip.strip():
                    raise ValueError(
                        f"{obj.name} — select the opening or departure Action"
                    )
                floor[role.lower()] = dict(node=obj.name, clip=p.clip.strip())
            else:
                if obj.type != "EMPTY" and not (
                    role == "LIGHT" and obj.type == "LIGHT"
                ):
                    raise ValueError(
                        f"{obj.name} — place a separate Empty to mark this fixture"
                    )
                markers.append((role, ident, title, obj))
        for role, ident, title, obj in markers:
            at = point(obj, base)
            room = room_for(rooms, obj, at)
            p = obj.zen_baan
            if role == "LIGHT":
                unique("light", ident, obj.name)
                zone = dict(
                    id=ident,
                    name=title,
                    at=at,
                    radius=round(p.radius, 3),
                    intensity=round(p.intensity, 3),
                    color="#" + "".join(f"{round(v * 255):02x}" for v in p.tint),
                )
                if p.rgb:
                    zone["rgb"] = True
                if room:
                    zone.update(room=room["id"], bounds=[room["bounds"]])
                floor["zones"].append(zone)
            else:
                kind = role.lower()
                fixtures = room.setdefault("fixtures", {})
                if kind in fixtures:
                    raise ValueError(
                        f"{obj.name} — Zen Baan 0.5 allows one {kind} per room. Use separate rooms"
                    )
                fixtures[kind] = at
                yaw = math.degrees(obj.matrix_world.to_euler().z)
                room.setdefault("surfaces", {})[kind] = rounded(
                    (p.width, p.height, yaw)
                )
        floor["rooms"] = list(rooms.values())
        result.append((coll, floor))
    return result
