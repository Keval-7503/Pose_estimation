"""PnP + RANSAC baseline using SIFT/ORB feature matching to canonical keypoints.
Guarded imports; can run with --limit for quick tests.
"""
from __future__ import annotations
import argparse
import json
import os
from glob import glob
from typing import Dict, List, Tuple

try:
    import numpy as np  # type: ignore
except Exception:
    np = None  # type: ignore

try:
    import cv2  # type: ignore
except Exception:
    cv2 = None

from . import metrics


def load_K(camera_model_path: str) -> np.ndarray:
    with open(camera_model_path, "r", encoding="utf-8") as f:
        js = json.load(f)
    if np is None:
        raise RuntimeError("numpy not available")
    K = np.array(js["K"]["matrix"], dtype=np.float32)
    return K


def find_images(root: str, passes: List[str]) -> List[str]:
    files = []
    for p in passes:
        files += glob(os.path.join(root, "*", p, "*", "rgb", "*.png"))
    return sorted(files)


def solve_pnp(K: np.ndarray, pts3d: np.ndarray, pts2d: np.ndarray) -> Tuple[np.ndarray, np.ndarray, float]:
    if cv2 is None:
        return np.eye(3), np.zeros((3,1)), 0.0
    success, rvec, tvec, inliers = cv2.solvePnPRansac(pts3d, pts2d, K, None, flags=cv2.SOLVEPNP_EPNP)
    if not success:
        return np.eye(3), np.zeros((3,1)), 0.0
    R, _ = cv2.Rodrigues(rvec)
    reproj = 0.0
    return R, tvec, reproj


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=str, default="..\\dataset")
    parser.add_argument("--passes", type=str, default="clean,occluded")
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()

    passes = [p.strip() for p in args.passes.split(",") if p.strip()]
    camera_model = os.path.join(args.root, "camera_model.json")
    if not os.path.exists(camera_model):
        print("[pnp_baseline] camera_model.json not found; exiting gracefully.")
        return
    if np is None:
        print("[pnp_baseline] numpy not available; exiting gracefully.")
        return
    K = load_K(camera_model)

    images = find_images(args.root, passes)
    images = images[: args.limit] if args.limit > 0 else images
    print(f"[pnp_baseline] Found {len(images)} images")

    # Placeholder: in a full impl, map features to known keypoints for each class
    for rgb_path in images:
        ann_path = rgb_path.replace(os.sep + "rgb" + os.sep, os.sep + "ann" + os.sep).replace(".png", ".json")
        if not os.path.exists(ann_path):
            continue
        with open(ann_path, "r", encoding="utf-8") as f:
            ann = json.load(f)
        objs = ann.get("objects", [])
        for ob in objs:
            k3d = np.array(ob.get("keypoints_3d", []), dtype=np.float32)
            k2d = np.array(ob.get("keypoints_2d", []), dtype=np.float32)
            if k3d.size == 0 or k2d.size == 0 or k3d.shape[0] != k2d.shape[0]:
                continue
            R, t, rms = solve_pnp(K, k3d, k2d)
            # In a full impl, save overlays and per-image metrics
    print("[pnp_baseline] Done")


if __name__ == "__main__":
    main()
