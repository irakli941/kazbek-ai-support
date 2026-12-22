import os
import subprocess
import sys
from pathlib import Path

from chatbot.core.passages import Passage
from chatbot.services.pack_live import Vectors, shop_data, write_program

SHOP = [Passage("a#b", "ka", "მიწოდება", 'It\'s "8"', "8 ლარი\n", ("a#b",))]
SAVED = Vectors(fingerprint="x", model="m", count=1, packed="AAA=")


def test_the_copied_program_starts_from_its_own_files_alone(tmp_path: Path) -> None:
    write_program(shop_data(SHOP, SAVED), tmp_path)
    code = """
import json, chatbot.services.live as live, shop_data
page = json.loads(shop_data.PAGES)[0]
print(live.__file__, page["heading"], page["text"] == "8 ლარი\\n", shop_data.VECTORS)
"""
    ran = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        check=True,
        env=os.environ | {"PYTHONPATH": str(tmp_path)},
    )
    assert ran.stdout.startswith(str(tmp_path))
    assert ran.stdout.strip().endswith('It\'s "8" True AAA=')
