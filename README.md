# Contour Press

Turn real terrain, streets, and building footprints into a 3D-printable relief map. Mark a favorite building with a tiny chimney, preview the model, and export a test piece or the full map as an STL.

![Single-color relief of the Golden Gate Bridge, with San Francisco on the left and Marin on the right](examples/golden-gate/golden-gate.png)

## Explore the Golden Gate Bridge

[**Open 3D Preview →**](https://whosthatknocking.github.io/contour-press/) · [Compare terrain heights](https://whosthatknocking.github.io/contour-press/#compare) · [Download the offline viewer](https://whosthatknocking.github.io/contour-press/golden-gate-viewer.zip)

Rotate the assembled **1.88×** model by dragging, zoom with the scroll wheel, and pan by dragging with the right mouse button. On a touchscreen, drag to rotate, pinch to zoom, and move two fingers together to pan. **Reset view** brings the whole map back into frame. The preview simplifies the terrain for speed and keeps both bridge frames at full detail.

For offline use, extract the ZIP and open `index.html` in a WebGL 2 browser.

In **Terrain Comparison**, drag the divider across the Marin Headlands. Choose any two terrain heights, then switch to **Low view** to see how the ridge compares with the bridge towers. The towers stay 24.5 mm tall in every model.

<details>
<summary>Compare all three heights here on GitHub</summary>

| 1.0× · Natural | 1.48× · Moderate | 1.88× · Print kit |
| --- | --- | --- |
| ![Marin Headlands at natural scale](docs/terrain/ridge-1.0.webp) | ![Marin Headlands at 1.48 times natural height](docs/terrain/ridge-1.48.webp) | ![Marin Headlands at the print kit height](docs/terrain/ridge-1.88.webp) |
| 18.0 mm terrain | 24.3 mm terrain | 29.7 mm terrain |
| 24.5 mm assembled | 24.5 mm assembled | 29.7 mm assembled |

Heights include the base. All three renders use the same 4.5 km crop, camera and lighting.

</details>

## Print the Golden Gate Bridge

[**Download the STL kit**](examples/golden-gate/golden-gate.zip) · [**Assembly guide**](examples/golden-gate/PRINT.md) · [**Regenerate the model**](examples/golden-gate/README.md)

The 216 mm square takes in 4.5 km of shoreline, from the Presidio to the Marin Headlands. Two matching bridge halves print flat and slot into the map. Start with the included **26 mm tower test** to check the fit in about 20 minutes on a P1S with a 0.4 mm nozzle.

![Close-up of the modeled suspension cables, open hangers and deck across the strait](examples/golden-gate/bridge.png)

The images are renders of the assembled parts. [Print estimates and data credits](examples/golden-gate/PRINT.md) are included in the kit. The bridge and lettering were designed for this example.

## Make your own map

[**Follow the recipe**](docs/recipe.md) · [**Copy the generation prompt**](docs/prompt.md)

1. Verify a point inside the intended building. A street address can resolve to the curb.
2. Choose a ground width with `--span` or a horizontal scale with `--scale`. A smaller area gives each roof more room. Then compare the same crop with `--relief 1 1.25 1.48`. Open `build/<name>/compare.html` to slide between natural and exaggerated terrain, inspect the low view and [choose a scale](docs/recipe.md#3-choose-the-crop-and-terrain-height).
3. Print a **26 mm square sample** cut from the chosen mesh. Use the selected factor for both commands, such as `sample close --relief 1.25` and `export close --relief 1.25`.
4. Export the **216 × 216 mm STL** from the same geometry. The [print settings](docs/recipe.md#4-print-the-small-test-first) target a Bambu Lab P1S with a 0.4 mm nozzle and one color of PLA.

The [generator](tools/map.py) combines terrain, streets and building footprints. Roof shapes are inferred unless local lidar supports a fit. The chimney is a symbolic marker.

## Keep locations private

The Golden Gate example is a reviewed public landmark. Keep personal locations and generated maps out of Git. Keep inputs in `private/`, generated previews and meshes in `build/`, print archives in `maps/` and scratch files in `work/`. Git ignores these directories.

**The chimney can identify a building even without an address.** Street patterns, terrain, project metadata and screenshots can also disclose a location. Review files before sharing them. The [recipe](docs/recipe.md) explains which requests go to external data providers.

## Development

Follow the [setup instructions](docs/recipe.md#1-set-up-once) to create a Python 3.11 environment and install the [dependencies](requirements.txt). Run the offline [tests](tests/) from the repository root with `python -m unittest discover -s tests -v`. No private map files are required.

## Data sources

Street and shoreline data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) via [OpenFreeMap](https://openfreemap.org/) and © [OpenMapTiles](https://openmaptiles.org/). The default terrain and building sources are [Mapzen](https://registry.opendata.aws/terrain-tiles/) and [Microsoft building footprints](https://github.com/microsoft/GlobalMLBuildingFootprints).

## License

Contour Press code and documentation are available under the [MIT License](LICENSE). Third-party software and map data retain their own licenses. When sharing a map, include the [credits for the data you used](docs/recipe.md#7-verify-and-archive).
