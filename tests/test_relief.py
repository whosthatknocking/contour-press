"""Offline coverage for the preview, comparison and export commands."""

from collections import defaultdict
from contextlib import redirect_stderr
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import shapely as sp
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from map import main, read_mesh, selected_folder


def run_cli(*args):
    with patch.object(sys, "argv", ["map.py", *args]):
        main()


class TestRelief(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(directory.name)
        self.folder = Path("build/test")
        self.preview = ["preview", "test", "--point", "0", "0"]

    @patch("map.load")
    def test_reject_invalid_factors_and_spans_before_download(self, load):
        for flag in [
            ["--relief", "1", "1.00"],
            ["--relief", "0"],
            ["--relief", "nan"],
            ["--relief", "5.1"],
            ["--scale", "100"],
            ["--scale", "10000", "--span", "2000"],
        ]:
            with self.subTest(flag=flag), redirect_stderr(
                io.StringIO()
            ), self.assertRaises(SystemExit):
                run_cli(*self.preview, *flag)
        load.assert_not_called()
        self.assertFalse(self.folder.exists())

    @patch("map.render")
    @patch("map.load")
    def test_choose_saved_terrain(self, load, render):
        home = sp.box(-7, -8, 7, 8)
        data = defaultdict(list, buildings=[(home, 5)])
        load.return_value = data, home, lambda x, y: x * 0.04 + 50 + 0 * y
        run_cli(*self.preview, "--scale", "6250", "--relief", "1", "1.48")
        self.assertEqual(load.call_count, 1)
        self.assertEqual(render.call_count, 6)
        page = (self.folder / "compare.html").read_text()
        self.assertNotIn("/*BUILD*/null", page)
        self.assertNotIn('"point"', page)
        self.assertFalse(list(self.folder.rglob("*.stl")))
        for factor in (None, 1.25):
            with self.assertRaisesRegex(SystemExit, "Select one"):
                selected_folder(self.folder, factor)
        low = selected_folder(self.folder, 1)
        high = selected_folder(self.folder, 1.48)
        first, roof = read_mesh(low)
        second, other_roof = read_mesh(high)
        np.testing.assert_allclose(roof[:2], other_roof[:2])
        # Highest point on this synthetic slope is bare terrain above the 4.14 mm base.
        self.assertAlmostEqual(
            (second.extents[2] - 4.14) / (first.extents[2] - 4.14), 1.48, places=4
        )
        for idx, (folder, factor) in enumerate([(low, 1), (high, 1.48)]):
            settings = json.loads((folder / "settings.json").read_text())
            self.assertEqual(settings["span"], 1350)
            self.assertEqual(settings["relief"], factor)
            self.assertIn(folder.name, page)
            for call in render.call_args_list[3 * idx : 3 * idx + 2]:
                self.assertEqual(call.kwargs["frame_height"], second.extents[2])
        run_cli("sample", "test", "--relief", "1.0")
        run_cli("export", "test", "--relief", "1")
        load.assert_called_once()
        self.assertTrue((low / "test-26mm.stl").is_file())
        np.testing.assert_allclose(
            trimesh.load(low / "map-216mm.stl").extents, first.extents
        )
        self.assertFalse(list(high.glob("*.stl")))

    @patch("map.render")
    @patch("map.triangulate")
    @patch("map.layout", return_value=())
    @patch("map.load", return_value=({}, None, None))
    def test_legacy_preview_and_render_failure(self, load, layout, triangulate, render):
        solid = trimesh.creation.box([216, 216, 8]).apply_translation([108, 108, 4])
        triangulate.return_value = solid, np.array([108, 108, 8])
        render.side_effect = RuntimeError("render failed")
        with self.assertRaisesRegex(RuntimeError, "render failed"):
            run_cli(*self.preview, "--relief", "1", "1.25")
        self.assertFalse(self.folder.exists())
        render.side_effect = None
        run_cli(*self.preview)
        self.assertEqual(layout.call_args.args[0].relief, 1.48)
        self.assertEqual(selected_folder(self.folder, None), self.folder)
        self.assertFalse((self.folder / "compare.html").exists())
        with self.assertRaisesRegex(SystemExit, "not previewed"):
            run_cli("export", "test", "--relief", "1")
        run_cli("export", "test")
        self.assertTrue((self.folder / "map-216mm.stl").is_file())
        with self.assertRaisesRegex(SystemExit, "already exists"):
            run_cli(*self.preview)


if __name__ == "__main__":
    unittest.main()
