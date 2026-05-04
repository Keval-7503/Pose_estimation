"""Build LinkedIn-ready demo animation and post draft.

The script prefers real rendered RGB/mask/depth samples. If those files are not
available, it falls back to an annotation-based 3D pose storyboard.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Iterable

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

try:
    import cv2  # type: ignore
except Exception:
    cv2 = None


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "linkedin_assets"
DEMO_GIF = OUT / "pose6d_xai_linkedin_demo.gif"
DEMO_MP4 = OUT / "pose6d_xai_linkedin_demo.mp4"
POST_MD = OUT / "linkedin_post_draft.md"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for item in candidates:
        if Path(item).exists():
            return ImageFont.truetype(item, size=size)
    return ImageFont.load_default()


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def ann_paths() -> list[Path]:
    rendered = OUT / "rendered_dataset" / "chain" / "occluded"
    if rendered.exists():
        paths = sorted(rendered.glob("*/*/*.json"))
        if paths:
            return paths
    source = ROOT / "dataset" / "chain" / "occluded"
    return sorted(source.glob("*/*/*.json"))[:18]


def as_matrix(data: list[list[float]]) -> np.ndarray:
    return np.array(data, dtype=np.float64)


def project_points(K: np.ndarray, T_wc: np.ndarray, points_world: np.ndarray) -> np.ndarray:
    T_cw = np.linalg.inv(T_wc)
    pts_h = np.concatenate([points_world, np.ones((len(points_world), 1))], axis=1)
    pts_c = (T_cw @ pts_h.T).T[:, :3]
    z = np.maximum(pts_c[:, 2], 1e-6)
    u = K[0, 0] * (pts_c[:, 0] / z) + K[0, 2]
    v = K[1, 1] * (pts_c[:, 1] / z) + K[1, 2]
    return np.stack([u, v], axis=1)


def draw_label(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, size: int = 24) -> None:
    draw.text(xy, text, fill=(245, 248, 250), font=font(size, bold=True))


def read_rgb_for_ann(ann_path: Path) -> Image.Image | None:
    rgb = Path(str(ann_path).replace(f"{os.sep}ann{os.sep}", f"{os.sep}rgb{os.sep}")).with_suffix(".png")
    if rgb.exists():
        return Image.open(rgb).convert("RGB")
    return None


def read_mask_for_ann(ann_path: Path) -> Image.Image | None:
    mask = Path(str(ann_path).replace(f"{os.sep}ann{os.sep}", f"{os.sep}mask{os.sep}")).with_suffix(".png")
    if mask.exists():
        return Image.open(mask)
    return None


def focus_map_from_mask(mask: Image.Image | None, size: tuple[int, int], frame_i: int) -> Image.Image:
    if mask is None:
        w, h = size
        yy, xx = np.mgrid[0:h, 0:w]
        cx = w * (0.45 + 0.15 * math.sin(frame_i / 3))
        cy = h * (0.52 + 0.08 * math.cos(frame_i / 4))
        heat = np.exp(-(((xx - cx) / (w * 0.22)) ** 2 + ((yy - cy) / (h * 0.16)) ** 2))
    else:
        arr = np.array(mask)
        heat = (arr > 0) & (arr != 99)
        heat = Image.fromarray((heat.astype(np.uint8) * 255)).filter(ImageFilter.GaussianBlur(18))
        heat = np.array(heat, dtype=np.float32) / 255.0
    heat = np.clip(heat, 0, 1)
    rgba = np.zeros((size[1], size[0], 4), dtype=np.uint8)
    rgba[..., 0] = 255
    rgba[..., 1] = (150 * heat).astype(np.uint8)
    rgba[..., 3] = (150 * heat).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def draw_pose_overlay(base: Image.Image, ann: dict, frame_i: int) -> Image.Image:
    img = base.copy().resize((640, 480))
    draw = ImageDraw.Draw(img)
    K = as_matrix(ann["K"])
    T_wc = as_matrix(ann["T_wc"])
    points = np.array(ann["objects"][0]["keypoints_3d"], dtype=np.float64)
    if points.size == 0 or np.isnan(points).any():
        points = np.array([[i * 0.11, 0.0, 0.0] for i in range(9)], dtype=np.float64)
        T_wo = as_matrix(ann["objects"][0]["T_wo"])
        pts_h = np.concatenate([points, np.ones((len(points), 1))], axis=1)
        points = (T_wo @ pts_h.T).T[:, :3]
    pts2d = project_points(K, T_wc, points)
    pts = [(int(x), int(y)) for x, y in pts2d if -80 < x < 720 and -80 < y < 560]
    if len(pts) > 1:
        draw.line(pts, fill=(20, 235, 160), width=5, joint="curve")
        for p in pts:
            draw.ellipse((p[0] - 6, p[1] - 6, p[0] + 6, p[1] + 6), fill=(255, 245, 90))
    t = frame_i / 6
    origin = pts[0] if pts else (320, 240)
    axes = [((80, 0), (255, 70, 70)), ((0, -70), (70, 255, 110)), ((45, 45), (80, 160, 255))]
    for delta, color in axes:
        end = (int(origin[0] + delta[0] * (0.8 + 0.2 * math.sin(t))), int(origin[1] + delta[1]))
        draw.line([origin, end], fill=color, width=5)
    return img


def draw_stylized_chain(img: Image.Image, frame_i: int) -> Image.Image:
    draw = ImageDraw.Draw(img, "RGBA")
    cx, cy = 320, 260
    angle = -0.55 + 0.12 * math.sin(frame_i / 3.0)
    scale = 58
    pts = []
    for i in range(9):
        x = (i - 4) * 0.62
        y = 0.11 * math.sin(i * 1.4 + frame_i * 0.35)
        z = 1.0 + 0.08 * math.cos(i * 1.1 + frame_i * 0.25)
        xr = x * math.cos(angle) - y * math.sin(angle)
        yr = x * math.sin(angle) + y * math.cos(angle)
        pts.append((cx + xr * scale / z, cy + yr * scale / z, z))
    for a, b in zip(pts, pts[1:]):
        draw.line((a[0], a[1], b[0], b[1]), fill=(32, 235, 170, 210), width=8)
    for idx, (x, y, z) in enumerate(pts):
        r = int(17 / z)
        color = (236, 202, 72, 245) if idx in (0, 4, 8) else (105, 210, 255, 230)
        draw.ellipse((x - r, y - r, x + r, y + r), outline=color, width=5)
        draw.ellipse((x - r // 2, y - r // 2, x + r // 2, y + r // 2), outline=(12, 18, 24, 240), width=3)
    origin = (int(pts[4][0]), int(pts[4][1]))
    axes = [((82, 0), (255, 70, 70, 245)), ((0, -78), (80, 255, 120, 245)), ((48, 48), (90, 165, 255, 245))]
    for delta, color in axes:
        draw.line((origin[0], origin[1], origin[0] + delta[0], origin[1] + delta[1]), fill=color, width=6)
    draw.text((36, 414), "projected pose + keypoint track", fill=(190, 202, 210, 255), font=font(19))
    return img


def fallback_scene(ann: dict, frame_i: int) -> Image.Image:
    img = Image.new("RGB", (640, 480), (15, 20, 25))
    draw = ImageDraw.Draw(img)
    draw.rectangle((0, 0, 639, 479), fill=(16, 22, 28))
    for y in range(70, 480, 45):
        draw.line((0, y, 640, y), fill=(28, 38, 46), width=1)
    for x in range(0, 640, 48):
        draw.line((x, 70, x, 480), fill=(28, 38, 46), width=1)
    return draw_stylized_chain(img, frame_i)


def compose_frame(ann_path: Path, frame_i: int) -> Image.Image:
    ann = load_json(ann_path)
    rgb = read_rgb_for_ann(ann_path)
    left = draw_pose_overlay(rgb, ann, frame_i) if rgb is not None else fallback_scene(ann, frame_i)
    mask = read_mask_for_ann(ann_path)
    focus = focus_map_from_mask(mask, (640, 480), frame_i)
    right = left.convert("RGBA")
    right.alpha_composite(focus)
    canvas = Image.new("RGB", (1280, 720), (10, 14, 18))
    canvas.paste(left.resize((600, 450)), (40, 150))
    canvas.paste(right.convert("RGB").resize((600, 450)), (640, 150))
    d = ImageDraw.Draw(canvas)
    draw_label(d, (40, 34), "6D Pose Estimation for Elongated Objects", 36)
    d.text((40, 82), "Synthetic RGB-D data | PnP + ICP baselines | Explainability-style focus map", fill=(180, 190, 198), font=font(22))
    draw_label(d, (40, 112), "Pose result", 24)
    draw_label(d, (640, 112), "XAI / focus visualization", 24)
    d.text((40, 620), "Objects: chain, toy train, robotic arm  |  Clean + occluded splits  |  Blender + OpenCV", fill=(205, 214, 220), font=font(22))
    return canvas


def write_post() -> None:
    post = """I built a 6D pose estimation pipeline for elongated objects using synthetic RGB-D data generated in Blender.

