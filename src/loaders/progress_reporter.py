
"""Console progress reporting for data ingestion operations."""

import sys


class ProgressReporter:
    """Display live progress of data ingestion operations."""

    def __init__(self, stream=None):
        self.stream = stream or sys.stdout
        self.stats = None
        self.symbol = None
        self.document_type = None
        self.stage_index = 0
        self.stage_count = 0
        self._last_line_length = 0
        self._baselines = {}
        self.total_files = 0

    def start(self, symbol, document_types, stats):
        """Start reporting a new ingestion operation."""

        self.stats = stats
        self.symbol = symbol
        self.stage_count = len(document_types)
        self.stage_index = 0

        self.stream.write(
            f"\nCODAL DATA INGESTION | Symbol: {symbol}\n"
        )
        self.stream.flush()

    def start_document_type(self, document_type):
        """Start reporting a document type."""

        self._clear_line()

        self.stage_index += 1
        self.document_type = document_type

        self._baselines = {
            "api_success": self.stats.api_requests_successful,
            "api_failed": self.stats.api_requests_failed,
            "announcements": self.stats.announcements_received,
            "downloads": self.stats.files_downloaded,
            "download_attempts": self.stats.file_download_attempts,
            "download_failures": self.stats.file_download_failures,
        }

        self.stream.write(
            f"\n[{self.stage_index}/{self.stage_count}] "
            f"{document_type}\n"
        )
        self.stream.flush()

        self.refresh()

    def refresh(self):
        """Refresh the current progress line."""

        if self.stats is None or self.document_type is None:
            return

        api_success = (
            self.stats.api_requests_successful
            - self._baselines["api_success"]
        )

        api_failed = (
            self.stats.api_requests_failed
            - self._baselines["api_failed"]
        )

        announcements = (
            self.stats.announcements_received
            - self._baselines["announcements"]
        )

        downloads = (
            self.stats.files_downloaded
            - self._baselines["downloads"]
        )

        attempts = (
            self.stats.file_download_attempts
            - self._baselines["download_attempts"]
        )

        failures = (
            self.stats.file_download_failures
            - self._baselines["download_failures"]
        )

        line = (
            f"  API Requests: {api_success} successful | "
            f"{api_failed} failed"
            f"  ||  Announcements: {announcements}"
            f"  ||  Downloads: {downloads}/{self.total_files}"
            f"  ||  Attempts: {attempts}"
            f"  ||  Failed Downloads: {failures}"
        )

        self._write_line(line)

    def finish_document_type(self):
        """Finish reporting the current document type."""

        self.refresh()
        self._clear_line(newline=True)
        self.document_type = None

    def finish(self):
        """Finish the complete ingestion operation."""

        self._clear_line()

        self.stream.write(
            "\nCODAL ingestion progress completed.\n"
        )
        self.stream.flush()

    def _write_line(self, text):
        """Overwrite the previous progress line."""

        padding = max(
            0,
            self._last_line_length - len(text)
        )

        self.stream.write(
            "\r" + text + (" " * padding)
        )
        self.stream.flush()

        self._last_line_length = len(text)

    def _clear_line(self, newline=False):
        """Clear the current progress line."""

        if self._last_line_length:
            self.stream.write(
                "\r" + (" " * self._last_line_length) + "\r"
            )

            if newline:
                self.stream.write("\n")

            self.stream.flush()
            self._last_line_length = 0

    def set_total_files(self, total: int) -> None:
        self.total_files = total
        self.refresh()
