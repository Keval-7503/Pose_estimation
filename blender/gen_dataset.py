"""Dataset generator for clean and occluded passes using Blender.
This module is safe to import without Blender; main() requires Blender.
"""
from __future__ import annotations
import argparse
import json
import os
import random
from datetime import datetime
from typing import Dict, List, Tuple

try:
    import bpy  # type: ignore
except Exception:
    bpy = None

# Support running as a script (Blender -P) and as a package
try:
    from . import camera as cam_mod  # type: ignore
    from . import materials  # type: ignore
    from . import utils  # type: ignore
    from . import occluders  # type: ignore
    from .objects_chain import build_chain_segment  # type: ignore
    from .objects_toy_train import build_toy_train  # type: ignore
    from .objects_robotic_arm import build_robotic_arm  # type: ignore
    from . import compositor as comp  # type: ignore
except Exception:
    import sys
    import os as _os
    here = _os.path.dirname(_os.path.abspath(__file__))
    sys.path.insert(0, here)
    sys.path.insert(0, _os.path.dirname(here))
    import camera as cam_mod  # type: ignore
    import materials  # type: ignore
    import utils  # type: ignore
    import occluders  # type: ignore
    from objects_chain import build_chain_segment  # type: ignore
    from objects_toy_train import build_toy_train  # type: ignore
    from objects_robotic_arm import build_robotic_arm  # type: ignore
    import compositor as comp  # type: ignore

def load_config(path: str) -> Dict:
    import yaml
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def compute_counts(total: int, clean_ratio: float) -> Dict:
    clean = int(round(total * clean_ratio))
    occ = total - clean
    def split_counts(n: int):
        tr = int(round(n * 0.70))
        va = int(round(n * 0.15))
        te = n - tr - va
        return {"train": tr, "val": va, "test": te}
    return {"clean": split_counts(clean), "occluded": split_counts(occ)}


def clear_scene():
    if bpy is None:
        return
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_engine(engine: str, cycles_samples: int = 48, denoise: bool = True):
    if bpy is None:
        return
    engine = engine.lower()
    if engine == "cycles":
        bpy.context.scene.render.engine = 'CYCLES'
        bpy.context.scene.cycles.samples = cycles_samples
        bpy.context.scene.cycles.use_denoising = bool(denoise)
    else:
        try:
            bpy.context.scene.render.engine = 'BLENDER_EEVEE'
        except TypeError:
            bpy.context.scene.render.engine = 'BLENDER_EEVEE_NEXT'


def mat4_to_list(M) -> List[List[float]]:
    return [[float(M[i][j]) for j in range(4)] for i in range(4)]


def project_points(cam_obj, K: Dict, pts_world: List[Tuple[float, float, float]]) -> List[List[float]]:
    import mathutils
    fx, fy, cx, cy = K["fx"], K["fy"], K["cx"], K["cy"]
    RT = cam_obj.matrix_world.inverted()
    out = []
    for p in pts_world:
        v = mathutils.Vector((p[0], p[1], p[2], 1.0))
        vc = RT @ v
        X, Y, Z = float(vc.x), float(vc.y), float(vc.z)
        if Z <= 1e-6:
            out.append([float('nan'), float('nan')])
        else:
            u = fx * (X / Z) + cx
            v2 = fy * (Y / Z) + cy
            out.append([float(u), float(v2)])
    return out


def count_visible_pixels_from_viewer(cls_id: int) -> int:
    # Access the viewer image (mask) and count pixels equal to class id
    if bpy is None:
        return 0
    img = bpy.data.images.get('Viewer Node') or bpy.data.images.get('VIEWER_MASK')
    if img is None:
        return 0
    px = list(img.pixels)  # RGBA floats
    w, h = img.size
    count = 0
    # The value is in the first channel per pixel
    for y in range(h):
        base = y * w * 4
        for x in range(w):
            v = px[base + x*4]
            if int(round(v)) == int(cls_id):
                count += 1
    return count


