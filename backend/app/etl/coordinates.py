import json
from pathlib import Path

import numpy as np

CONFIG = Path(__file__).resolve().parents[3] / "data/config"
MAPS = json.loads((CONFIG / "maps.json").read_text())
AGENTS = json.loads((CONFIG / "agents.json").read_text())


def fit(points):
    samples = np.asarray(points, dtype=float)
    if samples.ndim != 2 or samples.shape[1] != 4 or len(samples) < 4 or not np.isfinite(samples).all():
        raise ValueError("Expected four or more finite XYUV pairs")
    design = np.column_stack((samples[:, :2], np.ones(len(samples))))
    matrix, _, rank, _ = np.linalg.lstsq(design, samples[:, 2:], rcond=None)
    if rank < 3 or np.linalg.matrix_rank(matrix[:2]) < 2:
        raise ValueError("Degenerate calibration")
    return matrix


def project(matrix, x, y):
    if x is None or y is None:
        return None
    uv = np.array([x, y, 1.0]) @ matrix
    if not np.isfinite(uv).all() or np.any(uv < -1e-9) or np.any(uv > 1+1e-9):
        return None
    return tuple(float(v) for v in uv.clip(0, 1).round(10))


def zone_at(zones, point):
    if point is None:
        return None
    x, y = point
    matches = []
    for name, polygon in zones.items():
        inside = False
        for (a, b), (c, d) in zip(polygon, polygon[1:] + polygon[:1]):
            # Leave polygon edges unassigned, regardless of traversal order.
            cross = (x-a)*(d-b) - (y-b)*(c-a)
            if (abs(cross) <= 1e-10 and min(a,c) <= x <= max(a,c)
                    and min(b,d) <= y <= max(b,d)):
                return None
            if (b > y) != (d > y) and x < (c-a)*(y-b)/(d-b)+a:
                inside = not inside
        if inside:
            matches.append(name)
    return matches[0] if len(matches) == 1 else None


def calibration(spec):
    matrix = fit(spec["anchors"])
    rows = np.array(spec["validation"], dtype=float)
    errors = np.c_[rows[:, :2], np.ones(len(rows))] @ matrix - rows[:, 2:]
    rmse = float(np.sqrt(np.mean(np.sum(errors**2, axis=1))))
    if not np.isfinite(rmse) or rmse > 0.02:
        raise ValueError("Held-out projection error exceeds tolerance")
    return matrix, rmse
