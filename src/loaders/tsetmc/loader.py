"""Orchestration for TSETMC data ingestion."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from config.paths import DEFAULT_PATHS, Paths
from src.loaders.base_loader import BaseLoader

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


class TsetmcLoader(BaseLoader[None, TsetmcLoadResult]):
    """Download and persist TSETMC all-symbol snapshots."""

    def __init__(
        self,
        *,
        client: TsetmcClient | None = None,
        paths: Paths = DEFAULT_PATHS,
    ) -> None:
        self.client = client or TsetmcClient(
            TsetmcClientConfig.from_env()
        )

        self.storage = TsetmcSnapshotStorage(
            raw_data_dir=paths.raw_data_dir
        )

    def load(
        self,
        source: None = None,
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