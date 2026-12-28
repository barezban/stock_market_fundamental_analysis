
"""Orchestration for TSETMC data ingestion."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from config.paths import RAW_DATA_DIR

from .client import TsetmcClient, TsetmcClientConfig, ProgressCallback
from .models import TsetmcSnapshot
from .storage import TsetmcSnapshotStorage

from config.logging_config import get_logger
from src.loaders.operation_stats import IngestionStats

logger = get_logger("tsetmc")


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

        self.stats = IngestionStats(
            source="TSETMC",
            logger=logger,
        )
        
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
        progress_callback: ProgressCallback | None = None,
    ) -> TsetmcLoadResult:
        """Fetch and persist TSETMC all-symbol snapshots."""

        self.stats.start(symbol_type=symbol_type)

        status = "FAILED"

        try:
            self.stats.api_requests_attempted += 1

            try:
                snapshot = self.client.fetch_all_symbols(
                    symbol_type=symbol_type,
                    progress_callback=progress_callback,
                )

                self.stats.api_requests_successful += 1

            except Exception:
                self.stats.api_requests_failed += 1
                self.stats.api_errors += 1
                raise

            self.stats.records_received = snapshot.record_count

            if progress_callback is not None:
                progress_callback(
                    "storage_started",
                    {
                        "record_count": snapshot.record_count,
                    },
                )

            try:
                snapshot_path = self.storage.save(snapshot)

            except Exception as exc:
                self.stats.storage_errors += 1

                if progress_callback is not None:
                    progress_callback(
                        "storage_failed",
                        {
                            "error_type": type(exc).__name__,
                        },
                    )

                logger.exception(
                    "Failed to save TSETMC snapshot."
                )
                
                raise

            if progress_callback is not None:
                progress_callback(
                    "storage_completed",
                    {
                        "snapshot_path": str(snapshot_path),
                    },
                )

            status = "SUCCESS"

            return TsetmcLoadResult(
                snapshot=snapshot,
                snapshot_path=snapshot_path,
            )

        finally:
            self.stats.finish(
                status=status,
                symbol_type=symbol_type,
            )
