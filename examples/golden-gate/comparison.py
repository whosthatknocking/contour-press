"""Rebuild the nine public comparison views and their offline archive."""

from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image

from generate import assembled, base, bridge, check
from studio import picture

SITE = Path("docs")
FACTORS = (1.0, 1.48, 1.88)
VIEWS = {
    # Same target, eye displacement, framing and height for every relief.
    "low": ([108, 108, 9], [705, 71, 197], 133, 572),
    "ridge": ([102, 161, 20.5], [533, -314, 199], 70, 695),
    "overview": ([108, 108, 5], [648, 192, 461], 147, 885),
}


def publish(folder):
    """Only publish the named public renders, never local settings or meshes."""
    images = SITE / "terrain"
    images.mkdir(exist_ok=True)
    with ZipFile(SITE / "golden-gate-viewer.zip", "w", ZIP_DEFLATED) as archive:
        archive.write(SITE / "index.html", "index.html")
        for factor in FACTORS:
            for view in VIEWS:
                name = f"{view}-{factor}"
                path = images / f"{name}.webp"
                with Image.open(folder / f"{name}.png") as frame:
                    frame.save(path, quality=92, method=6)
                archive.write(path, path.relative_to(SITE))


def main():
    half = bridge()
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        for factor in FACTORS:
            land, _ = base(factor)
            check(land, 216)
            model = assembled(land, half)
            print(
                f"{factor}× terrain {land.extents[2]:.1f} mm, assembled {model.extents[2]:.1f} mm"
            )
            for view, (target, eye, zoom, height) in VIEWS.items():
                picture(
                    model,
                    folder,
                    f"{view}-{factor}",
                    target,
                    eye,
                    zoom,
                    1350,
                    height,
                    36,
                )
        publish(folder)


if __name__ == "__main__":
    main()
