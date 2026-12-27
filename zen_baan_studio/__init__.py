# SPDX-License-Identifier: GPL-3.0-or-later
"""Zen Baan Studio. Open the 3D Viewport sidebar with N."""

import bpy
from bpy.props import (
    BoolProperty,
    EnumProperty,
    FloatProperty,
    FloatVectorProperty,
    IntProperty,
    PointerProperty,
    StringProperty,
)
from bpy.types import Operator, Panel, PropertyGroup

from .exporter import export_home
from .model import FLOOR, ROLES, identify, plan, valid_id


class ZB_House(PropertyGroup):
    slug: StringProperty(name="Folder ID", default="home")
    label: StringProperty(name="House name")
    bake: BoolProperty(
        name="Bake sunlight and shadows",
        description="Studio profile for solid-color models",
    )
    resolution: IntProperty(
        name="Map size", default=192, min=64, max=512, subtype="PIXEL"
    )


class ZB_Floor(PropertyGroup):
    elevation: FloatProperty(
        name="Base Z",
        unit="LENGTH",
        description="World Z of this floor's walking surface",
    )
    label: StringProperty(name="Floor name")


class ZB_Object(PropertyGroup):
    role: EnumProperty(
        name="Role",
        items=[
            ("AUTO", "From name", "Use a ZB_ prefix or export as ordinary geometry"),
            ("MODEL", "Model", "Ordinary geometry or an unmarked object"),
        ]
        + [(code, label, "") for label, code in ROLES.items()],
    )
    key: StringProperty(name="ID")
    label: StringProperty(name="Display name")
    room: StringProperty(
        name="Room ID", description="Blank uses the room under this marker"
    )
    tint: FloatVectorProperty(
        name="Color",
        subtype="COLOR_GAMMA",
        size=3,
        min=0,
        max=1,
        default=(1, 0.84, 0.63),
    )
    radius: FloatProperty(name="Range", unit="LENGTH", min=0.1, max=100, default=5)
    intensity: FloatProperty(name="Intensity", min=0.01, max=500, default=5)
    rgb: BoolProperty(name="Follow RGB color")
    width: FloatProperty(name="Width", unit="LENGTH", min=0.01, default=1.3)
    height: FloatProperty(name="Height / depth", unit="LENGTH", min=0.01, default=0.72)
    clip: StringProperty(name="Action")


def active_floor(ctx):
    for floor in ctx.scene.collection.children:
        if floor.name.startswith(FLOOR) and (
            ctx.collection == floor or ctx.collection in list(floor.children_recursive)
        ):
            return floor


def activate(context, coll):
    context.view_layer.active_layer_collection = (
        context.view_layer.layer_collection.children[coll.name]
    )


def add_marker(coll, kind, key, location):
    obj = bpy.data.objects.new("ZB_" + kind + "_" + key, None)
    coll.objects.link(obj)
    obj.location = location
    obj.empty_display_type = {"Room": "CUBE", "Light": "SPHERE"}.get(kind, "PLAIN_AXES")
    obj.empty_display_size = 1 if kind == "Room" else 0.14
    if kind == "Room":
        obj.scale = (2, 1.5, 0.08)
    if kind == "Stove":
        obj.zen_baan.width = 0.68
        obj.zen_baan.height = 0.58
    return obj


class ZB_OT_Floor(Operator):
    bl_idname = "zen_baan.add_floor"
    bl_label = "Add Floor"
    bl_options = {"REGISTER", "UNDO"}
    key: StringProperty(name="Floor ID", default="ground")
    elevation: FloatProperty(name="Base Z", unit="LENGTH")

    def invoke(self, ctx, event):
        heights = [
            c.zen_baan.elevation
            for c in ctx.scene.collection.children
            if c.name.startswith(FLOOR)
        ]
        if heights:
            self.key = "upper" if len(heights) == 1 else f"floor_{len(heights) + 1}"
            self.elevation = max(heights) + 3
        return ctx.window_manager.invoke_props_dialog(self)

    def execute(self, ctx):
        try:
            valid_id(self.key, "Floor")
            if bpy.data.collections.get(FLOOR + self.key):
                raise ValueError("Choose a unique floor ID")
        except ValueError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        coll = bpy.data.collections.new(FLOOR + self.key)
        coll.zen_baan.elevation = self.elevation
        ctx.scene.collection.children.link(coll)
        activate(ctx, coll)
        return {"FINISHED"}


class ZB_OT_Marker(Operator):
    bl_idname = "zen_baan.add_marker"
    bl_label = "Add Marker at Cursor"
    bl_options = {"REGISTER", "UNDO"}
    kind: EnumProperty(
        name="Type", items=[(k, k, "") for k in ("Room", "Light", "TV", "Stove")]
    )
    key: StringProperty(name="ID")

    @classmethod
    def poll(cls, ctx):
        return ctx.mode == "OBJECT" and active_floor(ctx) is not None

    def invoke(self, ctx, event):
        return ctx.window_manager.invoke_props_dialog(self)

    def execute(self, ctx):
        floor = active_floor(ctx)
        try:
            valid_id(self.key, "Marker")
            if bpy.data.objects.get("ZB_" + self.kind + "_" + self.key):
                raise ValueError("Choose a unique marker ID")
        except ValueError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        p = ctx.scene.cursor.location.copy()
        if self.kind == "Room":
            p.z = floor.zen_baan.elevation + 0.08
        if self.kind == "Light" and p.z <= floor.zen_baan.elevation + 0.2:
            p.z = floor.zen_baan.elevation + 2.35
        obj = add_marker(floor, self.kind, self.key, p)
        for item in ctx.selected_objects:
            item.select_set(False)
        obj.select_set(True)
        ctx.view_layer.objects.active = obj
        return {"FINISHED"}


