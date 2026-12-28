# src/loaders/codal/codal_loader.py


from config.constants import CODAL_DOCUMENT_TYPES
from config.logging_config import get_logger

from src.loaders.codal.api_client import CodalAPIClient
from src.loaders.codal.announcement_processor import AnnouncementProcessor
from src.loaders.codal.document_downloader import DocumentDownloader
from src.loaders.codal.storage import CodalStorage
from src.loaders.operation_stats import IngestionStats
from src.loaders.progress_reporter import ProgressReporter


logger = get_logger("codal")


class CodalLoader:

    def __init__(self):

        # One shared statistics instance for the entire operation.
        self.stats = IngestionStats(
            source="CODAL",
            logger=logger,
        )

        self.progress_reporter = ProgressReporter()

        self.api_client = CodalAPIClient(
            stats=self.stats,
            progress_reporter=self.progress_reporter,
        )

        self.processor = AnnouncementProcessor(
            self.api_client
        )

        self.downloader = DocumentDownloader(
            stats=self.stats,
            progress_reporter=self.progress_reporter,
        )

        self.storage = CodalStorage()

    def download(
        self,
        symbol,
        document_types=None,
        date_start=None,
        date_end=None,
        date_field="date_send",
    ):

        if document_types is None:
            document_types = list(
                CODAL_DOCUMENT_TYPES.keys()
            )

        results = {}
        total_failed_announcements = 0

        status = "FAILED"

        self.stats.start(
            symbol=symbol,
            document_types=document_types,
            date_start=date_start,
            date_end=date_end,
            date_field=date_field,
        )

        self.progress_reporter.start(
            symbol=symbol,
            document_types=document_types,
            stats=self.stats,
        )

        try:

            for document_type in document_types:

                if document_type not in CODAL_DOCUMENT_TYPES:
                    raise ValueError(
                        f"Unknown document type: {document_type}"
                    )

                self.progress_reporter.start_document_type(
                    document_type
                )

                try:
                    
                    config = CODAL_DOCUMENT_TYPES[document_type]

                    announcements = self.processor.fetch_all(
                        symbol=symbol,
                        document_title=config["title"],
                        date_start=date_start,
                        date_end=date_end,
                        date_field=date_field,
                    )

                    total_files = 0

                    for announcement in announcements:
                        if announcement.get("link_pdf") != None:
                            total_files += 1
                        if announcement.get("link_excel") != None:
                            total_files += 1

                    self.progress_reporter.set_total_files(total_files)

                    failed_count = 0

                    # Count only files downloaded during this document type.
                    downloaded_before = self.stats.files_downloaded

                    for announcement in announcements:

                        try:

                            self.storage.save_metadata(
                                symbol=symbol,
                                document_type=document_type,
                                announcement=announcement,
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

                        # Snapshot error counters to distinguish
                        # already-classified errors from processing errors.
                        errors_before = (
                            self.stats.download_errors,
                            self.stats.storage_errors,
                        )

                        try:

                            self.downloader.download_announcement(
                                announcement=announcement,
                                storage=self.storage,
                                symbol=symbol,
                                document_type=document_type,
                            )

                        except Exception:

                            failed_count += 1

                            errors_after = (
                                self.stats.download_errors,
                                self.stats.storage_errors,
                            )

                            if errors_after == errors_before:
                                self.stats.processing_errors += 1

                            logger.exception(
                                "Announcement processing failed. "
                                "Symbol: %s | Document type: %s | Tracing number: %s",
                                symbol,
                                document_type,
                                announcement.get("tracing_no"),
                            )

                    downloaded_count = (
                        self.stats.files_downloaded - downloaded_before
                    )

                    total_failed_announcements += failed_count

                    results[document_type] = {
                        "announcement_count": len(announcements),
                        "downloaded_files": downloaded_count,
                        "failed_announcements": failed_count,
                    }

                    # print("")

                finally:

                    self.progress_reporter.finish_document_type()

            has_errors = (
                self.stats.api_errors > 0
                or self.stats.download_errors > 0
                or self.stats.processing_errors > 0
                or self.stats.storage_errors > 0
                or total_failed_announcements > 0
            )

            status = (
                "COMPLETED_WITH_ERRORS"
                if has_errors
                else "SUCCESS"
            )

            return results

        finally:

            self.progress_reporter.finish()

            self.stats.finish(
                status=status,
                symbol=symbol,
                results=results,
            )

    def close(self):

        self.api_client.close()
        self.downloader.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
