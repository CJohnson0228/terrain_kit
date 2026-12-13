"""Running the graph.

Start at the Output node and work backwards: to compute a node, first compute
whatever is plugged into each of its inputs. Results are cached so a node used
twice is only computed once. Pure Python + numpy, no bpy.types registration here.
"""

import numpy as np

from .nodes import OutputNode


def find_output(tree):
    for node in tree.nodes:
        if isinstance(node, OutputNode):
            return node
    return None


def _upstream(socket):
    """The node feeding this input socket, skipping reroute dots. None if unplugged."""
    while socket.is_linked:
        link = socket.links[0]
        if not link.is_valid or link.is_muted:
            return None
        node = link.from_node
        if node.bl_idname == "NodeReroute":
            socket = node.inputs[0]
            continue
        return node
    return None


def evaluate(tree):
    """Return the finished heightmap (float32, values 0..1), or None without an Output node."""
    output = find_output(tree)
    if output is None:
        return None
    resolution = int(output.resolution)
    cache = {}

    def compute(node):
        if node.name not in cache:
            inputs = []
            for socket in node.inputs:
                source = _upstream(socket)
                if source is None:
                    inputs.append(np.zeros((resolution, resolution), dtype=np.float32))
                else:
                    inputs.append(compute(source))
            cache[node.name] = node.compute(inputs, resolution)
        return cache[node.name]

    return compute(output)
