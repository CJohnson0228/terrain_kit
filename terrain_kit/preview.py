"""Showing the terrain in the 3D viewport.

The heightmap is written into a Blender image ("Terrain Height"). A grid mesh
("Terrain Preview") has a Displace modifier that reads that image, so the grid
rises and falls with the heightmap. Changing the image updates the mesh.
"""

import bmesh
import bpy
import numpy as np

from .evaluate import evaluate

IMAGE_NAME = "Terrain Height"
TEXTURE_NAME = "Terrain Height"
OBJECT_NAME = "Terrain Preview"
GRID_SEGMENTS = 255  # 256 x 256 vertices: detailed enough to judge the shape.


def write_image(height):
    """Copy a heightmap array into the Terrain Height image, creating it if needed."""
    res = height.shape[0]
    image = bpy.data.images.get(IMAGE_NAME)
    if image is None or tuple(image.size) != (res, res):
        if image is not None:
            bpy.data.images.remove(image)
        # float_buffer keeps full precision. is_data means "not a colour": no sRGB conversion.
        image = bpy.data.images.new(IMAGE_NAME, res, res, float_buffer=True, is_data=True)

    # Blender wants a flat RGBA list. Put the height in R, G and B, with alpha = 1.
    rgba = np.empty((res, res, 4), dtype=np.float32)
    rgba[..., :3] = height[..., None]
    rgba[..., 3] = 1.0
    image.pixels.foreach_set(rgba.ravel())  # foreach_set is much faster than a loop.
    image.update()
    return image


def ensure_preview_object(context, image, settings):
    """Get (or build) the grid object with its Displace modifier."""
    texture = bpy.data.textures.get(TEXTURE_NAME) or bpy.data.textures.new(TEXTURE_NAME, "IMAGE")
    texture.image = image
    texture.extension = "EXTEND"  # Don't tile at the edges.

    obj = bpy.data.objects.get(OBJECT_NAME)
    if obj is None:
        mesh = bpy.data.meshes.new(OBJECT_NAME)
        bm = bmesh.new()
        # size is half the width, so size=1 makes a 2x2 grid. Scale comes from the object.
        bmesh.ops.create_grid(bm, x_segments=GRID_SEGMENTS, y_segments=GRID_SEGMENTS,
                              size=1.0, calc_uvs=True)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(OBJECT_NAME, mesh)
        context.scene.collection.objects.link(obj)

    mod = obj.modifiers.get("Terrain") or obj.modifiers.new("Terrain", "DISPLACE")
    mod.texture = texture
    mod.texture_coords = "UV"    # Map the image using the grid's UVs.
    mod.direction = "Z"
    mod.mid_level = 0.0          # Height 0 stays at ground level.

    half = settings.size / 2
    obj.scale = (half, half, 1.0)
    mod.strength = settings.height
    texture.update_tag()
    obj.update_tag()
    return obj


def refresh(context, tree):
    """Evaluate the tree and update the preview. Returns an error message or None."""
    height = evaluate(tree)
    if height is None:
        return "Add a Terrain Output node first"
    image = write_image(height)
    ensure_preview_object(context, image, context.scene.terrain_kit)
    return None


def auto_refresh(tree):
    """Called whenever the tree or a node setting changes."""
    context = bpy.context
    settings = getattr(context.scene, "terrain_kit", None)
    if settings is None or not settings.auto_update:
        return
    try:
        refresh(context, tree)
    except Exception as error:
        # Never let a bad graph crash the editor. Report it and carry on.
        print(f"Terrain Kit: preview failed: {error}")


# ---------------------------------------------------------------- settings + operator


class TerrainKitSettings(bpy.types.PropertyGroup):
    """Scene-level settings, stored in the .blend as scene.terrain_kit."""

    def _changed(self, context):
        obj = bpy.data.objects.get(OBJECT_NAME)
        if obj is not None:
            half = self.size / 2
            obj.scale = (half, half, 1.0)
            mod = obj.modifiers.get("Terrain")
            if mod is not None:
                mod.strength = self.height

    auto_update: bpy.props.BoolProperty(
        name="Auto Update", default=True,
        description="Rebuild the preview whenever a node changes",
    )
    size: bpy.props.FloatProperty(
        name="Size", default=10.0, min=0.1, unit="LENGTH",
        description="Width of the terrain", update=_changed,
    )
    height: bpy.props.FloatProperty(
        name="Height", default=2.0, min=0.0, unit="LENGTH",
        description="Height of the tallest point", update=_changed,
    )


class TERRAIN_KIT_OT_update_preview(bpy.types.Operator):
    """Evaluate the terrain nodes and update the viewport preview"""

    bl_idname = "terrain_kit.update_preview"
    bl_label = "Update Preview"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        # Only clickable while a terrain tree is open in the node editor.
        space = context.space_data
        return space is not None and space.type == "NODE_EDITOR" and space.node_tree is not None

    def execute(self, context):
        error = refresh(context, context.space_data.node_tree)
        if error:
            self.report({"ERROR"}, error)
            return {"CANCELLED"}
        return {"FINISHED"}


classes = (TerrainKitSettings, TERRAIN_KIT_OT_update_preview)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.terrain_kit = bpy.props.PointerProperty(type=TerrainKitSettings)


def unregister():
    del bpy.types.Scene.terrain_kit
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
