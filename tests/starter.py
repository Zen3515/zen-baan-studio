"""Generate a standalone starter .blend and card package in a new directory."""

import bpy
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import zen_baan_studio as studio

out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
out.mkdir(exist_ok=False, parents=True)
studio.register()
assert bpy.ops.zen_baan.demo() == {"FINISHED"}
assert bpy.ops.zen_baan.validate() == {"FINISHED"}
from mathutils import Vector

for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        view = area.spaces.active
        view.shading.color_type = "MATERIAL"
        view.shading.show_cavity = True
        view.overlay.show_extras = False
        view.region_3d.view_location = (0, -0.6, 2.1)
        view.region_3d.view_rotation = Vector((-1, 1, -1)).to_track_quat("-Z", "Y")
        view.region_3d.view_distance = 16
        view.region_3d.view_perspective = "ORTHO"
bpy.ops.wm.save_as_mainfile(filepath=str(out / "Courtyard.blend"))
assert bpy.ops.zen_baan.export(directory=str(out)) == {"FINISHED"}
studio.unregister()
