"""Data contracts for TSETMC all-symbol snapshots."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any


@dataclass(frozen=True, slots=True)
class TsetmcSnapshot:
    """One immutable API response captured at a specific UTC time."""

    fetched_at: datetime
    endpoint: str
    request_params: dict[str, str | int]
    records: tuple[dict[str, Any], ...]

    def __post_init__(self) -> None:
        if self.fetched_at.tzinfo is None:
            raise ValueError("fetched_at must be timezone-aware.")

        if not self.endpoint.strip():
            raise ValueError("endpoint cannot be empty.")

        if not isinstance(self.records, tuple):
            raise TypeError("records must be a tuple.")

        if any(not isinstance(record, dict) for record in self.records):
            raise TypeError("Every TSETMC record must be a dictionary.")

    @property
    def record_count(self) -> int:
        return len(self.records)

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serializable representation."""
        return {
            "schema_version": "1.0",
            "source": "brsapi_tsetmc_all_symbols",
            "fetched_at": self.fetched_at.isoformat(),
            "endpoint": self.endpoint,
            "request_params": self.request_params,
            "record_count": self.record_count,
            "data": list(self.records),
        }