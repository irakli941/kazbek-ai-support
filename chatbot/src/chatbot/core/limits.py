"""The hosted demo's limits: so many questions per visitor and hour, and per day for everyone."""

import ipaddress
from collections import defaultdict, deque
from dataclasses import dataclass, field

HOUR = 3600.0
DAY = 24 * HOUR


def network_of(address: str) -> str:
    """Who counts as one visitor. A home has every IPv6 address behind its first 64 bits."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return address
    if ip.version == 4 or ip.ipv4_mapped:  # noqa: PLR2004 - the versions are 4 and 6
        return str(getattr(ip, "ipv4_mapped", None) or ip)
    return str(ipaddress.ip_network((ip, 64), strict=False))


@dataclass(slots=True)
class DemoLimits:
    per_visitor_hour: int
    per_day: int
    _visitors: defaultdict[str, deque[float]] = field(default_factory=lambda: defaultdict(deque))
    _everyone: deque[float] = field(default_factory=deque)

    def take(self, visitor: str, now: float) -> float | None:
        """Count one question. Returns None when it may go ahead, or the seconds to wait."""
        self._forget(now)
        asked = self._visitors.get(visitor, deque())
        waits = []
        if len(asked) >= self.per_visitor_hour:
            waits.append(asked[0] + HOUR - now)
        if len(self._everyone) >= self.per_day:
            waits.append(self._everyone[0] + DAY - now)
        if waits:
            return max(waits)
        self._visitors[visitor].append(now)
        self._everyone.append(now)
        return None

    def _forget(self, now: float) -> None:
        while self._everyone and self._everyone[0] <= now - DAY:
            self._everyone.popleft()
        for visitor, asked in list(self._visitors.items()):
            while asked and asked[0] <= now - HOUR:
                asked.popleft()
            if not asked:
                del self._visitors[visitor]
