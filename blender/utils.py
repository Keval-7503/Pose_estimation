"""General Blender and dataset utilities (Windows-safe, guarded bpy)."""
from __future__ import annotations
import json
import math
import os
import random
from dataclasses import dataclass
from typing import Dict, List, Tuple, Optional

try:
    import bpy  # type: ignore
    import mathutils  # type: ignore
except Exception:
    bpy = None
    mathutils = None


def set_seed(seed: int) -> None:
    random.seed(seed)
    try:
        import numpy as _np
        _np.random.seed(seed)
    except Exception:
        pass


def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def setup_world_background(color=(0.03, 0.03, 0.03, 1.0)):
    if bpy is None:
        return
    world = bpy.data.worlds.new("Pose6D_World") if not bpy.context.scene.world else bpy.context.scene.world
    if bpy.context.scene.world is None:
        bpy.context.scene.world = world
    nodes = bpy.context.scene.world.node_tree
    if not nodes:
        world.use_nodes = True
        nodes = world.node_tree
    nt = nodes
    bg = nt.nodes.get("Background") or nt.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = color


def camera_orbit_around(obj, radius: float = 1.0, elev_deg: float = 20.0, azim_deg: float = 30.0):
    if bpy is None:
        return None
    cam = bpy.context.scene.camera
    if cam is None:
        return None
    elev = math.radians(elev_deg)
    azim = math.radians(azim_deg)
    x = radius * math.cos(elev) * math.cos(azim)
    y = radius * math.cos(elev) * math.sin(azim)
    z = radius * math.sin(elev)
    cam.location = (x, y, z)
    cam.rotation_euler = (math.radians(90 - elev_deg), 0.0, math.radians(90 + azim_deg))
    return cam


def compute_bbox_2d_from_mask(mask_img) -> Tuple[int, int, int, int]:
    # mask_img as numpy array
    import numpy as np
    ys, xs = np.where(mask_img > 0)
    if ys.size == 0 or xs.size == 0:
        return 0, 0, 0, 0
    x0, y0 = int(xs.min()), int(ys.min())
    x1, y1 = int(xs.max()), int(ys.max())
    return x0, y0, x1 - x0 + 1, y1 - y0 + 1


def quick_mask_area_ratio(mask_img, target_id: int) -> float:
    import numpy as np
    total = (mask_img == target_id).size
    visible = (mask_img == target_id).sum()
    if total == 0:
        return 0.0
    return float(visible) / float(total)


def annotation_dict(file_name: str,
                    size: Tuple[int, int],
                    K: Dict,
                    T_wc: List[List[float]],
                    objects: List[Dict]) -> Dict:
    return {
        "file_name": file_name,
        "width": size[0],
        "height": size[1],
        "K": K["matrix"],
        "camera": {
            "fx": K["fx"], "fy": K["fy"], "cx": K["cx"], "cy": K["cy"],
            "sensor_width_mm": K["sensor_width_mm"],
            "sensor_height_mm": K["sensor_height_mm"],
            "focal_length_mm": K["focal_length_mm"],
        },
        "T_wc": T_wc,
        "objects": objects,
    }


def make_object_entry(class_id: int,
                      T_wo: List[List[float]],
                      keypoints_3d: List[List[float]],
                      keypoints_2d: List[List[float]],
                      bbox_xywh: List[int]) -> Dict:
    return {
        "class_id": class_id,
        "T_wo": T_wo,
        "keypoints_3d": keypoints_3d,
        "keypoints_2d": keypoints_2d,
        "bbox_xywh": bbox_xywh,
    }

