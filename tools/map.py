"""Prepare a model from a verified roof point, preview it, then export the same geometry."""

import argparse
import json
import math
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import numpy as np
import trimesh
from render import render
from sample import crop
from solid import triangulate
from sources import load, lookup
from terrain import layout


def check(mesh, width):
    if not (
        mesh.is_volume
        and mesh.euler_number == 2
        and mesh.body_count == 1
        and mesh.area_faces.min() > 0
        and np.isfinite(mesh.vertices).all()
        and np.allclose(mesh.bounds[0], 0)
        and np.allclose(mesh.extents[:2], width)
    ):
        raise ValueError("Expected a closed, connected solid with a flat square base.")
    if mesh.extents[2] > 250:
        raise ValueError("Model too tall for this profile. Reduce --relief.")
    print(
        "Verified solid (mm)", np.round(mesh.extents, 3), "triangles", len(mesh.faces)
    )


def relief_value(value):
    factor = float(value)
    if not 0 < factor <= 5:
        raise argparse.ArgumentTypeError(
            "Terrain relief must be greater than 0 and at most 5."
        )
    return factor


def variant(folder, factor):
    return folder / f"{float(factor)}x"


def read_mesh(folder):
    with np.load(folder / "mesh.npz") as data:
        return (
            trimesh.Trimesh(data["vertices"], data["faces"], process=False),
            data["roof"],
        )


def preview(args, folder):
    if folder.exists():
        raise SystemExit(
            "That build already exists. Choose a new name to keep the earlier preview."
        )
    for lat, lon in (args.point, args.center or args.point):
        if not (-80 <= lat <= 80 and -180 <= lon <= 180):
            raise SystemExit(
                "Expected latitude then longitude, outside the polar regions."
            )
    if not 500 <= args.span <= 8000 or not math.isfinite(args.angle):
        raise SystemExit("Use a 500–8000 m span and a finite angle.")
    factors = args.relief
    if len(set(factors)) != len(factors):
        raise SystemExit("Choose distinct relief factors, for example --relief 1 1.48.")
    comparing = len(factors) > 1
    horizontal = args.span * 1000 / 216
    print(f"Width {args.span:g} m · horizontal scale 1:{horizontal:,.0f}")
    layers, target, elevation = load(args)
    profiles = {}
    if args.lidar:
        from lidar import prepare

        elevation, profiles = prepare(args.lidar, args.span, layers["buildings"])
    # Stage the whole comparison together. A failed render leaves no partial build.
    folder.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=folder.parent) as tmp:
        root = Path(tmp) / "preview"
        heights = {}
        for factor in factors:
            opts = argparse.Namespace(**vars(args))
            opts.relief = factor
            path = variant(root, factor) if comparing else root
            path.mkdir(parents=True)
            print(
                f"Building {factor}× terrain · vertical scale 1:{horizontal/factor:,.0f}"
            )
            mesh, roof = triangulate(*layout(opts, layers, target, elevation, profiles))
            check(mesh, 216)
            heights[factor] = float(mesh.extents[2])
            np.savez(
                path / "mesh.npz",
                vertices=mesh.vertices.astype("f"),
                faces=mesh.faces.astype("i"),
                roof=roof,
            )
            (path / "settings.json").write_text(
                json.dumps(vars(opts), default=str, indent=2) + "\n"
            )
            del mesh

        # Reopen the saved meshes one at a time, with identical framing for every factor.
        for factor in factors:
            path = variant(root, factor) if comparing else root
            mesh, roof = read_mesh(path)
            if comparing:
                height = max(heights.values())
                render(mesh, path, frame_height=height)
                render(mesh, path, low=True, frame_height=height)
            else:
                render(mesh, path)
            render(mesh, path, roof)
            del mesh
        if comparing:
            info = dict(
                name=args.name,
                span=args.span,
                options=[
                    dict(factor=f, height=h, directory=variant(root, f).name)
                    for f, h in heights.items()
                ],
            )
            template = Path(__file__).with_name("compare.html").read_text()
            (root / "compare.html").write_text(
                template.replace("/*BUILD*/null", json.dumps(info))
            )
        root.rename(folder)
    if comparing:
        print("Review", folder / "compare.html")
        for f, h in heights.items():
            print(
                f"{f}× · {h:.1f} mm tall · python tools/map.py sample {args.name} --relief {f}"
            )
    else:
        print("Review", folder / "preview.png", "and", folder / "detail.png")


