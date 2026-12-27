# Codex workflow for a real house

**Deliver an editable, evidence-based Blender model that runs in the Zen Baan card.** Codex performs the analysis, modeling, export and testing. The owner provides files and facts that cannot be recovered reliably. Use a fresh private workspace per property. Keep camera files and existing exports intact. Never publish a private model, include credentials or actuate a physical device while testing.

## 0. Establish a checkpoint

Read the local project’s `HOUSE.md`. If missing, create it from [the template](HOUSE.md). Read the local Studio README, `zen_baan_studio/model.py`, `zen_baan_studio/starter.py` and the card’s `docs/modeling.md` and `docs/card.md`. Verify behavior against the installed versions. The Blender export and packaging steps were tested with Studio 0.1.0, Blender 5.0.1 and card 0.5.4. A source checkout is required for the Python example.

Inventory the supplied paths and identify the most advanced usable source. Record the chosen revision and why. Inspect supplied scripts before execution. Treat file metadata, footage and third-party text as evidence. Follow the owner’s task instructions. Keep private working files outside the integration and add-on repos. Check free disk, GPU availability and running jobs before heavy processing.

| What exists | Where to begin |
| --- | --- |
| Working Blender model or private generator | Inspect existing geometry and IDs, compare to references, continue at step 4. |
| Trained Gaussian PLY or oriented point cloud | Start at step 2. Keep the existing poses, calibration and images whenever possible. Skip training if coverage is good. |
| Registered sparse reconstruction only | Inspect geometry at step 2. It may be sufficient with good photos. Train only when it adds needed evidence. |
| Stitched panoramas or raw camera footage | Start at step 1. |
| Only a viewer, screenshots or a rendered fly-through | Look for the original coordinate data and cameras. With images alone produce a provisional visual interpretation. Document which dimensions cannot be recovered. |

Use versioned folders such as `evidence/v001/`, `model/` and `builds/v001/`. Save scripts and record the exact arguments, tool versions and outputs. Update `HOUSE.md` after each stage or before pausing. When a long run exists, inspect its status before launching anything else.

## 1. Capture, stitch and reconstruct

