"""Studio views of the actual fitted solids, independent of the STL orientation."""

from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np


def rgb(v):
    return {"type": "rgb", "value": v}


def mat(v):
    return {"type": "diffuse", "reflectance": rgb(v)}


def picture(mesh, folder, name, at, delta, view, w, h, samples, key=(212, -455, 370)):
    import mitsuba as mi

    mi.set_variant("scalar_rgb")
    T = mi.ScalarTransform4f
    with TemporaryDirectory(dir=folder) as scratch:
        geom = Path(scratch) / "scene.ply"
        mesh.export(geom)
        scene = mi.load_dict(
            {
                "type": "scene",
                "integrator": {"type": "direct", "hide_emitters": True},
                "sensor": {
                    "type": "orthographic",
                    "to_world": T().look_at(
                        origin=np.add(at, delta).tolist(), target=list(at), up=[0, 0, 1]
                    )
                    @ T().scale([view, view, 1]),
                    "film": {
                        "type": "hdrfilm",
                        "width": w,
                        "height": h,
                        "rfilter": {"type": "gaussian", "stddev": 0.54},
                    },
                    "sampler": {"type": "multijitter", "sample_count": samples},
                },
                "map": {
                    "type": "ply",
                    "filename": str(geom),
                    "bsdf": mat([0.83, 0.80, 0.72]),
                    "face_normals": True,
                },
                "ground": {
                    "type": "rectangle",
                    "to_world": T().translate([108, 108, -0.02]) @ T().scale(1600),
                    "bsdf": mat([0.035, 0.066, 0.104]),
                },
                "sun": {
                    "type": "rectangle",
                    "to_world": T().look_at(
                        origin=np.add(key, [108, 108, 0]).tolist(),
                        target=[108, 108, 0],
                        up=[0, 0, 1],
                    )
                    @ T().scale([95, 94, 1]),
                    "emitter": {"type": "area", "radiance": rgb([19.2, 18.5, 17.2])},
                },
                "sky": {"type": "constant", "radiance": rgb([0.17, 0.216, 0.272])},
            }
        )
        mi.util.write_bitmap(
            str(folder / (name + ".png")),
            mi.render(scene, spp=samples),
            write_async=False,
        )


def showcase(whole, small, folder):
    picture(
        whole,
        folder,
        "golden-gate",
        [108, 108, 5],
        [648, 192, 461],
        147,
        1800,
        1180,
        64,
    )
    picture(
        whole,
        folder,
        "bridge",
        [108, 126, 14],
        [655, 152, 218],
        63,
        1540,
        690,
        64,
        (159, -378, 343),
    )
    picture(
        small,
        folder,
        "fit",
        [13, 13, 10.3],
        [505, -360, 327],
        25,
        1040,
        858,
        48,
        (235, -410, 370),
    )
