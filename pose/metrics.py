"""Pose metrics: rotation/translation error, ADD/ADD-S, occlusion bins.
Safe to import without numpy; functions will raise if numpy missing.
"""
from __future__ import annotations
try:
    import numpy as np  # type: ignore
except Exception:  # pragma: no cover
    np = None  # type: ignore


def rotation_error_deg(R_gt, R_est) -> float:
    if np is None:
        raise RuntimeError("numpy not available")
    R = R_est @ R_gt.T
    cos = (np.trace(R) - 1.0) / 2.0
    cos = np.clip(cos, -1.0, 1.0)
    return float(np.degrees(np.arccos(cos)))


def translation_error(t_gt, t_est) -> float:
    if np is None:
        raise RuntimeError("numpy not available")
    return float(np.linalg.norm(t_gt.reshape(3) - t_est.reshape(3)))


def add_error(pts, R_gt, t_gt, R_est, t_est) -> float:
    if np is None:
        raise RuntimeError("numpy not available")
    X_gt = (R_gt @ pts.T).T + t_gt.reshape(1, 3)
    X_est = (R_est @ pts.T).T + t_est.reshape(1, 3)
    return float(np.mean(np.linalg.norm(X_gt - X_est, axis=1)))


def adds_error(pts, R_gt, t_gt, R_est, t_est) -> float:
    if np is None:
        raise RuntimeError("numpy not available")
    X_gt = (R_gt @ pts.T).T + t_gt.reshape(1, 3)
    X_est = (R_est @ pts.T).T + t_est.reshape(1, 3)
    # For symmetric, compute closest distance
    from scipy.spatial import cKDTree
    kdt = cKDTree(X_est)
    dists, _ = kdt.query(X_gt, k=1)
    return float(np.mean(dists))


def occlusion_bin(visible_ratio: float) -> str:
    occ = 1.0 - float(visible_ratio)
    if 0.30 <= occ < 0.35:
        return "30-35"
    if 0.35 <= occ <= 0.40:
        return "35-40"
    return "other"
