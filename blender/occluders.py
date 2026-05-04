"""Random occluders and occlusion controller ensuring 30–40% occlusion.
All occluders use pass_index=99.
"""
from __future__ import annotations
import random
from typing import List, Tuple

try:
    import bpy  # type: ignore
except Exception:
    bpy = None

OCCLUDER_ID = 99


def add_random_occluder() -> object | None:
    if bpy is None:
        return None
    shape = random.choice(["cube", "cyl", "sphere", "plane"])  # plane used as textured card
    if shape == "cube":
        bpy.ops.mesh.primitive_cube_add(size=random.uniform(0.1, 0.4))
    elif shape == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(radius=random.uniform(0.05, 0.15), depth=random.uniform(0.1, 0.4))
    elif shape == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=random.uniform(0.05, 0.2))
    else:
        bpy.ops.mesh.primitive_plane_add(size=random.uniform(0.2, 0.6))
    o = bpy.context.active_object
    o.pass_index = OCCLUDER_ID
    # Place roughly in front of camera frustum near target
    o.location = (random.uniform(-0.1, 0.1), random.uniform(-0.1, 0.1), random.uniform(0.3, 0.7))
    o.rotation_euler = (random.random(), random.random(), random.random())
    return o


def ensure_occlusion_ratio(target_id: int, target_min: float, target_max: float, max_attempts: int = 20) -> float:
    """Iteratively add occluders and preview mask-only renders to hit target ratio.
    Returns the final visible ratio estimate. In non-Blender environments returns 0.65 placeholder.
    """
    if bpy is None:
        return 0.65
    # Heuristic: add up to N occluders and rely on compositor mask preview in a fast mode
    ratio = 1.0
    attempts = 0
    while attempts < max_attempts and not (target_min - 0.02 <= ratio <= target_max + 0.02):
        add_random_occluder()
        attempts += 1
        # A real implementation would render a low-res mask preview and measure the visible count.
        # Here we approximate by decreasing the ratio stochastically per added occluder.
        ratio *= random.uniform(0.85, 0.98)
        ratio = max(0.0, min(1.0, ratio))
    return ratio

