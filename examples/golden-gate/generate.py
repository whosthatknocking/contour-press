"""Generate the Golden Gate exhibit. Run from the project root, see README.md."""

import argparse
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import shapely as sp
from shapely.geometry import box
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from map import check, export
from sample import crop
from solid import triangulate
from sources import load
from terrain import layout

OUT = Path("build/golden-gate")
# Local axes follow the mapped roadway. Coordinates below are in model mm.
X, Y = 108.0, 125.76
HALF = 1280 * 216 / 4500 / 2
THICK = 1.88
FOOT = 4.2
DECK = 10.65
END = 53.5


def base(relief=1.88):
    opts = SimpleNamespace(
        center=(37.816461, -122.478184),
        point=(37.8077789, -122.4748556),
        angle=5.32,
        span=4500,
        relief=relief,
        street=None,
        trails=True,
        buildings=None,
    )
    layers, target, elevation = load(opts)
    return landscape(*layout(opts, layers, target, elevation, {}))


def title(z, detail):
    """Emboss the title in the open water on the bay side of the base."""
    from PIL import Image, ImageDraw, ImageFont
    from scipy.ndimage import gaussian_filter

    label = Image.new("L", (2100, 440))
    pen = ImageDraw.Draw(label)
    for line, y, size, tracking, weight in [
        ("GOLDEN GATE", 135, 181, 38, 2),
        ("SAN FRANCISCO", 321, 92, 30, 2),
    ]:
        font = ImageFont.load_default(size=size)
        advance = [font.getlength(c) + tracking for c in line]
        x = (label.width - sum(advance) + tracking) / 2
        for c, step in zip(line, advance):
            pen.text((x, y), c, font=font, fill=255, anchor="lm", stroke_width=weight)
            x += step
    pen.line((224, 325, 490, 325), fill=255, width=14)
    pen.line((1610, 325, 1876, 325), fill=255, width=14)
    mask = gaussian_filter(np.asarray(label, dtype="f").T / 255, 1.15)
    region = np.s_[1450:3550, 3550:3990]
    if not np.allclose(z[region], 3.2, atol=0.01):
        raise ValueError("Check the lettering against the shoreline.")
    z[region] += mask * 0.61
    detail[region] += mask * 0.61


def landscape(z, detail, blocks, home, close):
    # Shape the abutments and sockets directly in the 20 samples/mm height field.
    # The deck is a separate part. Remove the road's sea-level imprint.
    title(z, detail)
    cols = slice(2000, 2321)
    u = np.abs(np.arange(2000, 2321)[None, :] / 20 - X)
    v = np.abs(np.arange(z.shape[0])[:, None] / 20 - Y)
    field = z[:, cols]
    original = field.copy()

    def blend(to, amount):
        field[:] = field + (to - field) * np.clip(amount, 0, 1)

    blend(3.2, np.minimum((6 - u) / 2, (HALF + 2.6 - v) / 0.45))
    blend(
        np.minimum(field, DECK - 2.25),
        np.minimum((3.55 - u) / 1.2, (END + 0.5 - v) / 0.4),
    )
    # Both deck ends rest on raised approaches. Ease the ramps into the terrain.
    ramp = np.minimum((v - (END - 3.2)) / 0.22, (END + 8.7 - v) / 8.4)
    blend(DECK - 1.54, np.minimum((3.0 - u) / 0.82, ramp))
    blend(
        DECK - 0.35,
        np.minimum(
            (2.4 - u) / 0.65, np.minimum((v - END - 0.32) / 0.24, (END + 8.7 - v) / 8.1)
        ),
    )
    # Tower shoulders carry the load. Give the two joined tabs clearance below.
    dy = np.abs(v - HALF)
    pad = np.minimum(3.8 - u, 3.2 - dy)
    blend(FOOT, pad / 0.48)
    blend(1.74, np.minimum(2.31 - u, 1.63 - dy) / 0.105)
    detail[:, cols] += field - original
    corridor = box(X - 3.7, Y - END - 6, X + 3.7, Y + END + 6)
    blocks = [b for b in blocks if not b[0].intersects(corridor)]
    return triangulate(z, detail, blocks, home, close)


