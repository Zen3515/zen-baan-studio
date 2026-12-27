# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a private scene with the checked-out Studio source. See WORKFLOW.md."""

import runpy
import sys
from pathlib import Path

import bpy


def main():
    if not bpy.app.background:
        raise RuntimeError("Use a fresh background Blender process")
    args = sys.argv[sys.argv.index("--") + 1 :]
    if len(args) != 3:
        raise ValueError("Expected STUDIO_ROOT HOUSE_SCRIPT NEW_OUTPUT_DIRECTORY")
    studio_root, script, out = [Path(arg).resolve() for arg in args]
    if not (studio_root / "zen_baan_studio" / "blender_manifest.toml").is_file():
        raise ValueError("Point STUDIO_ROOT at the Zen Baan Studio source checkout")
    if not script.is_file() or script.suffix != ".py":
        raise ValueError("Expected your private house_scene.py")
    if out.exists():
        raise FileExistsError(f"Use a new revision folder. {out} already exists")

    # This is a disposable background process. Never load or overwrite a user's .blend.
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sys.path.insert(0, str(studio_root))
    import zen_baan_studio as studio

    studio.register()
    try:
        scene = bpy.context.scene
        scene.unit_settings.system = "METRIC"
        scene.unit_settings.scale_length = 1.0
        sys.path.insert(1, str(script.parent))
        build = runpy.run_path(str(script)).get("build")
        if not callable(build):
            raise TypeError("Define build(scene, studio) in your house script")
        build(scene, studio)
        if bpy.context.scene != scene:
            raise ValueError("Build in the supplied scene")
        scene.frame_set(scene.frame_start)
        bpy.context.view_layer.update()
        if bpy.ops.zen_baan.validate() != {"FINISHED"}:
            raise RuntimeError("Studio layout check failed")
        out.mkdir(parents=True, exist_ok=False)
        blend = out / (scene.zen_baan.slug + ".blend")
        if bpy.ops.wm.save_as_mainfile(filepath=str(blend)) != {"FINISHED"}:
            raise RuntimeError("Blender could not save the scene")
        house = studio.export_home(bpy.context, out)
        print("Editable source", blend)
        print("Studio export", house)
    finally:
        studio.unregister()


if __name__ == "__main__":
    main()
