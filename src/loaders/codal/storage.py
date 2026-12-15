# src/loaders/codal/storage.py

import json
import re

from pathlib import Path

from config.paths import CODAL_RAW_DIR


def safe_filename(value):

    value = str(value or "unknown")

    value = re.sub(
        r'[\\/*?:"<>|]',
        "_",
        value
    )

    value = re.sub(r"\s+", "_", value)

    return value.strip("._")


class CodalStorage:

    def __init__(self, root_dir=CODAL_RAW_DIR):

        self.root_dir = Path(root_dir)

    def get_announcement_dir(
        self,
        symbol,
        document_type,
        announcement
    ):

        tracing_no = safe_filename(
            announcement.get("tracing_no")
        )

        date = (
            announcement.get("date_send")
            or announcement.get("date_publish")
            or announcement.get("date_title")
            or "unknown-date"
        )

        year = date[:4] if len(date) >= 4 else "unknown"

        directory = (
            self.root_dir
            / safe_filename(symbol)
            / document_type
            / year
        )

        directory.mkdir(
            parents=True,
            exist_ok=True
        )

        return directory, tracing_no

    def save_metadata(
        self,
        symbol,
        document_type,
        announcement
    ):

        directory, tracing_no = (
            self.get_announcement_dir(
                symbol,
                document_type,
                announcement
            )
        )

        if tracing_no == "unknown":
            raise ValueError(
                "Announcement tracing_no is missing."
            )

        metadata_path = (
            directory
            / f"{tracing_no}.json"
        )

        metadata = {
            "symbol": symbol,
            "document_type": document_type,
            "announcement": announcement
        }

        metadata_path.write_text(
            json.dumps(
                metadata,
                ensure_ascii=False,
                indent=4
            ),
            encoding="utf-8"
        )

        return metadata_path

    def get_file_path(
        self,
        symbol,
        document_type,
        announcement,
        extension
    ):

        directory, tracing_no = (
            self.get_announcement_dir(
                symbol,
                document_type,
                announcement
            )
        )

        if tracing_no == "unknown":
            raise ValueError(
                "Announcement tracing_no is missing."
            )

        extension = extension.lstrip(".")

        return (
            directory
            / f"{tracing_no}.{extension}"
        )