"""Render the actual mesh with an orthographic camera and one matte material."""

from pathlib import Path
from tempfile import TemporaryDirectory


def render(mesh, folder, roof=None, sample=False, *, low=False, frame_height=None):
    # Keep the intermediate mesh private and clean it up even if rendering fails.
    with TemporaryDirectory(dir=folder) as scratch:
        path = Path(scratch) / "render.ply"
        mesh.export(path)
        _render(mesh, folder, roof, sample, path, low, frame_height)


def _render(mesh, folder, roof, sample, path, low, frame_height):
    import mitsuba as mi

    mi.set_variant("scalar_rgb")
    T = mi.ScalarTransform4f
    w, spp = (1100, 16) if sample or roof is not None else (1550, 25)
    h = int(w * 0.78)
    target = [108, 108, 7]
    up = [0, 0, 1]
    zoom = 158
    cam = [-212, -530, 705]
    name = "preview"
    if frame_height is not None:
        # Bound the projected square plus the tallest variant using a fixed camera
        # direction. All maps then occupy the same pixels, including their base.
        target[2] = frame_height / 2
        dx, dy, dz = (-145, -770, 210) if low else (-320, -638, 698)
        cam = [108 + dx, 108 + dy, target[2] + dz]
        if low:
            name = "low"
            h = int(w * 0.43)
        horizontal = (dx**2 + dy**2) ** 0.5
        length = (horizontal**2 + dz**2) ** 0.5
        width = 216 * (abs(dx) + abs(dy)) / horizontal
        height = (width * dz + frame_height * horizontal) / length
        zoom = 0.54 * max(width, height * w / h)
    if sample:
        name = "test"
        target = mesh.bounds.mean(0).tolist()
        cam = [-300, -532, 775]
        zoom = mesh.extents[0] * 0.90 + max(0, mesh.extents[2] - 14) * 0.65
    elif roof is not None:
        name = "detail"
        target = roof.tolist()
        cam = (roof + [-310, -325, 298]).tolist()
        zoom = 14

    def rgb(v):
        return {"type": "rgb", "value": v}

    def mat(v):
        return {"type": "diffuse", "reflectance": rgb(v)}

    scene = mi.load_dict(
        {
            "type": "scene",
            "integrator": {"type": "direct", "hide_emitters": True},
            "sensor": {
                "type": "orthographic",
                "to_world": T().look_at(origin=cam, target=target, up=up)
                @ T().scale([zoom, zoom, 1]),
                "film": {
                    "type": "hdrfilm",
                    "width": w,
                    "height": h,
                    "rfilter": {"type": "gaussian", "stddev": 0.57},
                },
                "sampler": {"type": "multijitter", "sample_count": spp},
            },
            "map": {
                "type": "ply",
                "filename": str(path),
                "bsdf": mat([0.812, 0.788, 0.74]),
                "face_normals": True,
            },
            "floor": {
                "type": "rectangle",
                "to_world": T().translate([108, 108, -0.015]) @ T().scale(1600),
                "bsdf": mat([0.104, 0.126, 0.146]),
            },
            "key": {
                "type": "rectangle",
                "to_world": T().look_at(
                    origin=[-423, 238, 500], target=[108, 108, 0], up=[0, 0, 1]
                )
                @ T().scale([152, 115, 1]),
                "emitter": {"type": "area", "radiance": rgb([15.5, 15.3, 15.1])},
            },
            "fill": {"type": "constant", "radiance": rgb([0.245, 0.264, 0.302])},
        }
    )

    image = mi.render(scene, spp=spp)
    mi.util.write_bitmap(str(folder / (name + ".png")), image, write_async=False)
