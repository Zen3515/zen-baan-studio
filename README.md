# Zen Baan Studio

[![License](https://img.shields.io/github/license/zen3515/zen-baan-studio.svg?style=for-the-badge&color=yellow)](LICENSE)
[![Total GitHub release downloads](https://img.shields.io/github/downloads/zen3515/zen-baan-studio/total?style=for-the-badge&logo=appveyor)][releases]

Turn a Blender scene into an interactive floor plan for Home Assistant. Studio runs locally in Blender and exports `house.json`, one self-contained GLB per floor and optional lighting maps. It never asks for a Home Assistant address or token.

**[Install in Blender 5.0+](#install)** · **[Build from source](#build-and-test)** · **[Releases][releases]**

**[Zen Baan](https://github.com/Zen3515/zen-baan)** is the Home Assistant integration that displays your exported house. Use its dashboard card to connect lights, appliances and animations to your entities.

![Courtyard with the gate open, lights on and the stove indicator visible in the Zen Baan dashboard](docs/courtyard.png)

**Starting with a 360° walkthrough or a scan?** Use the [AI house handoff](docs/ai-house/README.md). It covers capture, reconstruction, checking floor plans, building an editable Blender scene with Codex and testing the house in Home Assistant.

## Install

Use Blender 5.0 or newer with its glTF 2.0 exporter enabled. Install the [Zen Baan integration](https://github.com/Zen3515/zen-baan#install-the-integration) separately on Home Assistant. A Home Assistant installation can display an exported house without installing Studio.

1. [Build the extension locally](#build-and-test) or get a prebuilt `zen_baan_studio-<version>.zip` from [Releases][releases] when available. You can also download the **zen-baan-studio** artifact from a successful [Actions run](https://github.com/Zen3515/zen-baan-studio/actions/workflows/release.yml). Extract the outer artifact archive once to find the Blender ZIP. Its root should contain `blender_manifest.toml` directly.
2. Choose **Edit → Preferences → Get Extensions → ▾ → Install from Disk**. Pick the extension ZIP and enable **Zen Baan Studio**.
3. Open the 3D Viewport, press **N** and select **Zen Baan**. Start in Object Mode.

## Export the included house

From a fresh Blender file, choose **Open Starter House**. Studio creates a new scene called Courtyard with two floors, four areas, six light circuits, a TV, an electric hob and a sliding gate. It leaves the previous scene in the file. Scrub frames 1–49 to see the gate. Toggle the upper collection's eye in the Outliner to see the kitchen. Show both floors again before export.

Choose **Check Layout** and then **Export House**. Pick a parent directory. If you choose `exports` you get this folder.

```text
exports/courtyard/
├── house.json
├── ground.glb
├── ground-bake.png
├── upper.glb
└── upper-bake.png
```

Copy `courtyard/` into `/config/zen_baan/` on the Home Assistant server. [Add the Zen Baan dashboard card](https://github.com/Zen3515/zen-baan#add-the-dashboard-card) and set **Home → House folder** to `courtyard`.

```yaml
type: custom:zen-baan-card
house: courtyard
quality: auto
```

Unassigned bulbs change the local preview. Try **Display → Lighting → Night** and tap a room. To add fixed views for a tablet without WebGL 2, follow [Lite and packaging](#lite-and-packaging). A fresh Studio export contains 3D assets only.

## Build your own model

[Follow the first-room tutorial](docs/first-room.md) or use the same conventions on existing furniture and floor collections.

| Task | In Blender |
| --- | --- |
| Add a storey | **Add Floor** creates a top-level collection named `ZB_Floor_ground` or `ZB_Floor_upper`. Set **Base Z** to the actual walking height. |
| Mark a room | Select a floor in the Outliner. Click **Room**, enter an ID and resize the Cube Empty to the room footprint. |
| Place a circuit | Move the 3D cursor to a light source and click **Light**. Adjust height, range, color and intensity. |
| Locate a screen or hob | Use **TV** or **Stove**. Set the visible width and height or depth. |
| Animate a gate or vehicle | Select the moving root, choose the appropriate role and assign its Action. |
| Keep an existing name | Set **Role** and, for a room or light, **ID** on the object. The label can change independently of the ID. |

### Standard and baked lighting

**Standard** keeps the materials and textures supported by Blender's glTF export. The card adds daylight and local point lights. Use this first for imported models.

**Bake sunlight and shadows** is an optional CPU calculation for solid-color rigid geometry. Studio traces floor and vertex visibility against static geometry. It writes `COLOR_0` and `_SUN` vertex attributes plus a linear PNG with ambient visibility in red and sunlight in green. The card uses this data to shade the floor and lights interactively. It is an approximation with a fixed sun direction. Moving parts are excluded from the static shadow map. Materials with image textures, skinned meshes and morph targets require Standard. Start at 128 or 192 pixels and increase only if necessary. Large jobs block Blender until export completes.

### Compatibility

Studio exports one dedicated TV and stove per room and one primary gate and vehicle per house. For a second appliance, use distinct room areas. Use the card's **Animations → Object** for other named clips. The editor discovers clips in the GLB. The primary gate's confirmation and feedback flow is specific to that slot. Studio does not create vehicle wheel rigs or driving paths.

### Lite and packaging

The CLI below is optional. Use Python 3.10 or newer. Studio never overwrites an existing house folder or archive.

```sh
python3 tools/package_house.py /path/to/exports/courtyard courtyard-3d.zip
```

For fixed views, use a sibling checkout of Zen Baan with Node.js 24 and Chrome. Substitute absolute paths to your exports. Install the Node dependencies once.

```sh
cd ../zen_baan
npm ci
node tools/export-lite.mjs /path/to/exports/courtyard /path/to/courtyard-images
cd ../zen_baan_studio
python3 tools/package_house.py /path/to/exports/courtyard courtyard-full.zip --lite /path/to/courtyard-images
```

For a house with a `vehicles` list, you can also run `node tools/export-vehicles.mjs /path/to/exports/courtyard /path/to/courtyard-vehicles` from the Zen Baan checkout. Add `--vehicles /path/to/courtyard-vehicles` to the packaging command above. The packager includes the parked views, wheel positions and any local WebP files named in a room’s `appliance_images`. Keep your Home Assistant sensor IDs in the dashboard card.

Extract the resulting **house ZIP** beside `configuration.yaml`. It contains `zen_baan/courtyard/`. The extension ZIP installs in Blender. The Zen Baan integration installs in Home Assistant separately. Keep real house packages private. Signed-in users of that HA server can read the installed assets.

## Build and test

Run these commands at the repository root with Blender on your PATH. The tests use factory settings and a temporary or newly created directory. The add-on has no third-party Python dependencies.

```sh
blender --background --factory-startup --command extension validate zen_baan_studio
blender --background --factory-startup --command extension build --source-dir zen_baan_studio --output-dir .
blender --background --factory-startup --python-exit-code 1 --python tests/quick.py
blender --background --factory-startup --python-exit-code 1 --python tests/starter.py -- /path/to/new-sample
```

The last command produces `Courtyard.blend` and a 3D house folder. To test the dashboard, generate the full example ZIP as above and extract it under a test directory. Run `node tests/card.mjs ../zen_baan /path/to/test/zen_baan/courtyard`. This uses headless Chrome, loopback and simulated devices. Pass an existing screenshot directory as the last argument to capture both renderers.

## Optional Studio releases

You can [build and test Studio locally](#build-and-test) without a release. The [Studio workflow](.github/workflows/release.yml) runs only when you push a version tag to this repository. Branch pushes, pull requests and Zen Baan integration releases leave Studio idle.

To offer a public download on the Releases page, push a separate `vYYYY.M.PATCH` tag in **this** repository. For example, `v2026.12.1` builds `zen_baan_studio-2026.12.1.zip`. The workflow sets the extension version in the runner checkout, validates it with Blender 5.0.1 and tests the sample export before publishing. Local builds keep the version in [blender_manifest.toml](zen_baan_studio/blender_manifest.toml).

The Blender extension is licensed under [GPL-3.0-or-later](LICENSE). The included example is generated from [starter.py](zen_baan_studio/starter.py).

[releases]: https://github.com/Zen3515/zen-baan-studio/releases
