# src/loaders/codal/api_client.py

import requests
import time

from config.logging_config import get_logger

from config.settings import (
    BRSAPI_KEY,
    CODAL_API_BASE_URL,
    API_CONNECT_TIMEOUT,
    API_READ_TIMEOUT,
    MAX_RETRIES,
    RETRY_BACKOFF,
    REQUEST_HEADERS,
)

logger = get_logger("codal")


class CodalAPIClient:

    def __init__(self, stats=None):

        self.session = requests.Session()
        self.session.headers.update(REQUEST_HEADERS)

        self.stats = stats

    def get_announcements(
        self,
        symbol=None,
        company=None,
        title=None,
        date_start=None,
        date_end=None,
        date_field="date_send",
        page=1,
    ):

        params = {
            "key": BRSAPI_KEY,
            "l18": symbol or "",
            "l30": company or "",
            "title": title or "",
            "date_start": date_start or "",
            "date_end": date_end or "",
            "date_field": date_field,
            "page": str(page),
        }

        params = {
            key: value
            for key, value in params.items()
            if value != ""
        }

        for attempt in range(MAX_RETRIES):

            try:

                if self.stats:
                    self.stats.api_requests_attempted += 1

                response = self.session.get(
                    CODAL_API_BASE_URL,
                    params=params,
                    timeout=(
                        API_CONNECT_TIMEOUT,
                        API_READ_TIMEOUT,
                    ),
                )

                response.raise_for_status()

                result = response.json()

                if not isinstance(result, dict):
                    raise ValueError(
                        "Invalid API response structure."
                    )

                if not result.get("successful", False):
                    raise RuntimeError(
                        result.get(
                            "message_error",
                            "Unknown API error",
                        )
                    )

                if self.stats:
                    self.stats.api_requests_successful += 1

                return result

            except (
                requests.Timeout,
                requests.ConnectionError,
            ):

                self._record_api_failure()

                if attempt == MAX_RETRIES - 1:
                    logger.exception(
                        "Codal connection failed after retries. "
                        "Symbol: %s | Page: %s",
                        symbol,
                        page,
                    )
                    raise

            except requests.HTTPError as error:

                self._record_api_failure()

                status_code = (
                    error.response.status_code
                    if error.response is not None
                    else None
                )

                retryable = status_code in (
                    429, 500, 502, 503, 504
                )

                if not retryable or attempt == MAX_RETRIES - 1:
                    logger.exception(
                        "Codal HTTP request failed. "
                        "Symbol: %s | Page: %s | HTTP: %s",
                        symbol,
                        page,
                        status_code,
                    )
                    raise

            except (ValueError, RuntimeError):

                self._record_api_failure()

                logger.exception(
                    "Codal API response validation failed. "
                    "Symbol: %s | Page: %s",
                    symbol,
                    page,
                )
                raise

            if attempt < MAX_RETRIES - 1:

                logger.warning(
                    "Retrying Codal request. "
                    "Symbol: %s | Page: %s | Attempt: %s/%s",
                    symbol,
                    page,
                    attempt + 1,
                    MAX_RETRIES,
                )

                time.sleep(
                    RETRY_BACKOFF * (attempt + 1)
                )

    def _record_api_failure(self):

        if self.stats:
            self.stats.api_requests_failed += 1
            self.stats.api_errors += 1

    def close(self):
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


    def __init__(self, stats=None):

        self.session = requests.Session()

        self.session.headers.update(
            REQUEST_HEADERS
        )

        self.stats = stats


    def get_announcements(
        self,
        symbol=None,
        company=None,
        title=None,
        date_start=None,
        date_end=None,
        date_field="date_send",
        page=1
    ):

        params = {
            "key": BRSAPI_KEY,
            "l18": symbol or "",
            "l30": company or "",
            "title": title or "",
            "date_start": date_start or "",
            "date_end": date_end or "",
            "date_field": date_field,
            "page": str(page)
        }

        params = {
            key: value
            for key, value in params.items()
            if value != ""
        }

        for attempt in range(MAX_RETRIES):

            try:

                if self.stats:
                    self.stats.api_requests_attempted += 1

                response = self.session.get(
                    CODAL_API_BASE_URL,
                    params=params,
                    timeout=(
                        API_CONNECT_TIMEOUT,
                        API_READ_TIMEOUT
                    )
                )

                response.raise_for_status()

                try:
                    result = response.json()

                except ValueError:
                    raise

                if not isinstance(result, dict):
                    raise ValueError(
                        "Invalid API response structure."
                    )

                if not result.get("successful", False):

                    raise RuntimeError(
                        result.get(
                            "message_error",
                            "Unknown API error"
                        )
                    )

                return result

            except (
                requests.Timeout,
                requests.ConnectionError
            ):

                if attempt == MAX_RETRIES - 1:

                    logger.exception(
                        "Codal connection failed after retries. "
                        "Symbol: %s | Page: %s",
                        symbol,
                        page
                    )

                    if self.stats:
                        self.stats.api_requests_failed += 1
                        self.stats.api_errors += 1

                    raise

            except requests.HTTPError as error:

                status_code = (
                    error.response.status_code
                    if error.response is not None
                    else None
                )

                if status_code not in (
                    429, 500, 502, 503, 504
                ):

                    logger.exception(
                        "Codal HTTP request failed. "
                        "Symbol: %s | Page: %s | HTTP: %s",
                        symbol,
                        page,
                        status_code
                    )

                    if self.stats:
                        self.stats.api_requests_failed += 1
                        self.stats.api_errors += 1

                    raise

                if attempt == MAX_RETRIES - 1:

                    logger.exception(
                        "Codal HTTP request failed after retries. "
                        "Symbol: %s | Page: %s | HTTP: %s",
                        symbol,
                        page,
                        status_code
                    )

                    if self.stats:
                        self.stats.api_requests_failed += 1
                        self.stats.api_errors += 1

                    raise

            except (ValueError, RuntimeError):

                logger.exception(
                    "Codal API response validation failed. "
                    "Symbol: %s | Page: %s",
                    symbol,
                    page
                )

                if self.stats:
                    self.stats.api_requests_failed += 1
                    self.stats.api_errors += 1

                raise

            if attempt < MAX_RETRIES - 1:

                logger.warning(
                    "Retrying Codal request. "
                    "Symbol: %s | Page: %s | Attempt: %s/%s",
                    symbol,
                    page,
                    attempt + 1,
                    MAX_RETRIES
                )

            time.sleep(
                RETRY_BACKOFF * (attempt + 1)
            )
    
    def close(self):

        self.session.close()

    def __enter__(self):

        return self

    def __exit__(self, exc_type, exc_val, exc_tb):

        self.close()