# Golden Gate · San Francisco

![Ivory relief of the Golden Gate Bridge between the Presidio and Marin Headlands](golden-gate.png)

[**Download the print kit**](golden-gate.zip) · [**Print and assemble**](PRINT.md) · [**Map credits**](PRINT.md#sources-and-credits)

The map covers 4.5 km on each side. The bridge crosses the strait from the Presidio on the left to Marin on the right. The small chimney marks the Golden Gate Bridge Welcome Center.

The normal Contour Press pipeline generates the terrain, streets and rooftops. This example adds a custom bridge, sockets, ramps and raised lettering. The generator does not automatically reconstruct suspension bridges elsewhere.

## Explore the assembled model

[Open 3D Preview](https://whosthatknocking.github.io/contour-press/) or [compare terrain heights](https://whosthatknocking.github.io/contour-press/#compare). For offline use, extract [the offline ZIP](../../docs/golden-gate-viewer.zip) and open `index.html`. The 1.0×, 1.48× and 1.88× views share one bridge design. Only the 1.88× version is in the STL kit.

Drag to rotate, scroll to zoom and right-drag to pan. On touchscreens, pinch to zoom and drag with two fingers to pan. With the model focused, use the arrow keys to rotate, Shift + arrows to pan, + / − to zoom and Home to reset. The 3D view requires WebGL 2. The comparison works independently.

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

## Rebuild the web viewer

Use the Python setup above with `manifold3d` and a local Node.js installation with npm. From the repository root, run the following commands.

```bash
python examples/golden-gate/viewer/model.py
(cd examples/golden-gate/viewer && npm ci && npm run build)
python examples/golden-gate/viewer/package.py
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open [the local page](http://127.0.0.1:8000/). The model script reads the published STL kit, simplifies the base with a 0.08 mm tolerance, and assembles two full-detail bridge frames. The GLB uses metres with Y up. Use the original STLs for printing.

The build bundles Three.js and its license into `docs/preview.min.js`. After any HTML, JavaScript bundle, model or comparison image change, rerun `package.py` to include the current assets in the offline ZIP. It embeds the GLB in the script so an extracted viewer can open without a local server.

To rebuild the public comparison after setup, run `python examples/golden-gate/comparison.py` from the repository root. It renders three camera angles per scale and updates the public images in `docs/terrain/` and the offline ZIP. Check the measured heights against the values in `docs/index.html` and the root README if the source data changes. GitHub Pages serves the `docs/` folder on `main`. Keep private builds outside that folder.
