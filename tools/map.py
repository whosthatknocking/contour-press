"""Prepare a model from a verified roof point, preview it, then export the same geometry."""

import argparse
import json
import math
from pathlib import Path
import re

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
    if not (
        500 <= args.span <= 8000 and 0 < args.relief <= 5 and math.isfinite(args.angle)
    ):
        raise SystemExit(
            "Use a 500–8000 m span, a positive relief up to 5 and a finite angle."
        )
    layers, target, elevation = load(args)
    profiles = {}
    if args.lidar:
        from lidar import prepare

        elevation, profiles = prepare(args.lidar, args.span, layers["buildings"])
    mesh, roof = triangulate(*layout(args, layers, target, elevation, profiles))
    check(mesh, 216)
    folder.mkdir(parents=True)
    render(mesh, folder)
    render(mesh, folder, roof)
    np.savez(
        folder / "mesh.npz",
        vertices=mesh.vertices.astype("f"),
        faces=mesh.faces.astype("i"),
        roof=roof,
    )
    (folder / "settings.json").write_text(
        json.dumps(vars(args), default=str, indent=2) + "\n"
    )
    print("Review", folder / "preview.png", "and", folder / "detail.png")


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
    p.add_argument("--span", type=float, default=3650, help="Ground width in metres")
    p.add_argument(
        "--angle",
        type=float,
        default=0,
        help="Degrees clockwise from the page top to north",
    )
    p.add_argument(
        "--relief", type=float, default=1.48, help="Scale factor for terrain height"
    )
    sub.add_parser(
        "sample", help="Render and export a 26 mm test from a preview"
    ).add_argument("name")
    sub.add_parser("export", help="Write the 216 mm STL from a preview").add_argument(
        "name"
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
        return preview(args, folder)
    if not (folder / "mesh.npz").is_file():
        parser.error("Run preview with the same name first.")
    with np.load(folder / "mesh.npz") as data:
        mesh = trimesh.Trimesh(data["vertices"], data["faces"], process=False)
        if args.action == "sample":
            piece, shift = crop(mesh, data["roof"])
            check(piece, 26)
            render(piece, folder, sample=True)
            print("Crop translation in mm", shift)
            export(piece, folder / "test-26mm.stl", 26)
        else:
            export(mesh, folder / "map-216mm.stl", 216)


if __name__ == "__main__":
    main()
