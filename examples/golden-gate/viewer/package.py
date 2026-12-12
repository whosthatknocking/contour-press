"""Make a standalone file:// viewer from just the public demo assets."""

from base64 import b64encode
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

SITE = Path(__file__).resolve().parents[3] / "docs"
FACTORS = (1.0, 1.48, 1.88)


def package_viewer():
    script = (SITE / "preview.min.js").read_bytes()
    model = b64encode((SITE / "golden-gate.glb").read_bytes())
    assets = {
        "index.html": (SITE / "index.html").read_bytes(),
        "preview.min.js": script + b'\n;window.previewBytes="' + model + b'";\n',
    }
    for factor in FACTORS:
        for view in ("low", "ridge", "overview"):
            name = f"terrain/{view}-{factor}.webp"
            assets[name] = (SITE / name).read_bytes()
    with ZipFile(SITE / "golden-gate-viewer.zip", "w") as archive:
        for name, data in assets.items():
            # A fixed timestamp keeps unchanged builds out of the Git diff.
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    package_viewer()
