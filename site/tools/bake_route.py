# /// script
# requires-python = ">=3.13"
# dependencies = ["httpx>=0.29", "numpy>=2.5"]
# ///
"""Traces the normal route up Kazbek along OpenStreetMap's trails and measures it.

Downloads the trails once, into site/.cache, follows them from Gergeti church to the summit and
writes site/public/terrain/route.json. The climb is measured on the page's own elevation data.
"""

from __future__ import annotations

import heapq
import json
import math
import sys
from collections import defaultdict
from itertools import pairwise
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple

import httpx
import numpy as np

from fetch_tiles import SUMMIT_LAT, SUMMIT_LON

if TYPE_CHECKING:
    from collections.abc import Sequence

SITE = Path(__file__).resolve().parent.parent
TERRAIN = SITE / "public" / "terrain"
TRAILS = SITE / ".cache" / "trails.json"
OVERPASS = "https://overpass-api.de/api/interpreter"
QUERY = (
    "[out:json][timeout:90];"
    'way["highway"~"^(path|track|footway)$"](42.645,44.505,42.705,44.650);out geom;'
)

# Coordinates from OpenStreetMap; docs/research/kazbek-route.md has them with their heights.
START = (42.66235, 44.62048)  # Gergeti church
STOPS = {
    "trail": (42.65875, 44.57354),  # Sabertse pass
    "alpine": (42.67988, 44.53382),  # Bethlemi hut
    "summit": (SUMMIT_LAT, SUMMIT_LON),
}
# Roads aren't among the trails, so two trail ends this near each other are joined. A joined
# kilometre counts as four, so the way keeps to real trails where it can.
GAP_KM = 0.12
GAP_COST = 4
EVERY_KM = 0.05
U16 = 65535

type Point = tuple[float, float]


class Ground(NamedTuple):
    metres: np.ndarray[tuple[int, int], np.dtype[np.float64]]
    span_km: float

    def at(self, point: Point) -> float:
        size = self.metres.shape[0]
        col, row = ((axis / self.span_km + 0.5) * size - 0.5 for axis in point)
        c, r = int(col), int(row)
        across, down = col - c, row - r
        patch = self.metres[r : r + 2, c : c + 2]
        return float(np.array([1 - down, down]) @ patch @ np.array([1 - across, across]))


def ground() -> Ground:
    meta = json.loads((TERRAIN / "terrain.json").read_text(encoding="utf-8"))
    raw = np.fromfile(TERRAIN / "heights.bin", dtype="<u2").reshape(meta["size"], meta["size"])
    low, high = meta["lowestMetres"], meta["highestMetres"]
    return Ground(low + raw / U16 * (high - low), meta["spanMetres"] / 1000)


def from_summit(lat: float, lon: float) -> Point:
    """Kilometres east and south of the summit."""
    east = (lon - SUMMIT_LON) * 111.320 * math.cos(math.radians(SUMMIT_LAT))
    return east, (SUMMIT_LAT - lat) * 111.2


def trails() -> list[list[Point]]:
    if not TRAILS.exists():
        reply = httpx.post(
            OVERPASS, data={"data": QUERY}, timeout=120, headers={"User-Agent": "terrain-bake"}
        )
        reply.raise_for_status()
        TRAILS.parent.mkdir(parents=True, exist_ok=True)
        TRAILS.write_text(json.dumps(reply.json()), encoding="utf-8")
    ways = json.loads(TRAILS.read_text(encoding="utf-8"))["elements"]
    return [[from_summit(p["lat"], p["lon"]) for p in way.get("geometry", [])] for way in ways]


def network(ways: Sequence[Sequence[Point]]) -> dict[Point, dict[Point, float]]:
    links: dict[Point, dict[Point, float]] = defaultdict(dict)
    for way in ways:
        for one, other in pairwise(way):
            links[one][other] = links[other][one] = math.dist(one, other)
    cells: dict[tuple[int, int], list[Point]] = defaultdict(list)
    for point in links:
        cells[int(point[0] // GAP_KM), int(point[1] // GAP_KM)].append(point)
    for (col, row), points in cells.items():
        near = [
            p
            for c in range(col - 1, col + 2)
            for r in range(row - 1, row + 2)
            for p in cells.get((c, r), [])
        ]
        for one in points:
            for other in near:
                away = math.dist(one, other)
                if 0 < away < GAP_KM:
                    links[one].setdefault(other, away * GAP_COST)
    return links


def way_between(links: dict[Point, dict[Point, float]], start: Point, end: Point) -> list[Point]:
    cost, before = {start: 0.0}, {}
    waiting = [(0.0, start)]
    while waiting:
        so_far, here = heapq.heappop(waiting)
        if here == end:
            break
        if so_far > cost[here]:
            continue
        for there, length in links[here].items():
            if so_far + length < cost.get(there, math.inf):
                cost[there], before[there] = so_far + length, here
                heapq.heappush(waiting, (so_far + length, there))
    if end not in cost:
        message = f"No trail from {start} to {end}."
        raise ValueError(message)
    way = [end]
    while way[-1] != start:
        way.append(before[way[-1]])
    return way[::-1]


def finely(way: Sequence[Point]) -> list[Point]:
    """The same trail with a point at least every EVERY_KM, so it can lie on the ground."""
    line = [way[0]]
    for one, other in pairwise(way):
        steps = max(1, int(math.dist(one, other) / EVERY_KM))
        line += [
            (one[0] + (other[0] - one[0]) * i / steps, one[1] + (other[1] - one[1]) * i / steps)
            for i in range(1, steps + 1)
        ]
    return line


def bake() -> None:
    land, links = ground(), network(trails())

    def nearest(place: tuple[float, float]) -> Point:
        wanted = from_summit(*place)
        return min(links, key=lambda point: math.dist(point, wanted))

    here = nearest(START)
    points = [here]
    stops = []
    km = climb = 0.0
    for name, place in STOPS.items():
        there = nearest(place)
        stretch = finely(way_between(links, here, there))
        heights = [land.at(point) for point in stretch]
        km += sum(math.dist(a, b) for a, b in pairwise(stretch))
        climb += sum(max(0.0, b - a) for a, b in pairwise(heights))
        points += stretch[1:]
        here = there
        stops.append(
            {"set": name, "point": len(points) - 1, "km": round(km, 1), "climb": round(climb)}
        )
        sys.stdout.write(f"{name}: {km:.1f} km, {climb:.0f} m up, at {heights[-1]:.0f} m\n")
    route = {
        "source": {
            "what": "Route",
            "name": "OpenStreetMap",
            "url": "https://www.openstreetmap.org/copyright",
            "licence": "ODbL",
            "credit": "Route: © OpenStreetMap contributors",
        },
        "stops": stops,
        "points": [[round(east, 3), round(south, 3)] for east, south in points],
    }
    (TERRAIN / "route.json").write_text(
        json.dumps(route, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    bake()
