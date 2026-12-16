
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


    def _reset_counters(self) -> None:
        """Reset counters before a new ingestion operation."""

        self.api_requests_successful = 0
        self.api_requests_failed = 0
        self.api_requests_attempted = 0

        self.announcements_received = 0
        self.records_received = 0

        self.files_downloaded = 0
        self.file_download_attempts = 0
        self.file_download_failures = 0

        self.api_errors = 0
        self.download_errors = 0
        self.processing_errors = 0
        self.storage_errors = 0


    def start(self, **context) -> None:
        """Start a new ingestion operation."""

        self._reset_counters()

        self.started_at = datetime.now(UTC)
        self._start_counter = perf_counter()

        self.logger.info(
            "Ingestion started. Source: %s | Started at: %s | Context: %s",
            self.source,
            self.started_at.isoformat(),
            context,
        )


    def finish(self, status: str, **context) -> dict:
        """Finish ingestion and return an operation summary."""

        finished_at = datetime.now(UTC)

        duration = (
            perf_counter() - self._start_counter
            if self._start_counter is not None
            else 0.0
        )

        summary = {
            "source": self.source,
            "status": status,
            "started_at": (
                self.started_at.isoformat()
                if self.started_at is not None
                else None
            ),
            "finished_at": finished_at.isoformat(),
            "duration_seconds": round(duration, 3),

            "api_requests_attempted": self.api_requests_attempted,
            "api_requests_successful": self.api_requests_successful,
            "api_requests_failed": self.api_requests_failed,

            "announcements_received": self.announcements_received,
            "records_received": self.records_received,

            "files_downloaded": self.files_downloaded,
            "file_download_attempts": self.file_download_attempts,
            "file_download_failures": self.file_download_failures,

            "api_errors": self.api_errors,
            "download_errors": self.download_errors,
            "processing_errors": self.processing_errors,
            "storage_errors": self.storage_errors,

            "context": context,
        }

        self.logger.info(
            "Ingestion finished. Summary: %s",
            summary,
        )

        return summary
