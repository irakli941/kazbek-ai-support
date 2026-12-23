"""One visit is one fresh copy of the shop in its own small file, so two visitors never meet and
"start over" is a new visit."""

import logging
import re
import secrets
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

from agent.services.conversations import free_stuck
from agent.services.database import Database
from agent.services.files import ShopFiles

_ID = re.compile(r"[\w-]{22}")
_DAY = 86_400
_log = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class Visits:
    folder: Path
    shop: ShopFiles
    keep_days: int

    def start(self) -> str:
        self._forget_old()
        visit = secrets.token_urlsafe(16)
        self.database(visit).fill(self.shop)
        return visit

    def path(self, visit: str) -> Path:
        # The id comes from a browser and becomes a file name.
        if not _ID.fullmatch(visit):
            message = "that is not a visit"
            raise LookupError(message)
        return self.folder / f"{visit}.db"

    def database(self, visit: str) -> Database:
        return Database(self.path(visit))

    def existing(self, visit: str) -> Database:
        if not self.path(visit).exists() or not self.database(visit).is_current():
            message = "this visit has ended"
            raise LookupError(message)
        return self.database(visit)

    def free_stuck(self) -> None:
        for path in self.folder.glob("*.db"):
            try:
                free_stuck(Database(path))
            except sqlite3.DatabaseError as error:  # one bad file must not stop the program
                _log.warning("a visit that can't be read is skipped: %s, %s", path.name, error)

    def _forget_old(self) -> None:
        oldest = time.time() - self.keep_days * _DAY
        for path in self.folder.glob("*.db"):
            if path.stat().st_mtime < oldest:
                for part in self.folder.glob(f"{path.name}*"):
                    part.unlink(missing_ok=True)
