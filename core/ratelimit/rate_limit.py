import re
from dataclasses import dataclass

_RATE_PATTERN = re.compile(r"^(?P<limit>[0-9]+)/(?P<count>[0-9]*)(?P<unit>[smhd])\Z")
_UNIT_SECONDS = {"s": 1, "m": 60, "h": 3600, "d": 86400}


@dataclass(frozen=True, slots=True)
class RateLimit:
    """``limit`` hits allowed per fixed window of ``window`` seconds."""

    limit: int
    window: int

    def __post_init__(self) -> None:
        if self.limit < 1 or self.window < 1:
            raise ValueError("limit and window must both be >= 1")

    @classmethod
    def parse(cls, value: str) -> "RateLimit":
        """``"5/s"``, ``"100/m"``, ``"60/10m"`` (60 per 10 minutes), ``"10/d"``."""
        match = _RATE_PATTERN.match(value)
        if match is None:
            raise ValueError(f"Invalid rate {value!r}; expected e.g. '10/m' or '60/10m'.")
        count = int(match["count"] or 1)
        return cls(int(match["limit"]), count * _UNIT_SECONDS[match["unit"]])