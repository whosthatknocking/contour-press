# From an address to a printable map

This recipe makes a 216 mm square relief for a 0.4 mm nozzle. It produces a full preview, a roof close-up, a 26 mm print test and a full-size STL. Use the [assistant prompt](prompt.md) if you prefer to describe the place in words.

## 1. Set up once

Run commands from the repository root. The following commands were tested in a fresh environment with Python 3.11 and OpenSSL on an Apple Silicon Mac. Package versions are recorded in [requirements.txt](../requirements.txt).

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python tools/map.py --help
```

If you use `uv`, you can replace the first command with `uv venv --python 3.11 --seed .venv`. On macOS, an older system Python linked to LibreSSL can trigger a warning from urllib3. Use the project environment for all commands below.

The preview needs internet access and enough memory for several large terrain arrays. Downloads are reused in `build/cache/`. Test and full exports work from the local preview mesh. Each preview requires a new name so that a later design cannot silently replace an earlier one.

On some Macs, Mitsuba reports `LLVM API initialization failed` at startup. This project uses the `scalar_rgb` renderer. In the tested setup the preview still rendered successfully. Check the output images before exporting.

## 2. Verify a roof point

For US addresses, the optional lookup below sends the address to the [US Census Geocoder](https://geocoding.geo.census.gov/geocoder/). Skip lookup when using a private or already verified point. For other countries use a local map or address service. The rest of the workflow takes decimal WGS84 latitude and longitude, in that order. Use negative longitudes west of Greenwich.

```bash
read -r -p "US address: " address
python tools/map.py lookup "$address"
unset address
```

A street match can be near the curb. For a home, compare parcel boundaries with a recent aerial view. Pick a point well inside the main roof, away from garages and neighboring properties. The generator stops if the point misses all supplied footprints. If footprints overlap it uses the largest containing polygon. Verify this choice in the close-up.

The tool downloads geographic tiles covering the selected area. A provider can infer the general area from those requests. Coordinates and local input paths stay in ignored build settings. Avoid putting a private address in a command if shell history is a concern.

## 3. Choose the crop and terrain height

Choose the **ground width** first. A tighter crop makes each house larger on the 216 mm base. Then compare **terrain height** while keeping the crop fixed. The terrain multiplier changes slopes without scaling the base, road relief or roof dimensions.

In Bash, enter your verified point at the prompts. Use neutral build names. The variables keep the values out of the commands saved in shell history. Running processes can still expose command arguments locally.

```bash
read -r -p "Roof latitude: " lat
read -r -p "Roof longitude: " lon
python tools/map.py preview close --point "$lat" "$lon" --span 1350 --relief 1 1.25 1.48
```

Open **`build/close/compare.html`** locally in a browser. Select any two factors and drag the divider. Look at the low view to judge the ridgeline, then check the roof detail for the marker. Each option shows the vertical scale and the actual height of the entire model, including buildings and base. No STL is written at this stage.

| Terrain factor | What to look for |
| --- | --- |
| **1.0×** | Start here for natural proportions. Check whether the ridges and valleys already read clearly. |
| **1.25×** | Try a modest increase when low hills look too flat. |
| **1.48×** | Compare stronger relief. Check whether hills obscure streets and roofs from your viewing angle. |

These are starting points. Each extra factor adds a mesh and three renders. If you already know the factor, pass one value, such as `--relief 1`. A single preview saves `preview.png`, `detail.png`, `mesh.npz` and `settings.json` directly under its build name. Omit the factor for the existing 1.48× default.

For a wider view, choose a center between the building and the desired landmark. Use the same shell so the roof point stays the same.

```bash
read -r -p "Center latitude: " center_lat
read -r -p "Center longitude: " center_lon
python tools/map.py preview wide --point "$lat" "$lon" \
  --center "$center_lat" "$center_lon" --span 3650 --angle 12 --relief 1 1.48 --trails
