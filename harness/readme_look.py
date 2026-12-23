"""The look of every drawing in the READMEs: the brand's colours and typeface.

`harness/readme-numbers` draws the charts with this, and `readme_diagrams.py` the diagrams. The
look is the brand's (store/brand/README.md). A picture on GitHub can load nothing from outside
itself, so the typeface goes inside each SVG.
"""

import base64
import re
from collections.abc import Iterable
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "site/public/fonts"

NIGHT, SLOPE, ROCK, SNOW, EMBER, GLOW = (
    "#0d0e0f",
    "#17181a",
    "#7f8388",
    "#ece8df",
    "#e8703a",
    "#ff9457",
)
QUIET, LINE = 0.62, 0.16
WIDTH, EDGE = 880, 32
FONT = "'Google Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
GEORGIAN = re.compile("[\u10a0-\u10ff]")


def face(name: str) -> str:
    font = base64.b64encode((FONTS / f"google-sans-{name}.woff2").read_bytes()).decode("ascii")
    return (
        "@font-face{font-family:'Google Sans';font-weight:400 700;"
        f"src:url(data:font/woff2;base64,{font}) format('woff2')}}"
    )


def text(  # noqa: PLR0913 - one mark, and each of these is a thing a mark has
    x: float,
    y: float,
    words: str,
    size: float = 13,
    *,
    quiet: bool = False,
    bold: bool = False,
    anchor: str = "start",
    fill: str = SNOW,
) -> str:
    look = f' fill-opacity="{QUIET}"' if quiet else ""
    look += ' font-weight="500"' if bold else ""
    look += f' text-anchor="{anchor}"' if anchor != "start" else ""
    return f'<text x="{x:g}" y="{y:g}" font-size="{size:g}" fill="{fill}"{look}>{words}</text>'


def drawing(width: float, height: float, label: str, marks: Iterable[str], style: str = "") -> str:
    """An SVG on the night ground, with the typeface inside it and words for who can't see it."""
    body = "\n".join(marks)
    faces = face("latin") + (face("georgian") if GEORGIAN.search(body) else "")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width:g} {height:g}" '
        f'width="{width:g}" role="img" aria-label="{escape(label)}" font-family="{FONT}">\n'
        f"<style>{faces}{style}</style>\n"
        f'<rect width="{width:g}" height="{height:g}" rx="6" fill="{NIGHT}"/>\n'
        f"{body}\n</svg>\n"
    )
