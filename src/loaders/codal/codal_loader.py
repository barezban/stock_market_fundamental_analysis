# src/loaders/codal/codal_loader.py

from config.constants import CODAL_DOCUMENT_TYPES

from src.loaders.codal.api_client import CodalAPIClient
from src.loaders.codal.announcement_processor import AnnouncementProcessor
from src.loaders.codal.document_downloader import DocumentDownloader
from src.loaders.codal.storage import CodalStorage
from src.loaders.operation_stats import IngestionStats
from config.logging_config import get_logger

logger = get_logger("codal")

class CodalLoader:

    def __init__(self):

        self.stats = IngestionStats(
            source="CODAL",
            logger=logger,
        )

        self.api_client = CodalAPIClient()

        self.processor = AnnouncementProcessor(
            self.api_client
        )

        self.downloader = DocumentDownloader()

        self.storage = CodalStorage()

    def download(
        self,
        symbol,
        document_types=None,
        date_start=None,
        date_end=None,
        date_field="date_send"
    ):

        self.stats.start(
            symbol=symbol,
            document_types=document_types,
            date_start=date_start,
            date_end=date_end,
        )

        if document_types is None:
            document_types = list(
                CODAL_DOCUMENT_TYPES.keys()
            )

        results = {}

        try: 

            for document_type in document_types:

                if document_type not in CODAL_DOCUMENT_TYPES:

                    raise ValueError(
                        f"Unknown document type: {document_type}"
                    )

                config = CODAL_DOCUMENT_TYPES[
                    document_type
                ]

                print(
                    f"\nDownloading {document_type}: {symbol}"
                )

                announcements = self.processor.fetch_all(
                    symbol=symbol,
                    document_title=config["title"],
                    date_start=date_start,
                    date_end=date_end,
                    date_field=date_field
                )

                downloaded_count = 0
                failed_count = 0

                for announcement in announcements:

                    try:

                        self.storage.save_metadata(
                            symbol=symbol,
                            document_type=document_type,
                            announcement=announcement
                        )

                    except (OSError, ValueError):

                        self.stats.storage_errors += 1
                        failed_count += 1

                        logger.exception(
                            "Failed to save announcement metadata. "
                            "Symbol: %s | Document type: %s | Tracing number: %s",
                            symbol,
                            document_type,
                            announcement.get("tracing_no"),
                        )

                        continue

                    try:

                        previous_errors = (
                            self.stats.download_errors
                            + self.stats.storage_errors
                        )

                        files = self.downloader.download_announcement(
                            announcement=announcement,
                            storage=self.storage,
                            symbol=symbol,
                            document_type=document_type
                        )

                        downloaded_count += len([
                            path for path in files.values()
                            if path is not None
                        ])

                    except Exception:

                        failed_count += 1

                        current_errors = (
                            self.stats.download_errors
                            + self.stats.storage_errors
                        )

                        if current_errors == previous_errors:
                            self.stats.processing_errors += 1

                        logger.exception(
                            "Unexpected announcement processing failure. "
                            "Symbol: %s | Document type: %s | Tracing number: %s",
                            symbol,
                            document_type,
                            announcement.get("tracing_no")
                        )

                results[document_type] = {
                    "announcement_count": len(announcements),
                    "downloaded_files": downloaded_count,
                    "failed_announcements": failed_count
                }

                print(
                    f"Announcements: {len(announcements)} | "
                    f"Downloaded files: {downloaded_count} | "
                    f"Failed: {failed_count}"
                )

        finally:

            status = (
                "SUCCESS"
                if self.stats.api_errors == 0
                and self.stats.download_errors == 0
                and self.stats.processing_errors == 0
                and self.stats.storage_errors == 0
                else "COMPLETED_WITH_ERRORS"
            )

            self.stats.finish(
                status=status,
                symbol=symbol,
                results=results,
            )

        return results

    def close(self):

        self.api_client.close()
        self.downloader.close()

    def __enter__(self):

        return self

    def __exit__(self, exc_type, exc_val, exc_tb):

        self.close()