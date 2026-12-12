# Golden Gate · San Francisco

![Ivory relief of the Golden Gate Bridge between the Presidio and Marin Headlands](golden-gate.png)

[**Download the print kit**](golden-gate.zip) · [**Print and assemble**](PRINT.md) · [**Map credits**](PRINT.md#sources-and-credits)

The map covers 4.5 km on each side. The bridge crosses the strait from the Presidio on the left to Marin on the right. The small chimney marks the Golden Gate Bridge Welcome Center.

The normal Contour Press pipeline generates the terrain, streets and rooftops. This example adds a custom bridge, sockets, ramps and raised lettering. The generator does not automatically reconstruct suspension bridges elsewhere.

## How the bridge works

![Close view of the bridge and the two sockets at its towers](bridge.png)

The [1,280 m main span](https://www.goldengate.org/bridge/history-research/statistics-data/design-construction-stats/) becomes 61.44 mm between tower centers. The model widens the deck and thickens the cables and hangers for a 0.4 mm nozzle. Two identical halves print flat, so the printer can follow each cable on the bed. The ribbed sides meet in the middle, leaving a gap between the two cable planes. The included test reproduces the joint at full scale.

## Regenerate the example

The ZIP contains all the parts needed to print. To generate your own copy from public data, follow the [Python setup](../../docs/recipe.md#1-set-up-once) and run these commands from the repository root. Only this example needs the additional mesh library.

```bash
python -m pip install manifold3d==4.0.0
python examples/golden-gate/generate.py preview
```

Inspect the three PNGs in `build/golden-gate/`. The preview saves the geometry locally so the next commands use exactly the parts you reviewed. The generator expects a new output directory. Move an existing build aside to preserve it before running another preview.

```bash
python examples/golden-gate/generate.py test
```

Print the [fit test](PRINT.md#1-test-the-joint-first) and check the socket. For the full map and the bridge half, run the following command.

```bash
python examples/golden-gate/generate.py export
```

All three STLs are written to `build/golden-gate/`. The [generator](generate.py) aligns the bridge with the roadway by rotating north 5.32° clockwise from the model's positive Y axis. The terrain has 1.88× vertical exaggeration. [Studio views](studio.py) position the separate parts for display. Live data can change, so use the archived kit for the exact geometry shown here.
