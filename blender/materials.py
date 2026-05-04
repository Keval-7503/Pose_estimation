"""Procedural PBR materials and lighting utilities (guarded when no bpy)."""
from __future__ import annotations
import random
from typing import Tuple

try:
    import bpy  # type: ignore
except Exception:
    bpy = None


def kelvin_to_rgb(kelvin: float) -> Tuple[float, float, float]:
    k = kelvin / 100.0
    # Simple approximation
    r = 255.0 if k <= 66 else 329.698727446 * ((k - 60.0) ** -0.1332047592)
    g = 99.4708025861 * (k ** 0.1332047592) if k <= 66 else 288.1221695283 * ((k - 60.0) ** -0.0755148492)
    b = 0.0 if k <= 19 else (138.5177312231 * ((k - 10.0) ** 0.058) if k <= 66 else 255.0)
    r = max(0.0, min(255.0, r)) / 255.0
    g = max(0.0, min(255.0, g)) / 255.0
    b = max(0.0, min(255.0, b)) / 255.0
    return (r, g, b)


def random_pbr_material(name: str = "P6_PBR"):
    if bpy is None:
        return None
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    # Random base color and properties
    bsdf.inputs[0].default_value = (random.random(), random.random(), random.random(), 1.0)
    bsdf.inputs[4].default_value = random.uniform(0.0, 1.0)  # metallic
    bsdf.inputs[7].default_value = random.uniform(0.1, 0.9)  # roughness
    # Optional noise texture to break uniformity
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs[2].default_value = random.uniform(1.0, 10.0)  # scale
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = 'MULTIPLY'
    nt.links.new(noise.outputs[1], mix.inputs[1])
    nt.links.new(bsdf.outputs[0], mix.inputs[2])
    out = nt.nodes.get("Material Output")
    nt.links.new(mix.outputs[0], out.inputs[0])
    return mat


def add_area_light(name: str, power_watts: float, kelvin: float = 5000.0):
    if bpy is None:
        return None
    light_data = bpy.data.lights.new(name=name, type='AREA')
    light_obj = bpy.data.objects.new(name, light_data)
    bpy.context.collection.objects.link(light_obj)
    light_data.energy = power_watts
    light_data.color = kelvin_to_rgb(kelvin)
    return light_obj

