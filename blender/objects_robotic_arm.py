"""Procedural articulated robotic arm with base-link pose and optional per-link export."""
from __future__ import annotations
from typing import Dict, List

try:
    import bpy  # type: ignore
except Exception:
    bpy = None


def build_robotic_arm(base_class_id: int = 31, link_ids: List[int] | None = None, include_per_link: bool = False) -> Dict:
    keypoints_3d: List[List[float]] = []
    base_obj = None
    links: List[object] = []
    if bpy is not None:
        # Base
        bpy.ops.mesh.primitive_cylinder_add(radius=0.08, depth=0.05)
        base = bpy.context.active_object
        base.location = (0.0, 0.0, 0.025)
        base.pass_index = base_class_id
        base_obj = base
        # Link1
        bpy.ops.mesh.primitive_cylinder_add(radius=0.03, depth=0.25)
        l1 = bpy.context.active_object
        l1.location = (0.0, 0.0, 0.15)
        l1.rotation_euler = (0.0, 0.0, 0.0)
        l1.pass_index = (link_ids[0] if link_ids else base_class_id)
        # Link2
        bpy.ops.mesh.primitive_cylinder_add(radius=0.025, depth=0.25)
        l2 = bpy.context.active_object
        l2.location = (0.12, 0.0, 0.27)
        l2.rotation_euler = (0.0, 1.5708, 0.0)
        l2.pass_index = (link_ids[1] if link_ids and len(link_ids) > 1 else base_class_id)
        # Tool tip sphere
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.02, location=(0.24, 0.0, 0.27))
        tip = bpy.context.active_object
        tip.pass_index = (link_ids[2] if link_ids and len(link_ids) > 2 else base_class_id)
        # Collect links
        links = [l1, l2, tip]
        # Keypoints: base center, joints, tip
        keypoints_3d = [
            [0.0, 0.0, 0.025],  # base center
            [0.0, 0.0, 0.15],    # joint1
            [0.12, 0.0, 0.27],   # joint2
            [0.24, 0.0, 0.27],   # tool tip
        ]
        if not include_per_link:
            # Join all for a single rigid base-link mesh representation
            for o in links:
                o.select_set(True)
            base.select_set(True)
            bpy.context.view_layer.objects.active = base
            bpy.ops.object.join()
            links = []
    else:
        keypoints_3d = [[0.0, 0.0, 0.025], [0.0, 0.0, 0.15], [0.12, 0.0, 0.27], [0.24, 0.0, 0.27]]

    return {"base_obj": base_obj, "links": links, "keypoints_3d": keypoints_3d, "class_id": base_class_id}

