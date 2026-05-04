"""Procedural fused toy train (5–6 cars) with stable keypoints."""
from __future__ import annotations
from typing import Dict, List

try:
    import bpy  # type: ignore
except Exception:
    bpy = None


def build_toy_train(class_id: int = 21, cars: int = 6) -> Dict:
    keypoints_3d: List[List[float]] = []
    obj = None
    cars = max(5, min(6, cars))
    length = cars * 0.15
    width = 0.08
    height = 0.08
    # Keypoints at corners and roofline
    keypoints_3d = [
        [0.0, -width/2, 0.0], [0.0, width/2, 0.0], [length, -width/2, 0.0], [length, width/2, 0.0],
        [0.0, -width/2, height], [0.0, width/2, height], [length, -width/2, height], [length, width/2, height],
    ]
    if bpy is not None:
        bpy.ops.mesh.primitive_cube_add(size=1.0)
        base = bpy.context.active_object
        base.scale = (length/2, width/2, height/2)
        base.location = (length/2, 0.0, height/2)
        base.pass_index = class_id
        # Add a roof
        bpy.ops.mesh.primitive_cylinder_add(radius=width/2, depth=length)
        roof = bpy.context.active_object
        roof.location = (length/2, 0.0, height + width/2)
        roof.rotation_euler = (0.0, 1.5708, 0.0)
        roof.pass_index = class_id
        base.select_set(True)
        roof.select_set(True)
        bpy.context.view_layer.objects.active = base
        bpy.ops.object.join()
        obj = bpy.context.active_object
    return {"obj": obj, "keypoints_3d": keypoints_3d, "class_id": class_id}