unset lat lon center_lat center_lon
```

| Option | How to use it |
| --- | --- |
| `--point LAT LON` | Required roof point. Use the same point in both previews. |
| `--center LAT LON` | Defaults to the roof point. Shift it to include another feature, leaving at least 15 mm between the marker center and each edge. |
| `--span METRES` | Ground width per side, from 500 to 8,000. The default is 3,650. A span of 2,000 or less uses wider streets and larger minimum roof sizes. |
| `--scale DENOMINATOR` | Alternative to `--span`. For example, `--scale 15000` gives a 1:15,000 map spanning 3,240 m on the 216 mm base. The same ground width limits apply. |
| `--angle DEGREES` | North points this many degrees clockwise from the top of the model. The default is north up. |
| `--relief FACTOR [FACTOR ...]` | One or more distinct multipliers greater than 0 and at most 5. Values below 1 compress the terrain. The vertical scale denominator equals the horizontal denominator divided by this factor. |
| `--street "Street Name"` | Raise one road using the exact name in the vector tiles. Omit it if uncertain. |
| `--trails` | Recess named paths and tracks. Check whether they clutter the slopes. |
| `--buildings FILE`, `--lidar FILE` | Optional local data, described below. |

**Check the scale before choosing.** A 12 m house at a 3,650 m span is 12 × 216 ÷ 3,650 = 0.71 mm across. At 1,350 m it is 1.92 mm. Reducing the span lets the printer resolve more individual roofs. Zooming the render alone changes nothing in the STL.

Look for a continuous coast, recognizable streets, a visible chimney, enough relief to read slopes and no unexpected spikes. Outside coastal areas, the lowest terrain elevation is subtracted to save plastic. The coastline treatment applies to ocean polygons. Inland waterways have simpler styling. Narrow gaps, small buildings and tight clusters may be omitted or simplified.

## 4. Print the small test first

In the comparison page, choose a factor to display the matching sample and export commands. Run them separately. The page works offline using the variant folders alongside it. Keep the entire build private.

Here we choose `close` at 1.25×. Both commands must specify a saved factor when using a comparison. A single preview still accepts `sample close` and `export close` without a factor.

```bash
python tools/map.py sample close --relief 1.25
```

Review `build/close/1.25x/test.png` and open `build/close/1.25x/test-26mm.stl` in Bambu Studio. The sample cuts the actual mesh without resizing it. The tool trims the underside by a multiple of 0.12 mm and closes the bottom and walls. Buildings crossing the cut line will be partial.

| P1S setting | Starting value |
| --- | --- |
| Nozzle and material | 0.4 mm, one color of PLA |
| Process | 0.12 mm Fine, 0.20 mm first layer |
| Walls | Arachne, 2 loops |
| Infill | 10% gyroid |
| Supports and brim | Off |
| Placement | Flat bottom, centered, edges aligned with the bed, 100% scale |

Keep the full mesh. Slice and scrub the layers around the marked roof. Check that the chimney still has extrusion paths above the ridge and that the side streets stay open. A narrow chimney can disappear in the slicer. Check the real print before spending filament on a full map.

If several neighboring roofs merge, try a smaller span under a new name. If the ridges overwhelm the streets, try a lower factor from the same comparison. Test the new selection before exporting. The test cannot predict full-bed adhesion or warping.

## 5. Export the reviewed design

```bash
python tools/map.py export close --relief 1.25
```

The result is `build/close/1.25x/map-216mm.stl`. Import it in millimeters and re-slice with the same settings. At 100% scale the centered base spans X and Y 20–236 mm on the P1S plate. Check the active profile's exclusion area, preview the first and last layers, and record time and filament estimates. The generator checks connectedness, volume, face areas, bounds and winding through a fresh STL import. It never controls the printer.

## 6. Optional higher-detail inputs

The default pipeline downloads [Mapzen terrain](https://registry.opendata.aws/terrain-tiles/), [OpenFreeMap](https://openfreemap.org/) vector tiles and [Microsoft building footprints](https://github.com/microsoft/GlobalMLBuildingFootprints). Elevation and streets use zoom 14. Building heights default to 5 m if absent. The tool infers pitched roofs from size and orientation and keeps large footprints flat. Local files can replace the building and terrain sources independently. The other tiles still download.

- **Footprints** go in `private/buildings.geojson`. Supply a WGS84 FeatureCollection of valid Polygon or MultiPolygon geometries. GeoJSON coordinates are longitude first. Use building height above ground in meters in `properties.height`. For data with roof and base elevations, subtract base from roof and convert units. Cover the whole area, since this file replaces the entire default building layer.
- **Lidar** goes in `private/points.npy`. Supply an N × 4 numeric NumPy array. Columns are local east, local north, elevation in meters and LAS classification. Class 2 supplies terrain. Classes 1 and 6 are candidates for roof fits. Cover the rotated crop and include a buffer. Unobserved ground is filled from the nearest ground cells, which can distort large data gaps.
- **Coordinate conversion** starts with EPSG:3857 coordinates in meters. Subtract the projected map center from every X and Y, then multiply both offsets by the cosine of the center latitude in radians. Leave Z in meters. Keep axes east and north, since rotation happens in the generator. Convert LAS or LAZ separately before passing the array to the tool.
- **Compare inputs** by overlaying both sets of outlines on elevated lidar returns, checking the property and nearby roads and looking for missing buildings. Tree cover can resemble roof returns.

Append `--buildings private/buildings.geojson --lidar private/points.npy` to a new preview command. The optional lidar fit compares simple gables in two directions and a hip roof. Sparse or ambiguous points use an illustrative roof. The marked building is always stylized.

## 7. Verify and archive

Run the offline checks after changing the code. These use synthetic geometry and the public print kit. They need no private inputs.

```bash
python -m unittest discover -s tests -v
```

Copy the approved STL, sample, images, print notes and credits into a new directory under `maps/`. Record ground span, map orientation, horizontal and vertical scales, terrain multiplier, overall height, software, estimated material, data dates when known and any changes made after a physical print. Keep the entire archive outside version control. Check staged files and their contents with `git diff --cached` before committing.

Credit © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) and © [OpenMapTiles](https://openmaptiles.org/) via OpenFreeMap, plus the terrain and building sources actually used. Preserve [Mapzen source credits](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) and any local data terms.
