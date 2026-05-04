"""Procedural fixed 9-ring chain segment with stable keypoints."""
from __future__ import annotations
from typing import Dict, List, Tuple

try:
    import bpy  # type: ignore
    import mathutils  # type: ignore
except Exception:
    bpy = None
    mathutils = None


def build_chain_segment(class_id: int = 11) -> Dict:
    """Create a rigid 9-ring chain segment and return metadata.
    Returns dict with keys: obj (bpy object or None), keypoints_3d (list), class_id
    """
    keypoints_3d: List[List[float]] = []
    obj = None
    if bpy is not None:
        coll = bpy.context.collection
        # Create 9 torus rings offset along X
        prev = None
        centers = []
        for i in range(9):
            bpy.ops.mesh.primitive_torus_add(major_radius=0.05, minor_radius=0.015)
            ring = bpy.context.active_object
            ring.location = (i * 0.11, 0.0, 0.0)
            ring.rotation_euler = (0.0, 1.5708 if i % 2 == 0 else 0.0, 0.0)
            ring.pass_index = class_id
            centers.append([ring.location.x, ring.location.y, ring.location.z])
            if prev is None:
                obj = ring
                prev = ring
            else:
                # Join into single object
                prev.select_set(True)
                ring.select_set(True)
                bpy.context.view_layer.objects.active = prev
                bpy.ops.object.join()
                prev = bpy.context.active_object
        if obj is None:
            obj = prev
        keypoints_3d = centers
    else:
        # Provide nominal keypoints in absence of bpy for external logic
        keypoints_3d = [[i * 0.11, 0.0, 0.0] for i in range(9)]
    return {"obj": obj, "keypoints_3d": keypoints_3d, "class_id": class_id}

