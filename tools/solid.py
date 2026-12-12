"""Constrain the terrain triangulation at walls, then close the walls, roofs and base."""

import numpy as np
import triangle, trimesh
import scipy.spatial as ss
from scipy.ndimage import maximum_filter, minimum_filter, map_coordinates
import shapely as sp
from shapely.geometry.polygon import orient


def heights(p, z):
    return map_coordinates(z, p[:, ::-1].T * 20, order=1, mode="nearest")


def triangulate(z, detail, blocks, home, close):
    W = 216
    hx, hy = home
    det = detail[::2, ::2]
    a = z[::2, ::2]
    i, j = np.indices(a.shape)
    # Keep a coarse land grid, then refine slopes and road edges to 0.1 mm.
    m = (i % 8 == 0) & (j % 8 == 0) & (a > 3.201)

    def variation(g, n):
        return maximum_filter(g, n) - minimum_filter(g, n)

    m |= (i % 16 == 0) & (j % 16 == 0)
    m |= (i % 4 == 0) & (j % 4 == 0) & (variation(a, 9) > 0.16)
    m |= (i % 2 == 0) & (j % 2 == 0) & (variation(det, 7) > 0.035)
    m |= variation(det, 3) > 0.045
    pts = np.stack((j[m], i[m]), 1) / 10
    tree = ss.cKDTree(pts)
    use = np.ones(len(pts), bool)
    # Carve each building out of the triangulation. Walls share these boundary vertices.
    P = []
    segs = []
    holes = []
    vs = []
    fs = []
    n = 0

    def walls(lo, hi):
        l = np.roll(lo, -1)
        h = np.roll(hi, -1)
        return np.vstack([np.stack(g, -1) for g in [(lo, l, h), (lo, h, hi)]])

    for g, h, kind, rise in blocks:
        if kind == "flat":
            g = g.segmentize(1.12)
        poly = np.asarray(orient(g, 1).exterior.coords)[:-1].copy()
        mid = poly.mean(0)
        ids = tree.query_ball_point(mid, np.linalg.norm(poly - mid, axis=1).max() + 0.2)
        if ids:
            buf = sp.Polygon(g.exterior).buffer(0.062)
            use[ids] &= ~sp.contains_xy(buf, *pts[ids].T)
        ids = np.arange(n, n + len(poly))
        n += len(poly)
        segs.append(np.column_stack((ids, np.roll(ids, -1))))
        P.append(poly)
        holes.append(sp.Polygon(g.exterior).representative_point().coords[0])
    pts = pts[use]
    # Walk the square counterclockwise, including each corner once.
    bd = []
    for k in range(4):
        idx = np.where(pts[:, (k + 1) % 2] == (0 if k in (0, 3) else W))[0]
        idx = idx[np.argsort(pts[idx, k % 2])]
        if k > 1:
            idx = idx[::-1]
        bd.extend(idx[:-1])
    bd = np.array(bd) + n
    seg = np.vstack(segs + [np.stack((bd, np.roll(bd, -1)), 1)])
    p = np.vstack(P + [pts])
    t = triangle.triangulate(
        dict(vertices=p, segments=seg, holes=np.asarray(holes)), "pQY"
    )
    assert len(t["vertices"]) == len(p)
    v = np.column_stack((p, heights(p, z)))
    f = t["triangles"]
    base = np.column_stack((v[bd, :2], np.zeros(len(bd))))
    bottom = np.arange(len(bd)) + len(v)
    fs = [
        f,
        walls(bottom, bd),
        np.column_stack(
            (np.roll(bottom, -1), bottom, np.full_like(bottom, len(v) + len(bottom)))
        ),
    ]
    vs = [v, base, [[108, 108, 0]]]
    N = len(v) + len(bd) + 1
    for (g, h, kind, rise), edges, poly in zip(blocks, segs, P):
        lo = edges[:, 0]
        hi = np.arange(N, N + len(poly))
        N += len(poly)
        zz = v[lo, 2]
        top = max(zz.mean() + h, zz.max() + (0.49 if close else 0.29))
        eave = np.column_stack((poly, np.full(len(poly), top)))
        vs.append(eave)
        fs.append(walls(lo, hi))
        if kind == "flat":
            t = triangle.triangulate(dict(vertices=poly, segments=edges - lo[0]), "pQY")
            fs.append(hi[t["triangles"]])
            continue
        a, b, c, d = hi
        width = np.linalg.norm(poly[0] - poly[1])
        length = np.linalg.norm(poly[1] - poly[2])
        height = rise
        # Shorten the ridge at each end to form a hip. Full-length ridges form gables.
        k = min(0.28, 0.34 * width / length) if kind == "hip" else 0
        R = (eave[0] + eave[1]) * 0.5 + np.array([0, 0, height])
        S = (eave[2] + eave[3]) * 0.5 + np.array([0, 0, height])
        R, S = R + k * (S - R), S - k * (S - R)
        r, s = N, N + 1
        N += 2
        vs.append([R, S])
        fs.append([[a, b, r], [c, d, s], [a, r, s], [a, s, d]])
        if kind != "home":
            fs.append([[b, c, s], [b, s, r]])
        else:
            # Build a chimney through the roof panel with a shared perimeter.
            panel = np.array([b, c, s, r])
            y0 = 0.535
            y1 = y0 + 0.99 / length
            x0 = 0.062
            x1 = x0 + 0.93 / (width * 0.5)
            corners = np.array(
                [
                    eave[1] + u * (eave[2] - eave[1]) + w * (R - eave[1])
                    for u, w in ((y0, x0), (y1, x0), (y1, x1), (y0, x1))
                ]
            )
            ring = N + np.arange(4)
            N += 8
            cap = corners.copy()
            cap[:, 2] = top + height + 0.52
            vs.extend([corners, cap])
            fs.extend(
                [
                    walls(panel, ring),
                    walls(ring, ring + 4),
                    (ring + 4)[[[0, 1, 2], [0, 2, 3]]],
                ]
            )
            print("house roof", R, S, top + height + 0.52)
            roof = np.array([hx, hy, top + 0.36])
    mesh = trimesh.Trimesh(
        vertices=np.vstack(vs).astype("f"), faces=np.vstack(fs), process=False
    )
    mesh.remove_unreferenced_vertices()
    return mesh, roof
