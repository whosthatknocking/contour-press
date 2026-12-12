"""Cut a square from the full map and re-cap its edge walls at the original scale."""

import numpy as np
import trimesh as tm
import triangle


def crop(source, home, w=26, origin=None):
    # Keep slice planes off the regular 0.1 mm grid.
    lo = np.round(home[:2] - w / 2, 1) + 0.037
    lo[1] += 0.017
    if origin is not None:
        lo = np.asarray(origin)
    hi = lo + w
    tri = source.triangles
    keep = np.all(
        (tri[:, :, :2].max(1) >= lo) & (tri[:, :, :2].min(1) <= hi), axis=1
    ) & (tri[:, :, 2].min(1) > 0)
    face = tri[keep].copy()
    mesh = tm.Trimesh(
        vertices=face.reshape(-1, 3), faces=np.arange(face.size // 3).reshape(-1, 3)
    )
    for axis in [0, 1]:
        for sign in [1, -1]:
            norm = np.eye(3)[axis] * sign
            mesh = mesh.slice_plane([*(lo if sign == 1 else hi), 0], norm, cap=False)
            mesh.merge_vertices()
    mesh.remove_unreferenced_vertices()
    # Preserve layer alignment with a 0.12 mm profile and leave a solid base.
    floor = np.floor((mesh.bounds[0, 2] - 1.75) / 0.12) * 0.12
    shift = np.r_[lo, floor]
    print("bounds", mesh.bounds, shift)
    mesh.apply_translation(-shift)
    V = mesh.vertices.copy()
    F = mesh.faces
    boundary = mesh.edges[tm.grouping.group_rows(mesh.edges_sorted, require_count=1)]
    loop = dict(boundary.tolist())
    assert len(loop) == len(boundary)
    p = [boundary[0, 0]]
    while len(p) <= len(loop) and loop[p[-1]] != p[0]:
        p.append(loop[p[-1]])
    assert len(p) == len(loop)
    p = np.array(p)
    Q = V[p, :2].copy()
    corners = np.array([[0, 0], [w, 0], [w, w], [0, w]])
    ids = np.array([np.linalg.norm(Q - a, axis=1).argmin() for a in corners])
    assert np.allclose(Q[ids], corners)
    bottom = np.arange(len(V), len(V) + 4)
    V = np.vstack([V, np.c_[corners, np.zeros(4)]])
    extra = [bottom[[[0, 2, 1], [0, 3, 2]]]]
    for i in range(4):
        j = (i + 1) % 4
        ii, jj = ids[i], ids[j]
        if jj < ii:
            jj += len(p)
        pp = p[np.arange(ii, jj + 1) % len(p)]
        idx = np.r_[bottom[i], bottom[j], pp[::-1]]
        coord = (V[idx, :2] - corners[i]) @ ((corners[j] - corners[i]) / w)
        vv = np.c_[coord, V[idx, 2]]
        ns = np.arange(len(idx))
        poly = triangle.triangulate(
            {"vertices": vv, "segments": np.c_[ns, np.roll(ns, -1)]}, "pQY"
        )
        assert len(poly["vertices"]) == len(idx)
        extra.append(idx[poly["triangles"]])
    F = np.vstack([F] + extra)
    out = tm.Trimesh(vertices=V.astype("f"), faces=F, process=True)
    print(
        out,
        out.bounds,
        out.is_volume,
        out.euler_number,
        out.body_count,
        out.area_faces.min(),
    )
    assert (
        out.is_volume
        and out.euler_number == 2
        and out.body_count == 1
        and out.area_faces.min() > 0
    )
    return out, shift
