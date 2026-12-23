"""Writes the dashboard as plain files for the public demo site: the saved runs and nothing else.

uv run python -m quality.web.export ../site/public/dashboard

The copy has no traffic, no keys and nothing to ask: the page and the brand's files, and the
measurements as one JSON file. It is kept in the site's folder, and a test says when it is stale.
"""

import argparse
import shutil
from pathlib import Path

from quality.services.measured import load_measured
from quality.services.settings import Settings

STATIC = Path(__file__).parent / "static"
# What the page asks of the brand, and no more: the rest of that folder isn't published with it.
BRAND = ("brand.css", "icon.svg", "logo-white.svg", "kazbek-night.jpg", "contours.webp")
_PLAIN, _PUBLIC = '<html lang="en">', '<html lang="en" data-public>'
# The runs are asked for with the page and not after its programs, so a slow phone waits less.
_HEAD = "</head>"
_EARLY = '<link rel="preload" href="measured.json" as="fetch" crossorigin>\n'


def files(brand: Path) -> dict[str, bytes]:
    """Every file of the public copy, by its path."""
    page = {path.name: path.read_bytes() for path in sorted(STATIC.iterdir()) if path.is_file()}
    index = page["index.html"].decode()
    if _PLAIN not in index or _HEAD not in index:
        message = "index.html no longer starts the way the public copy expects"
        raise ValueError(message)
    page["index.html"] = index.replace(_PLAIN, _PUBLIC).replace(_HEAD, _EARLY + _HEAD).encode()
    page["measured.json"] = (load_measured().model_dump_json(indent=1) + "\n").encode()
    return page | {f"brand/{name}": (brand / name).read_bytes() for name in BRAND}


def _text(path: Path) -> str:
    return path.read_text("utf-8") if path.is_file() else ""


def write(folder: Path, brand: Path) -> None:
    copy = files(brand)
    if folder.exists():
        # A path one part short would take the site's other files with it.
        if any(folder.iterdir()) and "data-public" not in _text(folder / "index.html"):
            message = f"{folder} holds something other than the dashboard's copy. Not touched."
            raise ValueError(message)
        shutil.rmtree(folder)
    for name, content in copy.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(content)


def main() -> None:
    arguments = argparse.ArgumentParser()
    arguments.add_argument("folder", type=Path)
    write(arguments.parse_args().folder, Settings().store_dir / "brand")


if __name__ == "__main__":
    main()
