
"""Orchestration for TSETMC data ingestion."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from config.paths import RAW_DATA_DIR

from .client import TsetmcClient, TsetmcClientConfig
from .models import TsetmcSnapshot
from .storage import TsetmcSnapshotStorage


@dataclass(frozen=True, slots=True)
class TsetmcLoadResult:
    """Result of one successful TSETMC ingestion run."""

    snapshot: TsetmcSnapshot
    snapshot_path: Path

    @property
    def record_count(self) -> int:
        return self.snapshot.record_count


class TsetmcLoader:
    """Download and persist TSETMC all-symbol snapshots."""

    def __init__(
        self,
        *,
        client: TsetmcClient | None = None,
        raw_data_dir: Path | None = None,
    ) -> None:
        self.client = client or TsetmcClient(
            TsetmcClientConfig.from_env()
        )

        self.storage = TsetmcSnapshotStorage(
            raw_data_dir=(
                Path(raw_data_dir)
                if raw_data_dir is not None
                else RAW_DATA_DIR
            )
        )

    def load(
        self,
        *,
        symbol_type: str | int | None = None,
    ) -> TsetmcLoadResult:
        """Fetch all symbols and persist the raw API response."""

        snapshot = self.client.fetch_all_symbols(
            symbol_type=symbol_type
        )

        snapshot_path = self.storage.save(snapshot)

        return TsetmcLoadResult(
            snapshot=snapshot,
            snapshot_path=snapshot_path,
        )