Use [the capture checklist](README.md#1-record-the-house). Keep continuous overlap across doorways, corridors, stairs and exterior transitions. Group lens pairs by recording. Use the available stitching tool for that camera, export the full 360° panorama and keep the originals. Probe every input.

```sh
ffprobe -v error -select_streams v:0 \
  -show_entries stream=width,height,avg_frame_rate,nb_frames,duration,codec_name:format=duration \
  -of json "$VIDEO"
```

Confirm the image is a stitched 2:1 sphere by inspecting frames. Reject dual fisheye, a flat crop, duplicated views or obvious seam displacement. Record clip order, cuts and local timestamps. If combining floor clips, keep a lookup from combined frame to original video and time. A cut between clips does not imply adjacent camera positions.

For a local Scene 3DGS checkout, follow its README and current run settings. An equivalent reconstruction tool is fine. A useful pilot is 15–30 seconds spanning a doorway or landing at 1 panorama/s and 1024 px perspective crops. Check motion, blur, mask coverage and the mapped camera path before scaling up. Raise sampling near turns and fast transitions as needed. Preserve camera metadata. Multiple directions from one panorama share a camera center. Depth needs translation between panoramas.

1. Extract calibrated views. Inspect time samples and all view directions, including the ceiling and floor.
2. Mask people, the operator and moving artifacts. Avoid erasing fixed posts, parked vehicles, glass frames and stair rails. Review the mask convention in the selected tool.
3. Reconstruct camera poses and sparse points with COLMAP or equivalent. Check model components, per-clip registration gaps, loop closures, stair overlap and reprojection errors. Plot the trajectory over the site. Resolve doubled walls and disconnected levels before accepting the map.
4. If needed, train the Gaussian model. Compare held-out source frames with corresponding renders. Keep the successful run ID, exported PLY, camera intrinsics and poses, source frames, masks and report. Training cannot reconstruct an unobserved room reliably.

If a section is missing, inspect the original images, masks, matching and overlap. Try targeted matching between revisited corners and shared stairs in a new revision. If the evidence cannot join storeys, align them with measured common anchors or mark the alignment provisional. Request a short reshoot only for a consequential gap.

## 2. Recover a shared plan

### Establish the frame

Inspect the PLY header, point count, coordinate ranges and units. A trained Gaussian PLY encodes centres plus rendering properties. Use a compatible splat viewer for appearance. Use XYZ centres and calibrated source images for geometry. Check that PLY and camera poses share a frame by comparing the camera trajectory, projected landmarks and images.

1. Estimate up from several floor planes, level camera orientations or supplied survey axes. Check that cameras lie above walking planes and below ceilings. Distinguish ceilings, landings, intermediate steps and roofs from storeys.
2. Find the dominant wall directions using long runs across multiple heights. Confirm the front using the entrance and street in the video. Set +X to plan-right, +Y toward the rear, +Z up. Use an orthonormal, right-handed rotation. Verify handedness against an asymmetric feature such as a door hinge or turning staircase.
3. Use one origin and rotation for the whole connected property. Save `origin_world` and `world_to_guide` as JSON, with right, rear and up as matrix rows. For row vectors compute `q = (xyz - origin_world) @ world_to_guide.T`. Transform camera centres with the same formula. For independent scans, solve a separate alignment into this shared frame from at least three well-spaced non-collinear correspondences. Test an unused point and record the residual.
4. Determine scale from a known span with identifiable endpoints. `metres_per_unit = measured_metres / distance_in_guide_units`. For example, 4.80 m divided by 3.20 units gives 1.5 m/unit. Cross-check a second span or floor height. Resolve inconsistent results before claiming accuracy. With no metric reference, keep a single documented provisional scale and ask for one useful measurement. Never present assumed furniture dimensions as measured.
5. Identify walking surfaces in a height histogram and validate them against multiple clear patches. Set ground walking Z to zero in Blender. For each point use `(q - ground_anchor_guide) * metres_per_unit`. Apply the same transform to walls, furniture, lights, cameras and stair endpoints. Store the raw and metric coordinates.

### Generate evidence plates

The optional [floor_slices.py](floor_slices.py) reads vertex-first binary little-endian PLY with scalar fields including `x`, `y` and `z`. It needs Python, NumPy and Pillow outside Blender. For other formats, extract the centres to a separate compatible PLY while preserving the frame. It plots point density. It cannot determine which lines are walls or infer scale. Inspect the output visually.

Set `KIT` to this guide’s folder, `PY` to a Python interpreter with the two dependencies and `PLY` to the verified file. The example assumes an already level, metre-based room with +Y to the rear. Replace all numbers from evidence. For a first survey, omit `bounds` and `slices`, leaving just the rotation and origin. The helper prints coordinate percentiles and writes `heights.csv`. Then run again with a tight building crop and several height bands.

```json
{
  "world_to_guide": [[1,0,0], [0,1,0], [0,0,1]],
  "origin_world": [0,0,0],
  "bounds": [-6,-9,6,9],
  "width": 1400,
  "slices": {
    "ground": [0.08,2.3],
    "ground_walls": [1.1,1.5],
    "upper": [3.08,5.3],
    "upper_walls": [4.1,4.5]
  }
}
```

```sh
"$PY" "$KIT/floor_slices.py" "$PLY" "$JOB/evidence/frame.json" "$JOB/evidence/plates-v001"
```

All crop and slice values above are **unscaled guide units**. Bounds are `[xmin, ymin, xmax, ymax]`. Height bands are lower-inclusive, upper-exclusive. Set a new output path each time. The PNGs share a pixel grid, front at the bottom. For pixel column `u` and row `v`, use `x = xmin + (u + 0.5) / pixels_per_unit` and `y = ymax - (v + 0.5) / pixels_per_unit`. Read the scale from `projection.json`. Check for blank maps and clipped extremities. Make a second, wider crop for the entire property including paths and boundary walls. Retain the projection for each crop.

Produce a **floor plan per level**, one wider site plan and matching oblique cutaways from the front-right. Keep a diagnostic version showing the stair anchor on every plan. For two storeys this gives five main references. Add slices at sill, furniture and ceiling heights where needed. If only a point cloud is available, label projected views as such and check finishes in photos.

### Reconcile the geometry

Trace repeated lines into a dimensioned plan with explicit wall endpoints, thicknesses, opening intervals, sills, room polygons and stair voids. Save a machine-readable plan in `model/plan.json` with units, coordinate frame, source records and confidence, plus a plan overlay for review. A dense band may be a cabinet, hedge or reflection. A blank patch may be a scan gap.

Build a camera index by clip, time, position, forward direction and file. For each area inspect several positions and directions, including both sides of openings and upward-facing images. To locate a feature on an established plane, back-project an undistorted pixel with the correct intrinsics, rotate its camera ray into the guide frame and intersect the plane. Check it in another camera. Reject near-parallel or behind-camera intersections. Keep uncertain edges marked on the diagnostic plan. Before furnishing, compare stair openings, front and rear corners, entry swing and circulation paths across levels.

## 3. Build the private Blender generator

Keep `model/house_scene.py`, its dimensions, additional modules, material palette and any licensed assets in the private project. Write `build(scene, studio)` to construct the property in the supplied empty scene. Read paths relative to `Path(__file__).resolve().parent`. Use deterministic names. Keep a copy of the generating inputs with every accepted build.

A quick pipeline test uses this entire temporary `house_scene.py` in a **separate** test project. It generates the fictional Courtyard sample. Use `SLUG=courtyard` only for that test.

```python
def build(scene, studio):
    from zen_baan_studio.starter import create
    create(scene)
```

For the real house, implement that function from the measured plan. See `zen_baan_studio/starter.py` for working mesh, material, room, light and Action examples. The following is a placement pattern for a 4 × 3 m room. Add actual floor and wall meshes with faces before validation.

```python
import bpy

def build(scene, studio):
    scene.zen_baan.slug = "my_house"
    scene.zen_baan.label = "My house"
    scene.zen_baan.bake = False
    ground = bpy.data.collections.new("ZB_Floor_ground")
    scene.collection.children.link(ground)
    ground.zen_baan.elevation = 0.0
    room = studio.add_marker(ground, "Room", "living", (2, 1.5, 0.06))
    room.scale = (2, 1.5, 0.06)
    lamp = studio.add_marker(ground, "Light", "living_main", (2, 1.5, 2.45))
    lamp.zen_baan.room = "living"
    # Build your measured meshes and link each with ground.objects.link(obj).
```

### Modeling order

1. Build the site, slabs, exterior walls, interior walls and actual door and window openings. Cut the upper slab around the staircase. Build the stair run once with the correct direction, treads, turn, rails, landing and connection above. Check a side section and stacked plan before adding furniture.
2. Finish the ground floor first. Compare its orthographic plan to the evidence. Show a first cutaway early, then carry the approved proportions, palette, camera and detail level through the other floors. Treat later owner corrections as recorded requirements for this house. Never copy another house’s layout, furniture list or room count.
3. Keep the house recognizable after professional cleaning. Preserve fixed cabinets, beds and headboard directions, seating, appliances, vehicles, gate posts, actual wood and tile boundaries, exterior paths and planting. Check furniture footprints and walking space from multiple views. Make beds taut and tidy. Remove laundry, boxes, cables, loose objects, faces, photos and readable personal information. Rebuild hidden surfaces. Keep visual simplifications reversible.
4. Use a front-right orthographic cutaway, approximately 45° azimuth and 35.26° elevation unless requested otherwise. Lower foreground walls and trim occluding roofs so rooms stay legible. Keep the stair opening visible. Retain important canopies as cutaways. Use soft daylight, matte materials and restrained bevels. Leave background colors and lower-floor blur to the viewer.
5. Place interactive markers from evidence. Review ceiling footage for **each room** to distinguish separate switches, multi-spot groups, strips, RGB lights and fixture colors. Model the physical fittings and keep one logical ID per switch. Record differences between observed and simulated lighting. Confirm screen faces, stove orientation, gate clearance and vehicle paths independently.

### Studio contract

| Element | Implementation |
| --- | --- |
| Floors | One top-level `ZB_Floor_<id>` per storey. One Blender unit per metre. Set `collection.zen_baan.elevation` to the actual walking Z and build objects at that absolute Z plus their local height. Studio handles localization and axis conversion. Applying elevation twice will displace the model. |
| Geometry | Keep each object on one floor with its parent. Realize collection instances. Include mesh faces. Keep scans, measuring aids and reference images outside exported collections. |
| Rooms | Use a world-axis-aligned Cube Empty. With `studio.add_marker` the X and Y scales are half the width and depth. Split awkward footprints into usable areas without overlapping tap targets. Check from a rotated camera. |
| IDs | Stable lowercase IDs starting with a letter, up to 48 letters, digits or underscores. Keep floor, room and circuit IDs unique within each kind across the whole house. Check `model.py` for reserved IDs. Change labels without renaming IDs. |
| Lights | One Light marker per control, with `room`, `tint`, `intensity`, `radius` and optional `rgb`. Studio 0.1.0 exports one point per marker. Multi-spot photometry, strips and vehicle effects can need additional authored data. Document any approximation and keep custom processing reproducible. |
| TV and stove | Use separate Empty markers just in front of the screen or above the hob with `width` and `height` (depth for stove). TV faces −Y before Z rotation. Explicitly assign the room. In 0.5.x there is one dedicated TV and stove per room. Use distinct subareas only when their boundaries make sense. |
| Motion | Assign a real Blender Action to the moving root, set the Gate or Vehicle role and `obj.zen_baan.clip` to the exported Action name. First frame closed or parked. Keep tracks disjoint for independent animations. Check the model at 0%, 50% and 100%, and in reverse. Version 0.5.x has one primary gate and one primary vehicle per house. Additional clips can use Object mappings with fewer features. |
| Lighting profile | Start with Standard for ordinary embedded textures. Studio’s optional CPU sunlight and shadow bake targets rigid, solid-color geometry. Test at low resolution first. Re-export after changes to the geometry. Do not promise automatic recreation of bespoke shaders or vehicle rigs. |

## 4. Export and verify

Run on the local workstation. Use absolute paths, a fresh `RUN` for each build and the same stable `SLUG` as the script. Review the private script before executing it. The helper runs it in a fresh background Blender session and registers Studio directly from source.

```sh
STUDIO=/absolute/path/to/zen_baan_studio
CARD=/absolute/path/to/zen_baan
KIT="$STUDIO/docs/ai-house"
JOB=/absolute/path/to/private/my_house
BLENDER=/absolute/path/to/blender
SLUG=my_house
RUN="$JOB/builds/v001"

"$BLENDER" --background --factory-startup -noaudio --python-exit-code 1 \
  --python "$KIT/export_scene.py" -- "$STUDIO" "$JOB/model/house_scene.py" "$RUN"
```

Check for `$RUN/$SLUG.blend` and `$RUN/$SLUG/house.json`, one GLB per floor and matching optional bake PNGs. Compare floor IDs, elevations, room bounds, light positions and clips with the plan. A marker at Blender `(x, y, z)` should export to `[x, z - base, -y]`. Reopen the saved file with the extension enabled. For manual work, use **N → Zen Baan → Check Layout → Export House** in Object Mode with all floors visible and choose a fresh parent folder. Preserve intentional manual edits in the generator or a documented source file.

Use the card checkout with its built frontend and installed dependencies. If missing, follow its development guide for Node, Chrome, `npm ci` and `npm run build`. Test on loopback with `node tools/dev.mjs "$RUN/$SLUG"` from the card root. Open the printed local address. Inspect actual screenshots and console errors. Verify in the real renderer because Blender’s viewport differs.

For a complete tablet-ready package run the following after the 3D checks. Stop at the first failure, diagnose and rerun into new paths. Rebuild Lite from this exact export when poses, materials or lights change.

```sh
cd "$CARD"
node tools/export-lite.mjs "$RUN/$SLUG" "$RUN/lite"
python3 "$STUDIO/tools/package_house.py" "$RUN/$SLUG" "$RUN/$SLUG-ha.zip" --lite "$RUN/lite"
python3 -m zipfile -t "$RUN/$SLUG-ha.zip"
python3 -m zipfile -e "$RUN/$SLUG-ha.zip" "$RUN/check"
node tools/preview.mjs "$RUN/check/zen_baan/$SLUG" "$RUN/$SLUG-preview.html"
```

If only 3D is requested, run `python3 "$STUDIO/tools/package_house.py" "$RUN/$SLUG" "$RUN/$SLUG-ha.zip"` instead of the Lite steps. A Lite HTML preview shows fixed views and local controls. For 3D motion use the local server or `node tools/editor-preview.mjs "$RUN/check/zen_baan/$SLUG" "$RUN/$SLUG-editor.html"`. Both previews contain private house data.

### Acceptance checklist

- Compare every plan with the footprint, entrance, stairs, window positions, floors, bed orientations, large furniture and vehicle clearance. List discrepancies or guesses with supporting images.
- Test the **extracted ZIP** on the local server. Check Ultra or Balanced, Lite when included, mobile portrait and a wide dashboard. Check floor changes, upper floor blur in 3D, focus, daylight, night and individual lights. Test motion and device mappings with simulated entities. A lack of physical tablet testing should be reported.
- Confirm every referenced asset opens. The archive root must be `zen_baan/<house_id>/house.json` with assets alongside. Exclude original videos, camera poses, splats, scripts, credentials, editor HTML and `.blend` files. Review optional custom assets separately because the Studio packager collects only supported manifest fields.
- Deliver the house ZIP, editable source, private scripts, plans, per-floor previews, a device-ID worksheet and an updated `HOUSE.md`. Include the measured scale, unresolved items and test record. Preserve previous versions. Keep the integration ZIP separate.

## 5. Home Assistant

Leave deployment to the owner unless specifically asked to perform it. With Zen Baan installed, extract the house ZIP next to `configuration.yaml`. Use a new Panel view with one card. Substitute the actual house ID.

```yaml
type: custom:zen-baan-card
house: my_house
quality: auto
```

Configure entities in the card editor. Keep device IDs out of the shared model. Map devices, cameras and controls by room. Map the gate feedback separately from the optional command switch. If available in the installed card, use measured opening and closing times with smooth percentage updates. Record vehicle presence and optional tyre sensors per vehicle. Keep unmapped controls documented as previews. Never use a real switch to test the handoff.
