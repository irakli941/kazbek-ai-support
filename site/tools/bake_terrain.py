# /// script
# requires-python = ">=3.13"
# dependencies = ["httpx>=0.29", "numpy>=2.5", "pillow>=12", "scipy>=1.17"]
# ///
"""Turns the downloaded map tiles into the files the page draws the mountain from.

Downloads the tiles it lacks, then writes site/public/terrain/: heights.pack, light.pack,
ground.webp and terrain.json, which says how to read them and where each came from.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from fetch_tiles import (
    ELEVATION_ZOOM,
    PICTURE_LAYER,
    PICTURE_ZOOM,
    SUMMIT_LAT,
    SUMMIT_LON,
    fetch,
    tile_path,
    window,
)
from packing import U16, packed

OUT = Path(__file__).resolve().parent.parent / "public" / "terrain"
TILE = 256
EARTH_AROUND = 40_075_016.686  # metres, at the equator

# Where the first light comes from: a little south of east, as on an autumn morning.
SUN_AZIMUTH = 105.0  # degrees clockwise from north
# The page stores angles from this many degrees below level to this many above.
ANGLE_LOW, ANGLE_HIGH = -20.0, 70.0
SKY_DIRECTIONS = 24
REACH = 420  # points a ridge can be away and still shade, about 12 km
# Steps of 0.25 m in height, 0.09 degrees towards the sun and 0.4% of the sky. Finer ones can't be
# seen and are most of the download.
HEIGHT_BITS, SUN_BITS, SKY_BITS = 14, 10, 8

type Grid = np.ndarray[tuple[int, int], np.dtype[np.float64]]


def mosaic(kind: str, zoom: int) -> Image.Image:
    win = window(zoom)
    tiles = win.tiles()
    left, top = min(x for x, _ in tiles), min(y for _, y in tiles)
    right, bottom = max(x for x, _ in tiles), max(y for _, y in tiles)
    sheet = Image.new("RGB", ((right - left + 1) * TILE, (bottom - top + 1) * TILE))
    for x, y in tiles:
        with Image.open(tile_path(kind, zoom, x, y)) as tile:
            sheet.paste(tile.convert("RGB"), ((x - left) * TILE, (y - top) * TILE))
    x0, y0 = round((win.left - left) * TILE), round((win.top - top) * TILE)
    side = round(win.size * TILE)
    return sheet.crop((x0, y0, x0 + side, y0 + side))


def heights() -> Grid:
    rgb = np.asarray(mosaic("elevation", ELEVATION_ZOOM), dtype=np.float64)
    metres = rgb[..., 0] * 256 + rgb[..., 1] + rgb[..., 2] / 256 - 32768
    # The radar data has stripes a few metres high; without this they show as ripples in the light.
    return ndimage.gaussian_filter(metres, 0.8)


def horizon(height: Grid, azimuth: float, spacing: float, step: float = 1.0) -> Grid:
    """The angle, in degrees, up to the highest ground seen from each point towards `azimuth`."""
    east, south = math.sin(math.radians(azimuth)), -math.cos(math.radians(azimuth))
    highest = np.full(height.shape, -math.inf)
    distance = step
    while distance <= REACH:
        # shift() moves the picture, so moving it against the direction brings the far ground here.
        far = ndimage.shift(height, (-south * distance, -east * distance), order=1, mode="nearest")
        np.maximum(highest, (far - height) / (distance * spacing), out=highest)
        distance += step
        step *= 1.01
    return np.degrees(np.arctan(highest))


def sky_seen(height: Grid, spacing: float) -> Grid:
    """How much of the sky each point sees: 1 on a summit, less in a gorge."""
    seen = np.zeros(height.shape)
    for index in range(SKY_DIRECTIONS):
        angle = horizon(height, 360 * index / SKY_DIRECTIONS, spacing, step=2.0)
        seen += np.cos(np.radians(np.clip(angle, 0, 90))) ** 2
    return seen / SKY_DIRECTIONS


def as_u16(values: Grid, low: float, high: float) -> np.ndarray:
    return np.round(np.clip((values - low) / (high - low), 0, 1) * U16).astype(np.uint16)


def main() -> None:
    fetch()
    OUT.mkdir(parents=True, exist_ok=True)

    height = heights()
    size = height.shape[0]
    metres_per_tile = EARTH_AROUND * math.cos(math.radians(SUMMIT_LAT)) / 2**ELEVATION_ZOOM
    span = metres_per_tile * window(ELEVATION_ZOOM).size
    spacing = span / size

    low, high = float(height.min()), float(height.max())
    heights_file = packed([(as_u16(height, low, high), HEIGHT_BITS)])
    (OUT / "heights.pack").write_bytes(heights_file)

    sun = horizon(height, SUN_AZIMUTH, spacing)
    sky = sky_seen(height, spacing)
    light_file = packed(
        [(as_u16(sun, ANGLE_LOW, ANGLE_HIGH), SUN_BITS), (as_u16(sky, 0, 1), SKY_BITS)]
    )
    (OUT / "light.pack").write_bytes(light_file)

    mosaic(PICTURE_LAYER, PICTURE_ZOOM).save(OUT / "ground.webp", quality=75, method=6)

    meta = {
        "size": size,
        "spanMetres": round(span, 1),
        "lowestMetres": round(low, 1),
        "highestMetres": round(high, 1),
        "summit": {"lat": SUMMIT_LAT, "lon": SUMMIT_LON},
        "sunAzimuth": SUN_AZIMUTH,
        "angleRange": [ANGLE_LOW, ANGLE_HIGH],
        "bits": {"heights": HEIGHT_BITS, "sun": SUN_BITS, "sky": SKY_BITS},
        "files": {
            "heights": "heights.pack: size x size, lowest to highest, packed as "
            "tools/packing.py says",
            "light": "light.pack: the same for two grids: the angle up to the ground towards "
            "the sun over angleRange, then the share of sky seen, 0 to 1",
            "ground": "ground.webp: the satellite picture, north up",
        },
        "sources": [
            {
                "what": "Elevation",
                "name": "Terrain Tiles",
                "url": "https://registry.opendata.aws/terrain-tiles/",
                "zoom": ELEVATION_ZOOM,
                "credit": (
                    "Terrain Tiles by Mapzen: EU-DEM, produced using Copernicus data and "
                    "information funded by the European Union, and SRTM, courtesy of the "
                    "U.S. Geological Survey"
                ),
            },
            {
                "what": "Satellite picture",
                "name": "Sentinel-2 cloudless 2016",
                "url": "https://s2maps.eu",
                "zoom": PICTURE_ZOOM,
                "licence": "CC BY 4.0",
                "credit": "Sentinel-2 cloudless by EOX IT Services GmbH "
                "(contains modified Copernicus Sentinel data 2016 and 2017)",
            },
        ],
    }
    (OUT / "terrain.json").write_text(json.dumps(meta, indent=2) + "\n")
    sys.stdout.write(f"{size} x {size}, {low:.0f} to {high:.0f} m, {spacing:.1f} m a point\n")


if __name__ == "__main__":
    main()
