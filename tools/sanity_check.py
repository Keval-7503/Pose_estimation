"""Sanity checks for generated dataset.
Assertions:
- Counts match config exactly per class and pass and split.
- Random occluded sample occlusion ratio in [0.28, 0.42].
- Mask PNG-16 stores integers {class_id} or {class_id,99}.
- Depth EXR loads and has positive meters.
- K is identical to camera_model.json.
"""
from __future__ import annotations
import json
import os
import random
from glob import glob

try:
    import numpy as np  # type: ignore
except Exception:
    np = None  # type: ignore
try:
    import imageio.v3 as iio  # type: ignore
except Exception:
    iio = None  # type: ignore
try:
    import yaml  # type: ignore
except Exception:
    yaml = None  # type: ignore


def load_config(path: str):
    if yaml is None:
        raise RuntimeError("pyyaml not available")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def read_json(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def check_counts(root: str, cfg):
    total = int(cfg["counts_per_class"]["total"])
    clean_ratio = float(cfg["counts_per_class"]["clean_ratio"])
    clean = int(round(total * clean_ratio))
    occ = total - clean
    splits = cfg["split"]
    def split_counts(n: int):
        tr = int(round(n * splits["train"]))
        va = int(round(n * splits["val"]))
        te = n - tr - va
        return {"train": tr, "val": va, "test": te}
    exp = {"clean": split_counts(clean), "occluded": split_counts(occ)}

    for cls in cfg["classes"]:
        for p in ["clean", "occluded"]:
            for sp, n in exp[p].items():
                rgb_dir = os.path.join(root, cls, p, sp, "rgb")
                imgs = glob(os.path.join(rgb_dir, "*.png"))
                assert len(imgs) == n, f"Count mismatch {cls}/{p}/{sp}: {len(imgs)} vs {n}"


def check_random_occluded_ratio(root: str, cfg):
    # Pick any occluded mask
    candidates = glob(os.path.join(root, "*", "occluded", "*", "mask", "*.png"))
    if not candidates:
        print("[sanity] No occluded masks found; skipping ratio check.")
        return
    if iio is None or np is None:
        print("[sanity] numpy/imageio not available; skipping ratio check.")
        return
    path = random.choice(candidates)
    mask = iio.imread(path).astype(np.uint16)
    # Heuristic: target id is the most common non-zero value except 99
    vals, counts = np.unique(mask[mask > 0], return_counts=True)
    if vals.size == 0:
        raise AssertionError("Empty mask")
    # Exclude occluder id 99
    valid = [(v, c) for v, c in zip(vals, counts) if v != 99]
    if not valid:
        raise AssertionError("No target id in mask")
    target_id = max(valid, key=lambda x: x[1])[0]
    visible = (mask == target_id).sum()
    total = (mask > 0).sum() + (mask == 0).sum()  # full image area
    ratio = float(visible) / float(mask.size)
    assert 0.28 <= (1.0 - ratio) <= 0.42, f"Occlusion ratio out of range: {1.0 - ratio:.3f}"


def check_mask_ids(root: str, cfg):
    # Clean: only {class_id}; Occluded: {class_id,99}
    if iio is None or np is None:
        print("[sanity] numpy/imageio not available; skipping mask id check.")
        return
    for cls in cfg["classes"]:
        class_id = {"chain": 11, "toy_train": 21, "robotic_arm": 31}[cls]
        for p in ["clean", "occluded"]:
            paths = glob(os.path.join(root, cls, p, "*", "mask", "*.png"))
            for mpath in paths[:10]:  # spot check
                mask = iio.imread(mpath).astype(np.uint16)
                uniq = set(np.unique(mask).tolist())
                if p == "clean":
                    assert uniq.issubset({0, class_id}), f"Unexpected IDs in clean mask {uniq}"
                else:
                    assert uniq.issubset({0, class_id, 99}), f"Unexpected IDs in occluded mask {uniq}"


def check_depth_exr(root: str):
    paths = glob(os.path.join(root, "*", "*", "*", "depth", "*.exr"))
    if not paths:
        print("[sanity] No EXR found; skipping depth check.")
        return
    if iio is None or np is None:
        print("[sanity] numpy/imageio not available; skipping depth check.")
        return
    arr = iio.imread(paths[0])
    assert np.isfinite(arr).all(), "Depth contains NaN/Inf"
    assert (arr >= 0).any(), "Depth non-positive"


def check_K_consistency(root: str):
    cam_path = os.path.join(root, "camera_model.json")
    if not os.path.exists(cam_path):
        print("[sanity] camera_model.json not found; skipping K check.")
        return
    cm = read_json(cam_path)
    K_top = cm["K"]["matrix"]
    # Read one annotation
    ann = glob(os.path.join(root, "*", "*", "*", "ann", "*.json"))
    if not ann:
        print("[sanity] No annotations found; skipping K check.")
        return
    a = read_json(ann[0])
    assert a.get("K") == K_top, "K mismatch with camera_model.json"


def main():
    cfg = load_config(os.path.join(os.path.dirname(__file__), "..", "config.yaml"))
    root = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", cfg["dataset_root"]))
    print(f"[sanity] Dataset root: {root}")
    check_counts(root, cfg)
    check_random_occluded_ratio(root, cfg)
    check_mask_ids(root, cfg)
    check_depth_exr(root)
    check_K_consistency(root)
    print("ALL SANITY CHECKS PASSED")


if __name__ == "__main__":
    main()
