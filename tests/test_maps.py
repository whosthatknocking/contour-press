"""Local checks only. Run from the repository root with python -m unittest discover -s tests."""

from base64 import b64encode
import sys
from types import SimpleNamespace
from collections import defaultdict
import re
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile
from unittest.mock import patch

import numpy as np
import shapely as sp
from scipy.spatial import cKDTree
import trimesh

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from lidar import prepare
from map import check, export
from render import render
from sample import crop
from solid import triangulate
from terrain import layout
from sources import quadkey, tile


class TestMaps(unittest.TestCase):
    def test_document_links(self):
        pages = [
            ROOT / "README.md",
            *ROOT.glob("docs/**/*.md"),
            *ROOT.glob("examples/**/*.md"),
        ]
        for page in pages:
            for target in re.findall(r"\]\(([^)]+)\)", page.read_text()):
                target = target.split("#", 1)[0]
                if "://" not in target:
                    self.assertTrue((page.parent / target).exists(), (page, target))

    def test_golden_gate_comparison(self):
        site = ROOT / "docs"
        views = {
            f"terrain/{camera}-{factor}.webp"
            for camera in ("low", "ridge", "overview")
            for factor in ("1.0", "1.48", "1.88")
        }
        with ZipFile(site / "golden-gate-viewer.zip") as archive:
            self.assertCountEqual(
                archive.namelist(), {"index.html", "preview.min.js"} | views
            )
            for name in {"index.html"} | views:
                self.assertEqual(archive.read(name), (site / name).read_bytes())
            script = (site / "preview.min.js").read_bytes()
            model = b64encode((site / "golden-gate.glb").read_bytes())
            self.assertEqual(
                archive.read("preview.min.js"),
                script + b'\n;window.previewBytes="' + model + b'";\n',
            )

    def test_golden_gate_preview(self):
        path = ROOT / "docs/golden-gate.glb"
        self.assertLess(path.stat().st_size, 3_000_000)
        scene = trimesh.load_scene(path)
        self.assertCountEqual(scene.geometry, ["Terrain", "Pacific", "Bay"])
        for name, part in scene.geometry.items():
            self.assertTrue(part.is_volume, name)
            self.assertEqual(part.body_count, 1, name)
            self.assertGreater(part.area_faces.min(), 0, name)
        np.testing.assert_allclose(
            scene.geometry["Terrain"].extents * 1000, [216, 29.7, 216], atol=0.1
        )
        # Compare both assembled frames against the full-resolution printed part.
        with ZipFile(ROOT / "examples/golden-gate/golden-gate.zip") as kit:
            with kit.open("bridge-half.stl") as stream:
                half = trimesh.load(stream, file_type="stl")
        for side, name in [(-1, "Pacific"), (1, "Bay")]:
            frame = scene.geometry[name]
            self.assertEqual(len(frame.faces), len(half.faces))
            x, y, z = frame.vertices.T * 1000
            local = np.column_stack([side * (x - 17.76), y, side * z + 1.88])
            distance, _ = cKDTree(half.vertices).query(local)
            self.assertLess(distance.max(), 0.001)

    def test_public_print_kit(self):
        example = ROOT / "examples/golden-gate"
        # An explicit list prevents accidental inclusion of local inputs and metadata.
        docs = {"PRINT.md", "golden-gate.png", "bridge.png", "fit.png"}
        parts = {"map.stl": 1, "bridge-half.stl": 1, "fit-test.stl": 3}
        with ZipFile(example / "golden-gate.zip") as archive:
            self.assertCountEqual(archive.namelist(), docs | parts.keys())
            for name in docs:
                self.assertEqual(archive.read(name), (example / name).read_bytes())
            for name, count in parts.items():
                with archive.open(name) as stream:
                    model = trimesh.load(stream, file_type="stl")
                self.assertTrue(model.is_volume, name)
                self.assertEqual(model.body_count, count, name)
                self.assertAlmostEqual(model.bounds[0, 2], 0)
                if name == "map.stl":
                    check(model, 216)
                elif name == "bridge-half.stl":
                    np.testing.assert_allclose(
                        model.extents, [107, 22.32, 1.88], atol=1e-4
                    )

    def test_failed_render_removes_only_its_own_mesh(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            existing = folder / "render.ply"
            existing.write_bytes(b"existing file")
            with patch("render._render", side_effect=RuntimeError("render failed")):
                with self.assertRaisesRegex(RuntimeError, "render failed"):
                    render(trimesh.creation.box(), folder)
            self.assertEqual(list(folder.iterdir()), [existing])
            self.assertEqual(existing.read_bytes(), b"existing file")

    def test_inland_map(self):
        # Exercise roads, four roof styles, and a synthetic slope.
        data = defaultdict(list)
        home = sp.box(-6, -8, 6, 8)
        pair = sp.box(36, 25, 50, 38)
        data["buildings"] = [
            (home, 5),
            (pair, 5),
            (sp.box(-66, -8, -47, 10), 4),
            (sp.box(90, 40, 144, 64), 8),
        ]
        data["transportation"] = [
            (sp.LineString([(-900, -28), (900, -28)]), {"class": "minor"})
        ]
        opts = SimpleNamespace(angle=12, span=1350, street=None, relief=1, trails=False)
        surface = layout(
            opts, data, home, lambda x, y: 5 + 0.04 * x, {pair: ("hip", False, 0.32)}
        )
        mesh, roof = triangulate(*surface)
        check(mesh, 216)
        self.assertEqual(len(surface[2]), 4)
        self.assertTrue(np.allclose(roof[:2], 108))
        sample, shift = crop(mesh, roof)
        check(sample, 26)
        self.assertAlmostEqual(shift[2] / 0.12, round(shift[2] / 0.12))

        # Cropping must leave the original interior vertices at full scale.
        local = mesh.vertices - shift
        inside = (local[:, 2] > 0) & np.all(
            (local[:, :2] > 0) & (local[:, :2] < 26), axis=1
        )
        self.assertTrue(inside.any())
        distances, _ = cKDTree(sample.vertices).query(local[inside])
        self.assertLess(distances.max(), 1e-5)

        with tempfile.TemporaryDirectory() as tmp:
            for model, width in [(mesh, 216), (sample, 26)]:
                path = Path(tmp) / f"model-{width}.stl"
                export(model, path, width)
                np.testing.assert_allclose(
                    trimesh.load(path).extents, model.extents, atol=1e-5
                )

    def test_tile_origin(self):
        np.testing.assert_allclose(tile(0, 0), [8192, 8192])

    def test_quadkey(self):
        for x, y, expected in [
            (0, 0, "000000000"),
            (8192, 0, "100000000"),
            (0, 8192, "200000000"),
            (16383, 16383, "333333333"),
            (32, 31, "000000001"),
        ]:
            self.assertEqual(quadkey(x, y), expected)

    def test_synthetic_lidar(self):
        x, y = np.mgrid[-4:4:0.5, -8:8:0.5]
        roof = np.column_stack(
            [x.ravel(), y.ravel(), 6 - 0.35 * abs(x.ravel()), np.full(x.size, 6)]
        )
        x, y = np.mgrid[-400:400:5, -400:400:5]
        ground = np.column_stack(
            [x.ravel(), y.ravel(), np.zeros(x.size), np.full(x.size, 2)]
        )
        building = sp.box(-4, -8, 4, 8)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "example.npy"
            np.save(path, np.vstack([ground, roof]))
            elevation, profiles = prepare(path, 500, [(building, 5)])
            self.assertEqual(profiles[building][0], "gable")
            self.assertAlmostEqual(profiles[building][2], 0.35, places=2)


if __name__ == "__main__":
    unittest.main()
