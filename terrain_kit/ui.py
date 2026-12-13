"""Menus and panels.

- Adds our nodes to the node editor's Add menu (Shift+A), only inside terrain trees.
- Adds a "Terrain" tab to the node editor's sidebar (N panel) with settings and buttons.
"""

import bpy

from .tree import TREE_ID

# (node bl_idname, menu label). Add new nodes here.
NODE_ENTRIES = (
    ("TERRAIN_KIT_noise", "Noise"),
    ("TERRAIN_KIT_output", "Terrain Output"),
)


def draw_add_menu(self, context):
    """Appended to Blender's own Add menu; does nothing outside terrain trees."""
    if context.space_data.tree_type != TREE_ID:
        return
    layout = self.layout
    layout.separator()
    if context.space_data.edit_tree is None:
        # No tree open yet: nodes have nowhere to go, so Blender would only show them greyed out.
        layout.label(text="Click New in the header first", icon="INFO")
        return
    layout.label(text="Terrain")
    for idname, label in NODE_ENTRIES:
        op = layout.operator("node.add_node", text=label)
        op.type = idname
        op.use_transform = True  # Node follows the mouse until you click, like built-in nodes.


class TERRAIN_KIT_PT_panel(bpy.types.Panel):
    bl_label = "Terrain Kit"
    bl_space_type = "NODE_EDITOR"
    bl_region_type = "UI"   # The sidebar (N panel).
    bl_category = "Terrain"  # The sidebar tab name.

    @classmethod
    def poll(cls, context):
        return context.space_data.tree_type == TREE_ID

    def draw(self, context):
        layout = self.layout
        if context.space_data.edit_tree is None:
            layout.label(text="Click New in the header to start", icon="INFO")
            return
        settings = context.scene.terrain_kit
        layout.prop(settings, "size")
        layout.prop(settings, "height")
        layout.prop(settings, "auto_update")
        layout.operator("terrain_kit.update_preview", icon="FILE_REFRESH")
        layout.operator("terrain_kit.export_heightmap", icon="EXPORT")


def register():
    bpy.utils.register_class(TERRAIN_KIT_PT_panel)
    bpy.types.NODE_MT_add.append(draw_add_menu)


def unregister():
    bpy.types.NODE_MT_add.remove(draw_add_menu)
    bpy.utils.unregister_class(TERRAIN_KIT_PT_panel)
