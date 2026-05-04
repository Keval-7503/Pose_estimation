"""
Camera utilities for setting exact intrinsics in Blender.
Windows-safe paths and guarded bpy import.
"""
from __future__ import annotations
import json
import os
from typing import Dict, Tuple

try:
    import bpy  # type: ignore
except Exception:
    bpy = None  # Allows import outside Blender


def compute_focal_length_mm(fx: float, sensor_width_mm: float, image_width_px: int) -> float:
    return fx * sensor_width_mm / float(image_width_px)


def setup_camera_from_config(cfg: Dict) -> Tuple[Dict, object, object]:
    """Create or configure the scene camera using config preset.
    Returns (K dict, camera_obj, camera_data).
    If bpy is not available, returns K and (None, None).
    """
    preset = cfg.get("camera_preset", "kinect")
    res = cfg["resolution"][preset]
    width = int(res["width"])  # px
    height = int(res["height"])  # px
    fx = float(res["fx"])  # px
    fy = float(res["fy"])  # px
    cx = float(res["cx"])  # px
    cy = float(res["cy"])  # px
    sensor_w = float(res.get("sensor_width_mm", 36.0))
    sensor_h = float(res.get("sensor_height_mm", 24.0))

    f_mm = compute_focal_length_mm(fx, sensor_w, width)

    K = {
        "width": width,
        "height": height,
        "fx": fx,
        "fy": fy,
        "cx": cx,
        "cy": cy,
        "sensor_width_mm": sensor_w,
        "sensor_height_mm": sensor_h,
        "focal_length_mm": f_mm,
        "matrix": [[fx, 0.0, cx], [0.0, fy, cy], [0.0, 0.0, 1.0]],
    }

    if bpy is None:
        return K, None, None

    # Ensure scene resolution
    bpy.context.scene.render.resolution_x = width
    bpy.context.scene.render.resolution_y = height
    bpy.context.scene.render.resolution_percentage = 100

    # Create camera if not present
    cam_data = bpy.data.cameras.new(name="Pose6D_Camera")
    cam_obj = bpy.data.objects.new("Pose6D_Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    # Set intrinsics
    cam_data.lens = f_mm
    cam_data.sensor_width = sensor_w
    cam_data.sensor_height = sensor_h
    cam_data.clip_start = 0.05
    cam_data.clip_end = 100.0

    # Store intrinsics in custom props for reference
    cam_obj["K"] = K

    return K, cam_obj, cam_data


def write_K_json(path: str, K: Dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(K, f, indent=2)

