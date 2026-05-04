"""Compositor setup for RGB PNG, ID Mask PNG-16, and Depth EXR (meters).
Creates three File Output nodes named: RGB_OUT, MASK_OUT, DEPTH_OUT.
Update their base_path and file slot path per sample before rendering.
"""
from __future__ import annotations
try:
    import bpy  # type: ignore
except Exception:
    bpy = None


def setup_compositor() -> None:
    if bpy is None:
        return
    scene = bpy.context.scene
    scene.use_nodes = True
    nt = scene.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)

    rl = nt.nodes.new(type='CompositorNodeRLayers')

    # Ensure necessary passes
    view_layer = bpy.context.view_layer
    view_layer.use_pass_z = True
    view_layer.use_pass_object_index = True

    # Resolve sockets robustly across Blender versions
    def get_socket(node, names, contains=None):
        for socket in node.outputs:
            if socket.name in names:
                return socket
        if contains:
            for socket in node.outputs:
                if contains.lower() in socket.name.lower():
                    return socket
        return None

    img_out = get_socket(rl, ["Image"])  # required
    index_out = get_socket(rl, ["IndexOB"], contains="Index")
    depth_out_socket = get_socket(rl, ["Depth", "Z"], contains="Depth")

    # File outputs
    rgb_out = nt.nodes.new(type='CompositorNodeOutputFile'); rgb_out.name = 'RGB_OUT'
    rgb_out.format.file_format = 'PNG'
    rgb_out.file_slots[0].path = "######"

    mask_out = nt.nodes.new(type='CompositorNodeOutputFile'); mask_out.name = 'MASK_OUT'
    mask_out.format.file_format = 'PNG'
    mask_out.format.color_depth = '16'
    mask_out.file_slots[0].path = "######"

    depth_out = nt.nodes.new(type='CompositorNodeOutputFile'); depth_out.name = 'DEPTH_OUT'
    depth_out.format.file_format = 'OPEN_EXR'
    depth_out.file_slots[0].path = "######"

    # Links (guarded)
    if img_out is not None:
        nt.links.new(img_out, rgb_out.inputs[0])
    if index_out is not None:
        nt.links.new(index_out, mask_out.inputs[0])
    if depth_out_socket is not None:
        nt.links.new(depth_out_socket, depth_out.inputs[0])

    # Viewer for on-the-fly mask inspection (IndexOB)
    viewer = nt.nodes.new(type='CompositorNodeViewer')
    viewer.name = 'VIEWER_MASK'
    if index_out is not None:
        nt.links.new(index_out, viewer.inputs['Image'])


def set_output_paths(rgb_dir: str, mask_dir: str, depth_dir: str) -> None:
    if bpy is None:
        return
    nt = bpy.context.scene.node_tree
    rgb = nt.nodes.get('RGB_OUT')
    mask = nt.nodes.get('MASK_OUT')
    depth = nt.nodes.get('DEPTH_OUT')
    if rgb: rgb.base_path = rgb_dir
    if mask: mask.base_path = mask_dir
    if depth: depth.base_path = depth_dir
