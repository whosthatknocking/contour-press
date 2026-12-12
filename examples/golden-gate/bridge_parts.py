"""Position the two printed frames in the sockets on the Golden Gate base."""

import numpy as np

X, Y = 108.0, 125.76
THICK = 1.88


def assembled_parts(land, half):
    yield "Terrain", land
    for side, name in [(-1, "Pacific"), (1, "Bay")]:
        part = half.copy()
        s, z, d = part.vertices.T.copy()
        part.vertices = np.column_stack([X + side * (d - THICK), Y + side * s, z])
        yield name, part
