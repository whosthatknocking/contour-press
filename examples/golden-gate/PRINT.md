# Golden Gate · Print and assembly guide

The full model uses three pieces in a single color. Print the 216 mm base once and the same bridge half twice. The two halves stand back to back to form a roadway with open cable frames on both sides.

## 1. Test the joint first

![Assembled sample of the north tower seated beside the Marin shoreline](fit.png)

Open **fit-test.stl** in millimeters at 100%. Keep all three pieces flat in the supplied layout. The file contains a 26 × 26 mm section of the north shore and two matching tower sections. The entire layout takes 73.6 × 26 mm on the bed.

1. Lift the pieces by their thick edges. Hold the tower sections upright with their smooth bed faces pointing out. The raised crossbars and thick deck edges face each other.
2. Line up the cable curves and pinch the two rectangular tabs together. Lower the joined tabs straight into the socket. The wide shoulders should rest on the pier and the tower should stand upright.
3. Check that the hangers printed separately and the crossbars meet. If the tabs bind, check for first-layer flare or brim residue before changing slicer compensation. Avoid forcing the thin cables. Keep all parts at the same scale.

The test uses the full-size joint. It cannot predict full-plate warping or the fit across both towers.

## 2. Print the full relief

Use a Bambu Lab P1S with a 0.4 mm nozzle, PLA, 0.12 mm Fine, 0.20 mm first layer, Arachne walls, two wall loops and 10% gyroid. The estimates below use Bambu PLA Basic with supports and brim off. Keep the supplied orientation and decline mesh simplification.

| File | Copies | Size per copy in mm | Time per print | PLA per print |
| --- | ---: | --- | ---: | ---: |
| fit-test.stl | 1 optional | 73.6 × 26 × 17.2 | 20 min | 2.7 g |
| map.stl | 1 | 216 × 216 × 29.7 | 4 h 33 min | 121.2 g |
| bridge-half.stl | 2 | 107 × 22.32 × 1.88 | 11 min | 0.87 g |

The estimates come from Bambu Studio 02.09.02.62, slicing each file separately. Printing the full base and two halves separately totals about **4 h 54 min and 123 g**, excluding the test. Physical print quality and fit remain unverified.

Center the base with its sides parallel to the bed. In the tested profile it occupies X and Y from 20 to 236 mm. Inspect the first layer, lettering and sockets in your slicer. Print both copies of the bridge flat on their broad faces. Use the same file twice without mirroring it.

## 3. Install the bridge

![Two cable frames, open hangers and the deck on the assembled bridge](bridge.png)

Hold the bridge halves as in the test, with the two smooth bed faces outside. Align both pairs of tabs over the piers. Lower both ends evenly until the shoulders seat. Handle the bridge by the towers and deck. If you want a permanent assembly, check the dry fit first and use a small amount of adhesive suitable for your filament on the inner mating surfaces.

Face the lettering toward you. San Francisco sits on the left and the Marin Headlands on the right. Look for the small chimney near the south approach. It marks the public Welcome Center. The roof and chimney are symbolic.

## Sources and credits

- Shoreline, roads and trails from [OpenFreeMap](https://openfreemap.org/), © [OpenMapTiles](https://openmaptiles.org/), data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under the Open Database License.
- Building outlines from [Microsoft Global ML Building Footprints](https://github.com/microsoft/GlobalMLBuildingFootprints) under [CDLA Permissive 2.0](https://cdla.dev/permissive-2-0/).
- Elevation from [Mapzen Terrain Tiles](https://registry.opendata.aws/terrain-tiles/). 3DEP data courtesy of the U.S. Geological Survey. See the [terrain data credits](https://github.com/tilezen/joerd/blob/master/docs/attribution.md).
- Span dimensions from the [Golden Gate Bridge, Highway and Transportation District](https://www.goldengate.org/bridge/history-research/statistics-data/design-construction-stats/). The suspension structure, approaches, roof shapes and water contours were stylized for printing.

Keep these credits with the model when sharing it. The images show digital renders of the assembled parts.
