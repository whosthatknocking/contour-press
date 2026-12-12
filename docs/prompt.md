# Prompt for a new address

Copy the block into a coding assistant that can read this repository, run Python and access public map data. Supply a verified point or address. For a private site, refer to a local file instead of pasting the address into chat. The landmark is optional. Keep personal inputs in the ignored `private/` directory.

```text
Make a single-color 3D relief of the area around [ADDRESS OR PRIVATE INPUT FILE].
The intended roof point, if known, is [LATITUDE, LONGITUDE].
Include [LANDMARK OR LANDSCAPE FEATURE] if it fits.
Use [NEUTRAL BUILD ID] for filenames. Keep the house number off the map and out of version control.

Read README.md and docs/recipe.md. Keep all inputs, outputs and location details out of Git.
Use tools/map.py in a new build folder. Preserve existing designs.

1. Verify the site using a parcel map and building outline or an independently confirmed roof point.
   A street geocoder alone is insufficient. If a specific property remains ambiguous, ask for a pin.
2. Compare a landscape view around 3.65 km wide and a closer neighborhood view around 1.35 km.
   Shift the center and rotate the map to include the landmark. Keep the house at least 15 mm
   inside the model edges. Explain any important feature lost to the crop.
3. Prefer reliable local footprints and ground lidar when available. Otherwise use the default
   public data and identify which details are inferred. Retain the natural terrain, recognizable
   streets and pitched roofs. Use one slightly enlarged house with a printable chimney.
4. Target one 216 × 216 mm flat-bottomed piece, in millimeters, for a Bambu Lab P1S with a
   0.4 mm nozzle. Produce an oblique render and roof close-up from the actual geometry first.
   Show the two views and recommend one. Wait for my choice before exporting an STL.
5. Cut a 26 mm square from the chosen design around the house at 100% scale. Preserve the
   roof dimensions. Render it, export the test STL and check that it is a single watertight solid.
   Slice if available and report estimated time, filament and whether the chimney survives.
   Pause for my test-print feedback before full export.
6. Export the chosen full STL from the reviewed geometry. Check size, base, connectedness,
   winding and plate clearance. Use the print settings in the recipe. Keep slicer estimates
   separate from physical print results. Do not start a printer.
7. Place reviewed files under maps/[NEUTRAL BUILD ID]/ with previews, the sample, the full STL,
   print settings, credits, map span, orientation and notes about uncertain features.
   Report any checks you could not run. Leave the entire maps/ archive untracked.
```

For an inland address, useful landmarks include a river bend, park, school track or ridge. If the landscape is flat, let roads and roofs carry the detail. Inspect the preview before increasing vertical exaggeration.
