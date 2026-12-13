"""Saving the heightmap as a 16-bit greyscale PNG.

Game engines (Unreal, Unity, Godot) import 16-bit PNG heightmaps directly.
We write the PNG by hand with zlib + struct instead of going through Blender's
image saving. That way no colour management can touch the values: the numbers
in the file are exactly the numbers we computed.
"""

import struct
import zlib
from pathlib import Path

import bpy
import numpy as np
from bpy_extras.io_utils import ExportHelper

from .evaluate import evaluate


def write_png16(path, height):
    """Write a (rows, cols) float array, values 0..1, as a 16-bit greyscale PNG."""
    rows, cols = height.shape
    # PNG stores the top row first, Blender the bottom row first, so flip.
    # '>u2' = big-endian unsigned 16-bit, the byte order PNG requires.
    data = (np.flipud(height) * 65535 + 0.5).astype(">u2")
    # Each row starts with a filter-type byte; 0 means "no filter".
    raw = b"".join(b"\x00" + row.tobytes() for row in data)

    def chunk(kind, payload):
        body = kind + payload
        return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body))

    # IHDR: width, height, bit depth 16, colour type 0 (greyscale), then 3 zero flags.
    header = struct.pack(">IIBBBBB", cols, rows, 16, 0, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", header)
           + chunk(b"IDAT", zlib.compress(raw, 6))
           + chunk(b"IEND", b""))
    Path(path).write_bytes(png)


class TERRAIN_KIT_OT_export_heightmap(bpy.types.Operator, ExportHelper):
    """Save the terrain as a 16-bit PNG heightmap"""

    bl_idname = "terrain_kit.export_heightmap"
    bl_label = "Export Heightmap"

    # ExportHelper uses these for the file browser.
    filename_ext = ".png"
    filter_glob: bpy.props.StringProperty(default="*.png", options={"HIDDEN"})

    @classmethod
    def poll(cls, context):
        space = context.space_data
        return space is not None and space.type == "NODE_EDITOR" and space.node_tree is not None

    def execute(self, context):
        height = evaluate(context.space_data.node_tree)
        if height is None:
            self.report({"ERROR"}, "Add a Terrain Output node first")
            return {"CANCELLED"}
        write_png16(self.filepath, height)
        self.report({"INFO"}, f"Saved {self.filepath}")
        return {"FINISHED"}


def register():
    bpy.utils.register_class(TERRAIN_KIT_OT_export_heightmap)


def unregister():
    bpy.utils.unregister_class(TERRAIN_KIT_OT_export_heightmap)
