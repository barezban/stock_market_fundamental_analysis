# src/loaders/codal/document_downloader.py

import requests
import time

from urllib.parse import urlparse
from pathlib import Path

from config.settings import (
    DOWNLOAD_CONNECT_TIMEOUT,
    DOWNLOAD_READ_TIMEOUT,
    MAX_RETRIES,
    RETRY_BACKOFF
)


class DocumentDownloader:

    DOWNLOAD_FIELDS = {
        "link_pdf": "pdf",
        "link_excel": "xlsx"
    }

    def __init__(self):

        self.session = requests.Session()

        self.session.headers.update({
            "User-Agent": "iran_stock_ai/1.0"
        })

    def download(
        self,
        url,
        output_path
    ):

        if not url:
            return None

        output_path = Path(output_path)

        if output_path.exists() and output_path.stat().st_size > 0:
            return output_path

        for attempt in range(MAX_RETRIES):

            temp_path = output_path.with_name(
                output_path.name + ".part"
            )

            try:

                with self.session.get(
                    url,
                    stream=True,
                    timeout=(
                        DOWNLOAD_CONNECT_TIMEOUT,
                        DOWNLOAD_READ_TIMEOUT
                    )
                ) as response:

                    response.raise_for_status()

                    total_size = 0

                    with open(temp_path, "wb") as file:

                        for chunk in response.iter_content(
                            chunk_size=1024 * 64
                        ):

                            if chunk:

                                file.write(chunk)
                                total_size += len(chunk)

                if total_size == 0:
                    raise ValueError(
                        "Downloaded file is empty."
                    )

                temp_path.replace(output_path)

                return output_path

            except (
                requests.RequestException,
                OSError,
                ValueError
            ):

                if temp_path.exists():
                    temp_path.unlink()

                if attempt == MAX_RETRIES - 1:
                    raise

                time.sleep(
                    RETRY_BACKOFF * (attempt + 1)
                )

    def download_announcement(
        self,
        announcement,
        storage,
        symbol,
        document_type
    ):

        downloaded_files = {}

        for field, extension in self.DOWNLOAD_FIELDS.items():

            url = announcement.get(field)

            if not url:
                continue

            output_path = storage.get_file_path(
                symbol=symbol,
                document_type=document_type,
                announcement=announcement,
                extension=extension
            )

            downloaded_files[field] = self.download(
                url=url,
                output_path=output_path
            )

        return downloaded_files

    def close(self):

        self.session.close()

    def __enter__(self):

        return self

    def __exit__(self, exc_type, exc_val, exc_tb):

        self.close()