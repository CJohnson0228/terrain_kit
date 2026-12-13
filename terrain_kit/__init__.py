"""Terrain Kit: a node-based heightmap generator.

This file is the add-on's front door. Blender calls register() when the add-on is
enabled and unregister() when it is disabled. Every module below has its own
register()/unregister(), and we call them in order here.

Reading order: tree.py -> nodes.py -> evaluate.py -> preview.py -> export.py -> ui.py
"""

from . import tree, nodes, preview, export, ui

# Order matters: the tree and socket types must exist before nodes that use them,
# and the UI comes last because it references the operators.
modules = (tree, nodes, preview, export, ui)


def register():
    for module in modules:
        module.register()


def unregister():
    # Unregister in reverse order, the mirror image of register().
    for module in reversed(modules):
        module.unregister()
