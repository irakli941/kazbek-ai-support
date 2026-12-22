# /// script
# requires-python = ">=3.13"
# dependencies = ["brotli>=1.2", "fonttools>=4.60", "numpy>=2.5", "pillow>=12", "scipy>=1.17"]
# ///
"""Makes the brand's two pictures from the mountain the demo site already has, and sets its name.

Writes store/brand/contours.webp, the contour lines of Kazbek from heights.pack, and
store/brand/kazbek-night.jpg, the site's still frame in black and white under more sky.
Sets KAZBEK beside the mark in the three logo files, in the site's own typeface.
Run it again when a source changes: uv run site/tools/brand_art.py
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image
from scipy import ndimage

from packing import unpacked

ROOT = Path(__file__).resolve().parents[2]
TERRAIN = ROOT / "site/public/terrain"
BRAND = ROOT / "store/brand"

SNOW = (236, 232, 223)
NIGHT = 13 / 255

# The map: a 16:10 window around the summit, one line every 100 m and a heavier one every 500.
MAP_CELLS = (608, 380)
MAP_SCALE = 3
EVERY = 100.0
HEAVY = 5
THIN, THICK = 1.0, 2.0

# The night picture: this much of the still, under this much new sky.
KEPT_ROWS = 880
SKY_ROWS = 320
PICTURE_WIDTH = 1800

# The wordmark: capitals in a medium weight, set wide like a name on a map. The letters are this
# share of the mark's height, with this share of their own height between two of them.
NAME = "KAZBEK"
WEIGHT = 500
LETTERS = 0.44
BETWEEN = 0.34
AFTER_MARK = 0.36
# The mark in a logo file: every path that starts left of this, in a box this high from TOP.
MARK_WIDTH = 114.94
MARK_HEIGHT = 108.0
TOP = -4.0
LOGOS = ("logo-white.svg", "logo-black.svg")


def heights() -> tuple[np.ndarray, dict[str, float]]:
    facts = json.loads((TERRAIN / "terrain.json").read_text(encoding="utf-8"))
    size = facts["size"]
    raw = unpacked((TERRAIN / "heights.pack").read_bytes(), size, [facts["bits"]["heights"]])[0]
    low, high = facts["lowestMetres"], facts["highestMetres"]
    return low + raw.astype(np.float32) / 65535 * (high - low), facts


def contours() -> None:
    metres, facts = heights()
    middle = facts["size"] // 2
    across, down = MAP_CELLS
    window = metres[
        middle - down // 2 : middle + down // 2, middle - across // 2 : middle + across // 2
    ]
    smooth = ndimage.gaussian_filter(ndimage.zoom(window, MAP_SCALE, order=3), 2.0)
    steepness = np.hypot(*np.gradient(smooth)) + 1e-3

    # How many pixels each point lies from the nearest line of a step, so lines keep one width.
    def lines(step: float, width: float) -> np.ndarray:
        away = np.abs(smooth - np.round(smooth / step) * step) / steepness
        return np.clip(width / 2 + 0.5 - away, 0, 1)

    ink = np.maximum(lines(EVERY, THIN) * 0.55, lines(EVERY * HEAVY, THICK) * 0.9)
    # Higher ground is drawn stronger, so the summit reads first.
    share = (smooth - smooth.min()) / (smooth.max() - smooth.min())
    alpha = ink * (0.35 + 0.65 * share)

    picture = np.empty((*smooth.shape, 4), dtype=np.uint8)
    picture[..., :3] = SNOW
    picture[..., 3] = (alpha * 255).astype(np.uint8)
    Image.fromarray(picture, "RGBA").save(BRAND / "contours.webp", quality=82, method=6)
    span = facts["spanMetres"] / facts["size"]
    print(f"contours.webp: {across * span / 1000:.2f} by {down * span / 1000:.2f} km")


def black_and_white(still: np.ndarray) -> np.ndarray:
    red, blue = still[..., 0], still[..., 2]
    brightest = still.max(-1) + 1e-4
    lightness = still @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    colour = (brightest - still.min(-1)) / brightest
    # The still's first light is orange. Where it falls is snow; the rest is sky, mist and shade.
    lit = np.clip(((red - blue) / brightest - 0.08) / 0.25, 0, 1)
    snow = np.clip(red * 1.05 - 0.45 * np.clip(colour - 0.35, 0, 1) * red, 0, 1)
    grey = lightness * 0.62 * (1 - lit) + snow * lit
    grey = np.clip((grey - 0.02) / 0.9, 0, 1) ** 0.92
    # The darkest tone is the page's night, so the picture has no edge.
    return grey * (1 - NIGHT) + NIGHT


def more_sky(grey: np.ndarray) -> np.ndarray:
    random = np.random.default_rng(7)
    top = ndimage.uniform_filter1d(grey[:6].mean(axis=0), 301, mode="nearest")
    down = (np.arange(SKY_ROWS, dtype=np.float32) / (SKY_ROWS - 1))[:, None] ** 1.15
    sky = NIGHT * (1 - down) + top[None, :] * down
    # A stretched top row shows as streaks; grain hides the join.
    return sky + random.normal(0, 1.6 / 255, sky.shape)


def night() -> None:
    still = np.asarray(Image.open(ROOT / "site/public/still.jpg").convert("RGB"), dtype=np.float32)
    grey = black_and_white(still / 255)[:KEPT_ROWS]
    whole = np.concatenate([more_sky(grey), grey])
    picture = Image.fromarray((np.clip(whole, 0, 1) * 255).astype(np.uint8))
    height = round(picture.height * PICTURE_WIDTH / picture.width)
    picture = picture.resize((PICTURE_WIDTH, height), Image.Resampling.LANCZOS)
    picture.save(BRAND / "kazbek-night.jpg", quality=84, optimize=True, progressive=True)
    print(f"kazbek-night.jpg: {picture.width} by {picture.height}")


def name_in_letters() -> tuple[str, float]:
    font = instancer.instantiateVariableFont(
        TTFont(ROOT / "site/public/fonts/google-sans-latin.woff2"), {"wght": WEIGHT}
    )
    glyphs, names = font.getGlyphSet(), font.getBestCmap()
    high = LETTERS * MARK_HEIGHT
    size = high / font["OS/2"].sCapHeight
    baseline = TOP + (MARK_HEIGHT + high) / 2
    pen = SVGPathPen(glyphs, ntos=lambda number: f"{number:.2f}".rstrip("0").rstrip("."))
    left = MARK_WIDTH + AFTER_MARK * MARK_HEIGHT
    for letter in NAME:
        glyph = glyphs[names[ord(letter)]]
        glyph.draw(TransformPen(pen, (size, 0, 0, -size, left, baseline)))
        left += glyph.width * size + BETWEEN * high
    return pen.getCommands(), left - BETWEEN * high


def wordmark() -> None:
    letters, width = name_in_letters()
    box = f"0 {TOP:g} {width:.1f} {MARK_HEIGHT:g}"
    for file in LOGOS:
        old = (BRAND / file).read_text(encoding="utf-8")
        paths = re.findall(r"<path[^>]*/>", old)
        mark = [
            path for path in paths if float(re.search(r' d="M\s*(-?[\d.]+)', path)[1]) < MARK_WIDTH
        ]
        ink = re.search(r'fill="([^"]+)"', next(path for path in paths if path not in mark))[1]
        (BRAND / file).write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}"><title>Kazbek</title>'
            f"{''.join(mark)}"
            f'<path fill="{ink}" d="{letters}"/></svg>\n',
            encoding="utf-8",
        )
        print(f"{file}: {len(mark)} paths of the mark, then {NAME}, {width:.0f} wide")


if __name__ == "__main__":
    contours()
    night()
    wordmark()