def bridge():
    # Each half lies on its outer face. Only the deck, crossbars and feet
    # reach the join plane. Open space remains between the two cable planes.
    def slab(shape, thickness):
        return trimesh.creation.extrude_polygon(shape, thickness, engine="triangle")

    web = [box(-END, DECK - 1.48, END, DECK + 0.34)]
    ribs = [box(-END, DECK - 1.48, END, DECK)]
    peak = 23.5
    low = DECK + 1.86

    def route(x):
        if abs(x) <= HALF:
            return low + (peak - low) * (x / HALF) ** 2
        t = (abs(x) - HALF) / 16.46
        return peak - (peak - DECK - 0.68) * (1.36 * t - 0.36 * t * t)

    xs = np.linspace(-HALF - 16.46, HALF + 16.46, 241)
    web.append(sp.LineString([(x, route(x)) for x in xs]).buffer(0.51))
    for side in (-1, 1):
        a = side * HALF
        web.append(
            sp.Polygon(
                [(a - 1.45, FOOT), (a + 1.45, FOOT), (a + 0.79, 24.5), (a - 0.79, 24.5)]
            )
        )
        web += [
            box(a - 1.2, 2.18, a + 1.2, FOOT + 0.2),
            box(a - 1.94, FOOT, a + 1.94, 5.72),
            box(a - 1.62, 5.60, a + 1.62, 7.12),
            box(a - 1.06, 22.85, a + 1.06, 24.05),
        ]
        ribs += [
            box(a - 1.20, 2.18, a + 1.20, 5.68),
            box(a - 1.94, FOOT, a + 1.94, 5.72),
        ]
        for level in [7.3, 12.85, 16.5, 19.85, 22.95]:
            width = 1.20 - 0.025 * (level - 7.3)
            ribs.append(box(a - width, level, a + width, level + 0.91))
        anchor = side * (HALF + 16.46)
        web.append(box(anchor - 1.1, DECK - 1.4, anchor + 1.1, DECK + 1.18))
        for distance in [
            *np.arange(2.8, 29, 2.8),
            HALF + 3,
            HALF + 6,
            HALF + 9,
            HALF + 12,
        ]:
            x = side * distance
            web.append(box(x - 0.36, DECK, x + 0.36, route(x)))
    web.append(box(-0.36, DECK, 0.36, low))
    outer = slab(sp.union_all(web).simplify(0.018), 0.92)
    inner = [
        slab(p, THICK - 0.42).apply_translation([0, 0, 0.42])
        for p in sp.get_parts(sp.union_all(ribs))
    ]
    half = trimesh.boolean.union([outer, *inner], engine="manifold")
    return half


def assembled(land, half):
    pieces = [land]
    for side in (-1, 1):
        part = half.copy()
        s, z, d = part.vertices.T.copy()
        part.vertices = np.column_stack([X + side * (d - THICK), Y + side * s, z])
        pieces.append(part)
    return trimesh.util.concatenate(pieces)


def miniature(land, half):
    # Clip the real north socket and two matching, mirrored tower sections.
    pad, shift = crop(land, np.array([X, Y + HALF]))
    check(pad, 26)
    cutter = trimesh.creation.box([19.6, 32, 8])
    cutter.apply_translation([HALF, 14, 0])
    tower = trimesh.boolean.intersection([half, cutter], engine="manifold")
    other = tower.copy()
    other.apply_transform(np.diag([-1, 1, 1, 1]))
    parts = [pad]
    for i, part in enumerate([tower.copy(), other]):
        part.apply_translation([30 + i * 24, 0, 0] - part.bounds[0])
        parts.append(part)
    test = trimesh.util.concatenate(parts)
    preview = [pad]
    for side in [-1, 1]:
        t = tower.copy()
        a, b, c = t.vertices.T.copy()
        t.vertices = np.column_stack([X + side * (c - THICK), Y + a, b]) - shift
        if side == -1:
            t.invert()
        preview.append(t)
    return test, trimesh.util.concatenate(preview)


def save_part(model, path, bodies):
    # The open frames have through-holes, unlike the terrain solid.
    with path.open("xb") as f:
        f.write(
            b"Contour Press | Golden Gate | mm | see accompanying credits".ljust(80)
            + model.export(file_type="stl")[80:]
        )
    reloaded = trimesh.load(path)
    if not (
        reloaded.is_volume
        and reloaded.body_count == bodies
        and reloaded.area_faces.min() > 0
        and np.allclose(reloaded.extents, model.extents)
    ):
        path.unlink()
        raise ValueError("Invalid part after STL import")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["preview", "test", "export"])
    args = parser.parse_args()
    store = OUT / "geometry.npz"
    if args.action == "preview":
        from studio import showcase

        OUT.mkdir(parents=True, exist_ok=False)
        land, _ = base()
        check(land, 216)
        half = bridge()
        test, small = miniature(land, half)
        showcase(assembled(land, half), small, OUT)
        np.savez(
            store,
            land=land.vertices,
            terrain_faces=land.faces,
            half=half.vertices,
            frame_faces=half.faces,
            test=test.vertices,
            test_faces=test.faces,
        )
        print("Review the PNG files in", OUT)
        return
    if not store.exists():
        parser.error("Run preview first.")
    with np.load(store) as data:

        def mesh(v, f):
            return trimesh.Trimesh(data[v], data[f], process=False)

        if args.action == "test":
            save_part(mesh("test", "test_faces"), OUT / "fit-test.stl", 3)
        else:
            save_part(mesh("half", "frame_faces"), OUT / "bridge-half.stl", 1)
            export(mesh("land", "terrain_faces"), OUT / "map.stl", 216)


if __name__ == "__main__":
    main()
