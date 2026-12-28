# src/loaders/codal/announcement_processor.py

import re
import unicodedata

from datetime import datetime

from config.constants import VALID_DATE_FIELDS
from config.constants import VERSION_SUFFIXES

class AnnouncementProcessor:

    def __init__(self, api_client):

        self.api_client = api_client

    @staticmethod
    def normalize_persian_text(text: str) -> str:
        """
        Normalize Persian text for reliable string comparison.
        """

        if not text:
            return ""
        
        replacements = {
            "ي": "ی",
            "ك": "ک",
            "ۀ": "ه",
            "ة": "ه",
            "\u200c": " ",  # نیم‌فاصله
            "\u200f": "",
            "\u200e": "",
        }

        text = unicodedata.normalize("NFC", text)

        for old, new in replacements.items():
            text = text.replace(old, new)

        # حذف فاصله‌های اضافی
        text = re.sub(r"\s+", " ", text)

        return text.strip()

    @staticmethod
    def get_base_announcement_title(title):

        title = AnnouncementProcessor.normalize_persian_text(title)

        pattern = re.compile(
            r"\s*\(\s*(?:"
            + "|".join(
                re.escape(suffix)
                for suffix in VERSION_SUFFIXES
            )
            + r")\s*\)\s*$"
        )

        # Remove version suffixes repeatedly.
        while True:

            updated_title = pattern.sub("", title)

            if updated_title == title:
                break

            title = updated_title.strip()

        return title

    @staticmethod
    def get_announcement_datetime(announcement):

        date = (
            announcement.get("date_publish")
            or announcement.get("date_send")
        )

        time = (
            announcement.get("time_publish")
            or announcement.get("time_send")
            or "00:00:00"
        )

        if not date:
            return None

        try:

            return datetime.strptime(
                f"{date} {time}",
                "%Y-%m-%d %H:%M:%S"
            )

        except ValueError:

            return None

    @staticmethod
    def get_version_sort_key(announcement):

        published_at = AnnouncementProcessor.get_announcement_datetime(
            announcement
        )

        if published_at is None:
            published_at = datetime.min

        tracing_no = announcement.get(
            "tracing_no",
            ""
        )

        try:
            tracing_no = int(tracing_no)
        except (ValueError, TypeError):
            tracing_no = 0

        return published_at, tracing_no

    @staticmethod
    def filter_latest_announcements(announcements):

        grouped = {}

        for announcement in announcements:

            symbol = AnnouncementProcessor.normalize_persian_text(
                announcement.get("l18", "")
            )

            title = announcement.get("title", "")

            base_title = AnnouncementProcessor.get_base_announcement_title(
                title
            )

            # Announcements without a title cannot
            # reliably be grouped with other records.
            if not base_title:

                key = (
                    symbol,
                    "__unknown__",
                    announcement.get("tracing_no")
                )

            else:

                key = (
                    symbol,
                    base_title
                )

            if key not in grouped:

                grouped[key] = announcement

            else:

                current = grouped[key]

                if (
                    AnnouncementProcessor.get_version_sort_key(announcement)
                    >
                    AnnouncementProcessor.get_version_sort_key(current)
                ):

                    grouped[key] = announcement

        return list(grouped.values())

    @staticmethod
    def extract_company_name(title: str) -> str | None:
        """
        Extract company name appearing after the word 'شرکت'
        in an announcement title.
        """

        if not title or "شرکت" not in title:
            return None

        pattern = r"شرکت\s+(.+?)(?=\s*[\)،,؛:]|\s+-\s+|$)"

        match = re.search(pattern, title)

        if not match:
            return None

        company_name = match.group(1).strip()

        return AnnouncementProcessor.normalize_persian_text(company_name)

    def fetch_all(
        self,
        symbol,
        document_title,
        date_start=None,
        date_end=None,
        date_field="date_send"
    ):

        if date_field not in VALID_DATE_FIELDS:

            raise ValueError(
                f"Invalid date_field: {date_field}"
            )

        announcements = []

        page = 1
        total_pages = None

        while True:

            result = self.api_client.get_announcements(
                symbol=symbol,
                title=document_title,
                date_start=date_start,
                date_end=date_end,
                date_field=date_field,
                page=page
            )

            data = result.get("data") or []

            if not isinstance(data, list):
                raise ValueError(
                    "API data field must be a list."
                )

            if self.api_client.stats:
                self.api_client.stats.announcements_received += len(data)

            if self.api_client.progress_reporter:
                self.api_client.progress_reporter.refresh()

            if total_pages is None:
                total_pages = int(
                    result.get("count_page") or 1
                )

            announcements.extend(data)

            if page >= total_pages:
                break

            page += 1

        # Step 1: Remove duplicate announcements by tracing number.
        unique_announcements = {}
        announcements_without_id = []

        for item in announcements:

            tracing_no = item.get("tracing_no")

            if tracing_no:
                unique_announcements[tracing_no] = item
            else:
                announcements_without_id.append(item)

        announcements = (
            list(unique_announcements.values()) 
            + announcements_without_id
        )
        
        # Step2: Excluding the sibdiniaries from tha main company
        filtered_announcements = []
        for announcement in announcements:
            if "شرکت" not in announcement.get("title", ""):
                filtered_announcements.append(announcement)

        announcements = filtered_announcements
        
        # Step 3: Keep only the latest version.
        announcements = AnnouncementProcessor.filter_latest_announcements(
            announcements
        )
        
        return announcements


