"""Estimate ground and simple roof profiles from a local, classified lidar array."""

import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter, distance_transform_edt, map_coordinates
from shapely.geometry.polygon import orient


def grid(pts, x0, y0, shape, res):
    x, y, z, c = pts.T
    ok = c == 2
    yi = np.floor((y[ok] - y0) / res).astype(int)
    xi = np.floor((x[ok] - x0) / res).astype(int)
    z1 = z[ok]
    ind = (yi >= 0) & (yi < shape) & (xi >= 0) & (xi < shape)
    ij = (yi[ind], xi[ind])
    s = np.zeros((shape, shape), "f")
    np.add.at(s, ij, z1[ind])
    w = np.zeros_like(s)
    np.add.at(w, ij, 1)
    valid = w > 0
    if not valid.any():
        raise ValueError("No classified ground inside the crop")
    s[valid] /= w[valid]
    # Fill roof shadows from nearby ground.
    dist, idx = distance_transform_edt(~valid, return_indices=True)
    s = s[tuple(idx)]
    return gaussian_filter(s, 1.2), dist * res


def getrect(g):
    p = np.array(orient(g.minimum_rotated_rectangle, 1).exterior.coords)[:4]
    u = p[1] - p[0]
    v = p[2] - p[1]
    if np.linalg.norm(u) > np.linalg.norm(v):
        u, v = v, -u
    return p.mean(0), np.array([u, v])


def roof(g, tree, pts, sourceH):
    center, axes = getrect(g)
    lengths = np.linalg.norm(axes, axis=1)
    axes /= lengths[:, None]
    ids = tree.query_ball_point(center, np.linalg.norm(lengths) * 0.5 + 2.0)
    q = pts[ids]
    uv = (q[:, :2] - center) @ axes.T
    # Best simple symmetric roof with a short or long ridge, or a hipped roof
    good = (
        np.isin(q[:, 3], [1, 6])
        & (abs(q[:, 2] - sourceH) < 3.7)
        & np.all(abs(uv) < lengths * 0.495, axis=1)
    )
    uv = uv[good]
    z = q[good, 2]
    if len(z) < 14:
        return "unknown", False, 0.0, 0, len(z)
    x, y = abs(uv).T
    predictors = np.array(
        [-x, -y, np.minimum(lengths[0] * 0.5 - x, lengths[1] * 0.5 - y)]
    )
    h = predictors - np.mean(predictors, axis=1)[:, None]
    weights = 1.0
    for i in range(5):
        xm = np.sum(h * weights, 1) / np.sum(weights + np.zeros_like(h), 1)
        ym = np.sum(z * weights + np.zeros_like(h), 1) / np.sum(
            weights + np.zeros_like(h), 1
        )
        f = h - xm[:, None]
        slope = np.clip(
            np.sum(f * weights * (z - ym[:, None]), 1)
            / np.maximum(np.sum(f * f * weights, 1), 0.00001),
            0,
            0.85,
        )
        err = np.abs(z - ym[:, None] - f * slope[:, None])
        weights = 1 / (1 + (err / 0.46) ** 2)
    errors = np.mean(np.minimum(1, err), 1)
    best = np.argmin(errors)
    flat = np.mean(np.minimum(1, np.abs(z - np.median(z))))
    if errors[best] > 0.48 or flat - errors[best] < 0.055 or slope[best] < 0.095:
        return "unknown", False, 0, 0, len(z)
    return (
        ("hip" if best == 2 else "gable"),
        bool(best == 1),
        slope[best],
        flat - errors[best],
        len(z),
    )


def prepare(path, span, buildings):
    """Read an N x 4 numeric array, in the same local metre frame as the buildings."""
    pts = np.load(path, allow_pickle=False)
    if pts.ndim != 2 or pts.shape[1] != 4 or not np.isfinite(pts).all():
        raise ValueError(
            "Expected finite [east, north, elevation, classification] rows"
        )
    radius = span / np.sqrt(2) + 40
    res = 1 if span <= 2000 else 2
    dem, dist = grid(pts, -radius, -radius, int(np.ceil(2 * radius / res)), res)
    print(
        "Ground interpolation distance in metres, 90th percentile",
        np.percentile(dist, 90),
    )

    def elevation(x, y):
        return map_coordinates(
            dem,
            [(y + radius) / res - 0.5, (x + radius) / res - 0.5],
            order=1,
            mode="nearest",
        )

    tree = cKDTree(pts[:, :2])
    profiles = {}
    for building, height in buildings:
        if building.area > 410 or not np.all(
            np.abs(building.centroid.coords[0]) < radius
        ):
            continue
        x, y = building.centroid.coords[0]
        ground = elevation(np.array([x]), np.array([y]))[0]
        style, turn, slope, _, _ = roof(building, tree, pts, ground + height)
        if style != "unknown":
            profiles[building] = (style, turn, slope)
    print("Lidar roof estimates before simplification", len(profiles))
    return elevation, profiles