def selected_folder(folder, factor):
    if (folder / "compare.html").is_file():
        if factor is None or not (variant(folder, factor) / "mesh.npz").is_file():
            available = sorted(p.parent.name[:-1] for p in folder.glob("*x/mesh.npz"))
            raise SystemExit(
                "Select one saved --relief value from " + ", ".join(available)
            )
        return variant(folder, factor)
    if not (folder / "mesh.npz").is_file():
        raise SystemExit("Run preview with the same name first.")
    if factor is not None:
        settings = folder / "settings.json"
        if (
            not settings.is_file()
            or json.loads(settings.read_text()).get("relief") != factor
        ):
            raise SystemExit(
                "That relief was not previewed. Check the build name and factor."
            )
    return folder


def export(mesh, path, width):
    check(mesh, width)
    raw = mesh.export(file_type="stl")
    credit = b"Relief mm | OpenStreetMap contributors, OpenMapTiles, Mapzen | see source notes"
    with path.open("xb") as fp:
        fp.write(credit.ljust(80) + raw[80:])
    try:
        check(trimesh.load(path), width)
    except Exception:
        path.unlink()
        raise
    print("Saved", path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser(
        "lookup", help="US Census street estimate, sends address to Census"
    ).add_argument("address")
    p = sub.add_parser("preview", help="Download tiles and render the 216 mm relief")
    p.add_argument("name")
    p.add_argument(
        "--point",
        required=True,
        type=float,
        nargs=2,
        metavar=("LAT", "LON"),
        help="A verified point inside the target footprint",
    )
    p.add_argument(
        "--center",
        type=float,
        nargs=2,
        metavar=("LAT", "LON"),
        help="Map center, defaults to the point",
    )
    p.add_argument(
        "--buildings",
        type=Path,
        help="Local WGS84 GeoJSON instead of Microsoft building tiles",
    )
    p.add_argument(
        "--lidar",
        type=Path,
        help="Optional classified point array in local metres, see recipe",
    )
    p.add_argument("--street", help="Exact mapped street name to raise")
    p.add_argument("--trails", action="store_true", help="Include named paths")
    area = p.add_mutually_exclusive_group()
    area.add_argument(
        "--span", type=float, default=3650, help="Ground width in metres (default 3650)"
    )
    area.add_argument(
        "--scale",
        type=float,
        metavar="DENOMINATOR",
        help="Horizontal scale, e.g. 15000 for 1:15,000 on the 216 mm base",
    )
    p.add_argument(
        "--angle",
        type=float,
        default=0,
        help="Degrees clockwise from the page top to north",
    )
    p.add_argument(
        "--relief",
        type=relief_value,
        nargs="+",
        default=[1.48],
        metavar="FACTOR",
        help="Terrain multiplier (default 1.48). Compare with --relief 1 1.25 1.48.",
    )
    for command, help_text in [
        ("sample", "Render and export a 26 mm test from a preview"),
        ("export", "Write the 216 mm STL from a preview"),
    ]:
        output = sub.add_parser(command, help=help_text)
        output.add_argument("name")
        output.add_argument(
            "--relief",
            type=relief_value,
            metavar="FACTOR",
            help="Select one of the saved comparison factors.",
        )
    args = parser.parse_args()
    if args.action == "lookup":
        return lookup(args.address)
    if not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]*", args.name) or args.name == "cache":
        parser.error(
            "Use a short build name containing letters, digits, underscore or dash."
        )
    folder = Path("build") / args.name
    if args.action == "preview":
        if args.scale is not None:
            args.span = args.scale * 216 / 1000
        return preview(args, folder)
    folder = selected_folder(folder, args.relief)
    mesh, roof = read_mesh(folder)
    if args.action == "sample":
        piece, shift = crop(mesh, roof)
        check(piece, 26)
        render(piece, folder, sample=True)
        print("Crop translation in mm", shift)
        export(piece, folder / "test-26mm.stl", 26)
    else:
        export(mesh, folder / "map-216mm.stl", 216)


if __name__ == "__main__":
    main()
