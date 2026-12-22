# /// script
# requires-python = ">=3.13"
# dependencies = ["httpx>=0.29"]
# ///
"""Downloads the open map tiles the mountain is built from, into site/.cache/tiles.

Elevation: Terrain Tiles on AWS Open Data (Mapzen "terrarium" PNGs, no key).
Picture: Sentinel-2 cloudless 2016 by EOX (CC BY 4.0, no key).
"""

from __future__ import annotations

import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

import httpx

CACHE = Path(__file__).resolve().parent.parent / ".cache" / "tiles"

# The summit of Mount Kazbek (Mkinvartsveri).
SUMMIT_LAT = 42.6967
SUMMIT_LON = 44.5183

ELEVATION_ZOOM = 12
PICTURE_ZOOM = 14
# The square cut out around the summit, in elevation tiles. 4 tiles are 28.8 km here.
SPAN_TILES = 4

SOURCES = {
    "elevation": "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png",
    "picture": "https://tiles.maps.eox.at/wmts/1.0.0/{layer}/default/g/{z}/{y}/{x}.jpg",
}
# The 2016 mosaic is the one under CC BY 4.0; later years are non-commercial only.
PICTURE_LAYER = "s2cloudless_3857"


class Window(NamedTuple):
    """A square of the web-mercator tile grid, in fractional tile units at `zoom`."""

    zoom: int
    left: float
    top: float
    size: float

    def tiles(self) -> list[tuple[int, int]]:
        xs = range(math.floor(self.left), math.floor(self.left + self.size) + 1)
        ys = range(math.floor(self.top), math.floor(self.top + self.size) + 1)
        return [(x, y) for y in ys for x in xs]


def tile_position(lat: float, lon: float, zoom: int) -> tuple[float, float]:
    scale = 2**zoom
    x = (lon + 180) / 360 * scale
    y = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * scale
    return x, y


def window(zoom: int) -> Window:
    x, y = tile_position(SUMMIT_LAT, SUMMIT_LON, ELEVATION_ZOOM)
    factor = 2 ** (zoom - ELEVATION_ZOOM)
    half = SPAN_TILES / 2
    return Window(zoom, (x - half) * factor, (y - half) * factor, SPAN_TILES * factor)


def tile_path(kind: str, zoom: int, x: int, y: int) -> Path:
    if kind == "elevation":
        return CACHE / kind / str(zoom) / f"{x}_{y}.png"
    return CACHE / PICTURE_LAYER / str(zoom) / f"{x}_{y}.jpg"


def download(client: httpx.Client, kind: str, zoom: int, x: int, y: int) -> None:
    path = tile_path(kind, zoom, x, y)
    if path.exists():
        return
    url = SOURCES[kind].format(z=zoom, x=x, y=y, layer=PICTURE_LAYER)
    for attempt in range(4):
        try:
            response = client.get(url)
            response.raise_for_status()
        except httpx.HTTPError:
            if attempt == 3:  # noqa: PLR2004
                raise
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(response.content)
        return


def fetch() -> None:
    jobs = [("elevation", ELEVATION_ZOOM, x, y) for x, y in window(ELEVATION_ZOOM).tiles()]
    jobs += [("picture", PICTURE_ZOOM, x, y) for x, y in window(PICTURE_ZOOM).tiles()]
    with (
        httpx.Client(timeout=30, headers={"User-Agent": "terrain-bake"}) as client,
        ThreadPoolExecutor(max_workers=8) as pool,
    ):
        list(pool.map(lambda job: download(client, *job), jobs))
    sys.stdout.write(f"{len(jobs)} tiles in {CACHE}\n")


if __name__ == "__main__":
    fetch()
