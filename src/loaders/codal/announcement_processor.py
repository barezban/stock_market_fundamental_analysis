# src/loaders/codal/announcement_processor.py

import re
from config.constants import VALID_DATE_FIELDS


class AnnouncementProcessor:

    def __init__(self, api_client):

        self.api_client = api_client

    def normalize_persian_text(self, text: str) -> str:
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
        }

        for old, new in replacements.items():
            text = text.replace(old, new)

        # حذف فاصله‌های اضافی
        text = re.sub(r"\s+", " ", text)

        return text.strip()

    def extract_company_name(self, title: str) -> str | None:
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

        return self.normalize_persian_text(company_name)

    def is_parent_company_announcement(
        self,
        announcement: dict,
        parent_company_name: str,
    ) -> bool:
        """
        Keep announcements that belong to the parent company.

        If the title contains 'شرکت', extract the company name
        and compare it with the parent company name.
        """

        title = announcement.get("title", "")

        # اگر عنوان فاقد کلمه شرکت باشد، اطلاعیه پذیرفته می‌شود.
        if "شرکت" not in title:
            return True

        extracted_name = self.extract_company_name(title)

        # در صورت عدم امکان استخراج نام، اطلاعیه پذیرفته نمی‌شود.
        if not extracted_name:
            return False

        normalized_parent_name = self.normalize_persian_text(
            parent_company_name
        )

        return extracted_name == normalized_parent_name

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

            if total_pages is None:

                total_pages = int(
                    result.get("count_page") or 1
                )

            announcements.extend(data)

            if page >= total_pages:
                break

            page += 1

        # Remove duplicate announcements by tracing number.
        unique_announcements = {}
        announcements_without_id = []

        for item in announcements:

            tracing_no = item.get("tracing_no")

            if tracing_no:
                unique_announcements[tracing_no] = item
            else:
                announcements_without_id.append(item)

        uni_announcements = list(unique_announcements.values()) + announcements_without_id
        
        # Excluding the sibdiniaries from tha main company
        filtered_announcements = []

        for announcement in uni_announcements:

            parent_company = announcement.get("l30")

            if self.is_parent_company_announcement(
                announcement=announcement,
                parent_company_name="",
            ):
                filtered_announcements.append(announcement)
        
        return filtered_announcements


