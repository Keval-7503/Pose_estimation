# 6D Pose Estimation for Elongated Objects

Windows-focused synthetic RGB-D dataset generation and baseline evaluation pipeline for 6D pose estimation on elongated objects such as chains, toy trains, and robotic arms.

The project is designed around a practical robotics-perception problem: estimating object pose when the target has elongated geometry, partial symmetry, and occlusion.

## Demo

LinkedIn-ready demo assets are included in `outputs/linkedin_assets/`:

- `pose6d_xai_linkedin_demo.mp4`: short video showing pose/keypoint visualization and an explainability-style focus map.
- `pose6d_xai_linkedin_demo.gif`: GIF fallback for platforms that do not preview MP4 well.
- `linkedin_post_draft.md`: draft post text for sharing the project.

Note: the current shared animation is a compact visualization generated from project annotations and stylized pose overlays. The full Blender dataset renderer can generate real RGB, depth, mask, and occluded samples locally.

## Problem Statement

6D pose estimation predicts an object's 3D rotation and 3D translation from visual input. This is especially challenging for elongated objects because:

- small orientation errors can create large endpoint errors,
- visual symmetry can make multiple poses appear similar,
- occlusion removes important keypoint evidence,
- RGB-only appearance can be ambiguous without depth cues.

This project builds a reproducible synthetic-data pipeline and baseline methods to study those conditions.

## Objectives

- Generate synthetic RGB-D data for elongated objects using Blender.
- Export camera intrinsics, object transforms, keypoints, masks, depth maps, and occlusion metadata.
- Create clean and occluded dataset splits.
- Evaluate classical 6D pose baselines.
- Visualize pose predictions and explainability-style focus regions.
- Keep the workflow usable on Windows with PowerShell scripts.

## Repository Structure

```text
.
├── blender/                 # Blender scene generation, objects, materials, camera, compositor
├── notebooks/               # Lightweight exploratory notebooks
├── pose/                    # Pose baselines, metrics, evaluation, visualization helpers
├── tools/                   # Sanity checks, previews, LinkedIn demo generator
├── outputs/linkedin_assets/ # Small demo video/GIF and post draft
├── config.yaml              # Main dataset/render configuration
├── env.ps1                  # Windows environment setup helper
├── requirements.txt         # Python dependencies
└── README.md
```

Generated datasets are intentionally excluded from git. The dataset can be regenerated from the included source files and configuration.

## Data Generation

The Blender pipeline generates samples for:

- `chain`
- `toy_train`
- `robotic_arm`

Each generated sample can include:

- RGB image,
- depth image in meters,
- object ID mask,
- occluder mask,
- camera intrinsics,
- camera pose,
- object 6D pose,
- 2D and 3D keypoints,
- bounding box annotation.

The default configuration uses Kinect-style intrinsics at `640 x 480`.

## Methods

### PnP + RANSAC

The first baseline estimates pose from 2D/3D correspondences using Perspective-n-Point with RANSAC. This provides a simple and interpretable geometric baseline.

### Depth to ICP + PnP

The second baseline uses depth information to refine pose using an ICP-style alignment path before pose evaluation. This is useful for studying how RGB-D information affects elongated-object pose stability.

### XAI / Focus Visualization

The included demo visualizes pose evidence using an explainability-style focus map. This is meant as an inspection aid for understanding which visible object regions support pose reasoning. It should not be interpreted as neural-network attention unless a learned model is added.

## Evaluation Metrics

The evaluation code is structured around common 6D pose metrics:

- reprojection error,
- rotation error,
- translation error,
- ADD,
- ADD-S,
- occlusion-bin breakdown.

## Setup

Recommended Python version: `3.10` or `3.11`.

```powershell
cd pose6d_elon_win
.\env.ps1 -Python 3.11 -BlenderPath "C:\path\to\blender.exe"
```

If you want persistent local paths, copy `env.local.ps1.example` to `env.local.ps1` and edit the Blender/Python paths. The local file is ignored by git.

## Generate Dataset

```powershell
cd blender
.\run_all.ps1 -Engine eevee -CameraPreset kinect -BlenderPath "C:\path\to\blender.exe"
```

For higher-quality rendering:

```powershell
.\run_all.ps1 -Engine cycles -CameraPreset kinect -BlenderPath "C:\path\to\blender.exe"
```

## Run Checks

```powershell
python tools\sanity_check.py
```

## Evaluate Baselines

```powershell
python -m pose.evaluate --root ".\dataset" --preset both --report ".\reports" --limit 10
```

## Generate LinkedIn Demo Assets

```powershell
python tools\make_linkedin_demo.py
```

Outputs are written to:

```text
outputs/linkedin_assets/
```

## Current Limitations

- The project currently focuses on synthetic data and classical geometric baselines.
- The XAI visual is an explainability-style visualization, not a trained neural attention map.
- Full datasets and render outputs are not committed to keep the repository lightweight.
- Blender 4.x may require compatibility handling for render engine and compositor socket names; compatibility fixes are included in the current code.

## Tech Stack

- Python
- Blender / bpy
- OpenCV
- NumPy
- Open3D
- ImageIO
- Pillow
- Matplotlib
- PowerShell

## Use Cases

- robotics perception prototyping,
- synthetic data generation,
- RGB-D pose-estimation experiments,
- occlusion robustness analysis,
- computer vision portfolio demonstration.
