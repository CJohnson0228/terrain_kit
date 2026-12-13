"""The nodes.

Every node subclasses TerrainNode and implements compute(inputs, resolution),
which returns a float32 numpy array shaped (resolution, resolution).
Row 0 is the bottom of the terrain, matching Blender's image convention.

To add a node:
  1. Write a class below (copy NoiseNode as a template).
  2. Add it to `classes` at the bottom.
  3. Add it to the Add menu in ui.py (NODE_ENTRIES).
"""

import bpy
import numpy as np

from .tree import TREE_ID, SOCKET_ID


def _refresh(self, context):
    """Property update callback: re-run the preview when a node setting changes."""
    from . import preview

    preview.auto_refresh(self.id_data)  # id_data is the tree that owns this node.


class TerrainNode:
    """Shared behaviour for all Terrain Kit nodes (a mix-in, not registered itself)."""

    @classmethod
    def poll(cls, ntree):
        # Only allow these nodes inside our own tree type.
        return ntree.bl_idname == TREE_ID

    def compute(self, inputs, resolution):
        raise NotImplementedError


# ---------------------------------------------------------------- noise helpers


def value_noise(resolution, frequency, rng):
    """One octave of smooth random noise.

    Make a coarse grid of random values, then blend between them smoothly.
    Simple and fast in numpy. Perlin/simplex noise look nicer: a good upgrade later.
    """
    cells = max(1, int(frequency))
    grid = rng.random((cells + 1, cells + 1), dtype=np.float32)

    # Where each output pixel falls on the coarse grid.
    coords = np.linspace(0, cells, resolution, endpoint=False, dtype=np.float32)
    i = coords.astype(np.int32)        # Which cell.
    t = coords - i                     # How far across the cell (0..1).
    t = t * t * (3 - 2 * t)            # Smoothstep, which hides the grid lines.

    # Bilinear blend of the four corners, done for every pixel at once.
    y0, x0 = i[:, None], i[None, :]
    ty, tx = t[:, None], t[None, :]
    top = grid[y0, x0] * (1 - tx) + grid[y0, x0 + 1] * tx
    bottom = grid[y0 + 1, x0] * (1 - tx) + grid[y0 + 1, x0 + 1] * tx
    return top * (1 - ty) + bottom * ty


# ---------------------------------------------------------------- nodes


class NoiseNode(TerrainNode, bpy.types.Node):
    """Fractal noise: the starting point for most terrains"""

    bl_idname = "TERRAIN_KIT_noise"
    bl_label = "Noise"
    bl_icon = "TEXTURE"

    mode: bpy.props.EnumProperty(
        name="Mode",
        items=[
            ("FBM", "Smooth", "Rolling hills"),
            ("RIDGED", "Ridged", "Sharp mountain ridges"),
            ("BILLOW", "Billow", "Puffy, rounded bumps"),
        ],
        update=_refresh,
    )
    scale: bpy.props.FloatProperty(name="Scale", default=4.0, min=0.5, max=64.0, update=_refresh)
    octaves: bpy.props.IntProperty(name="Octaves", default=6, min=1, max=12, update=_refresh)
    roughness: bpy.props.FloatProperty(
        name="Roughness", default=0.5, min=0.0, max=1.0,
        description="How much each finer octave contributes", update=_refresh,
    )
    seed: bpy.props.IntProperty(name="Seed", default=0, min=0, update=_refresh)

    def init(self, context):
        # Called once when the node is created: make its sockets here.
        self.outputs.new(SOCKET_ID, "Height")

    def draw_buttons(self, context, layout):
        # What appears on the node body.
        layout.prop(self, "mode", text="")
        layout.prop(self, "scale")
        layout.prop(self, "octaves")
        layout.prop(self, "roughness")
        layout.prop(self, "seed")

    def compute(self, inputs, resolution):
        rng = np.random.default_rng(self.seed)
        height = np.zeros((resolution, resolution), dtype=np.float32)
        amplitude, frequency, total = 1.0, self.scale, 0.0

        # fBm: add octaves, each twice as detailed and `roughness` times as strong.
        for _ in range(self.octaves):
            n = value_noise(resolution, frequency, rng)
            if self.mode == "RIDGED":
                n = 1.0 - np.abs(n * 2 - 1)    # Fold at the middle, making sharp crests.
                n = n * n
            elif self.mode == "BILLOW":
                n = np.abs(n * 2 - 1)          # Fold the other way, making round bumps.
            height += n * amplitude
            total += amplitude
            amplitude *= self.roughness
            frequency *= 2
        return height / total                  # Back into the 0..1 range.


class OutputNode(TerrainNode, bpy.types.Node):
    """The final heightmap: preview and export read from here"""

    bl_idname = "TERRAIN_KIT_output"
    bl_label = "Terrain Output"
    bl_icon = "OUTPUT"

    resolution: bpy.props.EnumProperty(
        name="Resolution",
        items=[(str(r), f"{r} px", "") for r in (256, 512, 1024, 2048)],
        default="512",
        update=_refresh,
    )
    normalize: bpy.props.BoolProperty(
        name="Normalize", default=True,
        description="Stretch heights to fill the 0..1 range", update=_refresh,
    )

    def init(self, context):
        self.inputs.new(SOCKET_ID, "Height")

    def draw_buttons(self, context, layout):
        layout.prop(self, "resolution", text="")
        layout.prop(self, "normalize")

    def compute(self, inputs, resolution):
        height = inputs[0]
        if self.normalize:
            low, high = float(height.min()), float(height.max())
            if high > low:
                height = (height - low) / (high - low)
        return np.clip(height, 0.0, 1.0)


classes = (NoiseNode, OutputNode)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
