# src/loaders/codal/codal_loader.py

from config.constants import CODAL_DOCUMENT_TYPES

from src.loaders.codal.api_client import CodalAPIClient
from src.loaders.codal.announcement_processor import AnnouncementProcessor
from src.loaders.codal.document_downloader import DocumentDownloader
from src.loaders.codal.storage import CodalStorage
from config.logging_config import get_logger

logger = get_logger("codal")

class CodalLoader:

    def __init__(self):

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

        if document_types is None:
            document_types = list(
                CODAL_DOCUMENT_TYPES.keys()
            )

        results = {}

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

                    files = self.downloader.download_announcement(
                        announcement=announcement,
                        storage=self.storage,
                        symbol=symbol,
                        document_type=document_type
                    )

                    downloaded_count += len(files)

                except Exception as error:

                    failed_count += 1
                    
                    logger.exception(
                        "Announcement processing failed. "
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

        return results

    def close(self):

        self.api_client.close()
        self.downloader.close()

    def __enter__(self):

        return self

    def __exit__(self, exc_type, exc_val, exc_tb):

        self.close()