
"""Shared ingestion operation statistics."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from time import perf_counter
import logging


@dataclass
class IngestionStats:
    source: str
    logger: logging.Logger

    started_at: datetime | None = field(default=None, init=False)
    _start_counter: float | None = field(default=None, init=False)

    api_requests_successful: int = 0
    api_requests_failed: int = 0
    announcements_received: int = 0
    records_received: int = 0

    files_downloaded: int = 0
    file_download_attempts: int = 0
    file_download_failures: int = 0

    api_errors: int = 0
    download_errors: int = 0
    processing_errors: int = 0
    storage_errors: int = 0
    api_requests_attempted: int = 0

    def start(self, **context) -> None:
        self.started_at = datetime.now(UTC)
        self._start_counter = perf_counter()

        self.logger.info(
            "Ingestion started. Source: %s | Started at: %s | Context: %s",
            self.source,
            self.started_at.isoformat(),
            context,
        )

    def finish(self, status: str, **context) -> None:
        finished_at = datetime.now(UTC)

        duration = (
            perf_counter() - self._start_counter
            if self._start_counter is not None
            else 0.0
        )

        self.logger.info(
            "Ingestion finished. "
            "Source: %s | Status: %s | "
            "Started at: %s | Finished at: %s | "
            "Duration: %.3f seconds | "
            "API attempted: %s | API successful: %s | API failed: %s | "
            "Announcements: %s | Records: %s | "
            "Files downloaded: %s | Download attempts: %s | "
            "Download failures: %s | "
            "API errors: %s | Download errors: %s | "
            "Processing errors: %s | Storage errors: %s | "
            "Context: %s",
            self.source,
            status,
            self.started_at.isoformat() if self.started_at else None,
            finished_at.isoformat(),
            duration,
            self.api_requests_attempted,
            self.api_requests_successful,
            self.api_requests_failed,
            self.announcements_received,
            self.records_received,
            self.files_downloaded,
            self.file_download_attempts,
            self.file_download_failures,
            self.api_errors,
            self.download_errors,
            self.processing_errors,
            self.storage_errors,
            context,
        )
