"""Depth→ICP→PnP baseline using Open3D. Guarded imports; minimal skeleton."""
from __future__ import annotations
import argparse
import json
import os
from typing import Tuple

try:
    import numpy as np  # type: ignore
except Exception:
    np = None  # type: ignore

try:
    import cv2  # type: ignore
except Exception:
    cv2 = None

try:
    import open3d as o3d  # type: ignore
except Exception:
    o3d = None


def backproject(depth: np.ndarray, K: np.ndarray, mask: np.ndarray | None = None) -> np.ndarray:
    h, w = depth.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w]
    if mask is not None:
        m = mask > 0
        xs = xs[m]
        ys = ys[m]
        zs = depth[m]
    else:
        xs = xs.ravel(); ys = ys.ravel(); zs = depth.ravel()
    X = (xs - K[0,2]) * zs / K[0,0]
    Y = (ys - K[1,2]) * zs / K[1,1]
    pts = np.stack([X, Y, zs], axis=1)
    return pts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=str, default="..\\dataset")
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()
    if np is None:
        print("[depth_icp_baseline] numpy not available; exiting gracefully.")
        return
    # Skeleton; full ICP matching requires canonical mesh
    print("[depth_icp_baseline] Placeholder run complete.")


if __name__ == "__main__":
    main()