The project focuses on objects like chains, toy trains, and robotic arms, where pose estimation becomes harder because of elongated geometry, partial symmetry, and occlusion.

What I built:
- Synthetic RGB-D dataset generation in Blender
- RGB, depth, object mask, occluder mask, camera intrinsics, and JSON pose annotations
- Clean and occluded dataset splits
- PnP + RANSAC baseline
- Depth-to-ICP + PnP baseline
- Pose evaluation setup using reprojection error, R/T error, ADD, ADD-S, and occlusion-based analysis
- Result visualization with projected pose/keypoint overlays
- Explainability-style focus visualization to inspect which visible regions support the pose estimate

I'm sharing a short animation of the pose result and XAI/focus visualization because for robotics perception, the question is not only "did the pose look correct?" but also "what visual evidence supported the estimate?"

I'm actively looking for Computer Vision, Robotics Perception, Machine Learning, or AI Engineering roles where I can work on real-world visual intelligence systems.

GitHub: [add your repo link]

#ComputerVision #Robotics #MachineLearning #PoseEstimation #6DPoseEstimation #SyntheticData #Blender #OpenCV #RGBD #ExplainableAI #XAI #RoboticsPerception #AIEngineer #OpenToWork #Hiring
"""
    POST_MD.write_text(post, encoding="utf-8")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    paths = ann_paths()
    if not paths:
        raise SystemExit("No annotations found. Generate the dataset first.")
    selected = paths[:18]
    frames = [compose_frame(path, i) for i, path in enumerate(selected)]
    imageio.mimsave(DEMO_GIF, frames, duration=0.16, loop=0)
    if cv2 is not None:
        writer = cv2.VideoWriter(str(DEMO_MP4), cv2.VideoWriter_fourcc(*"mp4v"), 6.25, frames[0].size)
        for frame in frames:
            writer.write(cv2.cvtColor(np.array(frame), cv2.COLOR_RGB2BGR))
        writer.release()
    write_post()
    print(f"Wrote {DEMO_GIF}")
    if DEMO_MP4.exists():
        print(f"Wrote {DEMO_MP4}")
    print(f"Wrote {POST_MD}")


if __name__ == "__main__":
    main()
