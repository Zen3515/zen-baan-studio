# Build a Zen Baan house with Codex

Give Codex the folder containing your walkthrough, existing reconstruction or both. Codex can inspect the files, calculate a draft plan, build an editable Blender scene with Python and run Studio in the background. You supply the evidence and correct details the camera could not see. Studio exports the finished scene. It does not automatically convert scans into rooms.

**Already have a Gaussian splat?** Start at step 2. A complete reconstruction folder is ideal. A rendered video of a point cloud has less information than the file containing its 3D points.

## 1. Record the house

| Capture | What helps Codex later |
| --- | --- |
| Street side, garden and boundary | Start at the main entrance. Walk both directions around the property where accessible. Show the gate, tracks, roof edges, carport pillars, vehicles and route to the door. Mark which side is the front. |
| Every room | Walk slowly through each door, around the room and back. Change position so the same corner is visible from several places. Include the space behind doors, window sills, floor finishes and the gaps beside furniture. |
| Connections between floors | Record the entire flight, landings and adjacent rooms in a continuous pass. If filming storeys separately, include the **same stairs, landing and door frames** in both clips. Revisit distinctive corners from both directions. |
| Lighting and controls | Capture clear ceiling views. In a separate reference pass show which lights switch together, their colors and where strips run. Record appliance positions, gate endpoints and travel times if relevant. |
| Scale | Measure a long, visible span between two named fixed corners. Photograph or describe both endpoints. A second span in another direction and a floor-to-floor height help catch drift. |

Use the Insta360 in full 360° mode. Keep the lenses clean and the walking pace steady. Give the camera a view of both sides of each doorway. Keep furniture, doors and lighting consistent during the geometry pass. Save the original `.insv` files, including both lens files when the camera records a pair. Export a **stitched, full-sphere 2:1 equirectangular MP4**. A cropped or reframed video loses parts of the room.

## 2. Put the sources in a private folder

Keep these files outside public repos. Existing folders can stay where they are. Just give Codex the paths. Omit anything you do not have.

```text
my_house/
  originals/            camera files, grouped by recording
  video/                stitched MP4s, one per walk or floor
  reconstruction/       trained PLY, cameras, images, extraction manifest
  references/           measurements, sketches, ceiling photos, notes
  HOUSE.md              optional copy of the project template
```

For a trained project, include the **exact successful revision** if known. Useful files include `export_last.ply`, `sparse/0/`, `images/` and `extract_manifest.json`. Keeping the original videos lets Codex check areas the reconstruction missed. No Home Assistant credentials are needed.

## 3. Start a fresh chat

Open Codex in the private project folder. Point it to this file by its absolute path or attach this folder. Give it the locations of the Studio and card checkouts. Paste the following, replacing the folder placeholder.

```text
Build a new Zen Baan house from my local walkthrough and scan. Read the AI house handoff and WORKFLOW.md first. The project folder is <absolute folder>. Look for HOUSE.md or create it from the template. Inspect what I already have and start at the furthest usable stage. Reuse a sound reconstruction. Keep all private assets in the project folder and the original sources untouched.

You do the work. Derive the floor plans and camera alignment, check them against several video angles per area, write the Blender Python model, run Zen Baan Studio and test the exported house in the card. Start with a shared-scale plan and a ground-floor cutaway so I can review the layout early. Work through the remaining floors and tests unless I ask for a review stop. Record assumptions and decisions in HOUSE.md. Deliver the editable source, previews and installable house ZIP. Do not operate real devices or publish anything.
```

[Copy the project template](HOUSE.md) if you want to add notes before starting. [WORKFLOW.md](WORKFLOW.md) is the detailed brief for the AI. Keep the two Python helpers alongside it.

## 4. Review and install

Review the floor outline, front door, stair direction, windows, beds and walking space first. Compare ceiling lights one circuit at a time. It is cheaper to fix a wall before adding cabinetry and baking shadows.

Expect an editable `.blend`, the generating scripts, measured or provisional plans, room and device IDs, a 3D package with optional Lite views and a verification report. Extract the **house ZIP** alongside HA’s `configuration.yaml`. You should see `/config/zen_baan/<house_id>/house.json`. Add a new card for this house, set the house folder and map your own entities. Keep an existing house’s folder and mappings intact.

## Resume after a chat change

```text
Read <project>/HOUSE.md and the referenced WORKFLOW.md. Check the last successful build and the evidence listed there. Resume at “Next action”, preserve confirmed IDs and owner corrections, and write a new revision. Tell me what changed and which checks passed.
```

The private project folder is the handoff between chats. A new chat can use it without access to any earlier conversation.
