"""Build the public preview from the distributed STLs. No private build inputs."""

from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile

import manifold3d as m3d
import numpy as np
import trimesh

EXAMPLE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXAMPLE))
from bridge_parts import assembled_parts

OUTPUT = EXAMPLE.parents[1] / "docs" / "golden-gate.glb"


def main():
    with ZipFile(EXAMPLE / "golden-gate.zip") as kit:
        land = trimesh.load(BytesIO(kit.read("map.stl")), file_type="stl")
        half = trimesh.load(BytesIO(kit.read("bridge-half.stl")), file_type="stl")

    # Preserve every cable and hanger. Simplify only the million-face base.
    solid = m3d.Manifold(
        m3d.Mesh(land.vertices.astype("f"), land.faces.astype("uint32"))
    )
    reduced = solid.simplify(0.08).to_mesh()  # local tolerance in mm
    terrain = trimesh.Trimesh(
        reduced.vert_properties[:, :3], reduced.tri_verts, process=False
    )
    if not terrain.is_volume or terrain.euler_number != 2:
        raise ValueError("Preview terrain must remain a closed solid")
    if not np.allclose(terrain.extents, land.extents, atol=0.1):
        raise ValueError("Simplification changed model dimensions")

    # Use the same transforms as the printable example, then convert the scene
    # to glTF's Y-up coordinates in metres, facing the bay with Marin at right.
    scene = trimesh.Scene()
    for name, mesh in assembled_parts(terrain, half):
        x, y, z = mesh.vertices.T.copy()
        mesh.vertices = np.column_stack([y - 108, z, x - 108]) / 1000
        scene.add_geometry(mesh, geom_name=name, node_name=name)
    data = scene.export(file_type="glb", include_normals=False)
    OUTPUT.write_bytes(data)
    print(
        f"{OUTPUT.name} · {len(data):,} bytes · {len(terrain.faces):,} terrain triangles"
    )


if __name__ == "__main__":
    main()
