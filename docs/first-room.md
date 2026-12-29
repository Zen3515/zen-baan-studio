# Your first room

This exercise makes a 4 × 3 metre room and one light. It works without a scan. For a real house, start with measured walls and openings, then add furniture, room boxes and light markers.

## 1. Set the floor level

Open a new file with [Zen Baan Studio installed](../README.md#install). Remove the default cube if desired. Studio only exports objects in floor collections. Set **Scene Properties → Units → Unit Scale** to 1. Press **N** in the 3D Viewport and choose **Zen Baan**.

- Set **Folder ID** to `nook` and **House name** to `Reading nook`.
- Click **Add Floor**. Enter `ground` and set **Base Z** to 0. Select `ZB_Floor_ground` in the Outliner.
- For existing geometry, use **M** to move the objects and their parents into the collection. Keep personal reference photos or scans outside any exported collection. Check that every floor is visible before export.

## 2. Draw the shell

Use **Shift+A → Mesh → Cube** for each part. In the sidebar under **Item**, set **Dimensions** first and **Location** second. All numbers below are metres in X, Y, Z order.

| Part | Dimensions | Location |
| --- | --- | --- |
| Slab | 4, 3, 0.12 | 0, 0, −0.06 |
| Back wall | 4, 0.12, 2.4 | 0, 1.44, 1.2 |
| Left wall | 0.12, 3, 2.4 | −1.94, 0, 1.2 |
| Low front wall | 4, 0.12, 0.4 | 0, −1.44, 0.2 |
| Seat | 1.4, 0.7, 0.45 | −0.7, 0.65, 0.225 |

The top of the slab is the walking surface. The camera looks down from +X and −Y. A cutaway ceiling and low near walls keep the interior visible. To make the seat look less sharp, apply its scale with **Ctrl+A → Scale**, then add a small bevel. For color, create a material and change **Principled BSDF → Base Color**. For procedural surfaces, prepare glTF-compatible embedded textures and use Standard export.

## 3. Mark the room

Reset the cursor to the origin with **Shift+S → Cursor to World Origin**. In the Zen Baan panel choose **Room**, enter `den` and confirm. This creates a Cube Empty named `ZB_Room_den`. Its default dimensions already cover this room. In top view (**Numpad 7**), check the footprint. Turn on **Viewport Overlays → Extras** if empties are hidden.

The horizontal size of a room is twice its Empty display size multiplied by its X and Y scales. Keep boxes aligned to the world axes. Avoid overlaps. Split an L-shaped room into distinct rectangular areas with separate IDs. You can associate one AC entity with multiple areas in the card.

## 4. Place a light

With the floor still selected, choose **Light** and enter `reading`. Set **Location** to `(0, 0, 2.25)` and **Display name** to `Reading light`. Leave **Room ID** empty to infer `den` from its position. If a light is on a boundary, enter the room ID explicitly. For a second circuit, add another light with a different ID.

## 5. Check it in Home Assistant

Choose **Check Layout**. Expect one floor, one room and one light. Click **Export House** and choose an existing parent directory. Copy the new `nook` folder under `/config/zen_baan/` and set `house: nook` in the card. Switch lighting to night and tap the room. Toggle the bulb in preview before connecting a device.

Re-export after moving geometry or fixtures. Keep the same IDs to retain mappings. Use a new output parent each time. Back up the installed folder before replacing it, then reload the dashboard.

## Beyond the first room

| Role or name | Placement and behavior |
| --- | --- |
| `ZB_Floor_upper` | Top-level collection. An upper floor built at world Z = 3 needs **Base Z** 3. Both floors share X and Y. Studio handles the local offset. |
| `ZB_Room_den` | Axis-aligned Cube Empty. Ordinary meshes remain visible geometry. |
| `ZB_Light_reading` | Empty or Blender light. Studio reads its custom controls, including **Follow RGB color**. |
| `ZB_TV_main` | Empty on the screen center slightly in front of the glass. A screen faces −Y by default. Rotate the marker around world Z to orient it. |
| `ZB_Stove_hob` | Empty slightly above the horizontal cooktop. Use width and depth. The sensor represents whole-appliance power. |
| `ZB_Gate_front` | Mesh or parent with opening Action. Key closed position at frame 1 and open at 49. Choose the Action in the panel. |
| `ZB_Vehicle_car` | Mesh or parent with departure Action. The first pose is parked and the last pose is away. |

Use lower-case IDs starting with a letter, up to 48 letters, digits and underscores. Keep room IDs unique across the house and do the same for light IDs. Avoid `sun`, `sky`, `vehicle`, `gate`, `gate_switch`, `gate_lock`, `gate_latch_problem`, `constructor` and `prototype`. Keep object and Action names simple and unique. If Blender adds a `.001` suffix to a duplicated room or light, type a new ID in the sidebar.

For additional clips use the HA animation editor. Assigning Home Assistant entities or changing display labels requires no lighting bake. See [export profiles and packaging](../README.md#standard-and-baked-lighting).
