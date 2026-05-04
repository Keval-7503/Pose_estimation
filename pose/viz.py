"""Visualization helpers; guarded optional dependencies."""
from __future__ import annotations
import os
from typing import Optional

try:
    import numpy as np  # type: ignore
except Exception:
    np = None  # type: ignore

try:
    import cv2  # type: ignore
except Exception:
    cv2 = None

try:
    import matplotlib.pyplot as plt  # type: ignore
except Exception:
    plt = None


def draw_axes(image, K, R, t, scale: float = 0.05):
    if np is None:
        return image
    if cv2 is None:
        return image
    axes = np.float32([[0,0,0], [scale,0,0], [0,scale,0], [0,0,scale]])
    rvec, _ = cv2.Rodrigues(R)
    tvec = t.reshape(3, 1)
    pts2d, _ = cv2.projectPoints(axes, rvec, tvec, K, None)
    pts2d = pts2d.squeeze(1).astype(int)
    img = image.copy()
    cv2.line(img, tuple(pts2d[0]), tuple(pts2d[1]), (0,0,255), 2)
    cv2.line(img, tuple(pts2d[0]), tuple(pts2d[2]), (0,255,0), 2)
    cv2.line(img, tuple(pts2d[0]), tuple(pts2d[3]), (255,0,0), 2)
    return img


def show_panel(rgb, mask: Optional[object] = None, depth: Optional[object] = None, title: str = "") -> None:
    if plt is None:
        return
    ncols = 1 + int(mask is not None) + int(depth is not None)
    fig, axs = plt.subplots(1, ncols, figsize=(4*ncols, 4))
    if ncols == 1:
        axs = [axs]
    axs[0].imshow(cv2.cvtColor(rgb, cv2.COLOR_BGR2RGB) if cv2 is not None else rgb)
    axs[0].set_title("RGB")
    i = 1
    if mask is not None:
        axs[i].imshow(mask, cmap='gray')
        axs[i].set_title("Mask")
        i += 1
    if depth is not None:
        axs[i].imshow(depth, cmap='inferno')
        axs[i].set_title("Depth")
    fig.suptitle(title)
    plt.tight_layout()
    plt.show()