def save_json(path: str, data) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def instantiate_class(name: str):
    if name == "chain":
        return build_chain_segment(class_id=11)
    if name == "toy_train":
        return build_toy_train(class_id=21)
    if name == "robotic_arm":
        return build_robotic_arm(base_class_id=31, link_ids=[31, 32, 33], include_per_link=False)
    raise ValueError(f"Unknown class: {name}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out_root", type=str, default="..\\dataset")
    parser.add_argument("--engine", type=str, default="eevee")
    parser.add_argument("--camera_preset", type=str, default="kinect")
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--config", type=str, default="..\\config.yaml")
    # When running inside Blender, sys.argv contains Blender flags too. Only parse after '--'.
    import sys as _sys
    if "--" in _sys.argv:
        _argv = _sys.argv[_sys.argv.index("--") + 1 :]
    else:
        _argv = None  # default behavior
    args = parser.parse_args(_argv)

    cfg = load_config(args.config)
    cfg["camera_preset"] = args.camera_preset or cfg.get("camera_preset", "kinect")
    out_root = os.path.normpath(args.out_root)
    utils.set_seed(int(args.seed))

    # Early out if Blender missing (allows import for static checks)
    if bpy is None:
        print("[gen_dataset] Blender (bpy) not available. This script must be run via Blender.")
        return

    # Scene setup
    clear_scene()
    set_engine(args.engine, cfg["render"]["cycles_samples"], cfg["render"]["use_denoise"])
    utils.setup_world_background()
    K, cam_obj, cam_data = cam_mod.setup_camera_from_config(cfg)

    # Save top-level camera model file
    top_camera_json = os.path.join(out_root, "camera_model.json")
    os.makedirs(os.path.dirname(top_camera_json), exist_ok=True)
    save_json(top_camera_json, {"preset": cfg["camera_preset"], "K": K})

    manifest = {"created": datetime.now().isoformat(timespec="seconds"), "classes": {}, "passes": ["clean", "occluded"]}

    # Counts planning
    total_per_class = int(cfg["counts_per_class"]["total"])
    clean_ratio = float(cfg["counts_per_class"]["clean_ratio"])
    counts = compute_counts(total_per_class, clean_ratio)

    # For each class
    for cls in cfg["classes"]:
        manifest["classes"][cls] = counts
        # Compute directories and indices per split
        split_order = ["train", "val", "test"]
        for p in ["clean", "occluded"]:
            for sp in split_order:
                for ch in ["rgb", "mask", "depth", "ann"]:
                    utils.ensure_dir(os.path.join(out_root, cls, p, sp, ch))

        # Prepare scene
        clear_scene()
        set_engine(args.engine, cfg["render"]["cycles_samples"], cfg["render"]["use_denoise"])
        utils.setup_world_background()
        K, cam_obj, cam_data = cam_mod.setup_camera_from_config(cfg)
        obj_info = instantiate_class(cls)
        cls_id = int(obj_info["class_id"]) if "class_id" in obj_info else 1
        obj = obj_info.get("base_obj") or obj_info.get("obj")
        keypoints_local = obj_info.get("keypoints_3d", [])
        # Convert provided keypoints to object-local if in world
        if bpy is not None and obj is not None and keypoints_local:
            inv0 = obj.matrix_world.inverted()
            import mathutils
            keypoints_local = [list((inv0 @ mathutils.Vector([p[0], p[1], p[2], 1.0])).to_3d()) for p in keypoints_local]

        # Randomize lights
        for i in range(3):
            l = materials.add_area_light(f"L{i}", power_watts=random.uniform(50.0, 200.0), kelvin=random.uniform(3500.0, 6500.0))
            if l is not None:
                l.location = (random.uniform(-1.0, 1.0), random.uniform(-1.0, 1.0), random.uniform(0.5, 2.0))

        # Materials
        if obj is not None and hasattr(obj, "data"):
            mat = materials.random_pbr_material("P6_Mat")
            if mat is not None:
                if len(obj.data.materials) == 0:
                    obj.data.materials.append(mat)
                else:
                    obj.data.materials[0] = mat

        # Compositor
        comp.setup_compositor()

        # Per-split counters
        counters = {p: {sp: 1 for sp in split_order} for p in ["clean", "occluded"]}

        # Pre-generate pose seeds so clean and occluded share identical poses per index
        pose_seeds = {sp: [] for sp in split_order}
        for sp in split_order:
            m = min(counts["clean"][sp], counts["occluded"][sp])
            pose_seeds[sp] = [random.randint(0, 2**31-1) for _ in range(max(m, 0))]

        # Generate samples
        for p in ["clean", "occluded"]:
            for sp in split_order:
                n_samp = counts[p][sp]
                for i in range(n_samp):
                    idx = counters[p][sp]
                    counters[p][sp] += 1

                    # Randomize camera orbit and object pose
                    if bpy is not None and obj is not None:
                        # Ensure same pose for corresponding clean/occluded by resetting seed
                        if idx-1 < len(pose_seeds[sp]):
                            random.seed(pose_seeds[sp][idx-1])
                        # Object pose
                        obj.location = (random.uniform(-0.05, 0.05), random.uniform(-0.05, 0.05), random.uniform(0.0, 0.05))
                        obj.rotation_euler = (random.uniform(0, 6.28), random.uniform(0, 6.28), random.uniform(0, 6.28))
                        # Camera
                        utils.camera_orbit_around(obj, radius=random.uniform(0.6, 1.2), elev_deg=random.uniform(5, 45), azim_deg=random.uniform(0, 360))

                    # Set outputs and frame number
                    rgb_dir = os.path.join(out_root, cls, p, sp, "rgb")
                    mask_dir = os.path.join(out_root, cls, p, sp, "mask")
                    depth_dir = os.path.join(out_root, cls, p, sp, "depth")
                    comp.set_output_paths(rgb_dir, mask_dir, depth_dir)
                    bpy.context.scene.frame_current = idx

                    # If occluded, place occluders and control ratio using the clean baseline from the same pose
                    added_occluders = []
                    clean_mask_area = None
                    if p == "occluded":
                        # Measure baseline clean visibility
                        bpy.ops.render.render(write_still=False)
                        clean_mask_area = max(1, count_visible_pixels_from_viewer(cls_id))
                        # Now add occluders until target occlusion achieved
                        tmin = float(cfg["occlusion"]["target_min"])  # 0.30
                        tmax = float(cfg["occlusion"]["target_max"])  # 0.40
                        for attempt in range(15):
                            o = occluders.add_random_occluder()
                            if o is not None:
                                added_occluders.append(o)
                            bpy.ops.render.render(write_still=False)
                            vis = count_visible_pixels_from_viewer(cls_id)
                            ratio = (vis / max(1, clean_mask_area)) if clean_mask_area else 0.0
                            if (1.0 - ratio) >= (tmin - 0.02) and (1.0 - ratio) <= (tmax + 0.02):
                                break

                    # Prepare annotation
                    width, height = int(K["width"]), int(K["height"])
                    # Compute keypoints (projected)
                    k3d_world = []
                    k2d = []
                    if bpy is not None and obj is not None and keypoints_local:
                        import mathutils
                        for pL in keypoints_local:
                            pw = (obj.matrix_world @ mathutils.Vector([pL[0], pL[1], pL[2], 1.0])).to_3d()
                            k3d_world.append([float(pw.x), float(pw.y), float(pw.z)])
                        k2d = project_points(cam_obj, K, k3d_world)

                    # Render final (for clean it's the only render; for occluded latest state applies)
                    bpy.ops.render.render(write_still=False)

                    # Build annotation
                    ann = {
                        "file_name": f"{idx:06d}.png",
                        "width": width, "height": height,
                        "K": K["matrix"],
                        "camera": {k: K[k] for k in ["fx","fy","cx","cy","sensor_width_mm","sensor_height_mm","focal_length_mm"]},
                        "T_wc": mat4_to_list(cam_obj.matrix_world) if bpy is not None else [[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]],
                        "objects": [
                            {
                                "class_id": cls_id,
                                "T_wo": mat4_to_list(obj.matrix_world) if bpy is not None and obj is not None else [[1,0,0,0],[0,1,0,0],[0,0,1,0],[0,0,0,1]],
                                "keypoints_3d": k3d_world,
                                "keypoints_2d": k2d,
                                "bbox_xywh": [0,0,0,0],
                            }
                        ]
                    }
                    # Compute bbox directly from viewer mask
                    if bpy is not None:
                        img = bpy.data.images.get('Viewer Node') or bpy.data.images.get('VIEWER_MASK')
                        if img is not None:
                            px = list(img.pixels)
                            w, h = img.size
                            xs = []
                            ys = []
                            for y in range(h):
                                base = y * w * 4
                                for x in range(w):
                                    v = px[base + x*4]
                                    if int(round(v)) == int(cls_id):
                                        xs.append(x); ys.append(y)
                            if xs:
                                x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
                                ann["objects"][0]["bbox_xywh"] = [int(x0), int(y0), int(x1-x0+1), int(y1-y0+1)]

                    # Save annotation
                    ann_dir = os.path.join(out_root, cls, p, sp, "ann")
                    with open(os.path.join(ann_dir, f"{idx:06d}.json"), "w", encoding="utf-8") as f:
                        json.dump(ann, f, indent=2)

                    # Cleanup occluders for next sample
                    if added_occluders and bpy is not None:
                        for o in added_occluders:
                            try:
                                bpy.data.objects.remove(o, do_unlink=True)
                            except Exception:
                                pass

    # Save manifest
    save_json(os.path.join(out_root, "manifest.json"), manifest)
    print("[gen_dataset] Rendering completed for all planned samples.")


if __name__ == "__main__":
    main()
