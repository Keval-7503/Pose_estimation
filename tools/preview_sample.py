"""Quick sample viewer for RGB+mask+depth histogram+axes overlay."""
from __future__ import annotations
import argparse
import json
import os

try:
    import numpy as np  # type: ignore
except Exception:
    np = None  # type: ignore

try:
    import cv2  # type: ignore
except Exception:
    cv2 = None

try:
    import imageio.v3 as iio  # type: ignore
except Exception:
    iio = None

from ..pose.viz import draw_axes, show_panel


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ann", type=str, required=True)
    args = parser.parse_args()
    ann = json.load(open(args.ann, "r", encoding="utf-8"))
    rgb_path = args.ann.replace(os.sep + "ann" + os.sep, os.sep + "rgb" + os.sep).replace(".json", ".png")
    mask_path = args.ann.replace(os.sep + "ann" + os.sep, os.sep + "mask" + os.sep).replace(".json", ".png")
    depth_path = args.ann.replace(os.sep + "ann" + os.sep, os.sep + "depth" + os.sep).replace(".json", ".exr")
    if iio is None or np is None:
        print("imageio not available")
        return
    rgb = iio.imread(rgb_path)
    mask = iio.imread(mask_path)
    depth = iio.imread(depth_path)
    K = np.array(ann["K"], dtype=np.float32)
    if cv2 is not None:
        rgb = draw_axes(rgb, K, np.eye(3), np.zeros((3,1)))
    show_panel(rgb, mask, depth, title=os.path.basename(args.ann))


if __name__ == "__main__":
    main()
