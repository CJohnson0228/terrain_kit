"""The node tree type and the socket type.

A NodeTree subclass gives us a whole new editor: it shows up next to Shader Editor,
Geometry Nodes etc. in the editor-type menu, with the icon below.
A NodeSocket subclass is the little coloured dot nodes connect through.
Ours always carries a heightmap: a 2D numpy array of floats.
"""

import bpy

TREE_ID = "TERRAIN_KIT_tree"
SOCKET_ID = "TERRAIN_KIT_height_socket"


class TerrainNodeTree(bpy.types.NodeTree):
    """Build terrain heightmaps from nodes"""  # This docstring becomes the tooltip.

    bl_idname = TREE_ID
    bl_label = "Terrain Nodes"
    bl_icon = "RNDCURVE"

    def update(self):
        # Blender calls this when links or nodes are added/removed.
        # Imported here (not at the top) to avoid a circular import: preview imports tree.
        from . import preview

        preview.auto_refresh(self)


class TerrainHeightSocket(bpy.types.NodeSocket):
    """A heightmap"""

    bl_idname = SOCKET_ID
    bl_label = "Height"

    def draw(self, context, layout, node, text):
        layout.label(text=text)

    @classmethod
    def draw_color_simple(cls):
        return (0.55, 0.45, 0.3, 1.0)  # Earthy brown, RGBA.


classes = (TerrainNodeTree, TerrainHeightSocket)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
