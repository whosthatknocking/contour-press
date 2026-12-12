"""Public map inputs. Work in local east/north metres around the selected center."""

import csv
import gzip
import json
import math
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

import mapbox_vector_tile
import numpy as np
from PIL import Image
import requests
from scipy.ndimage import map_coordinates
import shapely as sp
from shapely.affinity import affine_transform
from shapely.geometry import shape

CACHE = Path("build/cache")
TILES = 2**14
CATALOG = (
    "https://minedbuildings.z5.web.core.windows.net/global-buildings/dataset-links.csv"
)


def lookup(address):
    """Show US address-range matches for verification before choosing a roof."""
    response = requests.get(
        "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress",
        params=dict(address=address, benchmark="Public_AR_Current", format="json"),
        timeout=30,
    )
    response.raise_for_status()
    matches = response.json()["result"]["addressMatches"]
    if not matches:
        raise SystemExit("No match. Use a verified latitude and longitude instead.")
    for match in matches:
        point = match["coordinates"]
        print(
            match["matchedAddress"],
            f"\n  Latitude {point['y']:.7f}, longitude {point['x']:.7f}",
        )
    print(
        "Street estimates only. Verify the point on the intended roof before building."
    )


def download(url):
    from hashlib import sha256

    CACHE.mkdir(parents=True, exist_ok=True)
    p = CACHE / sha256(url.encode()).hexdigest()
    if not p.exists():
        with requests.get(url, stream=True, timeout=60) as response:
            response.raise_for_status()
            with p.with_suffix(".part").open("wb") as file:
                for chunk in response.iter_content(262144):
                    file.write(chunk)
        p.with_suffix(".part").replace(p)
    return p


def tile(lon, lat):
    return (lon + 180) / 360 * TILES, (
        1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi
    ) * TILES / 2


def quadkey(x, y):
    return "".join(str(((x >> i) & 1) + 2 * ((y >> i) & 1)) for i in range(13, 4, -1))


def features(keys, path):
    if path:
        yield from json.loads(path.read_text())["features"]
        return
    with download(CATALOG).open(encoding="utf-8-sig") as catalog:
        urls = [r["Url"] for r in csv.DictReader(catalog) if r["QuadKey"] in keys]
    if not urls:
        raise SystemExit(
            "No Microsoft data for this area. Supply local footprints with --buildings."
        )
    for url in set(urls):
        if (
            urlsplit(url).netloc != urlsplit(CATALOG).netloc
            or urlsplit(url).scheme != "https"
        ):
            raise ValueError(
                "Unexpected building source. Check the Microsoft dataset index."
            )
        with gzip.open(download(url)) as rows:
            for row in rows:
                yield json.loads(row)


def load(args):
    lat, lon = args.center or args.point
    cx, cy = tile(lon, lat)
    scale = 40075016.686 * math.cos(math.radians(lat)) / TILES
    radius = (args.span / math.sqrt(2) + 200) / scale
    x1, x2 = math.floor(cx - radius), math.floor(cx + radius)
    y1, y2 = math.floor(cy - radius), math.floor(cy + radius)
    if min(x1, y1) < 0 or max(x2, y2) >= TILES:
        raise SystemExit("This crop crosses the map boundary. Move the center.")
    layers = defaultdict(list)
    rows = []
    keys = set()
    for y in range(y1, y2 + 1):
        row = []
        for x in range(x1, x2 + 1):
            keys.add(quadkey(x, y))
            url = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/14/{x}/{y}.png"
            rgb = np.asarray(Image.open(download(url)).convert("RGB"), float)
            row.append(rgb[:, :, 0] * 256 + rgb[:, :, 1] + rgb[:, :, 2] / 256 - 32768)
            url = f"https://tiles.openfreemap.org/planet/latest/14/{x}/{y}.pbf"
            layers_here = mapbox_vector_tile.decode(download(url).read_bytes())
            for k, l in layers_here.items():
                if k not in (
                    "transportation",
                    "transportation_name",
                    "water",
                    "waterway",
                    "landuse",
                ):
                    continue
                q = scale / l["extent"]
                for feature in l["features"]:
                    g = affine_transform(
                        shape(feature["geometry"]),
                        [q, 0, 0, q, (x - cx) * scale, (cy - y - 1) * scale],
                    )
                    layers[k].append((g, feature["properties"]))
        rows.append(np.hstack(row))
    dem = np.vstack(rows)

    def elevation(x, y):
        return map_coordinates(
            dem,
            [(cy - y1 - y / scale) * 256 - 0.5, (cx - x1 + x / scale) * 256 - 0.5],
            order=1,
        )

    def project(coords):
        u, v = tile(*coords.T)
        return np.column_stack(((u - cx) * scale, (cy - v) * scale))

    def local(pt):
        return sp.Point(project(np.array([pt[::-1]]))[0])

    point = local(args.point)
    addresses = []
    for f in features(keys, args.buildings):
        geom = f.get("geometry")
        if (
            not geom
            or geom["type"] not in ("Polygon", "MultiPolygon")
            or not geom["coordinates"]
        ):
            continue
        rings = geom["coordinates"]
        if geom["type"] == "MultiPolygon":
            rings = rings[0]
        # Reject distant buildings before constructing a Shapely polygon.
        u, v = rings[0][0][:2]
        if (
            abs(v - lat) * 111000 > radius * scale + 500
            or abs(u - lon) * 111000 * math.cos(math.radians(lat))
            > radius * scale + 500
        ):
            continue
        g = sp.transform(shape(geom), project)
        prop = f.get("properties") or {}
        try:
            height = float(prop.get("height"))
        except (TypeError, ValueError):
            height = 5
        if not 1 < height < 1000:
            height = 5
        for b in sp.get_parts(g):
            if b.is_valid and b.area > 20:
                addresses.append((b, height))
    if not addresses:
        raise SystemExit(
            "No usable footprints. Supply --buildings with a local GeoJSON file."
        )
    layers["buildings"] = addresses
    matches = [b for b, _ in addresses if b.covers(point)]
    if not matches:
        near = min(b.distance(point) for b, _ in addresses)
        raise SystemExit(
            f"Point falls outside all buildings (nearest edge {near:.1f} m). Verify a roof point or use --buildings."
        )
    target = max(matches, key=lambda g: g.area)
    print(
        f"Containing footprint {target.area:.0f} square metres. Check this selection in the close-up."
    )
    return layers, target, elevation
