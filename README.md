# Terrain Kit (Blender add-on)

A node-based terrain heightmap generator for Blender 4.2+ / 5.x: a Linux-friendly take on the
Gaea / World Machine idea. Version 0.1 is a scaffold with one generator node (Noise), an Output node,
a live viewport preview and 16-bit PNG export.

## Layout

| File | What it does |
|------|--------------|
| `terrain_kit/blender_manifest.toml` | Declares the extension (id, version, permissions). |
| `terrain_kit/__init__.py` | `register()` / `unregister()`: wires the modules together. **Start here.** |
| `terrain_kit/tree.py` | The "Terrain Nodes" editor type (`NodeTree`) and the Height socket (`NodeSocket`). |
| `terrain_kit/nodes.py` | The nodes. Each has a `compute()` that returns a numpy heightmap. |
| `terrain_kit/evaluate.py` | Walks the graph back from the Output node and runs each node once. |
| `terrain_kit/preview.py` | Heightmap → image → Displace modifier on a grid. Scene settings + Update operator. |
| `terrain_kit/export.py` | Writes a 16-bit greyscale PNG by hand (zlib + struct), so no colour management touches it. |
| `terrain_kit/ui.py` | Shift+A menu entries and the sidebar "Terrain" tab. |

## Install for development

Symlink the package folder into Blender's extensions folder (once):

    ln -s /mnt/projects/Blender_Addons/terrain_kit/terrain_kit ~/.config/blender/5.3/extensions/user_default/terrain_kit

Then restart Blender, or enable it under Edit → Preferences → Add-ons. After editing code: F3 → *Reload Scripts*
(or let BlendCharm reload it).

## Try it

1. Change any editor to **Terrain Nodes** (editor-type menu, top-left of the editor).
2. Click **New** to make a tree.
3. Shift+A → **Noise**, Shift+A → **Terrain Output**, then connect Height → Height.
4. A "Terrain Preview" grid appears in the 3D viewport and updates as you change the node settings.
5. N-panel → **Terrain** tab: size, height, Update Preview, Export Heightmap.

## Next nodes to add (good practice, roughly easy → hard)

- **Math / Blend**: two inputs → add, multiply, max, lerp with a factor. (Your first two-input node.)
- **Curve / Remap**: input → `np.clip`, power curve, invert.
- **Terrace**: `np.floor(h * steps) / steps`, mixed with the original for softness.
- **Mountain**: radial falloff × ridged noise.
- **Thermal Erosion**: repeatedly move material from steep cells to lower neighbours (numpy `np.roll`).
- **Hydraulic Erosion**: water droplets carrying sediment. Too slow in Python at high res: this is where a
  GPU compute shader or a small C++ library comes in.
- **Masks out**: slope, flow and height masks for texturing.
