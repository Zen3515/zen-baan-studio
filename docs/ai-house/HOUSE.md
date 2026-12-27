# Private house record

Codex keeps this file in the new house project. Fill it as work progresses. A blank field means unknown. Keep credentials, addresses and HA tokens out of this file.

## Resume here

- House ID and display name
- Absolute project root and path to WORKFLOW.md
- Current stage and last verified result
- Latest editable Blender file, generator and working house ZIP
- Next action
- Decisions or missing evidence that affect the next action

## Source inventory

| Source | Absolute path or relative to project root | What it covers | How verified |
| --- | --- | --- | --- |
| Original recordings or stitched MP4s | | Clip order, lens pairs, front side, stairs | |
| Reconstruction | | Project, revision, training run, coordinate frame | |
| Cameras and images | | Pose model, image pattern, index convention | |
| Measurements and stills | | Fixed endpoints, ceiling pass, finishes | |

Record the exact sample ranges per clip, source time offsets, sample rate and any omitted frames. Save changes to the reconstruction in a new revision. Note tool paths and versions for stitching, training, Blender, Studio, card, Python, Node and browser as used.

## Geometry

- What is front, right, rear and up
- Path to the guide matrix, origin, projection, height bands and camera index
- Scale status (verified against measurements, single reference or provisional)
- Scale calculation with raw point coordinates, physical distances and units
- Independent check and discrepancy
- Floor IDs, walking elevations, stair direction, landings and matching corners
- Current plan overlay paths and discrepancies

| Fact or dimension | Evidence with filenames and timecodes | Measured, observed, inferred or unknown | Decision and confidence |
| --- | --- | --- | --- |
| | | | |

## Room and device inventory

One row per room, outdoor area or stair zone. Add rows for independent light circuits. Record which physical fixtures share each switch. Reference the ceiling images separately.

| Floor and room ID | Wall bounds, openings and furniture | Fixture IDs, color, location and switch groups | Source views / checks |
| --- | --- | --- | --- |
| | | | |

| Device or animation | Stable ID or clip and floor | Entity type or optional local mapping | Verification or limitation |
| --- | --- | --- | --- |
| | | | |

## Owner decisions

Record the date, correction, affected files and how you rechecked it. Preserve earlier confirmations. Flag unresolved conflicts between measurements, video and the model.

## Build and checks

Record exact commands, output directories, assumptions, installed dependencies and any necessary local overrides. Make every build reproducible from its saved script and inputs.

| Revision | Plan, script and output paths | Checks run and results | Known differences / next fix |
| --- | --- | --- | --- |
| | | | |

Keep the latest successful build intact. Record any open jobs by project, revision, stage and log path so the next chat can reconnect. Mark untested items explicitly.
