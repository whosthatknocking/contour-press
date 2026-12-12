"""Turn projected map data into a printable height field and separated roofs."""

from collections import Counter, defaultdict
import numpy as np
from PIL import Image, ImageDraw
import shapely as sp
from shapely import affinity
from shapely.affinity import affine_transform
from shapely.geometry import box
from shapely.geometry.polygon import orient
from scipy.ndimage import gaussian_filter, grey_closing


def layout(args, d, target, elevation, profiles):
    W = 216
    size = args.span
    close = size <= 2000
    ct, st = np.cos(np.deg2rad(args.angle)), np.sin(np.deg2rad(args.angle))
    S = W / size

    def mm(g):
        return affine_transform(
            g,
            [
                ct * S,
                st * S,
                -st * S,
                ct * S,
                108,
                108,
            ],
        )

    def parts(g):
        return [h for h in sp.get_parts(g) if h.geom_type == "LineString"]

    def lines(k, func):
        return sp.union_all(
            [mm(h) for g, p in d[k] if func(p) for h in parts(g)]
        ).intersection(box(-2, -2, 218, 218))

    mm_target = mm(target)
    home = mm_target.centroid
    hx, hy = home.coords[0]
    print("home", hx, hy)
    ocean = (
        mm(
            sp.union_all(
                [sp.make_valid(g) for g, p in d["water"] if p.get("class") == "ocean"]
            )
        )
        .buffer(0.12)
        .buffer(-0.12)
    )
    ocean = sp.union_all([g for g in sp.get_parts(ocean) if g.area > 20])
    highway = lines(
        "transportation",
        lambda p: p.get("class") in ("motorway", "trunk", "primary", "secondary")
        and p.get("brunnel") != "tunnel",
    )
    main = lines("transportation", lambda p: p.get("class") == "tertiary")
    local = lines("transportation", lambda p: p.get("class") == "minor")
    creek = lines(
        "waterway",
        lambda p: p.get("class") in ("stream", "river", "canal") and p.get("name"),
    )
    highlight = lines(
        "transportation_name", lambda p: args.street and p.get("name") == args.street
    )

    def surface():
        n = 20

        def mask(geom):
            a = Image.new("L", (n * W + 1, n * W + 1))
            draw = ImageDraw.Draw(a)

            def render(g):
                if g.is_empty:
                    return
                if g.geom_type == "Polygon":
                    draw.polygon(
                        [
                            tuple(p)
                            for p in np.rint(np.asarray(g.exterior.coords) * n)
                            .astype(int)
                            .tolist()
                        ],
                        fill=255,
                    )
                    for r in g.interiors:
                        draw.polygon(
                            [
                                tuple(p)
                                for p in np.rint(np.asarray(r.coords) * n)
                                .astype(int)
                                .tolist()
                            ],
                            fill=0,
                        )
                elif hasattr(g, "geoms"):
                    for h in g.geoms:
                        render(h)

            render(geom)
            return np.asarray(a, dtype=np.float32) / 255

        def road(g, r):
            return gaussian_filter(mask(g.buffer(r, quad_segs=6)), 0.095 * n)

        sea = gaussian_filter(mask(ocean), 0.1 * n)
        waves = np.zeros_like(sea)
        if not close:
            for offset in (1.65, 3.9, 6.7):
                waves += gaussian_filter(
                    mask(ocean.buffer(-offset).boundary.simplify(0.04).buffer(0.32)),
                    0.10 * n,
                )
        maj = np.maximum(
            road(highway, 0.62) * 0.59, road(main, 0.85 if close else 0.485) * 0.44
        )
        maj = grey_closing(maj, size=10)
        maj = np.maximum(maj, road(highlight, 0.66 if close else 0.37) * 0.37)
        trails = lines(
            "transportation_name",
            lambda p: p.get("class") in ("path", "track")
            and p.get("name")
            and args.trails,
        )
        small = np.maximum(
            road(local, 0.52 if close else 0.275), road(trails, 0.245) * 0.64
        )
        stream = road(creek, 0.56 if close else 0.36)
        tracks = sp.union_all(
            [
                mm(h.exterior)
                for g, p in d["landuse"]
                if p.get("class") == "track" and g.area > 2000
                for h in sp.get_parts(g)
                if h.geom_type == "Polygon"
            ]
        )
        ovals = road(tracks, 0.46 if close else 0.29)
        detail = (
            maj
            + ovals * 0.35
            - np.maximum(small * 0.32, stream * 0.42) * np.maximum(1 - maj * 3.0, 0)
        ) * (1 - sea) + waves * 0.31 * sea
        u = (np.arange(n * W + 1) / n - 108) / S
        # Map print positions back to the original east/north grid.
        vals = np.vstack(
            [
                elevation(
                    u[None, :] * ct - a[:, None] * st,
                    a[:, None] * ct + u[None, :] * st,
                )
                for a in np.array_split(u, 35)
            ]
        ).astype("f")
        vals = gaussian_filter(vals, (0.42 if close else 0.29) * n)
        print("elevations", vals.min(), vals.max())
        base = 0 if sea.max() > 0.5 else vals.min()
        land = (1 - sea) * (0.94 + np.maximum(vals - base, 0) * S * args.relief)
        z = 3.20 + land + detail
        return z, detail + 0.94 * (1 - sea)

    def rectangle(g, w=0, l=0, scale=1):
        a = np.asarray(orient(g.minimum_rotated_rectangle, 1).exterior.coords)[:-1]
        u, v = a[1] - a[0], a[2] - a[1]
        if np.linalg.norm(u) > np.linalg.norm(v):
            u, v = v, -u
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        u = u * (0.5 * max(w, lu * scale) / lu)
        v = v * (0.5 * max(l, lv * scale) / lv)
        return sp.Polygon(a.mean(0) + np.array([-u - v, u - v, u + v, -u + v]))

    def footprints():
        reg = box(0.25, 0.25, 215.75, 215.75)
        b = [
            (mm(g), v, g.area, profiles.get(g))
            for g, v in d["buildings"]
            if g.area > (39 if close else 62)
            and abs(g.centroid.x) < size * 0.73
            and abs(g.centroid.y) < size * 0.73
        ]
        b = [p for p in b if reg.contains(p[0])]
        streets = [
            main.buffer(0.90 if close else 0.47),
            highway.buffer(0.62),
            local.buffer(0.56 if close else 0.26),
            highlight.buffer(0.695 if close else 0.37),
            creek.buffer(0.52 if close else 0.32),
            ocean,
        ]
        roads = sp.union_all(streets)
        roadtree = sp.STRtree(
            [h for g in (main, highway, local, creek) for h in parts(g)]
        )
        keep = []
        buckets = defaultdict(list)

        def cell(g):
            a, b, c, e = map(int, g.bounds)
            return [(x, y) for x in range(a - 1, c + 2) for y in range(b - 1, e + 2)]

        sp.prepare(roads)

        def free(r):
            if not reg.contains(r) or roads.intersects(r):
                return False
            return not any(
                sp.Polygon(r.exterior).distance(sp.Polygon(keep[i][0].exterior))
                < (0.315 if close else 0.255)
                for i in set(i for k in cell(r) for i in buckets[k])
            )

        def add(r, h, kind, rise=0):
            for k in cell(r):
                buckets[k].append(len(keep))
            keep.append((r, h, kind, rise))

        hero = rectangle(mm_target, 2.62 if close else 2.12, 3.22 if close else 2.45)
        if not reg.contains(hero) or min(hx, hy, W - hx, W - hy) < 15:
            raise ValueError(
                "Move the center closer to the target to leave 15 mm for a test crop."
            )
        add(hero, 2.05 if close else 1.48, "home", 1.06)
        for g, v, area, profile in sorted(b, key=lambda q: -q[2]):
            if g.contains(home) or g.equals(mm_target):
                continue
            big = area > 410
            r = rectangle(
                g,
                0.82 if close else 0.72,
                1.04 if close else 0.89,
                0.96 if close else 0.945,
            )
            off = np.zeros(2)
            if len(roadtree):
                nearest = roadtree.geometries[roadtree.nearest(g.centroid)]
                offset = np.array(g.centroid.coords[0]) - np.array(
                    nearest.interpolate(nearest.project(g.centroid)).coords[0]
                )
                off = offset / max(0.1, np.linalg.norm(offset))
            cand = []
            if big:
                poly = g.simplify(0.24 if close else 0.18)
                if (
                    poly.area < r.area * 0.94
                    and poly.is_valid
                    and poly.geom_type == "Polygon"
                    and poly.minimum_clearance > 0.055
                ):
                    cand.append(sp.Polygon(poly.exterior))
            cand.append(r)
            if not close and not big:
                cand.append(rectangle(g, 0.68, 0.82, 0.86))
            for dx in ([0.14, 0.27] if not close else [0.18, 0.32]):
                cand.append(affinity.translate(r, *(dx * off)))
            if not close and not big:
                cand.append(
                    affinity.translate(rectangle(g, 0.68, 0.83, 0.87), *(0.2 * off))
                )
            for r in cand:
                if not free(r):
                    continue
                if big:
                    h = np.clip(
                        max(v, 5) * S * 1.32
                        + (0.68 if close else 0.62)
                        + 0.00019 * area,
                        1.13,
                        3.45 if close else 2.45,
                    )
                    kind = "flat"
                else:
                    h = (
                        np.clip(0.235 + 0.118 * max(v, 3.5), 0.69, 1.42)
                        if close
                        else np.clip(0.14 + 0.066 * max(v, 3.5), 0.42, 0.92)
                    )
                    kind = (
                        "hip"
                        if (area > 222 or abs(int(g.centroid.y * 217)) % 5 == 1)
                        else "gable"
                    )
                rise = 0

                if not big:
                    slope = 0.37
                    if profile:
                        kind, turn, slope = profile
                        if turn:
                            r = sp.Polygon(
                                np.roll(np.asarray(r.exterior.coords)[:4], 1, axis=0)
                            )
                    width = np.linalg.norm(
                        np.diff(np.asarray(r.exterior.coords[:2]), axis=0)
                    )
                    rise = np.clip(
                        width * 0.5 * slope * (1.83 if close else 2.55),
                        0.48 if close else 0.37,
                        1.18 if close else 0.72,
                    )
                add(r, h, kind, rise)
                break

        print("homes", len(keep), "of", len(b), Counter(k for g, h, k, u in keep))
        return keep

    z, detail = surface()
    return z, detail, footprints(), (hx, hy), close
