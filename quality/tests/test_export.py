"""The public copy of the dashboard is the page and its saved runs, and nothing that asks."""

from pathlib import Path

import pytest

from quality.services.measured import Measured
from quality.services.settings import Settings
from quality.web.export import files, write

BRAND = Settings().store_dir / "brand"
ON_THE_SITE = Path(__file__).parents[2] / "site" / "public" / "dashboard"


def test_the_copy_is_marked_public_and_holds_the_saved_runs(tmp_path: Path) -> None:
    write(tmp_path / "dashboard", BRAND)
    index = (tmp_path / "dashboard" / "index.html").read_text("utf-8")
    assert "data-public" in index
    assert '<link rel="preload" href="measured.json"' in index
    measured = Measured.model_validate_json((tmp_path / "dashboard" / "measured.json").read_bytes())
    assert measured.models is not None
    assert (tmp_path / "dashboard" / "brand" / "brand.css").exists()


def test_writing_it_again_leaves_nothing_old_behind(tmp_path: Path) -> None:
    write(tmp_path, BRAND)
    (tmp_path / "old.js").write_text("old", "utf-8")
    write(tmp_path, BRAND)
    assert not (tmp_path / "old.js").exists()


def test_a_folder_that_is_not_the_copy_is_left_alone(tmp_path: Path) -> None:
    (tmp_path / "terrain.bin").write_text("the mountain", "utf-8")
    with pytest.raises(ValueError, match="Not touched"):
        write(tmp_path, BRAND)
    assert (tmp_path / "terrain.bin").exists()


@pytest.mark.skipif(not ON_THE_SITE.parents[1].exists(), reason="this part runs without the site")
def test_the_copy_on_the_site_is_todays() -> None:
    """Stale? cd quality && uv run python -m quality.web.export ../site/public/dashboard."""
    kept = {
        str(path.relative_to(ON_THE_SITE)): path.read_bytes()
        for path in ON_THE_SITE.rglob("*")
        if path.is_file()
    }
    assert kept == files(BRAND)