class ZB_OT_Check(Operator):
    bl_idname = "zen_baan.validate"
    bl_label = "Check Layout"

    def execute(self, ctx):
        try:
            valid_id(ctx.scene.zen_baan.slug, "House")
            ctx.view_layer.update()
            floors = plan(ctx.scene)
        except ValueError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        rooms = sum(len(f["rooms"]) for _, f in floors)
        lamps = sum(len(f["zones"]) for _, f in floors)
        self.report(
            {"INFO"},
            f"{len(floors)} floors, {rooms} rooms, {lamps} lights. Export also checks GLBs and clips.",
        )
        return {"FINISHED"}


class ZB_OT_Export(Operator):
    bl_idname = "zen_baan.export"
    bl_label = "Export House"
    bl_description = "Choose a parent directory. A new folder will be created inside it"
    directory: StringProperty(name="Parent directory", subtype="DIR_PATH")
    filter_folder: BoolProperty(default=True, options={"HIDDEN"})

    def invoke(self, ctx, event):
        ctx.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, ctx):
        if not self.directory:
            self.report({"ERROR"}, "Choose a parent folder")
            return {"CANCELLED"}
        try:
            path = export_home(ctx, bpy.path.abspath(self.directory))
        except (OSError, ValueError, RuntimeError) as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        self.report({"INFO"}, f"Exported {path}")
        return {"FINISHED"}


class ZB_OT_Demo(Operator):
    bl_idname = "zen_baan.demo"
    bl_label = "Open Starter House"
    bl_description = "Create a two-floor example in a new scene. Use a fresh file to avoid name collisions"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, ctx):
        from .starter import create

        if any(c.name.startswith(FLOOR) for c in bpy.data.collections):
            self.report(
                {"ERROR"}, "Open a fresh file first. A Zen Baan floor already exists"
            )
            return {"CANCELLED"}
        scene = bpy.data.scenes.new("Courtyard")
        ctx.window.scene = scene
        create(scene)
        activate(ctx, scene.collection.children[0])
        return {"FINISHED"}


class ZB_PT_Home(Panel):
    bl_label = "Zen Baan Studio"
    bl_idname = "ZB_PT_home"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Zen Baan"

    def draw(self, ctx):
        ui = self.layout
        ui.use_property_split = True
        ui.use_property_decorate = False
        house = ctx.scene.zen_baan
        ui.prop(house, "label")
        ui.prop(house, "slug")
        if not any(c.name.startswith(FLOOR) for c in ctx.scene.collection.children):
            ui.operator("zen_baan.demo", icon="HOME")
        ui.operator("zen_baan.add_floor", icon="OUTLINER_COLLECTION")
        floor = active_floor(ctx)
        if floor:
            box = ui.box()
            box.label(text=floor.name, icon="OUTLINER_COLLECTION")
            box.prop(floor.zen_baan, "label")
            box.prop(floor.zen_baan, "elevation")
            row = box.row(align=True)
            for k in ("Room", "Light", "TV", "Stove"):
                row.operator("zen_baan.add_marker", text=k).kind = k
        else:
            ui.label(text="Select a floor in the Outliner")
        obj = ctx.active_object
        if obj:
            box = ui.box()
            box.label(text=obj.name, icon="OBJECT_DATA")
            role, ident = identify(obj)
            p = obj.zen_baan
            box.prop(p, "role")
            if role in {"ROOM", "LIGHT"}:
                if p.role == "AUTO":
                    box.label(text=f"{role.title()}  /  {ident}")
                box.prop(p, "key")
                box.prop(p, "label")
            if role in {"LIGHT", "STOVE", "TV"}:
                box.prop(p, "room")
            if role == "LIGHT":
                for attr in ("tint", "radius", "intensity", "rgb"):
                    box.prop(p, attr)
            if role in {"TV", "STOVE"}:
                box.prop(p, "width")
                box.prop(p, "height", text="Depth" if role == "STOVE" else "Height")
            if role in {"GATE", "VEHICLE"}:
                box.prop_search(p, "clip", bpy.data, "actions")
        ui.prop(house, "bake")
        if house.bake:
            ui.prop(house, "resolution")
            ui.label(text="Solid colors • rigid meshes")
        ui.operator("zen_baan.validate", icon="CHECKMARK")
        ui.operator("zen_baan.export", icon="EXPORT")


CLASSES = (
    ZB_House,
    ZB_Floor,
    ZB_Object,
    ZB_OT_Floor,
    ZB_OT_Marker,
    ZB_OT_Check,
    ZB_OT_Export,
    ZB_OT_Demo,
    ZB_PT_Home,
)


def register():
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.zen_baan = PointerProperty(type=ZB_House)
    bpy.types.Collection.zen_baan = PointerProperty(type=ZB_Floor)
    bpy.types.Object.zen_baan = PointerProperty(type=ZB_Object)


def unregister():
    del (
        bpy.types.Object.zen_baan,
        bpy.types.Collection.zen_baan,
        bpy.types.Scene.zen_baan,
    )
    for cls in reversed(CLASSES):
        bpy.utils.unregister_class(cls)
